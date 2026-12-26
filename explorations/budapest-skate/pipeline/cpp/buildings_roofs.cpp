// Surfaces of sloping roofs for pipeline/buildings_roofs.py. The method and all constants are explained there.
//
// Everything is done with convex pieces. The outline comes as triangles. Each triangle is cut along the lines on which two sides of the
// house are equally near, and at the limits of what a slope reaches. In the end the pieces of one slope are joined again (class Joiner).

#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <limits>
#include <tuple>
#include <unordered_map>
#include <vector>

namespace {

const double NOTHING = 1e-7;                                         // m2, smaller pieces are dropped
const double INF = std::numeric_limits<double>::infinity();
const double BOX = 9.0;                                              // m, margin around the outline for slopes without a limit
enum Kind : uint8_t { SLOPE, GABLE, FLAT, PARAPET };
enum Shape { PLAIN, MANSARD };

struct Rules { double knee, knee_slope, knee_share, deepest, tip, tip_share, behind, ledge, too_deep, same, gap, thin, fin; };       // same order as RULES in buildings_roofs.py
struct P { double x, y; };
typedef std::vector<P> Ring;
typedef std::vector<Ring> Rings;

double area(const Ring& r) {                                         // positive when counter-clockwise
    double s = 0;
    for (size_t i = 1; i + 1 < r.size(); i++) s += (r[i].x - r[0].x) * (r[i + 1].y - r[0].y) - (r[i].y - r[0].y) * (r[i + 1].x - r[0].x);
    return s / 2;
}

Ring clip(const Ring& r, double a, double b, double c) {             // part of a convex ring with a x + b y <= c
    Ring out;
    const size_t n = r.size();
    out.reserve(n + 2);
    for (size_t k = 0; k < n; k++) {
        const P p = r[k ? k - 1 : n - 1], q = r[k];
        const double dp = a * p.x + b * p.y - c, dq = a * q.x + b * q.y - c;
        if ((dp <= 0) != (dq <= 0)) {
            const double t = dp / (dp - dq);
            out.push_back({p.x + t * (q.x - p.x), p.y + t * (q.y - p.y)});
        }
        if (dq <= 0) out.push_back(q);
    }
    if (out.size() < 3) out.clear();
    return out;
}

Ring common(Ring r, const Ring& domain, Rings* outside = nullptr) {  // part of r in a convex, counter-clockwise domain; the rest goes to outside
    for (size_t k = 0; k < domain.size() && !r.empty(); k++) {
        const P p = domain[k ? k - 1 : domain.size() - 1], q = domain[k];
        const double a = q.y - p.y, b = p.x - q.x, c = a * p.x + b * p.y;
        if (outside) {
            Ring o = clip(r, -a, -b, -c);
            if (area(o) > NOTHING) outside->push_back(std::move(o));
        }
        r = clip(r, a, b, c);
    }
    return r;
}

// ------------------------------------------------------------------------------------------------ sides and how far their slopes reach

struct Side {
    P p, q;
    double ux, uy, nx, ny, length, c;                                // along, inwards; distance of a point: nx x + ny y + c
    bool sloping;
    int before, start = -1, end = -1;                                // the side before it; tracks of the corners at p and at q
    double distance(P a) const { return nx * a.x + ny * a.y + c; }
    double way(P a) const {                                          // the same, but to the side itself, not to its line
        const double along = (a.x - p.x) * ux + (a.y - p.y) * uy, deep = (a.x - p.x) * nx + (a.y - p.y) * ny;
        return distance(a) - deep + std::hypot(std::max({-along, along - length, 0.0}), deep);
    }
};

struct Track { P o, v; double end; };                                // way of a corner while the outline shrinks: o + t v for t < end

void set_tracks(std::vector<Side>& sides, std::vector<Track>& tracks) {
    std::vector<int> inner;
    for (Side& b : sides) {
        Side& a = sides[b.before];
        const double sine = a.ux * b.uy - a.uy * b.ux;
        if (!(a.sloping || b.sloping) || std::fabs(sine) < 0.03 || (sine > 0 && a.sloping && b.sloping)) continue;
        const double wa = a.sloping, wb = b.sloping;
        Track t{b.p, {(wa * b.ny - wb * a.ny) / sine, (a.nx * wb - b.nx * wa) / sine}, INF};
        if (sine > 0) {                                              // along an upright side to its end
            t.end = (a.sloping ? b : a).length / std::max(std::hypot(t.v.x, t.v.y), 1e-9);
        } else {                                                     // to the first wall
            for (const Side& w : sides) {
                const double d = t.v.x * w.nx + t.v.y * w.ny;
                if (&w == &a || &w == &b || std::fabs(d) < 1e-9) continue;
                const double time = ((w.p.x - b.p.x) * w.nx + (w.p.y - b.p.y) * w.ny) / d;
                const double along = (b.p.x + time * t.v.x - w.p.x) * w.ux + (b.p.y + time * t.v.y - w.p.y) * w.uy;
                if (time > 1e-6 && time < t.end && along >= -1e-6 && along <= w.length + 1e-6) t.end = time;
            }
            inner.push_back(int(tracks.size()));
        }
        a.end = b.start = int(tracks.size());
        tracks.push_back(t);
    }
    std::vector<std::tuple<double, double, double, int, int>> meet;  // a track ends where it meets one that was there earlier
    for (size_t i = 0; i < inner.size(); i++)
        for (size_t j = 0; j < i; j++) {
            const Track &a = tracks[inner[i]], &b = tracks[inner[j]];
            const double det = a.v.x * b.v.y - a.v.y * b.v.x, dx = b.o.x - a.o.x, dy = b.o.y - a.o.y;
            if (std::fabs(det) < 1e-9) continue;
            const double ta = (dx * b.v.y - dy * b.v.x) / det, tb = (dx * a.v.y - dy * a.v.x) / det;
            if (ta > 1e-6 && tb > 1e-6) meet.push_back({std::max(ta, tb), ta, tb, inner[i], inner[j]});
        }
    std::sort(meet.begin(), meet.end());
    for (const auto& [last, ta, tb, i, j] : meet) {
        Track &a = tracks[i], &b = tracks[j];
        if (ta > a.end + 1e-6 || tb > b.end + 1e-6) continue;
        const bool same = std::fabs(ta - tb) < 0.02 * last;
        if (ta > tb || same) a.end = std::min(a.end, ta);
        if (tb > ta || same) b.end = std::min(b.end, tb);
    }
}

Ring reach(const Side& s, const std::vector<Track>& tracks, double far, double more) {      // convex ground that a slope can cover
    auto at = [&](double along, double deep) { return P{s.p.x + along * s.ux + deep * s.nx, s.p.y + along * s.uy + deep * s.ny}; };
    double lo = -more, hi = s.length + more;
    Ring r{at(lo, -more), at(hi, -more)}, last;
    if (s.end >= 0) {
        const Track& t = tracks[s.end];
        const double x = std::min(t.end, far), out = s.length + x * (t.v.x * s.ux + t.v.y * s.uy);
        if (out > hi) r.push_back(at(hi = out, x));
    }
    if (s.start >= 0) {
        const Track& t = tracks[s.start];
        const double x = std::min(t.end, far), out = x * (t.v.x * s.ux + t.v.y * s.uy);
        if (out < lo) last.push_back(at(lo = out, x));
    }
    r.push_back(at(hi, far));
    r.push_back(at(lo, far));
    r.insert(r.end(), last.begin(), last.end());
    return r;
}

struct Piece { Ring ring; int face; };

// Cut the cells into the parts in which each side is the nearest one of those whose domain covers the place. Without domains every slope
// reaches everywhere. Places that no domain covers go to rest.
void lowest(const std::vector<Side>& sides, const std::vector<int>& active, const Rings& domain, const Rings& cells, std::vector<Piece>& out, Rings& rest) {
    const bool everywhere = domain.empty();
    Rings parts, next;
    for (const Ring& cell : cells) {
        if (!everywhere) {
            parts = {cell};
            for (size_t i = 0; i < active.size() && !parts.empty(); i++) {
                next.clear();
                for (const Ring& r : parts) common(r, domain[i], &next);
                parts.swap(next);
            }
            rest.insert(rest.end(), parts.begin(), parts.end());
        }
        for (size_t i = 0; i < active.size(); i++) {
            const Side& s = sides[active[i]];
            const Ring first = everywhere ? cell : common(cell, domain[i]);
            if (area(first) < NOTHING) continue;
            parts = {first};
            for (size_t j = 0; j < active.size() && !parts.empty(); j++) {
                const Side& o = sides[active[j]];
                const double a = o.nx - s.nx, b = o.ny - s.ny, c = s.c - o.c;          // o is nearer where a x + b y < c
                const bool parallel = std::fabs(a) + std::fabs(b) < 1e-9;
                if (i == j || (parallel && !(c > 1e-9 || (std::fabs(c) <= 1e-9 && j < i)))) continue;
                next.clear();
                for (const Ring& r : parts) {
                    const Ring lost = parallel ? r : clip(r, a, b, c);
                    const Ring taken = everywhere || area(lost) < NOTHING ? lost : common(lost, domain[j]);
                    if (area(taken) < NOTHING) {
                        next.push_back(r);
                        continue;
                    }
                    if (!parallel) {
                        Ring keep = clip(r, -a, -b, -c);
                        if (area(keep) > NOTHING) next.push_back(std::move(keep));
                    }
                    if (!everywhere && area(lost) - area(taken) > NOTHING) common(lost, domain[j], &next);
                }
                parts.swap(next);
            }
            for (const Ring& r : parts) out.push_back({r, active[i]});
        }
    }
}

// A place close to a sloping side must be low. Where a slope from far away covers it, beside a small step of the wall, it would stand up
// like a fin. Only close places are tested: from further away the way to a side can lead round the corner of a party wall.
bool too_deep(const Piece& piece, const std::vector<Side>& sides, const std::vector<int>& active, const Rules& rules) {
    P m{0, 0};
    for (P q : piece.ring) m.x += q.x / double(piece.ring.size()), m.y += q.y / double(piece.ring.size());
    const double own = sides[piece.face].distance(m);
    for (int i : active) {
        const double way = sides[i].way(m);
        if (way < rules.behind && way + rules.too_deep < own) return true;
    }
    return false;
}

// Distance from the wall at which the roof is highest. Between the limits of two slopes slivers can be left over for a slope far away.
// They mostly vanish when points are merged. So the pieces that nearly reach the depth must have some area together, or it does not count.
double depth(const std::vector<Side>& sides, const std::vector<Piece>& pieces, const Rules& rules) {
    std::vector<std::pair<double, double>> reached;                  // minus the distance, so that the deepest piece is the first; area
    double all = 0, sum = 0;
    for (const Piece& p : pieces) {
        double d = 0;
        for (P q : p.ring) d = std::max(d, sides[p.face].distance(q));
        reached.push_back({-d, area(p.ring)});
        all += reached.back().second;
    }
    std::sort(reached.begin(), reached.end());
    size_t next = 0;
    for (const auto& [d, own] : reached) {
        for (; next < reached.size() && reached[next].first <= rules.tip * d; next++) sum += reached[next].second;
        if (sum >= rules.tip_share * all) return -d;
    }
    return 0;
}

// ------------------------------------------------------------------------------------------------ from pieces to a mesh

struct Face { double a, b, c; Kind kind; };                          // height above the eave: a x + b y + c
struct Hidden { P a, b; double top; };                               // stretch of the outline behind a neighbour of this height above the eave
struct Mesh { std::vector<std::array<double, 3>> v; std::vector<std::array<int, 3>> f; std::vector<uint8_t> kind; };

struct Length { P a, b; double length, width; };                     // longest side of a convex piece, and how wide the piece is at the middle of it

Length longest(const Ring& r) {
    Length l{{0, 0}, {0, 0}, 0, 0};
    for (size_t i = 0, j = r.size() - 1; i < r.size(); j = i++) {
        const double d = std::hypot(r[i].x - r[j].x, r[i].y - r[j].y);
        if (d > l.length) l = {r[j], r[i], d, 0};
    }
    const P m{(l.a.x + l.b.x) / 2, (l.a.y + l.b.y) / 2}, n{(l.a.y - l.b.y) / l.length, (l.b.x - l.a.x) / l.length};
    l.width = INF;
    for (size_t i = 0, j = r.size() - 1; i < r.size(); j = i++) {    // the first side that the way from the middle straight into the piece meets
        const double dx = r[i].x - r[j].x, dy = r[i].y - r[j].y, out = n.x * dy - n.y * dx;
        if (out > 1e-9) l.width = std::min(l.width, ((r[j].x - m.x) * dy - (r[j].y - m.y) * dx) / out);
    }
    return l;
}

// The slopes end at the simplified outline. Between it and a party wall that runs a little askew a strip some centimetres wide can be left, and it goes to
// a slope far away. The strip itself is never seen, but it is higher or lower than the roof beside it, and the upright faces that close this gap stand on
// the roof like a fin. It must go to the face beside it. The strip can be the tail of a wide piece, so pieces are looked at in parts: what lies along an
// upright side is cut off, and that and all slender pieces are cut across at their corners.
// profile: (distance from the side, height) of the section of the roof.
void absorb_fins(std::vector<Piece>& pieces, const std::vector<Side>& sides, const std::vector<std::pair<double, double>>& profile, const Rules& rules) {
    auto height = [&](int side, P p) {
        const double d = sides[side].distance(p);
        size_t k = 1;
        while (k + 1 < profile.size() && profile[k].first < d) k++;
        const auto [d0, z0] = profile[k - 1];
        const auto [d1, z1] = profile[k];
        return z0 + (z1 - z0) * (d - d0) / (d1 - d0);
    };
    auto inside = [](const Ring& r, P p) {
        for (size_t i = 0, j = r.size() - 1; i < r.size(); j = i++)
            if ((r[i].x - r[j].x) * (p.y - r[j].y) - (r[i].y - r[j].y) * (p.x - r[j].x) < 0) return false;
        return true;
    };
    auto beside = [&](const Ring& strip, int own) {                  // the face that a part should belong to
        const Length l = longest(strip);
        double least = INF;
        int face = own;
        if (l.width > rules.thin) return own;
        for (double way : {-2 * rules.same, l.width + 2 * rules.same}) {       // just outside its long side, just outside the opposite one
            const double off = way / l.length;
            const P p{(l.a.x + l.b.x) / 2 - off * (l.b.y - l.a.y), (l.a.y + l.b.y) / 2 + off * (l.b.x - l.a.x)};
            for (const Piece& o : pieces) {
                if (!inside(o.ring, p)) continue;
                const double gap = std::fabs(height(o.face, p) - height(own, p));
                if (gap < least) least = gap, face = o.face;
                break;
            }
        }
        return least > rules.fin ? face : own;
    };
    std::vector<Piece> out;
    for (const Piece& piece : pieces) {
        std::vector<Ring> strips, parts;
        Ring rest = piece.ring;
        for (const Side& s : sides) {
            if (s.sloping || rest.empty()) continue;
            Ring strip = clip(rest, s.nx, s.ny, rules.thin - s.c), body = clip(rest, -s.nx, -s.ny, s.c - rules.thin);
            if (area(strip) < NOTHING || area(body) < NOTHING) continue;
            strips.push_back(std::move(strip));
            rest = std::move(body);
        }
        strips.push_back(std::move(rest));
        for (Ring& strip : strips) {
            const Length l = longest(strip);
            if (l.width < 2 * rules.thin) {
                const double ux = (l.b.x - l.a.x) / l.length, uy = (l.b.y - l.a.y) / l.length;
                const Ring corners = strip;
                for (P c : corners) {
                    const double at = ux * c.x + uy * c.y;
                    Ring tail = clip(strip, ux, uy, at), body = clip(strip, -ux, -uy, -at);
                    if (area(tail) < NOTHING || area(body) < NOTHING) continue;
                    parts.push_back(std::move(tail));
                    strip = std::move(body);
                }
            }
            parts.push_back(std::move(strip));
        }
        std::vector<int> face;
        bool fin = false;
        for (const Ring& part : parts) {
            face.push_back(beside(part, piece.face));
            fin = fin || face.back() != piece.face;
        }
        for (size_t k = 0; fin && k < parts.size(); k++) out.push_back({parts[k], face[k]});
        if (!fin) out.push_back(piece);
    }
    pieces.swap(out);
}

class Joiner {
    struct Edge { int face, a, b; };
    typedef std::vector<int> Loop;
    const Rules& rules;
    const std::vector<Face>& faces;
    const std::vector<Hidden>& hidden;
    Mesh& mesh;
    std::vector<P> at;                                               // the points; the first ones are the corners of the outline
    std::unordered_map<int64_t, std::vector<int>> grid;
    std::vector<Edge> edges;
    std::vector<std::vector<std::pair<double, int>>> corner;         // of every point: heights and numbers of the corners of the mesh there

    int point(P p) {                                                 // one point for all that are closer than rules.same
        const int64_t cx = int64_t(std::floor(p.x / rules.same)), cy = int64_t(std::floor(p.y / rules.same));
        auto key = [](int64_t x, int64_t y) { return x * 100000007 + y; };
        int best = -1;
        double near = rules.same * rules.same;
        for (int64_t x = cx - 1; x <= cx + 1; x++)
            for (int64_t y = cy - 1; y <= cy + 1; y++) {
                const auto cell = grid.find(key(x, y));
                if (cell == grid.end()) continue;
                for (int i : cell->second) {
                    const double d = (at[i].x - p.x) * (at[i].x - p.x) + (at[i].y - p.y) * (at[i].y - p.y);
                    if (d < near) near = d, best = i;
                }
            }
        if (best >= 0) return best;
        at.push_back(p);
        grid[key(cx, cy)].push_back(int(at.size()) - 1);
        return int(at.size()) - 1;
    }

    void cancel() {                                                  // edges that run both ways within one face are no edges
        auto key = [](const Edge& e) { return std::make_tuple(e.face, std::min(e.a, e.b), std::max(e.a, e.b)); };
        std::sort(edges.begin(), edges.end(), [&](const Edge& x, const Edge& y) { return key(x) < key(y); });
        std::vector<Edge> left;
        for (size_t i = 0, j; i < edges.size(); i = j) {
            const auto [face, lo, hi] = key(edges[i]);
            int net = 0;
            for (j = i; j < edges.size() && key(edges[j]) == key(edges[i]); j++) net += edges[j].a == lo ? 1 : -1;
            for (; net > 0; net--) left.push_back({face, lo, hi});
            for (; net < 0; net++) left.push_back({face, hi, lo});
        }
        edges.swap(left);
    }

    bool insert() {                                                  // points on an edge divide it. They and its ends were moved by up to rules.same
        const double wide = 2.01 * rules.same;
        std::vector<Edge> out;
        std::vector<std::pair<double, int>> on;
        for (const Edge& e : edges) {
            const P p = at[e.a], q = at[e.b];
            const double length = std::hypot(q.x - p.x, q.y - p.y), ux = (q.x - p.x) / length, uy = (q.y - p.y) / length;
            const double x0 = std::min(p.x, q.x) - wide, x1 = std::max(p.x, q.x) + wide, y0 = std::min(p.y, q.y) - wide, y1 = std::max(p.y, q.y) + wide;
            on.clear();
            for (int i = 0; i < int(at.size()); i++) {
                const P m = at[i];
                if (m.x < x0 || m.x > x1 || m.y < y0 || m.y > y1 || i == e.a || i == e.b) continue;
                const double along = (m.x - p.x) * ux + (m.y - p.y) * uy, off = std::fabs((m.x - p.x) * uy - (m.y - p.y) * ux);
                if (off < wide && along * (length - along) > off * off) on.push_back({along, i});       // it sees the edge under more than 90 degrees
            }
            std::sort(on.begin(), on.end());
            int a = e.a;
            for (const auto& [along, i] : on) out.push_back({e.face, a, i}), a = i;
            out.push_back({e.face, a, e.b});
        }
        const bool more = out.size() > edges.size();
        edges.swap(out);
        return more;
    }

    std::vector<Loop> loops(size_t first, size_t last) const {       // closed ways of the edges first..last, which belong to one face
        std::vector<Loop> out;
        std::vector<char> used(last - first, 0);
        std::unordered_map<int, std::vector<size_t>> from;
        for (size_t k = first; k < last; k++) from[edges[k].a].push_back(k);
        for (size_t k = first; k < last; k++) {
            if (used[k - first]) continue;
            Loop way{edges[k].a};
            for (size_t e = k, next = k; next < last; e = next) {
                used[e - first] = 1;
                const int a = edges[e].a, b = edges[e].b;
                const auto seen = std::find(way.begin(), way.end(), b);
                if (seen != way.end()) {                             // back at a point of the way: a loop is complete
                    if (way.end() - seen > 2) out.emplace_back(seen, way.end());
                    way.erase(seen, way.end());
                }
                way.push_back(b);
                double best = -10;
                next = last;
                for (size_t m : from[b]) {                           // the leftmost way on keeps loops apart that touch in a point
                    if (used[m - first]) continue;
                    const P in{at[b].x - at[a].x, at[b].y - at[a].y}, go{at[edges[m].b].x - at[b].x, at[edges[m].b].y - at[b].y};
                    const double angle = std::atan2(in.x * go.y - in.y * go.x, in.x * go.x + in.y * go.y);
                    if (angle > best) best = angle, next = m;
                }
            }
        }
        return out;
    }

    std::vector<char> straight(int fixed) const {                    // points that no face needs: on a line between their only two neighbours
        std::vector<std::vector<int>> beside(at.size());
        auto has = [&](int a, int b) { return std::find(beside[a].begin(), beside[a].end(), b) != beside[a].end(); };
        for (const Edge& e : edges) {
            if (!has(e.a, e.b)) beside[e.a].push_back(e.b);
            if (!has(e.b, e.a)) beside[e.b].push_back(e.a);
        }
        std::vector<char> gone(at.size(), 0);
        for (int i = fixed; i < int(at.size()); i++) {
            if (beside[i].size() != 2) continue;
            const int a = beside[i][0], b = beside[i][1];
            const double dx = at[b].x - at[a].x, dy = at[b].y - at[a].y, length = std::hypot(dx, dy), x = at[i].x - at[a].x, y = at[i].y - at[a].y;
            const double along = (x * dx + y * dy) / length;
            if (std::fabs(x * dy - y * dx) / length > rules.same || along < 0 || along > length || has(a, b)) continue;
            gone[i] = 1;
            std::replace(beside[a].begin(), beside[a].end(), i, b);
            std::replace(beside[b].begin(), beside[b].end(), i, a);
        }
        return gone;
    }

    double size(const Loop& r) const {
        Ring p;
        for (int i : r) p.push_back(at[i]);
        return area(p);
    }

    double turn(int i, int j, int k) const {                         // positive if the way i, j, k turns left
        return (at[j].x - at[i].x) * (at[k].y - at[i].y) - (at[j].y - at[i].y) * (at[k].x - at[i].x);
    }

    bool contains(const Loop& r, P p) const {
        bool in = false;
        for (size_t i = 0, j = r.size() - 1; i < r.size(); j = i++) {
            const P a = at[r[i]], b = at[r[j]];
            if ((a.y > p.y) != (b.y > p.y) && p.x < (b.x - a.x) * (p.y - a.y) / (b.y - a.y) + a.x) in = !in;
        }
        return in;
    }

    bool crosses(int a, int b, const Loop& r) const {                // does the line between two points cut an edge of the loop?
        for (size_t i = 0, j = r.size() - 1; i < r.size(); j = i++) {
            const int c = r[j], d = r[i];
            if (a == c || a == d || b == c || b == d) continue;
            if (turn(a, b, c) * turn(a, b, d) <= 0 && turn(c, d, a) * turn(c, d, b) <= 0) return true;
        }
        return false;
    }

    bool opens(const Loop& r, size_t i, int k) const {               // does the line from corner i of the loop to point k start inside the loop?
        const int a = r[i ? i - 1 : r.size() - 1], b = r[i], c = r[i + 1 < r.size() ? i + 1 : 0];
        const bool one = turn(a, b, k) > 0, two = turn(b, c, k) > 0;
        return turn(a, b, c) > 0 ? one && two : one || two;
    }

    // Join holes to the outer loop by lines that run both ways. A point with such a line is in the loop twice, so the right place matters.
    // There always is a free line. Should rounding hide it, the roof covers a wrong area, and buildings_roofs.py reports that.
    void cut_open(Loop& outer, std::vector<Loop> holes) const {
        while (!holes.empty()) {
            std::vector<std::tuple<double, size_t, size_t, size_t>> lines;
            for (size_t h = 0; h < holes.size(); h++)
                for (size_t i = 0; i < outer.size(); i++)
                    for (size_t k = 0; k < holes[h].size(); k++) {
                        const P a = at[outer[i]], b = at[holes[h][k]];
                        lines.push_back({(a.x - b.x) * (a.x - b.x) + (a.y - b.y) * (a.y - b.y), h, i, k});
                    }
            std::sort(lines.begin(), lines.end());
            size_t pick = 0;
            for (; pick < lines.size(); pick++) {
                const auto& [d, h, i, k] = lines[pick];
                const bool touch = outer[i] == holes[h][k];          // then the line has no length, and the first side of the hole must start inside
                bool free = opens(outer, i, touch ? holes[h][(k + 1) % holes[h].size()] : holes[h][k]) && !crosses(outer[i], holes[h][k], outer);
                for (const Loop& o : holes) free = free && !crosses(outer[i], holes[h][k], o);
                if (free) break;
            }
            const auto [d, h, i, k] = lines[pick < lines.size() ? pick : 0];
            Loop way(holes[h].begin() + k, holes[h].end());
            way.insert(way.end(), holes[h].begin(), holes[h].begin() + k + 1);
            if (outer[i] == holes[h][k]) way.erase(way.begin());
            else way.push_back(outer[i]);
            outer.insert(outer.begin() + i + 1, way.begin(), way.end());
            holes.erase(holes.begin() + h);
        }
    }

    void ears(Loop r, std::vector<std::array<int, 3>>& out) const {  // triangles of a loop, well-shaped ones first
        const double tolerance[] = {2.01 * rules.same, 1e-9, -INF};  // how far outside a triangle a point still forbids it; the last one: never
        size_t level = 0;
        while (r.size() > 2 && level < 3) {
            const size_t n = r.size();
            double best = 1e-9;
            size_t ear = n;
            for (size_t i = 0; i < n; i++) {
                const int ia = r[i ? i - 1 : n - 1], ib = r[i], ic = r[i + 1 < n ? i + 1 : 0];
                const P a = at[ia], b = at[ib], c = at[ic];
                const double ab = std::hypot(b.x - a.x, b.y - a.y), bc = std::hypot(c.x - b.x, c.y - b.y), ca = std::hypot(a.x - c.x, a.y - c.y);
                const double twice = (b.x - a.x) * (c.y - b.y) - (b.y - a.y) * (c.x - b.x), longest = std::max({ab, bc, ca});
                if (twice < 1e-6 || twice / (longest * longest) <= best) continue;
                bool free = true;
                for (size_t k = 0; k < n && free; k++) {
                    const int id = r[k];
                    if (id == ia || id == ib || id == ic) continue;
                    const P d = at[id];
                    const double e = ((b.x - a.x) * (d.y - a.y) - (b.y - a.y) * (d.x - a.x)) / ab, f = ((c.x - b.x) * (d.y - b.y) - (c.y - b.y) * (d.x - b.x)) / bc,
                                 g = ((a.x - c.x) * (d.y - c.y) - (a.y - c.y) * (d.x - c.x)) / ca;
                    free = std::min({e, f, g}) < -tolerance[level];
                }
                if (free) best = twice / (longest * longest), ear = i;
            }
            if (ear == n) {
                level++;
                continue;
            }
            out.push_back({r[ear ? ear - 1 : n - 1], r[ear], r[ear + 1 < n ? ear + 1 : 0]});
            r.erase(r.begin() + ear);
        }
    }

    double height(int face, int i) const { return faces[face].a * at[i].x + faces[face].b * at[i].y + faces[face].c; }

    int vertex(int i, double z) {
        for (const auto& [h, k] : corner[i])
            if (std::fabs(h - z) <= rules.gap) return k;
        corner[i].push_back({z, int(mesh.v.size())});
        mesh.v.push_back({at[i].x, at[i].y, z});
        return int(mesh.v.size()) - 1;
    }

    void triangle(int a, int b, int c, Kind kind) {
        if (a == b || b == c || c == a) return;
        mesh.f.push_back({a, b, c});
        mesh.kind.push_back(kind);
    }

    void upright(int a, int b, double low_a, double low_b, double high_a, double high_b, Kind kind) {      // looks to the right of the way from a to b
        const int la = vertex(a, low_a), lb = vertex(b, low_b), ha = vertex(a, high_a), hb = vertex(b, high_b);
        triangle(la, lb, hb, kind);
        triangle(la, hb, ha, kind);
    }

    bool behind_neighbour(int a, int b, double top) const {
        for (const Hidden& h : hidden) {
            if (h.top < top - 0.05) continue;
            const double dx = h.b.x - h.a.x, dy = h.b.y - h.a.y, length = std::hypot(dx, dy);
            auto on = [&](P p) {
                const double x = p.x - h.a.x, y = p.y - h.a.y, along = (x * dx + y * dy) / length;
                return std::fabs(x * dy - y * dx) / length <= 0.25 && along > -0.2 && along < length + 0.2;
            };
            if (on(at[a]) && on(at[b])) return true;
        }
        return false;
    }

public:
    Joiner(const Rules& r, const std::vector<Face>& f, const std::vector<Hidden>& h, Mesh& m) : rules(r), faces(f), hidden(h), mesh(m) {}

    void run(const Ring& corners, const std::vector<Piece>& pieces) {
        for (P p : corners) point(p);
        const int fixed = int(at.size());
        for (const Piece& p : pieces) {
            Loop ids;
            for (P q : p.ring) ids.push_back(point(q));
            for (size_t i = 0, j = ids.size() - 1; i < ids.size(); j = i++)
                if (ids[j] != ids[i]) edges.push_back({p.face, ids[j], ids[i]});
        }
        cancel();
        for (int pass = 0; pass < 4 && insert(); pass++) cancel();
        const std::vector<char> gone = straight(fixed);
        corner.resize(at.size());

        const double tiny = 10 * rules.same * rules.same;            // m2, loops that are no larger get no triangles
        std::vector<Edge> border;
        for (size_t i = 0, j; i < edges.size(); i = j) {
            const int face = edges[i].face;
            for (j = i; j < edges.size() && edges[j].face == face; j++) {}
            std::vector<Loop> outer, holes;
            for (Loop& r : loops(i, j)) {
                r.erase(std::remove_if(r.begin(), r.end(), [&](int k) { return gone[k]; }), r.end());
                for (size_t k = 0, l = r.size() - 1; r.size() > 1 && k < r.size(); l = k++) border.push_back({face, r[l], r[k]});
                if (r.size() > 2 && std::fabs(size(r)) > tiny) (size(r) > 0 ? outer : holes).push_back(r);
            }
            std::vector<std::vector<Loop>> inside(outer.size());
            for (const Loop& h : holes)
                for (size_t k = 0; k < outer.size(); k++) {
                    const P a = at[h[0]], b = at[h[1]];
                    if (outer.size() == 1 || contains(outer[k], {(a.x + b.x) / 2, (a.y + b.y) / 2})) {
                        inside[k].push_back(h);
                        break;
                    }
                }
            std::vector<std::array<int, 3>> triangles;
            for (size_t k = 0; k < outer.size(); k++) {
                cut_open(outer[k], inside[k]);
                ears(outer[k], triangles);
            }
            for (const auto& [a, b, c] : triangles) triangle(vertex(a, height(face, a)), vertex(b, height(face, b)), vertex(c, height(face, c)), faces[face].kind);
        }

        // upright faces where two slopes, or a slope and the top of the wall, are not equally high
        std::unordered_map<int64_t, int> beyond;
        auto way = [](int a, int b) { return (int64_t(a) << 32) | b; };
        std::vector<Edge> once;
        for (const Edge& e : border)
            if (beyond.insert({way(e.a, e.b), e.face}).second) once.push_back(e);
        for (const Edge& e : once) {
            const auto other = beyond.find(way(e.b, e.a));
            const bool wall = other == beyond.end();
            const double ha = height(e.face, e.a), hb = height(e.face, e.b), oa = wall ? 0 : height(other->second, e.a), ob = wall ? 0 : height(other->second, e.b);
            if (std::max(ha - oa, hb - ob) > rules.gap && !(wall && behind_neighbour(e.a, e.b, std::max(ha, hb))))
                upright(e.a, e.b, std::min(ha, oa), std::min(hb, ob), ha, hb, GABLE);
            if (wall && std::min(ha, hb) < -rules.gap) upright(e.b, e.a, std::min(hb, 0.0), std::min(ha, 0.0), 0, 0, PARAPET);
        }
    }
};

// ------------------------------------------------------------------------------------------------ what Python calls

struct Input {                                                       // coordinates relative to the first corner of the outline
    P o;
    Ring corners;
    Rings cells;
    std::vector<Hidden> hidden;
};

Input read(const int* n, const double* corners, const double* cells, const double* hidden) {
    Input in{{corners[0], corners[1]}, {}, {}, {}};
    auto p = [&](const double* c) { return P{c[0] - in.o.x, c[1] - in.o.y}; };
    for (int i = 0; i < n[0]; i++) in.corners.push_back(p(corners + 2 * i));
    for (int i = 0; i < n[1]; i++) {
        Ring r{p(cells + 6 * i), p(cells + 6 * i + 2), p(cells + 6 * i + 4)};
        if (area(r) < 0) std::swap(r[1], r[2]);
        if (area(r) > NOTHING) in.cells.push_back(r);
    }
    for (int i = 0; i < n[2]; i++) in.hidden.push_back({p(hidden + 5 * i), p(hidden + 5 * i + 2), hidden[5 * i + 4]});
    return in;
}

int write(const Mesh& m, const Input& in, const int* room, double* v, int* f, uint8_t* kind, int* made) {      // 0 if the arrays are large enough
    made[0] = int(m.v.size()), made[1] = int(m.f.size());
    if (made[0] > room[0] || made[1] > room[1]) return 1;
    for (const auto& p : m.v) *v++ = p[0] + in.o.x, *v++ = p[1] + in.o.y, *v++ = p[2];
    for (const auto& t : m.f) *f++ = t[0], *f++ = t[1], *f++ = t[2];
    std::copy(m.kind.begin(), m.kind.end(), kind);
    return 0;
}

}  // namespace

extern "C" {

// n: numbers of corners, cells, hidden stretches, sides, points of the section. roof: shape, height, radius of the largest circle in the outline.
// sides: px py qx qy offset; links: number of the side before, sloping? section: share of the depth, share of the height
int slopes(const int* n, const double* corners, const double* cells, const double* hidden, const double* side, const int* link, const double* section,
           const double* roof, const Rules* rules, const int* room, double* v, int* f, uint8_t* kind, int* made) {
    const Input in = read(n, corners, cells, hidden);
    std::vector<Side> sides;
    std::vector<int> active;
    for (int i = 0; i < n[3]; i++) {
        const double* s = side + 5 * i;
        const P p{s[0] - in.o.x, s[1] - in.o.y}, q{s[2] - in.o.x, s[3] - in.o.y};
        const double length = std::hypot(q.x - p.x, q.y - p.y), ux = (q.x - p.x) / length, uy = (q.y - p.y) / length;
        sides.push_back({p, q, ux, uy, -uy, ux, length, s[4] + p.x * uy - p.y * ux, link[2 * i + 1] != 0, link[2 * i]});
        if (link[2 * i + 1]) active.push_back(i);
    }
    double x0 = INF, x1 = -INF, y0 = INF, y1 = -INF;
    for (P p : in.corners) x0 = std::min(x0, p.x), x1 = std::max(x1, p.x), y0 = std::min(y0, p.y), y1 = std::max(y1, p.y);
    const double far = 3 * std::max(x1 - x0, y1 - y0) + 10;
    const Ring box{{x0 - BOX, y0 - BOX}, {x1 + BOX, y0 - BOX}, {x1 + BOX, y1 + BOX}, {x0 - BOX, y1 + BOX}};

    bool convex = true;                                              // then every slope reaches everywhere
    for (const Side& s : sides) convex = convex && sides[s.before].ux * s.uy - sides[s.before].uy * s.ux > 0;
    std::vector<Piece> pieces;
    Rings rest;
    if (convex) {
        lowest(sides, active, {}, in.cells, pieces, rest);
    } else {
        std::vector<Track> tracks;
        set_tracks(sides, tracks);
        rest = in.cells;
        for (int level = 0; level < 3 && !rest.empty(); level++) {   // what no slope reaches, or only one from too far away, is given to
            Rings domain, todo;                                      // the slopes with wider and wider limits
            std::vector<Piece> found;
            for (int i : active) {
                const Side& s = sides[i];
                domain.push_back(level < 2 ? reach(s, tracks, far, level * rules->behind) : clip(box, -s.nx, -s.ny, rules->behind - s.p.x * s.nx - s.p.y * s.ny));
            }
            todo.swap(rest);
            lowest(sides, active, domain, todo, found, rest);
            for (Piece& p : found) {
                if (level < 2 && too_deep(p, sides, active, *rules)) rest.push_back(std::move(p.ring));
                else pieces.push_back(std::move(p));
            }
        }
    }

    double deepest = 0;
    for (const Piece& p : pieces)
        for (P q : p.ring) deepest = std::max(deepest, sides[p.face].distance(q));
    const double high = roof[1], deep = std::max(std::min(depth(sides, pieces, *rules), rules->deepest * roof[2]), 0.3);
    std::vector<std::pair<double, double>> profile;                  // distance from the wall, height
    const double knee = std::min(rules->knee, rules->knee_share * high), knee_at = knee / rules->knee_slope;
    if (int(roof[0]) == MANSARD && knee_at < 0.8 * deep) profile = {{0, 0}, {knee_at, knee}, {deep, high}};
    else for (int i = 0; i < n[4]; i++) profile.push_back({section[2 * i] * deep, section[2 * i + 1] * high});
    if (deepest > deep + 0.02) profile.push_back({deepest + 1, high});
    const double dip = -rules->ledge * profile[1].second / profile[1].first;                 // behind its side a slope goes on for a little,
    profile[0] = {-rules->ledge, dip};                                                       // then there is a level ledge
    profile.insert(profile.begin(), {-far, dip});

    absorb_fins(pieces, sides, profile, *rules);

    const int parts = int(profile.size()) - 1;
    std::vector<Face> faces;
    for (const Side& s : sides)
        for (int k = 0; k < parts; k++) {
            const double rise = (profile[k + 1].second - profile[k].second) / (profile[k + 1].first - profile[k].first);
            faces.push_back({rise * s.nx, rise * s.ny, profile[k].second + rise * (s.c - profile[k].first), rise == 0 ? FLAT : SLOPE});
        }
    faces.push_back({0, 0, 0, FLAT});                                // for places behind all slopes
    std::vector<Piece> cut;
    for (const Piece& p : pieces) {
        const Side& s = sides[p.face];
        for (int k = 0; k < parts; k++) {
            Ring r = p.ring;
            if (k) r = clip(r, -s.nx, -s.ny, s.c - profile[k].first);
            if (k + 1 < parts && !r.empty()) r = clip(r, s.nx, s.ny, profile[k + 1].first - s.c);
            if (area(r) > NOTHING) cut.push_back({std::move(r), p.face * parts + k});
        }
    }
    for (Ring& r : rest) cut.push_back({std::move(r), int(faces.size()) - 1});
    Mesh mesh;
    Joiner(*rules, faces, in.hidden, mesh).run(in.corners, cut);
    return write(mesh, in, room, v, f, kind, made);
}

// n: numbers of corners, cells, hidden stretches, strips. strips: ux uy from to a b c, for a slope a x + b y + c where from < ux x + uy y < to
int strips(const int* n, const double* corners, const double* cells, const double* hidden, const double* strip, const Rules* rules, const int* room,
           double* v, int* f, uint8_t* kind, int* made) {
    const Input in = read(n, corners, cells, hidden);
    std::vector<Face> faces;
    std::vector<Piece> pieces;
    for (int i = 0; i < n[3]; i++) {
        const double *s = strip + 7 * i, shift = s[0] * in.o.x + s[1] * in.o.y;
        faces.push_back({s[4], s[5], s[6] + s[4] * in.o.x + s[5] * in.o.y, SLOPE});
        for (const Ring& cell : in.cells) {
            Ring r = clip(cell, s[0], s[1], s[3] - shift);
            if (!r.empty()) r = clip(r, -s[0], -s[1], shift - s[2]);
            if (area(r) > NOTHING) pieces.push_back({std::move(r), i});
        }
    }
    Mesh mesh;
    Joiner(*rules, faces, in.hidden, mesh).run(in.corners, pieces);
    return write(mesh, in, room, v, f, kind, made);
}

}
