// Grid router for four metal layers: m2 vertical, m3 horizontal, m4 vertical, m5 horizontal.
//
// Called by route.py, which writes the problem as text on stdin and reads the
// wires from stdout. Progress goes to stderr.
//
// Method: negotiated congestion (as in the FPGA router PathFinder). Every net is
// first routed as if it were almost alone, and nets may share grid points. A
// shared point gets more expensive with every round, so that all but one of its
// nets find another way. When no point is shared, all wires are legal, because
// wires 4 wide on a pitch of 8 are always 4 apart. Then nets are taken out one
// by one and routed again without disturbing the others, to remove detours.
//
// A net is a tree. It grows from its first pin; each step connects the pin that
// is cheapest to reach from any point of the tree (A* search).
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <ctime>
#include <iostream>
#include <queue>
#include <string>
#include <unordered_set>
#include <vector>

using namespace std;

constexpr int NL = 4;                    // m2, m3, m4, m5
constexpr int FREE = -1, BLOCKED = -2;   // values of own; anything else: reserved for that net
constexpr float NEVER = 1e30f;

static int NX, NY;
static inline int node(int l, int x, int y) { return (l * NY + y) * NX + x; }
static inline int layerOf(int n) { return n / (NX * NY); }
static inline int xOf(int n) { return n % NX; }
static inline int yOf(int n) { return n / NX % NY; }

struct Point { int node; bool v1; };     // v1: a cell pin on m1, reached from m2 through a via
struct Term {
    vector<Point> pts;
    int x0, y0, x1, y1, lo, hi;          // outline and range of layers of the points
    float vias[NL][2][2];                // least cost of vias from a layer, if x / y still have to change
    void finish();
};
struct Net {
    int id;
    vector<Term> terms;
    vector<int> fixed;                   // points covered by shapes that exist already (supply straps)
    vector<int> nodes;                   // grid points of the tree
    vector<pair<int, int>> edges;        // neighbouring points joined by a wire or a via
    vector<int> v1;                      // points with a via down to a cell pin
};

// costs, in units of one grid step
static float VIA = 4, OVER_PIN = 1.5, HIST_STEP = 1, PRES_START = 0.5, PRES_GROW = 1.5, PRES_MAX = 400;
static int ROUNDS = 80, POLISH = 3, MARGIN = 24;
// The bound is stretched by a hair: among paths of equal cost the search then
// goes straight for the pin instead of trying them all.
constexpr float GREED = 1.005;

// Everything about one grid point, in half a cache line: the search is limited by memory.
struct Node {
    int own;                             // FREE, BLOCKED or the only net that may come here
    float extra;                         // fixed extra cost of this point
    float hist;                          // grows while nets fight for this point
    float dist;                          // the rest is search state, valid where a stamp
    uint32_t seen, target, tree;         // equals the serial number of the search or tree
    uint16_t occ;                        // number of nets using this point
    int8_t from;                         // direction of the last step, 6 = start
};
static vector<Node> g;
static vector<Net> nets;
static uint32_t serial = 0, treeSerial = 0;
static float pres;
static bool hard;                        // true: points used by other nets are closed
static long long expanded = 0;

static inline float enter(const Node& p, int net) {
    if (p.own != FREE && p.own != net) return NEVER;
    if (p.occ && hard) return NEVER;
    // The past multiplies the present price. If it were only added, a high price would drown it,
    // and two nets could fight for one point for fifty rounds.
    float c = hard ? 0 : p.hist + pres * p.occ * (1 + p.hist);
    return p.own == net ? c : c + p.extra;
}

// Wires in x need an odd layer (m3, m5), wires in y an even one (m2, m4).
void Term::finish() {
    auto toPins = [&](int l) { return max({lo - l, 0, l - hi}); };
    for (int l = 0; l < NL; ++l)
        for (int needX = 0; needX < 2; ++needX)
            for (int needY = 0; needY < 2; ++needY) {
                int best = toPins(l);
                bool odd = l & 1;
                if ((needX && !odd) || (needY && odd)) {
                    best = 99;
                    for (int m = 0; m < NL; ++m)
                        if ((m & 1) != odd) best = min(best, abs(l - m) + toPins(m));
                }
                vias[l][needX][needY] = best * VIA;
            }
}

struct Entry { float f; int n; bool operator<(const Entry& o) const { return f > o.f; } };

// Lower bound of the cost from a point to the nearest open terminal.
static inline float bound(int l, int x, int y, const Net& net, const vector<int>& open) {
    float best = NEVER;
    for (int t : open) {
        const Term& q = net.terms[t];
        int dx = max({q.x0 - x, 0, x - q.x1}), dy = max({q.y0 - y, 0, y - q.y1});
        best = min(best, dx + dy + q.vias[l][dx > 0][dy > 0]);
    }
    return best * GREED;
}

// Connect one more terminal to the tree. Returns its index, or -1 if none can be reached in the window.
static int connect(Net& net, vector<int>& open, const vector<int>& done, int margin) {
    ++serial;
    int wx0 = NX, wy0 = NY, wx1 = 0, wy1 = 0;
    auto grow = [&](int x0, int y0, int x1, int y1) {
        wx0 = min(wx0, x0), wy0 = min(wy0, y0), wx1 = max(wx1, x1), wy1 = max(wy1, y1);
    };
    for (int t : open) {
        grow(net.terms[t].x0, net.terms[t].y0, net.terms[t].x1, net.terms[t].y1);
        for (const Point& p : net.terms[t].pts) g[p.node].target = serial;
    }
    for (int t : done) grow(net.terms[t].x0, net.terms[t].y0, net.terms[t].x1, net.terms[t].y1);
    static vector<Entry> heap;
    heap.clear();
    auto push = [&](int n, int l, int x, int y, float d, int8_t dir) {
        Node& p = g[n];
        if (p.seen == serial && p.dist <= d) return;
        p.seen = serial, p.dist = d, p.from = dir;
        heap.push_back({d + bound(l, x, y, net, open), n});
        push_heap(heap.begin(), heap.end());
    };
    auto start = [&](int n, float d) { push(n, layerOf(n), xOf(n), yOf(n), d, 6); };
    for (int n : net.nodes) start(n, 0);
    for (int n : net.fixed) start(n, 0);
    // other landing points of pins that are connected already: their m1 joins them
    bool first = net.nodes.empty() && net.fixed.empty();
    for (int t : done)
        for (const Point& p : net.terms[t].pts)
            if (g[p.node].tree != treeSerial) {
                float c = enter(g[p.node], net.id);
                if (c < NEVER) start(p.node, c + (first ? 0 : VIA));
            }
    wx0 = max(0, wx0 - margin), wy0 = max(0, wy0 - margin);
    wx1 = min(NX - 1, wx1 + margin), wy1 = min(NY - 1, wy1 + margin);

    static const int DL[6] = {0, 0, 0, 0, 1, -1}, DX[6] = {1, -1, 0, 0, 0, 0}, DY[6] = {0, 0, 1, -1, 0, 0};
    int goal = -1;
    while (!heap.empty()) {
        pop_heap(heap.begin(), heap.end());
        Entry e = heap.back();
        heap.pop_back();
        int n = e.n, l = layerOf(n), x = xOf(n), y = yOf(n);
        float d0 = g[n].dist;
        if (e.f > d0 + bound(l, x, y, net, open) + 1e-3f) continue;    // an older, worse entry
        ++expanded;
        if (g[n].target == serial) { goal = n; break; }
        for (int d = (l & 1) ? 0 : 2, k = 0; k < 4; ++k, d = k == 2 ? 4 : d + 1) {
            int l2 = l + DL[d], x2 = x + DX[d], y2 = y + DY[d];
            if (l2 < 0 || l2 >= NL || x2 < wx0 || x2 > wx1 || y2 < wy0 || y2 > wy1) continue;
            int m = node(l2, x2, y2);
            float c = enter(g[m], net.id);
            if (c >= NEVER) continue;
            push(m, l2, x2, y2, d0 + c + (d < 4 ? 1 : VIA), d);
        }
    }
    if (goal < 0) return -1;
    int term = -1, n = goal;
    for (int t : open)
        for (const Point& p : net.terms[t].pts) if (p.node == goal) term = t;
    auto take = [&](int m) {
        if (g[m].tree != treeSerial) g[m].tree = treeSerial, net.nodes.push_back(m), ++g[m].occ;
    };
    auto needsV1 = [&](int t, int m) {
        for (const Point& p : net.terms[t].pts)
            if (p.node == m && p.v1 && find(net.v1.begin(), net.v1.end(), m) == net.v1.end()) net.v1.push_back(m);
    };
    while (g[n].from != 6) {
        int d = g[n].from, m = node(layerOf(n) - DL[d], xOf(n) - DX[d], yOf(n) - DY[d]);
        net.edges.push_back({m, n});
        take(n);
        n = m;
    }
    bool isNew = g[n].tree != treeSerial;
    take(n);
    if (isNew) for (int t : done) needsV1(t, n);
    needsV1(term, goal);
    return term;
}

static void rip(Net& net) {
    for (int n : net.nodes) --g[n].occ;
    net.nodes.clear(), net.edges.clear(), net.v1.clear();
}

static bool routeNet(Net& net, int root, int margin) {
    ++treeSerial;
    for (int n : net.fixed) g[n].tree = treeSerial;
    vector<int> open, done;
    for (int t = 0; t < (int)net.terms.size(); ++t)
        (t == root && net.fixed.empty() ? done : open).push_back(t);
    while (!open.empty()) {
        int t = connect(net, open, done, margin);
        if (t < 0) t = connect(net, open, done, max(NX, NY));
        if (t < 0) return false;
        open.erase(find(open.begin(), open.end(), t));
        done.push_back(t);
    }
    return true;
}

static float costOf(const Net& net) {
    float c = 0;
    for (auto& e : net.edges) c += layerOf(e.first) == layerOf(e.second) ? 1 : VIA;
    for (int n : net.nodes) if (g[n].own != net.id) c += g[n].extra;
    return c + VIA * net.v1.size();
}

static bool shares(const Net& net) {
    for (int n : net.nodes) if (g[n].occ > 1) return true;
    return false;
}

static void readProblem() {
    string word;
    while (cin >> word) {
        if (word == "grid") {
            string path;                         // per point, layer by layer, row by row: all own, then all extra
            cin >> NX >> NY >> path;
            size_t n = (size_t)NL * NX * NY;
            vector<int> own(n);
            vector<float> extra(n);
            FILE* f = fopen(path.c_str(), "rb");
            if (!f || fread(own.data(), 4, n, f) != n || fread(extra.data(), 4, n, f) != n) {
                cerr << "cannot read " << path << "\n";
                exit(2);
            }
            fclose(f);
            g.assign(n, Node{});
            for (size_t k = 0; k < n; ++k) g[k].own = own[k], g[k].extra = extra[k];
        } else if (word == "set") {
            string k; float v;
            cin >> k >> v;
            if (k == "via") VIA = v;
            else if (k == "over_pin") OVER_PIN = v;
            else if (k == "rounds") ROUNDS = v;
            else if (k == "polish") POLISH = v;
            else if (k == "margin") MARGIN = v;
            else { cerr << "unknown setting " << k << "\n"; exit(2); }
        } else if (word == "net") {              // net ID nterms, then per terminal: npoints (l x y)...; l = -1: m1
            Net net; int nt;
            cin >> net.id >> nt;
            for (int t = 0; t < nt; ++t) {
                Term q{{}, NX, NY, 0, 0, NL, 0, {}};
                int np;
                cin >> np;
                for (int k = 0; k < np; ++k) {
                    int l, x, y;
                    cin >> l >> x >> y;
                    bool v1 = l < 0;
                    l = max(l, 0);
                    if (x < 0 || y < 0 || x >= NX || y >= NY) { cerr << "pin outside the grid, net " << net.id << "\n"; exit(2); }
                    q.pts.push_back({node(l, x, y), v1});
                    q.x0 = min(q.x0, x), q.x1 = max(q.x1, x), q.y0 = min(q.y0, y), q.y1 = max(q.y1, y);
                    q.lo = min(q.lo, l), q.hi = max(q.hi, l);
                }
                net.terms.push_back(q);
            }
            int nf;                              // then the number of rectangles that belong to the net already
            cin >> nf;
            for (int k = 0; k < nf; ++k) {
                int l, x0, y0, x1, y1;
                cin >> l >> x0 >> y0 >> x1 >> y1;
                for (int y = y0; y <= y1; ++y)
                    for (int x = x0; x <= x1; ++x) net.fixed.push_back(node(l, x, y));
            }
            nets.push_back(net);
        } else { cerr << "unknown word " << word << "\n"; exit(2); }
    }
}

static void writeWires() {
    for (Net& net : nets) {
        printf("net %d\n", net.id);
        // join edges on the same line to segments
        vector<pair<int, int>> wires;
        vector<uint8_t> covered(net.nodes.size(), 0);
        for (auto e : net.edges) {
            if (e.first > e.second) swap(e.first, e.second);
            if (layerOf(e.first) != layerOf(e.second))
                printf("via %d %d %d\n", layerOf(e.first) + 1, xOf(e.first), yOf(e.first));
            else wires.push_back(e);
        }
        for (int n : net.v1) printf("via 0 %d %d\n", xOf(n), yOf(n));
        sort(wires.begin(), wires.end(), [](auto& a, auto& b) {
            auto key = [](int n) {
                int l = layerOf(n);
                return (l & 1) ? make_tuple(l, yOf(n), xOf(n)) : make_tuple(l, xOf(n), yOf(n));
            };
            return key(a.first) < key(b.first);
        });
        vector<int> touched;
        for (size_t k = 0; k < wires.size();) {
            size_t j = k;
            touched.push_back(wires[k].first);
            while (j + 1 < wires.size() && wires[j + 1].first == wires[j].second) touched.push_back(wires[j].second), ++j;
            touched.push_back(wires[j].second);
            int a = wires[k].first, b = wires[j].second;
            printf("seg %d %d %d %d %d\n", layerOf(a), xOf(a), yOf(a), xOf(b), yOf(b));
            k = j + 1;
        }
        sort(touched.begin(), touched.end());
        for (int n : net.nodes)
            if (!binary_search(touched.begin(), touched.end(), n))
                printf("seg %d %d %d %d %d\n", layerOf(n), xOf(n), yOf(n), xOf(n), yOf(n));
        // where a via lands on a shape that was there before
        unordered_set<int> own(net.nodes.begin(), net.nodes.end());
        for (auto& e : net.edges)
            for (int n : {e.first, e.second})
                if (layerOf(e.first) != layerOf(e.second) && !own.count(n)) printf("landing %d %d %d\n", layerOf(n), xOf(n), yOf(n));
    }
}

int main() {
    ios::sync_with_stdio(false);
    readProblem();
    for (Net& net : nets)
        for (Term& t : net.terms) t.finish();
    for (Net& net : nets)                        // passing over a pin of another net makes its life harder
        for (Term& t : net.terms)
            for (Point& p : t.pts)
                if (p.v1) g[p.node].extra += OVER_PIN * 3 / t.pts.size();
    vector<int> order(nets.size());
    vector<int> size(nets.size());
    for (size_t k = 0; k < nets.size(); ++k) {
        order[k] = k;
        int x0 = NX, y0 = NY, x1 = 0, y1 = 0;
        for (Term& t : nets[k].terms) x0 = min(x0, t.x0), y0 = min(y0, t.y0), x1 = max(x1, t.x1), y1 = max(y1, t.y1);
        size[k] = x1 - x0 + y1 - y0;
    }
    stable_sort(order.begin(), order.end(), [&](int a, int b) { return size[a] < size[b]; });

    pres = PRES_START, hard = false;
    size_t overused = 0;
    for (int round = 0; round < ROUNDS; ++round) {
        int moved = 0;
        for (int k : order) {
            Net& net = nets[k];
            if (round && !shares(net)) continue;
            rip(net);
            ++moved;
            if (!routeNet(net, 0, MARGIN + 4 * round)) {
                cerr << "net " << net.id << " cannot be connected at all: a pin is walled in\n";
                exit(3);
            }
        }
        overused = 0;
        for (Node& p : g)
            if (p.occ > 1) ++overused, p.hist += HIST_STEP * (1 + 0.3f * round) * (p.occ - 1);
        fprintf(stderr, "round %d: %d nets routed, %zu points shared, %lld M points searched, %.0f s\n", round, moved,
                overused, expanded / 1000000, clock() / double(CLOCKS_PER_SEC));
        if (!overused) break;
        pres = min(pres * PRES_GROW, PRES_MAX);
    }
    // polish: hard walls, keep the better of old and new
    hard = true;
    for (int pass = 0; pass < POLISH && !overused; ++pass) {
        double before = 0, after = 0;
        for (int k : order) {
            Net& net = nets[k];
            int nt = net.terms.size();
            vector<int> roots{0};
            if (nt > 2 && net.fixed.empty()) roots.insert(roots.end(), {nt - 1, nt / 2});
            before += costOf(net);
            for (int root : roots) {
                float old = costOf(net);
                Net keep = net;
                rip(net);
                bool ok = routeNet(net, root, MARGIN);
                if (!ok || costOf(net) >= old - 1e-3f) {
                    rip(net);
                    net = keep;
                    for (int n : net.nodes) ++g[n].occ;
                }
            }
            after += costOf(net);
        }
        fprintf(stderr, "polish %d: cost %.0f -> %.0f, %.0f s\n", pass, before, after, clock() / double(CLOCKS_PER_SEC));
    }
    writeWires();
    if (overused)
        for (Net& net : nets)
            for (int n : net.nodes)
                if (g[n].occ > 1) printf("shared %d %d %d %d\n", net.id, layerOf(n), xOf(n), yOf(n));
    return overused ? 1 : 0;
}
