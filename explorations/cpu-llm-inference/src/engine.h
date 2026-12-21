// LFM3-1.7B target + DFlash2 drafter, greedy tree speculative decoding, one stream.
// Everything inside fwd() / draft() / verify() is executed by all threads of the team together (SPMD).
#pragma once
#include <chrono>
#include <map>
#include <memory>
#include "kern.h"

constexpr int H = 2048, HQ = 16, HKV = 4, D = 128, V = 128000;   // shared by target and drafter
constexpr int NL = 24, IFF = 7680, KW = 7, WINDOW = 256;         // target
constexpr int DL = 5, DIFF = 6144, BLOCK = 16, NTAP = 5, SK = 16, SR = 256, GROUPS = H / 16;  // drafter
constexpr int TAPS[NTAP] = {2, 6, 10, 18, 22};                   // the drafter reads the residual after these target layers
constexpr int MASK_TOKEN = 124893, EOS_TOKEN = 124900;
constexpr float EPS = 1e-5f;
constexpr int QKVG = HQ * D + 2 * HKV * D + 32;                  // q | k | v | gate (16, padded to 32)
constexpr int TOPC = 8;                                          // candidates per row kept by the 4-bit head for exact rescoring

struct Rope { std::vector<float> c, s; void init(int cap, double base, int rot) { c.resize((size_t)cap * 64); s.resize(c.size());
    for (int p = 0; p < cap; p++) for (int i = 0; i < 64; i++) { double a = i < rot ? p * pow(base, -2.0 * i / D) : 0; c[p * 64 + i] = cos(a); s[p * 64 + i] = sin(a); } }
    void apply(float* x, int pos) const { const float *cc = &c[(size_t)pos * 64], *ss = &s[(size_t)pos * 64];
        for (int i = 0; i < 64; i += 16) { __m512 a = _mm512_loadu_ps(x + i), b = _mm512_loadu_ps(x + i + 64), C = _mm512_loadu_ps(cc + i), S = _mm512_loadu_ps(ss + i);
            _mm512_storeu_ps(x + i, _mm512_fnmadd_ps(b, S, _mm512_mul_ps(a, C))); _mm512_storeu_ps(x + i + 64, _mm512_fmadd_ps(a, S, _mm512_mul_ps(b, C))); } } };

struct Timers { double t[8] = {}; };  // seconds by phase, thread 0
struct Clock { std::chrono::steady_clock::time_point p = std::chrono::steady_clock::now();
    double lap() { auto n = std::chrono::steady_clock::now(); double d = std::chrono::duration<double>(n - p).count(); p = n; return d; } };

struct Cand { float v; int id; };
static inline void push_top(Cand* c, int n, float v, int id) { int i = n - 1; for (; i > 0 && c[i - 1].v < v; i--) c[i] = c[i - 1]; c[i] = {v, id}; }

struct Engine {
    Team& tm; int cap;
    // target
    struct Layer { bool conv, sliding; Mat in, out, w13, w2; std::vector<float> op_norm, op_post, ffn_norm, ffn_post, qn, kn, cw; KV kv; float *state = nullptr, *gated = nullptr; };
    std::vector<Layer> L; std::vector<float> final_norm; Mat head; f16* embed; Rope rope_full, rope_swa;
    // drafter
    struct DLayer { Mat aconv, qkv, o, mconv, w13, w2; std::vector<float> in_norm, ffn_norm, qn, kn, abase, mbase; KV kv; };
    std::vector<DLayer> DLs; Mat fc, ctx_kv, dhead, sel_h; std::vector<float> enc_norm, dfinal; std::vector<int> hot; f16 *selP, *selS; Rope rope_d;
    bool has_draft = false;
    // buffers
    Act ax{H}, aff{IFF}, afc{NTAP * H};
    float *h = huge<float>(MR * H), *o = huge<float>(MR * H), *ff = huge<float>(MR * (size_t)IFF), *qk = huge<float>(MR * QKVG), *att = huge<float>(MR * H), *taps = huge<float>((size_t)NTAP * MR * H);
    float *dh = huge<float>(MR * H), *xc = huge<float>(MR * H), *kc = huge<float>(MR * 512), *hp = huge<float>(MR * SR), *hn = huge<float>(MR * H);
    f16* Q = huge<f16>(HKV * 4 * MR * D);
    std::vector<Cand> cands = std::vector<Cand>(64 * MR * 32);    // [thread][row][up to 32]
    // the batch
    int M = 0, base = 0; int tok[MR], depth[MR], parent[MR]; uint32_t anc[MR]; int best[MR];
    int win[MR][KW - 1];  // conv window: row index >= 0 (gated) or -1 - j (state slot j)
    Timers tt;
    std::map<std::string, std::vector<float>> calib;

    Engine(Team& tm, const std::string& tp, const std::string& dp, const std::string& calib_path, const std::string& freq_path, int hot_n, int cap_) : tm(tm), cap(cap_) {
        GGUF g(tp); load_calib(calib_path);
        auto vec = [](const GTensor& t) { int64_t n = t.ne[0] * t.ne[1] * t.ne[2]; std::vector<float> v(n); if (t.type != G_F32) die(t.name + " is not F32"); memcpy(v.data(), t.data, n * 4); return v; };
        auto stack = [&](GGUF& f, std::vector<std::string> names, int interleave, const std::string& site) {  // rows of several matrices; interleaved by panels when asked
            std::vector<const GTensor*> ts; int N = 0; for (auto& n : names) { ts.push_back(&f[n]); N += (f[n].ne[1] + PN - 1) / PN * PN; }
            return pack(N, ts[0]->ne[0], [ts, interleave](int n, Q4Row& r) {
                if (interleave) { int p = n / PN, k = ts.size(); q4_from_gguf(*ts[p % k], p / k * PN + n % PN, r); return true; }
                for (auto t : ts) { int pad = (t->ne[1] + PN - 1) / PN * PN; if (n < pad) { if (n >= t->ne[1]) return false; q4_from_gguf(*t, n, r); return true; } n -= pad; }
                return false; }, bal(site));
        };
        L.resize(NL);
        for (int l = 0; l < NL; l++) {
            Layer& y = L[l]; const std::string b = "blk." + std::to_string(l) + ".", s = "L" + std::to_string(l);
            y.conv = g.t.count(b + "shortconv.conv.weight"); y.sliding = !y.conv && l % 4 == 0;
            if (y.conv) { y.in = stack(g, {b + "shortconv.in_proj.weight"}, 0, s + ".in"); y.out = stack(g, {b + "shortconv.out_proj.weight"}, 0, s + ".out"); y.cw = vec(g[b + "shortconv.conv.weight"]);
                y.state = huge<float>((KW - 1) * H); y.gated = huge<float>(MR * H);
                std::vector<float> t(y.cw); for (int c = 0; c < H; c++) for (int j = 0; j < KW; j++) y.cw[j * H + c] = t[c * KW + j]; }
            else { y.in = stack(g, {b + "attn_q.weight", b + "attn_k.weight", b + "attn_v.weight", b + "attn_gate.weight"}, 0, s + ".in"); y.out = stack(g, {b + "attn_output.weight"}, 0, s + ".out");
                y.qn = vec(g[b + "attn_q_norm.weight"]); y.kn = vec(g[b + "attn_k_norm.weight"]); y.kv.init(cap); }
            y.w13 = stack(g, {b + "ffn_gate.weight", b + "ffn_up.weight"}, 1, s + ".w13"); y.w2 = stack(g, {b + "ffn_down.weight"}, 0, s + ".w2");
            y.op_norm = vec(g[b + "attn_norm.weight"]); y.op_post = vec(g[b + "post_attention_norm.weight"]); y.ffn_norm = vec(g[b + "ffn_norm.weight"]); y.ffn_post = vec(g[b + "post_ffw_norm.weight"]);
        }
        final_norm = vec(g["output_norm.weight"]); rope_full.init(cap, 1e6, 32); rope_swa.init(cap, 1e4, 64);
        const GTensor& e = g["token_embd.weight"]; embed = huge<f16>((size_t)V * H);
        tm.run([&](int t) { std::vector<float> r(H); for (int i = t; i < V; i += tm.T) { e.row_f32(i, r.data()); for (int k = 0; k < H; k++) embed[(size_t)i * H + k] = (f16)r[k]; } });
        auto emb_row = [this](int id, Q4Row& r) { static thread_local std::vector<float> x(H); for (int k = 0; k < H; k++) x[k] = (float)embed[(size_t)id * H + k]; q4_from_f32(x.data(), H, r); return true; };
        head = pack(V, H, [&](int n, Q4Row& r) { return emb_row(n, r); }, bal("head"));
        if (dp.empty()) return;
        has_draft = true; GGUF d(dp); DLs.resize(DL); rope_d.init(cap + BLOCK, 1e6, 64);
        std::vector<std::string> ck;
        for (int l = 0; l < DL; l++) {
            DLayer& y = DLs[l]; const std::string b = "blk." + std::to_string(l) + ".", s = "D" + std::to_string(l);
            y.aconv = stack(d, {b + "attn_conv_proj.weight"}, 0, s + ".aconv"); y.mconv = stack(d, {b + "ffn_conv_proj.weight"}, 0, s + ".mconv");
            y.qkv = stack(d, {b + "attn_q.weight", b + "attn_k.weight", b + "attn_v.weight"}, 0, s + ".qkv"); y.o = stack(d, {b + "attn_output.weight"}, 0, s + ".o");
            y.w13 = stack(d, {b + "ffn_gate.weight", b + "ffn_up.weight"}, 1, s + ".w13"); y.w2 = stack(d, {b + "ffn_down.weight"}, 0, s + ".w2");
            y.in_norm = vec(d[b + "attn_norm.weight"]); y.ffn_norm = vec(d[b + "ffn_norm.weight"]); y.qn = vec(d[b + "attn_q_norm.weight"]); y.kn = vec(d[b + "attn_k_norm.weight"]);
            y.abase = vec(d[b + "attn_conv_base"]); y.mbase = vec(d[b + "ffn_conv_base"]); y.kv.init(cap + 64); ck.push_back(b + "attn_k.weight"); ck.push_back(b + "attn_v.weight");
        }
        fc = stack(d, {"fc.weight"}, 0, "fc"); ctx_kv = stack(d, ck, 0, "ctx_kv"); sel_h = stack(d, {"selector_hidden.weight"}, 0, "dhead");
        enc_norm = vec(d["enc.output_norm.weight"]); dfinal = vec(d["output_norm.weight"]);
        hot = hot_tokens(freq_path, hot_n);
        dhead = pack(hot.size(), H, [&](int n, Q4Row& r) { return emb_row(hot[n], r); }, bal("dhead"));
        selP = huge<f16>((size_t)V * SR); selS = huge<f16>(hot.size() * SR); std::vector<float> r(SR);
        for (int i = 0; i < V; i++) { d["selector_predecessor.weight"].row_f32(i, r.data()); for (int k = 0; k < SR; k++) selP[(size_t)i * SR + k] = (f16)r[k]; }
        for (size_t i = 0; i < hot.size(); i++) { d["selector_successor.weight"].row_f32(hot[i], r.data()); for (int k = 0; k < SR; k++) selS[i * SR + k] = (f16)r[k]; }
    }

    // --- activation balancing (see quantize): per-site input scales, measured once by --calibrate
    void load_calib(const std::string& path) {
        FILE* f = path.empty() ? nullptr : fopen(path.c_str(), "rb"); if (!f) { if (!path.empty()) die("cannot open " + path); return; }
        char nm[32]; int n; while (fread(nm, 1, 32, f) == 32) { if (fread(&n, 4, 1, f) != 1) die("bad calibration file"); auto& v = calib[nm]; v.resize(n); if (fread(v.data(), 4, n, f) != (size_t)n) die("bad calibration file"); }
        fclose(f);
    }
    std::vector<float> bal(const std::string& site) {
        auto i = calib.find(site); if (i == calib.end()) { if (!calib.empty()) die("no calibration for " + site); return {}; }
        std::vector<float> c = i->second; double g = 0; for (float x : c) g += log(std::max(x, 1e-9f)); g = exp(g / c.size());
        for (float& x : c) x = powf(std::max(x, 1e-9f) / g, BALANCE); return c;
    }
    static inline float BALANCE = 0.5f;  // 0: off, 1: fully equalized inputs
    std::map<std::string, std::vector<float>> seen; bool recording = false;
    void record(const std::string& site, const float* x, int K) {  // only called with one thread active on this site's row 0..M
        auto& v = seen[site]; v.resize(K / 32); for (int b = 0; b < K / 32; b++) for (int j = 0; j < 32; j++) v[b] = std::max(v[b], fabsf(x[b * 32 + j]));
    }
    void quant_rows(int tid, const std::string& site, const float* x, int stride, int K, const Mat& m, Act& a, int rows) {
        if (recording) { if (!tid) for (int r = 0; r < rows; r++) record(site, x + (size_t)r * stride, K); tm.bar(); }
        for (int r = tid; r < rows; r += tm.T) quantize(x + (size_t)r * stride, K, m.ics, a, r);
        tm.bar();
    }

    static std::vector<int> hot_tokens(const std::string& path, int n) {  // special tokens, then the most frequent ones (counts: 1-D float64 .npy, one per id)
        FILE* fp = fopen(path.c_str(), "rb"); if (!fp) die("cannot open " + path);
        uint8_t hd[10]; if (fread(hd, 1, 10, fp) != 10 || memcmp(hd, "\x93NUMPY", 6)) die("not a .npy file: " + path);
        std::string h(hd[8] | hd[9] << 8, 0); if (fread(h.data(), 1, h.size(), fp) != h.size() || h.find("'<f8'") == h.npos) die("token counts must be float64");
        const int len = atoi(h.c_str() + h.find("'shape': (") + 10); if (len < 1 || len > V) die("bad token count length");
        std::vector<double> f(V, 0.0); if (fread(f.data(), 8, len, fp) != (size_t)len) die("truncated token counts"); fclose(fp);
        std::vector<int> id(V); for (int i = 0; i < V; i++) id[i] = i;
        for (int i = 124893; i < 124910; i++) f[i] = INFINITY;
        std::stable_sort(id.begin(), id.end(), [&](int a, int b) { return f[a] > f[b]; }); id.resize(n / PN * PN); std::sort(id.begin(), id.end()); return id;
    }

    // --- building blocks -----------------------------------------------------------------------------------------
    // y [rows][N] = X W^T, plain float output
    void matmul(const Mat& m, const Act& a, int rows, float* y, int stride) {
        tm.dyn(m.panels(), [&](int p, int nx) { alignas(64) int32_t C[MR * 32]; gemm_panel(m.panel(p), m.K / 64, a.q, rows, C, m.panel(nx));
            for (int r = 0; r < rows; r++) to_f32(C + r * 32, m.rs + p * 32, a.s[r], y + (size_t)r * stride + p * 32); });
    }
    void swiglu(const Mat& m, const Act& a, int rows, float* y, int stride) {  // m = w1 | w3 interleaved by panels: y = silu(w1 x) * (w3 x)
        tm.dyn(m.panels() / 2, [&](int i, int nx) { alignas(64) int32_t C1[MR * 32], C3[MR * 32]; const int p = 2 * i;
            gemm_panel(m.panel(p), m.K / 64, a.q, rows, C1, m.panel(p + 1)); gemm_panel(m.panel(p + 1), m.K / 64, a.q, rows, C3, m.panel(2 * nx));
            alignas(64) float u[32], v[32];
            for (int r = 0; r < rows; r++) { to_f32(C1 + r * 32, m.rs + p * 32, a.s[r], u); to_f32(C3 + r * 32, m.rs + (p + 1) * 32, a.s[r], v);
                for (int z = 0; z < 32; z += 16) { __m512 x = _mm512_load_ps(u + z); _mm512_storeu_ps(y + (size_t)r * stride + i * 32 + z, _mm512_mul_ps(_mm512_mul_ps(x, sigmoid512(x)), _mm512_load_ps(v + z))); } } });
    }
    // h += rms(o) * post ; x = rms(h) * next -> quantized for m
    void residual(int tid, const std::string& site, const std::vector<float>* post, const std::vector<float>& next, const Mat& m, int rows, float* hh, float* tap, float* keep = nullptr) {
        alignas(64) float x[H];
        for (int r = tid; r < rows; r += tm.T) {
            float* hr = hh + r * H;
            if (post) { const float* or_ = o + r * H; const __m512 f = _mm512_set1_ps(rms_inv(or_, H, EPS));
                for (int i = 0; i < H; i += 16) _mm512_storeu_ps(hr + i, _mm512_fmadd_ps(_mm512_mul_ps(_mm512_loadu_ps(or_ + i), f), _mm512_loadu_ps(&(*post)[i]), _mm512_loadu_ps(hr + i))); }
            if (tap) memcpy(tap + r * H, hr, H * 4);
            const __m512 f = _mm512_set1_ps(rms_inv(hr, H, EPS)); float* xx = keep ? keep + r * H : x;
            for (int i = 0; i < H; i += 16) _mm512_storeu_ps(xx + i, _mm512_mul_ps(_mm512_mul_ps(_mm512_loadu_ps(hr + i), f), _mm512_loadu_ps(&next[i])));
            if (recording) { static std::atomic_flag lk; while (lk.test_and_set()) _mm_pause(); record(site, xx, H); lk.clear(); }
            quantize(xx, H, m.ics, ax, r);
        }
        tm.bar();
    }
    // q | k | v of rows -> normalized, rotated; q scaled into Q, k and v into the cache at slot[r]
    void qkv_rope(int tid, const float* y, int rows, int kvrows, const int* pos, int slot0, const std::vector<float>& qn, const std::vector<float>& kn, const Rope& rp, KV& kv) {
        alignas(64) float x[D];
        auto prep = [&](const float* s, const std::vector<float>& w, int p, float scale) { const __m512 f = _mm512_set1_ps(rms_inv(s, D, EPS) * scale);
            for (int i = 0; i < D; i += 16) _mm512_store_ps(x + i, _mm512_mul_ps(_mm512_mul_ps(_mm512_loadu_ps(s + i), f), _mm512_loadu_ps(&w[i]))); rp.apply(x, p); };
        for (int g = tid; g < HKV; g += tm.T) for (int r = 0; r < kvrows; r++) {
            const float* yr = y + r * QKVG;
            prep(yr + HQ * D + g * D, kn, pos[r], 1); kv.put(g, slot0 + r, x, yr + (HQ + HKV + g) * D);
            if (r < rows) for (int j = 0; j < 4; j++) { prep(yr + (g * 4 + j) * D, qn, pos[r], 1 / sqrtf(D)); f16* q = Q + ((size_t)g * 4 * MR + r * 4 + j) * D;
                for (int i = 0; i < D; i += 32) _mm512_storeu_ph(q + i, _mm512_castsi512_ph(_mm512_inserti64x4(_mm512_castsi256_si512(_mm256_castph_si256(_mm512_cvtxps_ph(_mm512_load_ps(x + i)))), _mm256_castph_si256(_mm512_cvtxps_ph(_mm512_load_ps(x + i + 16))), 1))); }
        }
        tm.bar();
    }

    // --- target forward over the batch (tok, depth, parent; the cache holds base tokens) ---------------------------
    void prepare() {
        for (int m = 0; m < M; m++) { anc[m] = 1u << m | (parent[m] >= 0 ? anc[parent[m]] : 0);
            int n = m; for (int j = 0, sl = KW - 2; j < KW - 1; j++) { if (n >= 0) n = parent[n]; win[m][KW - 2 - j] = n >= 0 ? n : -1 - sl--; } }
    }
    // Conv: panels interleave nothing; B, C, x are three stacked blocks of H outputs.
    void conv_layer(int tid, Layer& y) {
        tm.dyn(H / 32, [&](int i, int nx) {
            alignas(64) int32_t C[3][MR * 32]; const int hp_ = H / 32; const Mat& m = y.in;
            for (int j = 0; j < 3; j++) gemm_panel(m.panel(i + j * hp_), H / 64, ax.q, M, C[j], j < 2 ? m.panel(i + (j + 1) * hp_) : m.panel(nx));
            alignas(64) float cg[MR][32], a[32], b[32];
            for (int r = 0; r < M; r++) { to_f32(C[0] + r * 32, m.rs + i * 32, ax.s[r], a); to_f32(C[1] + r * 32, m.rs + (i + hp_) * 32, ax.s[r], cg[r]); to_f32(C[2] + r * 32, m.rs + (i + 2 * hp_) * 32, ax.s[r], b);
                for (int z = 0; z < 32; z += 16) _mm512_storeu_ps(y.gated + r * H + i * 32 + z, _mm512_mul_ps(_mm512_load_ps(a + z), _mm512_load_ps(b + z))); }
            for (int r = 0; r < M; r++) for (int z = i * 32; z < i * 32 + 32; z += 16) {
                __m512 s = _mm512_mul_ps(_mm512_loadu_ps(y.gated + r * H + z), _mm512_loadu_ps(&y.cw[(KW - 1) * H + z]));
                for (int j = 0; j < KW - 1; j++) { const int w = win[r][j]; const float* src = w >= 0 ? y.gated + w * H : y.state + (-1 - w) * H; s = _mm512_fmadd_ps(_mm512_loadu_ps(src + z), _mm512_loadu_ps(&y.cw[j * H + z]), s); }
                _mm512_storeu_ps(att + r * H + z, _mm512_mul_ps(s, _mm512_loadu_ps(cg[r] + z - i * 32)));
            }
        });
    }
    void attn_layer(int tid, Layer& y) {
        matmul(y.in, ax, M, qk, QKVG); int pos[MR]; for (int r = 0; r < M; r++) pos[r] = base + depth[r];
        qkv_rope(tid, qk, M, M, pos, base, y.qn, y.kn, y.sliding ? rope_swa : rope_full, y.kv);
        attention(y.kv, M, [&](int r) { return y.sliding ? std::max(0, pos[r] - WINDOW + 1) : 0; }, y.sliding ? std::max(0, base - WINDOW + 1) : 0, base + M, [&](int r) { return anc[r]; }, base);
        // the output gate
        for (int r = tid; r < M; r += tm.T) { alignas(64) float gt[16]; _mm512_store_ps(gt, sigmoid512(_mm512_loadu_ps(qk + r * QKVG + (HQ + 2 * HKV) * D)));
            for (int q = 0; q < HQ; q++) for (int i = 0; i < D; i += 16) _mm512_storeu_ps(att + r * H + q * D + i, _mm512_mul_ps(_mm512_set1_ps(gt[q]), _mm512_loadu_ps(att + r * H + q * D + i))); }
        tm.bar();
    }
    // rows of Q over slots [lo, hi): first(r) = first visible slot; slots >= tree0 are visible where bit (slot - tree0) of vis(r) is set
    template <class First, class Vis> void attention(KV& kv, int rows, First first, int lo, int hi, Vis vis, int tree0) {
        const int groups = (rows * 4 + 7) / 8;
        tm.dyn(HKV * groups, [&](int i, int) { const int g = i / groups, q0 = i % groups * 8, n = std::min(8, rows * 4 - q0); float* out[8];
            for (int j = 0; j < n; j++) { const int r = (q0 + j) / 4, qh = g * 4 + (q0 + j) % 4; out[j] = att + r * H + qh * D; }
            attend8(kv, g, Q + ((size_t)g * 4 * MR + q0) * D, n, lo, hi, [&](int j, f16* s, int s0, int Lx) { const int r = (q0 + j) / 4; const uint32_t v = vis(r); const int f = first(r);
                for (int k = s0; k < f; k++) s[k - s0] = -INFINITY;
                for (int k = std::max(tree0, s0); k < s0 + Lx; k++) if (k - tree0 >= 32 || !(v >> (k - tree0) & 1)) s[k - s0] = -INFINITY; }, out); });
    }

    void fwd(int tid) {  // residual after the last layer in h, its norm in hn and (quantized for the head) in ax
        Clock ck; if (!tid) prepare(); tm.bar();
        for (int r = tid; r < M; r += tm.T) for (int i = 0; i < H; i++) h[r * H + i] = (float)embed[(size_t)tok[r] * H + i];
        tm.bar();
        residual(tid, "L0.in", nullptr, L[0].op_norm, L[0].in, M, h, nullptr);
        int tp = 0;
        for (int l = 0; l < NL; l++) {
            Layer& y = L[l]; const std::string s = recording ? "L" + std::to_string(l) : "";
            if (y.conv) conv_layer(tid, y); else attn_layer(tid, y);
            quant_rows(tid, s + ".out", att, H, H, y.out, ax, M); matmul(y.out, ax, M, o, H);
            residual(tid, s + ".w13", &y.op_post, y.ffn_norm, y.w13, M, h, nullptr);
            swiglu(y.w13, ax, M, ff, IFF); quant_rows(tid, s + ".w2", ff, IFF, IFF, y.w2, aff, M); matmul(y.w2, aff, M, o, H);
            float* tap = has_draft && tp < NTAP && TAPS[tp] == l ? taps + (size_t)tp++ * MR * H : nullptr;
            if (l + 1 < NL) residual(tid, recording ? "L" + std::to_string(l + 1) + ".in" : "", &y.ffn_post, L[l + 1].op_norm, L[l + 1].in, M, h, tap);
            else residual(tid, "head", &y.ffn_post, final_norm, head, M, h, tap, hn);
        }
        if (!tid) tt.t[0] += ck.lap();
    }
    float dot_embed(const float* x, int id) const { const f16* e = embed + (size_t)id * H; __m512 s = _mm512_setzero_ps(), t = s;
        for (int i = 0; i < H; i += 32) { s = _mm512_fmadd_ps(_mm512_loadu_ps(x + i), _mm512_cvtxph_ps(_mm256_loadu_ph(e + i)), s); t = _mm512_fmadd_ps(_mm512_loadu_ps(x + i + 16), _mm512_cvtxph_ps(_mm256_loadu_ph(e + i + 16)), t); } return _mm512_reduce_add_ps(_mm512_add_ps(s, t)); }
    // per-thread top lists of each row over a packed head; the merged list ends in cands[0][row]
    void top_scan(int tid, const Mat& m, const Act& a, int rows, int k, int row0) {
        Cand* c = &cands[tid * MR * 32]; for (int r = row0; r < rows; r++) for (int i = 0; i < k; i++) c[r * 32 + i] = {-INFINITY, 0};
        tm.dyn(m.panels(), [&](int p, int nx) { alignas(64) int32_t C[MR * 32]; alignas(64) float y[32]; gemm_panel(m.panel(p), H / 64, a.q, rows, C, m.panel(nx));
            for (int r = row0; r < rows; r++) { to_f32(C + r * 32, m.rs + p * 32, a.s[r], y); Cand* cr = c + r * 32; const __m512 th = _mm512_set1_ps(cr[k - 1].v);
                uint32_t k32 = _mm512_cmp_ps_mask(_mm512_load_ps(y), th, _CMP_GT_OQ) | (uint32_t)_mm512_cmp_ps_mask(_mm512_load_ps(y + 16), th, _CMP_GT_OQ) << 16;
                for (; k32; k32 &= k32 - 1) { int i = __builtin_ctz(k32); if (y[i] > cr[k - 1].v) push_top(cr, k, y[i], p * 32 + i); } } });
        if (!tid) for (int t = 1; t < tm.T; t++) for (int r = row0; r < rows; r++) for (int i = 0; i < k; i++) { Cand x = cands[t * MR * 32 + r * 32 + i], *cr = &cands[r * 32]; if (x.v > cr[k - 1].v) push_top(cr, k, x.v, x.id); }
        tm.bar();
    }
    void greedy(int tid, int row0 = 0) {  // best[r] = argmax of the full head, by a 4-bit scan and exact rescoring of the top few
        Clock ck; top_scan(tid, head, ax, M, TOPC, row0);
        for (int r = row0 + tid; r < M; r += tm.T) { Cand b{-INFINITY, 0}; for (int i = 0; i < TOPC; i++) { int id = cands[r * 32 + i].id; float v = dot_embed(hn + r * H, id); if (v > b.v) b = {v, id}; } best[r] = b.id; }
        tm.bar(); if (!tid) tt.t[1] += ck.lap();
    }
    // keep rows path[0..n) (path[i] has depth i): compact caches, conv states and taps; the cache then holds base + n tokens
    void commit(int tid, const int* path, int n) {
        for (int l = tid; l < NL; l += tm.T) { Layer& y = L[l];
            if (y.conv) { alignas(64) float st[(KW - 1) * H]; for (int j = 0; j < KW - 1; j++) { int i = n - (KW - 1) + j; memcpy(st + j * H, i >= 0 ? y.gated + path[i] * H : y.state + (KW - 1 + i) * H, H * 4); } memcpy(y.state, st, sizeof st); }
            else for (int i = 0; i < n; i++) if (path[i] != i) for (int g = 0; g < HKV; g++) y.kv.move(g, base + path[i], base + i); }
        if (has_draft) for (int t = tid; t < NTAP; t += tm.T) for (int i = 0; i < n; i++) if (path[i] != i) memcpy(taps + ((size_t)t * MR + i) * H, taps + ((size_t)t * MR + path[i]) * H, H * 4);
        tm.bar();
    }

    // --- drafter ---------------------------------------------------------------------------------------------------
    // the n rows of taps (positions p0 ..) become context keys / values of every drafter layer
    void inject(int tid, int n, int p0) {
        Clock ck; alignas(64) static thread_local float x[NTAP * H];
        for (int r = tid; r < n; r += tm.T) { for (int t = 0; t < NTAP; t++) memcpy(x + t * H, taps + ((size_t)t * MR + r) * H, H * 4);
            if (recording) { static std::atomic_flag lk; while (lk.test_and_set()) _mm_pause(); record("fc", x, NTAP * H); lk.clear(); }
            quantize(x, NTAP * H, fc.ics, afc, r); }
        tm.bar(); matmul(fc, afc, n, xc, H);
        for (int r = tid; r < n; r += tm.T) { float* q = xc + r * H; const __m512 f = _mm512_set1_ps(rms_inv(q, H, EPS)); for (int i = 0; i < H; i += 16) _mm512_storeu_ps(q + i, _mm512_mul_ps(_mm512_mul_ps(_mm512_loadu_ps(q + i), f), _mm512_loadu_ps(&enc_norm[i]))); }
        tm.bar(); quant_rows(tid, "ctx_kv", xc, H, H, ctx_kv, ax, n); matmul(ctx_kv, ax, n, ff, DL * 2 * HKV * D);
        for (int l = tid; l < DL; l += tm.T) for (int r = 0; r < n; r++) { const float* y = ff + (size_t)r * DL * 2 * HKV * D + l * 2 * HKV * D; const std::vector<float>& kn = DLs[l].kn; alignas(64) float k[D];
            for (int g = 0; g < HKV; g++) { const float *s = y + g * D, f = rms_inv(s, D, EPS); for (int i = 0; i < D; i++) k[i] = s[i] * f * kn[i]; rope_d.apply(k, p0 + r); DLs[l].kv.put(g, p0 + r, k, y + (HKV + g) * D); } }
        tm.bar(); if (!tid) tt.t[2] += ck.lap();
    }
    // block-local dynamic convolution, two taps: y[m] = (base0 + c0) x[m] + (base1 + c1) x[m - 1]
    static void dconv(const float* x, const float* xp, const float* b, const float* c, float* y) {  // b [2][H], c [2][GROUPS]
        for (int g = 0; g < GROUPS; g++) { __m512 v = _mm512_mul_ps(_mm512_add_ps(_mm512_loadu_ps(b + g * 16), _mm512_set1_ps(c[g])), _mm512_loadu_ps(x + g * 16));
            if (xp) v = _mm512_fmadd_ps(_mm512_add_ps(_mm512_loadu_ps(b + H + g * 16), _mm512_set1_ps(c[GROUPS + g])), _mm512_loadu_ps(xp + g * 16), v); _mm512_storeu_ps(y + g * 16, v); }
    }
    void draft_block(int tid, int anchor, int p0, int B) {  // rows: anchor, then B - 1 masks, at positions p0 ..; result: hn (normed), ax (for the heads)
        Clock ck;
        for (int r = tid; r < B; r += tm.T) for (int i = 0; i < H; i++) dh[r * H + i] = (float)embed[(size_t)(r ? MASK_TOKEN : anchor) * H + i];
        tm.bar(); int pos[MR]; for (int r = 0; r < B; r++) pos[r] = p0 + r;
        auto conv_out = [&](const std::vector<float>& bs) {  // dh += conv(o), output side
            for (int r = tid; r < B; r += tm.T) { alignas(64) float t[H]; dconv(o + r * H, r ? o + (r - 1) * H : nullptr, &bs[2 * H], kc + r * 512 + 2 * GROUPS, t); for (int i = 0; i < H; i++) dh[r * H + i] += t[i]; } tm.bar(); };
        auto conv_in = [&](const std::vector<float>& bs) { for (int r = tid; r < B; r += tm.T) dconv(hn + r * H, r ? hn + (r - 1) * H : nullptr, &bs[0], kc + r * 512, xc + r * H); tm.bar(); };
        for (int l = 0; l < DL; l++) { DLayer& y = DLs[l]; const std::string s = recording ? "D" + std::to_string(l) : "";
            residual(tid, s + ".aconv", nullptr, y.in_norm, y.aconv, B, dh, nullptr, hn); matmul(y.aconv, ax, B, kc, 512); conv_in(y.abase);
            quant_rows(tid, s + ".qkv", xc, H, H, y.qkv, ax, B); matmul(y.qkv, ax, B, qk, QKVG);
            qkv_rope(tid, qk, B, B, pos, p0, y.qn, y.kn, rope_d, y.kv);
            attention(y.kv, B, [](int) { return 0; }, 0, p0 + B, [&](int) { return (uint32_t)((1ull << B) - 1); }, p0);
            quant_rows(tid, s + ".o", att, H, H, y.o, ax, B); matmul(y.o, ax, B, o, H); conv_out(y.abase);
            residual(tid, s + ".mconv", nullptr, y.ffn_norm, y.mconv, B, dh, nullptr, hn); matmul(y.mconv, ax, B, kc, 512); conv_in(y.mbase);
            quant_rows(tid, s + ".w13", xc, H, H, y.w13, ax, B); swiglu(y.w13, ax, B, ff, DIFF);
            quant_rows(tid, s + ".w2", ff, DIFF, DIFF, y.w2, aff, B); matmul(y.w2, aff, B, o, H); conv_out(y.mbase); }
        residual(tid, "dhead", nullptr, dfinal, dhead, B, dh, nullptr, hn);
        if (!tid) tt.t[3] += ck.lap();
    }
    // Candidates per position, their transition scores, and the N likeliest tree nodes (best first). Fills tok / parent / depth from row 1.
    std::vector<float> lp = std::vector<float>(MR * SK * SK), lsum = std::vector<float>(64 * MR * 2);
    void draft_tree(int tid, int anchor, int B, int N) {
        Clock ck; matmul(sel_h, ax, B, hp, SR);
        Cand* c = &cands[tid * MR * 32]; float* ls = &lsum[tid * MR * 2]; for (int r = 1; r < B; r++) { ls[2 * r] = -INFINITY; ls[2 * r + 1] = 0; for (int i = 0; i < SK; i++) c[r * 32 + i] = {-INFINITY, 0}; }
        tm.dyn(dhead.panels(), [&](int p, int nx) { alignas(64) int32_t C[MR * 32]; alignas(64) float y[32]; gemm_panel(dhead.panel(p), H / 64, ax.q, B, C, dhead.panel(nx));
            for (int r = 1; r < B; r++) { to_f32(C + r * 32, dhead.rs + p * 32, ax.s[r], y); Cand* cr = c + r * 32; const __m512 a = _mm512_load_ps(y), b = _mm512_load_ps(y + 16), th = _mm512_set1_ps(cr[SK - 1].v);
                float mx = _mm512_reduce_max_ps(_mm512_max_ps(a, b));  // running log-sum-exp for the mass of the top 16
                if (mx > ls[2 * r]) { ls[2 * r + 1] *= expf(ls[2 * r] - mx); ls[2 * r] = mx; }
                if (mx > ls[2 * r] - 16) { const __m512 q = _mm512_set1_ps(ls[2 * r]); ls[2 * r + 1] += _mm512_reduce_add_ps(_mm512_add_ps(exp512(_mm512_sub_ps(a, q)), exp512(_mm512_sub_ps(b, q)))); }
                uint32_t k32 = _mm512_cmp_ps_mask(a, th, _CMP_GT_OQ) | (uint32_t)_mm512_cmp_ps_mask(b, th, _CMP_GT_OQ) << 16;
                for (; k32; k32 &= k32 - 1) { int i = __builtin_ctz(k32); if (y[i] > cr[SK - 1].v) push_top(cr, SK, y[i], p * 32 + i); } } });
        if (!tid) for (int t = 1; t < tm.T; t++) for (int r = 1; r < B; r++) { Cand* cr = &cands[r * 32]; float *u = &lsum[2 * r], *v = &lsum[t * MR * 2 + 2 * r];
            for (int i = 0; i < SK; i++) { Cand x = cands[t * MR * 32 + r * 32 + i]; if (x.v > cr[SK - 1].v) push_top(cr, SK, x.v, x.id); }
            float mx = std::max(u[0], v[0]); u[1] = u[1] * expf(u[0] - mx) + v[1] * expf(v[0] - mx); u[0] = mx; }
        tm.bar();
        for (int r = 1 + tid; r < B; r += tm.T) { const Cand* cr = &cands[r * 32]; double top = 0; for (int i = 0; i < SK; i++) top += exp(cr[i].v - lsum[2 * r]); const float cm = log(top) - log(lsum[2 * r + 1]);
            for (int pi = 0; pi < (r == 1 ? 1 : SK); pi++) { const f16* P = selP + (size_t)(r == 1 ? anchor : hot[cands[(r - 1) * 32 + pi].id]) * SR; alignas(64) float a[SR]; float s[SK], m = -INFINITY;
                for (int k = 0; k < SR; k += 16) _mm512_store_ps(a + k, _mm512_mul_ps(_mm512_cvtxph_ps(_mm256_loadu_ph(P + k)), _mm512_loadu_ps(hp + r * SR + k)));
                for (int i = 0; i < SK; i++) { const f16* S = selS + (size_t)cr[i].id * SR; __m512 t = _mm512_setzero_ps(); for (int k = 0; k < SR; k += 16) t = _mm512_fmadd_ps(_mm512_load_ps(a + k), _mm512_cvtxph_ps(_mm256_loadu_ph(S + k)), t); s[i] = cr[i].v + _mm512_reduce_add_ps(t); m = std::max(m, s[i]); }
                double z = 0; for (float x : s) z += exp(x - m); for (int i = 0; i < SK; i++) lp[((size_t)(r - 1) * SK + pi) * SK + i] = s[i] - m - log(z) + cm; } }
        tm.bar();
        if (!tid) {
            struct F { float v; int parent, c; }; std::vector<F> f; for (int i = 0; i < SK; i++) f.push_back({lp[i], 0, i}); int pc[MR]; tok[0] = anchor; parent[0] = -1; depth[0] = 0; M = 1;
            while (M <= N) { auto b = std::max_element(f.begin(), f.end(), [](const F& a, const F& b) { return a.v < b.v; }); F x = *b; b->v = -INFINITY; if (x.v == -INFINITY) break;
                const int d = depth[x.parent] + 1; tok[M] = hot[cands[d * 32 + x.c].id]; parent[M] = x.parent; depth[M] = d; pc[M] = x.c;
                if (d < B - 1) for (int i = 0; i < SK; i++) f.push_back({x.v + lp[((size_t)d * SK + pc[M]) * SK + i], M, i}); M++; }
            tt.t[4] += ck.lap();
        }
        tm.bar();
    }

    // --- generation --------------------------------------------------------------------------------------------------
    struct Result { std::vector<int> out; double prefill_s = 0, decode_s = 0; int passes = 0; };
    void reset() { base = 0; for (auto& y : L) if (y.conv) memset(y.state, 0, (KW - 1) * H * 4); }
    void chain(const int* t, int n) { M = n; for (int i = 0; i < n; i++) tok[i] = t[i], depth[i] = i, parent[i] = i - 1; }
    // nodes = 0: one token per pass. Otherwise a tree of `nodes` drafted tokens per pass.
    Result generate(const std::vector<int>& prompt, int max_new, int nodes, bool stop_eos = true) {
        Result R; reset(); tt = Timers(); int anchor = 0; bool stop = false; int path[MR], np = 0; Clock ck; int id[MR]; for (int i = 0; i < MR; i++) id[i] = i;
        if ((int)prompt.size() + max_new + MR >= cap) die("context too long");
        tm.run([&](int tid) {
            for (size_t i = 0; i < prompt.size(); i += MR) { const int n = std::min<size_t>(MR, prompt.size() - i);
                if (!tid) chain(&prompt[i], n); tm.bar(); fwd(tid); commit(tid, id, n); if (nodes) inject(tid, n, base);
                if (i + n == prompt.size()) { // ax was overwritten by inject: requantize the last row for the head
                    if (!tid) quantize(hn + (n - 1) * H, H, head.ics, ax, n - 1); tm.bar(); greedy(tid, n - 1); }
                if (!tid) base += n; tm.bar(); }
            if (!tid) { anchor = best[M - 1]; R.out.push_back(anchor); R.prefill_s = ck.lap(); tt = Timers(); stop = (stop_eos && anchor == EOS_TOKEN) || max_new <= 1; }
            tm.bar();
            while (!stop) {
                if (nodes) { const int B = BLOCK; draft_block(tid, anchor, base, B); draft_tree(tid, anchor, B, nodes); }
                else { if (!tid) chain(&anchor, 1); tm.bar(); }
                fwd(tid); greedy(tid);
                if (!tid) { np = 0; int r = 0; for (;;) { path[np++] = r; int t = best[r], nx = -1; R.out.push_back(t); if ((stop_eos && t == EOS_TOKEN) || (int)R.out.size() >= max_new) { stop = true; break; }
                        for (int c = r + 1; c < M; c++) if (parent[c] == r && tok[c] == t) { nx = c; break; } if (nx < 0) break; r = nx; } anchor = R.out.back(); R.passes++; }
                tm.bar(); Clock c2; commit(tid, path, np); if (!tid) tt.t[5] += c2.lap(); if (nodes) inject(tid, np, base);
                if (!tid) base += np; tm.bar();
            }
        });
        R.decode_s = ck.lap(); return R;
    }
    // sum of -log p(t[i + 1] | t[0..i]) under the exact fp16 head, for quality checks
    double nll(const std::vector<int>& t, int skip, int& count, std::vector<int>* argmax = nullptr) {
        reset(); double total = 0; count = 0; int id[MR]; for (int i = 0; i < MR; i++) id[i] = i; std::vector<double> z(64 * MR); std::vector<float> m(64 * MR), mm(MR); std::vector<int> am(64 * MR);
        const bool hd = has_draft; has_draft = false;
        tm.run([&](int tid) { for (size_t i = 0; i < t.size(); i += MR) { const int n = std::min<size_t>(MR, t.size() - i); if (!tid) chain(&t[i], n); tm.bar(); fwd(tid);
            static thread_local std::vector<float> lg; const int v0 = (long)V * tid / tm.T, v1 = (long)V * (tid + 1) / tm.T; lg.resize((size_t)MR * (v1 - v0));
            for (int v = v0; v < v1; v++) for (int r = 0; r < n; r++) lg[(size_t)r * (v1 - v0) + v - v0] = dot_embed(hn + r * H, v);
            for (int r = 0; r < n; r++) { auto b = std::max_element(&lg[(size_t)r * (v1 - v0)], &lg[(size_t)r * (v1 - v0)] + (v1 - v0)); m[tid * MR + r] = *b; am[tid * MR + r] = v0 + (b - &lg[(size_t)r * (v1 - v0)]); }
            tm.bar(); if (!tid) for (int r = 0; r < n; r++) { int bt = 0; for (int q = 1; q < tm.T; q++) if (m[q * MR + r] > m[bt * MR + r]) bt = q; mm[r] = m[bt * MR + r]; if (argmax) argmax->push_back(am[bt * MR + r]); } tm.bar();
            for (int r = 0; r < n; r++) { double s = 0; const float* q = &lg[(size_t)r * (v1 - v0)]; for (int v = 0; v < v1 - v0; v += 16) { const __mmask16 k = v1 - v0 - v >= 16 ? 0xFFFF : (1 << (v1 - v0 - v)) - 1; s += _mm512_mask_reduce_add_ps(k, exp512(_mm512_sub_ps(_mm512_maskz_loadu_ps(k, q + v), _mm512_set1_ps(mm[r])))); } z[tid * MR + r] = s; }
            tm.bar(); if (!tid) for (int r = 0; r < n; r++) if ((int)i + r + 1 < (int)t.size() && (int)i + r >= skip) { double s = 0; for (int q = 0; q < tm.T; q++) s += z[q * MR + r]; total -= dot_embed(hn + r * H, t[i + r + 1]) - mm[r] - log(s); count++; }
            tm.bar(); commit(tid, id, n); if (!tid) base += n; tm.bar(); } });
        has_draft = hd; return total;
    }
};
