// LFM3-1.7B target + DFlash2 drafter, greedy tree speculative decoding, one stream.
// Everything inside fwd() / draft() / verify() is executed by all threads of the team together (SPMD).
#pragma once
#include <array>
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
    void lanes(const int* pos, int n, __m512* C, __m512* S) const { for (int i = 0; i < 64; i += 16) { __m512 a[16], b[16];  // cos, sin [frequency][token]
        for (int r = 0; r < 16; r++) { const size_t p = r < n ? (size_t)pos[r] * 64 + i : i; a[r] = _mm512_loadu_ps(&c[p]); b[r] = _mm512_loadu_ps(&s[p]); }
        tr16(a); tr16(b); for (int j = 0; j < 16; j++) C[i + j] = a[j], S[i + j] = b[j]; } }
};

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
    // buffers; [G] = token / 16, last index = token % 16 unless the name ends in A (then [token][feature])
    static constexpr int W = 16, GM = MR / W;
    Act ax{H}, aff{IFF}, afc{NTAP * H};
    float *h = huge<float>(GM * H * W), *o = huge<float>(GM * H * W), *ff = huge<float>((size_t)GM * IFF * W), *qk = huge<float>(GM * QKVG * W), *att = huge<float>(GM * H * W);
    float *attA = huge<float>(MR * H), *hA = huge<float>(MR * H), *taps = huge<float>((size_t)NTAP * GM * H * W);
    float *dh = huge<float>(H * W), *xc = huge<float>(GM * H * W), *kc = huge<float>(512 * W), *hp = huge<float>(SR * W), *hpA = huge<float>(W * SR);
    f16* Q = huge<f16>(HKV * 4 * MR * D);
    std::vector<Cand> cands = std::vector<Cand>(64 * MR * 32);    // [thread][token][up to 32]
    // the batch
    int M = 0, base = 0; int tok[MR], depth[MR], parent[MR]; uint32_t anc[MR]; int best[MR];
    struct Win { __m512i tok, st; __mmask16 from_state; } win[KW - 1][GM];   // where each token's conv inputs come from
    struct RopeV { __m512 c[GM][64], s[GM][64]; } rv_full, rv_swa, rv_d;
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
                y.state = huge<float>(H * W); y.gated = huge<float>(GM * H * W);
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
    std::map<std::string, std::vector<float>> seen; bool recording = false; std::atomic_flag seen_lock = ATOMIC_FLAG_INIT;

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
    // Per-token statistics gathered by each thread over the features it handled, then combined.
    struct Acc { __m512 ss[GM], mx[GM]; Acc() { for (int g = 0; g < GM; g++) ss[g] = mx[g] = _mm512_setzero_ps(); }
        void sq(int g, __m512 x) { ss[g] = _mm512_fmadd_ps(x, x, ss[g]); }
        void big(int g, __m512 x) { mx[g] = _mm512_max_ps(mx[g], _mm512_abs_ps(x)); } };
    struct alignas(64) Slot { Acc a; }; std::vector<Slot> slots = std::vector<Slot>(2 * 64); struct alignas(64) Ph { int v = 0; }; Ph phase[64];
    Acc reduce(int tid, const Acc& a) {  // contains a barrier; two alternating sets of slots, so nobody overwrites what others still read
        const int p = phase[tid].v ^= 1; slots[p * 64 + tid].a = a; tm.bar(); Acc r;
        for (int t = 0; t < tm.T; t++) for (int g = 0; g < GM; g++) { const Acc& x = slots[p * 64 + t].a; r.ss[g] = _mm512_add_ps(r.ss[g], x.ss[g]); r.mx[g] = _mm512_max_ps(r.mx[g], x.mx[g]); }
        return r;
    }
    static __m512 inv_rms(__m512 ss, int n) { return _mm512_div_ps(_mm512_set1_ps(1), _mm512_sqrt_ps(_mm512_fmadd_ps(ss, _mm512_set1_ps(1.f / n), _mm512_set1_ps(EPS)))); }
    static float ic(const Mat& m, int f) { return m.ics.empty() ? 1.f : m.ics[f / 32]; }
    static __m512 mulf(__m512 x, float f) { return _mm512_mul_ps(x, _mm512_set1_ps(f)); }
    template <class F> void features(int tid, int n, F f) { const int s = n / 64; for (int i = s * tid / tm.T * 64, e = s * (tid + 1) / tm.T * 64; i < e; i++) f(i); }

    // a = src(g, f) * unit[g], where big[g] bounds |src * ic|. Contains a barrier.
    template <class F> void quant(int tid, const std::string& site, const Mat& m, Act& a, int G, const __m512* big, const __m512* unit, F src) {
        __m512 f[GM]; for (int g = 0; g < G; g++) { const __m512 b = _mm512_max_ps(big[g], _mm512_set1_ps(1e-20f)); f[g] = _mm512_div_ps(_mm512_set1_ps(127), b); if (!tid) { a.s[g] = mulf(b, 1.f / 127); if (unit) a.s[g] = _mm512_mul_ps(a.s[g], unit[g]); } }
        const int st = m.K / 64;
        for (int k = st * tid / tm.T; k < st * (tid + 1) / tm.T; k++) for (int g = 0; g < G; g++) for (int i = 0; i < 16; i++) { const int e = k * 64 + 4 * i; const __m512 q = mulf(f[g], ic(m, e));
            _mm512_store_si512(a.q + (size_t)k * XS + g * 1024 + i * 64, quad(_mm512_mul_ps(src(g, e), q), _mm512_mul_ps(src(g, e + 1), q), _mm512_mul_ps(src(g, e + 2), q), _mm512_mul_ps(src(g, e + 3), q))); }
        if (recording) {
            std::vector<float> v(m.K / 32); for (int k = st * tid / tm.T; k < st * (tid + 1) / tm.T; k++) for (int g = 0; g < G; g++) for (int e = k * 64; e < k * 64 + 64; e++) {
                __m512 x = src(g, e); if (unit) x = _mm512_mul_ps(x, unit[g]); const int n = std::min(16, M - 16 * g); v[e / 32] = std::max(v[e / 32], _mm512_mask_reduce_max_ps((__mmask16)((1u << n) - 1), _mm512_abs_ps(x))); }
            while (seen_lock.test_and_set()) _mm_pause(); auto& w = seen[site]; w.resize(v.size()); for (size_t i = 0; i < v.size(); i++) w[i] = std::max(w[i], v[i]); seen_lock.clear();
        }
        tm.bar();
    }
    // out[G][N][16] = W x. Sums of squares are kept per panel, so that adding them up does not depend on which thread did what:
    // results are reproducible bit for bit, and equal for plain and tree decoding. The caller passes the barrier.
    std::vector<std::array<__m512, GM>> pss = std::vector<std::array<__m512, GM>>(256);
    void matmul(int tid, const Mat& m, const Act& a, int rows, float* out) {
        const int G = (rows + 15) / 16;
        tm.loop(tid, m.panels(), [&](int p, int nx) { alignas(64) int32_t C[MR * 32]; gemm_panel(m.panel(p), m.K / 64, a.q, rows, C, m.panel(nx));
            for (int g = 0; g < G; g++) { __m512 ss = _mm512_setzero_ps(); for (int n = 0; n < 32; n++) { const __m512 y = _mm512_mul_ps(_mm512_cvtepi32_ps(_mm512_load_si512(C + (g * 32 + n) * 16)), mulf(a.s[g], m.rs[p * 32 + n])); ss = _mm512_fmadd_ps(y, y, ss); _mm512_store_ps(out + ((size_t)g * m.N + p * 32 + n) * W, y); } pss[p][g] = ss; } });
    }
    // matmul, barrier, and 1 / rms of each token's output
    void matmul_rms(int tid, const Mat& m, const Act& a, int rows, float* out, __m512* inv) {
        matmul(tid, m, a, rows, out); tm.bar();
        for (int g = 0; g < (rows + 15) / 16; g++) { __m512 s = _mm512_setzero_ps(); for (int p = 0; p < m.panels(); p++) s = _mm512_add_ps(s, pss[p][g]); inv[g] = inv_rms(s, m.N); }
    }
    // m = w1 | w3 interleaved by panels: out = silu(w1 x) * (w3 x); gathers the largest |out| for the quantization of `next`
    Acc swiglu(int tid, const Mat& m, const Act& a, int rows, float* out, const Mat& next) {
        Acc c; const int G = (rows + 15) / 16, n2 = m.N / 2;
        tm.loop(tid, m.panels() / 2, [&](int i, int nx) { alignas(64) int32_t C1[MR * 32], C3[MR * 32]; const int p = 2 * i;
            gemm_panel(m.panel(p), m.K / 64, a.q, rows, C1, m.panel(p + 1)); gemm_panel(m.panel(p + 1), m.K / 64, a.q, rows, C3, m.panel(2 * nx));
            const float b = ic(next, i * 32);
            for (int g = 0; g < G; g++) { __m512 mx = _mm512_setzero_ps(); for (int n = 0; n < 32; n++) {
                const __m512 u = _mm512_mul_ps(_mm512_cvtepi32_ps(_mm512_load_si512(C1 + (g * 32 + n) * 16)), mulf(a.s[g], m.rs[p * 32 + n])), v = _mm512_mul_ps(_mm512_cvtepi32_ps(_mm512_load_si512(C3 + (g * 32 + n) * 16)), mulf(a.s[g], m.rs[p * 32 + 32 + n]));
                const __m512 y = _mm512_mul_ps(_mm512_mul_ps(u, sigmoid512(u)), v); mx = _mm512_max_ps(mx, _mm512_abs_ps(y)); _mm512_store_ps(out + ((size_t)g * n2 + i * 32 + n) * W, y); } c.big(g, mulf(mx, b)); } });
        return c;
    }
    // hh += o * inv[g] * post (when post is given); gathers the statistics of hh needed to quantize rms_norm(hh) * next for m
    Acc add_op(int tid, int G, float* hh, const float* post, const __m512* inv, const float* next, const Mat& m, float* tap) {
        Acc c;
        for (int g = 0; g < G; g++) features(tid, H, [&](int f) { float* p = hh + (g * H + f) * W; __m512 x = _mm512_load_ps(p);
            if (post) { x = _mm512_fmadd_ps(_mm512_load_ps(o + (g * H + f) * W), mulf(inv[g], post[f]), x); _mm512_store_ps(p, x); }
            if (tap) _mm512_store_ps(tap + (g * H + f) * W, x);
            c.sq(g, x); c.big(g, mulf(x, next[f] * ic(m, f))); });
        return c;
    }
    void quant_h(int tid, const std::string& site, int G, const float* hh, const Acc& c, const float* next, const Mat& m, __m512* inv) {
        for (int g = 0; g < G; g++) inv[g] = inv_rms(c.ss[g], H);
        quant(tid, site, m, ax, G, c.mx, inv, [&](int g, int f) { return mulf(_mm512_load_ps(hh + (g * H + f) * W), next[f]); });
    }
    void embed_rows(int tid, const int* id, int n, float* hh) {
        for (int g = 0; g * 16 < n; g++) for (int f = H / 16 * tid / tm.T * 16; f < H / 16 * (tid + 1) / tm.T * 16; f += 16) { __m512 x[16];
            for (int r = 0; r < 16; r++) x[r] = g * 16 + r < n ? _mm512_cvtxph_ps(_mm256_loadu_ph(embed + (size_t)id[g * 16 + r] * H + f)) : _mm512_setzero_ps();
            tr16(x); for (int j = 0; j < 16; j++) _mm512_store_ps(hh + (g * H + f + j) * W, x[j]); }
    }

    // --- attention -------------------------------------------------------------------------------------------------
    // one head's 128 features of 16 tokens: rms norm * w * scale, then rotation
    static void head_prep(const float* y, const float* w, float scale, const __m512* C, const __m512* S, __m512* x) {
        __m512 ss = _mm512_setzero_ps(); for (int d = 0; d < D; d++) { x[d] = _mm512_load_ps(y + d * W); ss = _mm512_fmadd_ps(x[d], x[d], ss); }
        const __m512 f = mulf(inv_rms(ss, D), scale); for (int d = 0; d < D; d++) x[d] = _mm512_mul_ps(x[d], mulf(f, w[d]));
        for (int i = 0; i < 64; i++) { const __m512 a = x[i], b = x[i + 64]; x[i] = _mm512_fnmadd_ps(b, S[i], _mm512_mul_ps(a, C[i])); x[i + 64] = _mm512_fmadd_ps(a, S[i], _mm512_mul_ps(b, C[i])); }
    }
    static void put_kv(KV& kv, int hd, int slot, int n, const float* k, const float* v, const float* kn, const __m512* C, const __m512* S) {
        __m512 x[D]; head_prep(k, kn, 1, C, S, x); for (int d = 0; d < D; d++) kv.put_k(hd, slot, n, d, x[d]);
        for (int d = 0; d < D; d += 16) { for (int j = 0; j < 16; j++) x[j] = _mm512_load_ps(v + (d + j) * W); tr16(x); for (int r = 0; r < n; r++) _mm256_storeu_ph(kv.v(hd, slot + r) + d, _mm512_cvtxps_ph(x[r])); }
    }
    // y [G][N][16] holds q | k | v (| gate). Tokens go to slots slot0 .. of the cache; first(r): first visible slot; vis(r): visible tokens of this batch
    template <class First, class Vis> Acc attention(int tid, const float* y, int N, int rows, const RopeV& rv, const std::vector<float>& qn, const std::vector<float>& kn, KV& kv, int slot0, int lo, First first, Vis vis, bool gate, const Mat& next) {
        const int G = (rows + 15) / 16;
        for (int hd = tid; hd < HKV; hd += tm.T) for (int g = 0; g < G; g++) { const float* b = y + (size_t)g * N * W; const int n = std::min(16, rows - 16 * g);
            put_kv(kv, hd, slot0 + 16 * g, n, b + (HQ + hd) * D * W, b + (HQ + HKV + hd) * D * W, kn.data(), rv.c[g], rv.s[g]);
            for (int j = 0; j < 4; j++) { __m512 x[D]; head_prep(b + (hd * 4 + j) * D * W, qn.data(), 1 / sqrtf(D), rv.c[g], rv.s[g], x);
                for (int d = 0; d < D; d += 16) { tr16(x + d); for (int r = 0; r < n; r++) _mm256_storeu_ph(Q + ((size_t)hd * 4 * MR + (16 * g + r) * 4 + j) * D + d, _mm512_cvtxps_ph(x[d + r])); } } }
        tm.bar();
        const int hi = slot0 + rows, groups = (rows * 4 + 7) / 8;
        tm.dyn(tid, HKV * groups, [&](int i, int) { const int hd = i / groups, q0 = i % groups * 8, n = std::min(8, rows * 4 - q0); float* out[8];
            for (int j = 0; j < n; j++) { const int r = (q0 + j) / 4, qh = hd * 4 + (q0 + j) % 4; out[j] = attA + r * H + qh * D; }
            attend8(kv, hd, Q + ((size_t)hd * 4 * MR + q0) * D, n, lo, hi, [&](int j, f16* s, int s0, int Lx) { const int r = (q0 + j) / 4; const uint32_t v = vis(r); const int f = first(r);
                for (int k = s0; k < f; k++) s[k - s0] = -INFINITY;
                for (int k = std::max(slot0, s0); k < s0 + Lx; k++) if (k - slot0 >= 32 || !(v >> (k - slot0) & 1)) s[k - s0] = -INFINITY; }, out); });
        Acc c;
        for (int q = HQ * tid / tm.T; q < HQ * (tid + 1) / tm.T; q++) for (int g = 0; g < G; g++) { __m512 gt = _mm512_set1_ps(1); if (gate) gt = sigmoid512(_mm512_load_ps(y + ((size_t)g * N + (HQ + 2 * HKV) * D + q) * W));
            for (int d = q * D; d < q * D + D; d += 16) { __m512 x[16]; for (int r = 0; r < 16; r++) x[r] = 16 * g + r < rows ? _mm512_loadu_ps(attA + (16 * g + r) * H + d) : _mm512_setzero_ps();
                tr16(x); for (int j = 0; j < 16; j++) { x[j] = _mm512_mul_ps(x[j], gt); c.big(g, mulf(x[j], ic(next, d + j))); _mm512_store_ps(att + (g * H + d + j) * W, x[j]); } } }
        return c;
    }

    // --- target forward over the batch (tok, depth, parent; the cache holds base tokens) ---------------------------
    void prepare() {
        alignas(64) int32_t t[KW - 1][MR] = {}, s[KW - 1][MR] = {}; uint32_t fs[KW - 1] = {}; int pos[MR];
        for (int m = 0; m < M; m++) { anc[m] = 1u << m | (parent[m] >= 0 ? anc[parent[m]] : 0); pos[m] = base + depth[m];
            for (int j = KW - 2, n = m, sl = KW - 2; j >= 0; j--) { if (n >= 0) n = parent[n]; if (n >= 0) t[j][m] = n; else { s[j][m] = sl--; fs[j] |= 1u << m; } } }
        for (int j = 0; j < KW - 1; j++) for (int g = 0; g < GM; g++) win[j][g] = {_mm512_load_si512(t[j] + 16 * g), _mm512_load_si512(s[j] + 16 * g), (__mmask16)(fs[j] >> (16 * g))};
        for (int g = 0; g * 16 < M; g++) { rope_full.lanes(pos + 16 * g, std::min(16, M - 16 * g), rv_full.c[g], rv_full.s[g]); rope_swa.lanes(pos + 16 * g, std::min(16, M - 16 * g), rv_swa.c[g], rv_swa.s[g]); }
    }
    Acc conv_layer(int tid, Layer& y) {  // in_proj gives B, C, x stacked; out = C * conv7(B * x) along each token's own path
        Acc c; const int G = (M + 15) / 16, hq = H / 32; const Mat& m = y.in;
        tm.loop(tid, hq, [&](int i, int nx) {
            alignas(64) int32_t C[3][MR * 32];
            for (int j = 0; j < 3; j++) gemm_panel(m.panel(i + j * hq), H / 64, ax.q, M, C[j], j < 2 ? m.panel(i + (j + 1) * hq) : m.panel(nx));
            const float b = ic(y.out, i * 32); __m512 mx[GM]; for (auto& x : mx) x = _mm512_setzero_ps();
            for (int n = 0; n < 32; n++) { const int f = i * 32 + n; __m512 t[GM], cg[GM]; t[1] = _mm512_setzero_ps(); const __m512 st = _mm512_load_ps(y.state + f * W);
                for (int g = 0; g < G; g++) { __m512 v[3]; for (int j = 0; j < 3; j++) v[j] = _mm512_mul_ps(_mm512_cvtepi32_ps(_mm512_load_si512(C[j] + (g * 32 + n) * 16)), mulf(ax.s[g], m.rs[(i + j * hq) * 32 + n]));
                    t[g] = _mm512_mul_ps(v[0], v[2]); cg[g] = v[1]; _mm512_store_ps(y.gated + (g * H + f) * W, t[g]); }
                for (int g = 0; g < G; g++) { __m512 s = mulf(t[g], y.cw[(KW - 1) * H + f]);
                    for (int j = 0; j < KW - 1; j++) { const Win& w = win[j][g]; s = _mm512_fmadd_ps(_mm512_mask_permutexvar_ps(_mm512_permutex2var_ps(t[0], w.tok, t[1]), w.from_state, w.st, st), _mm512_set1_ps(y.cw[j * H + f]), s); }
                    s = _mm512_mul_ps(s, cg[g]); mx[g] = _mm512_max_ps(mx[g], _mm512_abs_ps(s)); _mm512_store_ps(att + (g * H + f) * W, s); } }
            for (int g = 0; g < G; g++) c.big(g, mulf(mx[g], b));
        });
        return c;
    }
    void fwd(int tid) {  // leaves the normed residual in hA (by token) and in ax (quantized for the head)
        Clock ck; if (!tid) prepare(); tm.bar(); const int G = (M + 15) / 16; __m512 inv[GM];
        embed_rows(tid, tok, M, h); Acc c = add_op(tid, G, h, nullptr, nullptr, L[0].op_norm.data(), L[0].in, nullptr);
        int tp = 0; auto at_h = [&](int l, const char* s) { return recording ? "L" + std::to_string(l) + s : std::string(); };
        for (int l = 0; l < NL; l++) {
            Layer& y = L[l]; c = reduce(tid, c); quant_h(tid, at_h(l, ".in"), G, h, c, y.op_norm.data(), y.in, inv);
            if (y.conv) c = conv_layer(tid, y);
            else { matmul(tid, y.in, ax, M, qk); tm.bar();
                c = attention(tid, qk, QKVG, M, y.sliding ? rv_swa : rv_full, y.qn, y.kn, y.kv, base, y.sliding ? std::max(0, base - WINDOW + 1) : 0,
                              [&](int r) { return y.sliding ? std::max(0, base + depth[r] - WINDOW + 1) : 0; }, [&](int r) { return anc[r]; }, true, y.out); }
            c = reduce(tid, c); quant(tid, at_h(l, ".out"), y.out, ax, G, c.mx, nullptr, [&](int g, int f) { return _mm512_load_ps(att + (g * H + f) * W); });
            matmul_rms(tid, y.out, ax, M, o, inv);
            c = reduce(tid, add_op(tid, G, h, y.op_post.data(), inv, y.ffn_norm.data(), y.w13, nullptr)); quant_h(tid, at_h(l, ".w13"), G, h, c, y.ffn_norm.data(), y.w13, inv);
            c = reduce(tid, swiglu(tid, y.w13, ax, M, ff, y.w2)); quant(tid, at_h(l, ".w2"), y.w2, aff, G, c.mx, nullptr, [&](int g, int f) { return _mm512_load_ps(ff + ((size_t)g * IFF + f) * W); });
            matmul_rms(tid, y.w2, aff, M, o, inv);
            float* tap = has_draft && tp < NTAP && TAPS[tp] == l ? taps + (size_t)tp++ * GM * H * W : nullptr; const bool last = l + 1 == NL;
            c = add_op(tid, G, h, y.ffn_post.data(), inv, last ? final_norm.data() : L[l + 1].op_norm.data(), last ? head : L[l + 1].in, tap);
        }
        c = reduce(tid, c); quant_h(tid, "head", G, h, c, final_norm.data(), head, inv);
        for (int g = 0; g < G; g++) for (int f = H / 16 * tid / tm.T * 16; f < H / 16 * (tid + 1) / tm.T * 16; f += 16) { __m512 x[16];
            for (int j = 0; j < 16; j++) x[j] = _mm512_mul_ps(_mm512_load_ps(h + (g * H + f + j) * W), mulf(inv[g], final_norm[f + j]));
            tr16(x); for (int r = 0; r < std::min(16, M - 16 * g); r++) _mm512_storeu_ps(hA + (16 * g + r) * H + f, x[r]); }
        tm.bar(); if (!tid) tt.t[0] += ck.lap();
    }
    float dot_embed(const float* x, int id) const { const f16* e = embed + (size_t)id * H; __m512 s = _mm512_setzero_ps(), t = s;
        for (int i = 0; i < H; i += 32) { s = _mm512_fmadd_ps(_mm512_loadu_ps(x + i), _mm512_cvtxph_ps(_mm256_loadu_ph(e + i)), s); t = _mm512_fmadd_ps(_mm512_loadu_ps(x + i + 16), _mm512_cvtxph_ps(_mm256_loadu_ph(e + i + 16)), t); } return _mm512_reduce_add_ps(_mm512_add_ps(s, t)); }
    // The k largest outputs of m for every token, in cands[0][token]. mass (optional): this thread's sum of exp(y - 32) per token.
    void top_scan(int tid, const Mat& m, const Act& a, int rows, int k, __m512* mass) {
        const int G = (rows + 15) / 16; Cand* c = &cands[tid * MR * 32]; for (int r = 0; r < rows; r++) for (int i = 0; i < k; i++) c[r * 32 + i] = {-INFINITY, 0};
        alignas(64) float th[MR]; for (float& x : th) x = INFINITY; for (int r = 0; r < rows; r++) th[r] = -INFINITY;
        tm.loop(tid, m.panels(), [&](int p, int nx) { alignas(64) int32_t C[MR * 32]; gemm_panel(m.panel(p), H / 64, a.q, rows, C, m.panel(nx));
            for (int g = 0; g < G; g++) for (int n = 0; n < 32; n++) { const __m512 y = _mm512_mul_ps(_mm512_cvtepi32_ps(_mm512_load_si512(C + (g * 32 + n) * 16)), mulf(a.s[g], m.rs[p * 32 + n]));
                if (mass) mass[g] = _mm512_add_ps(mass[g], exp512(_mm512_sub_ps(y, _mm512_set1_ps(32))));
                uint32_t q = _mm512_cmp_ps_mask(y, _mm512_load_ps(th + 16 * g), _CMP_GT_OQ); if (!q) continue;
                alignas(64) float v[16]; _mm512_store_ps(v, y); for (; q; q &= q - 1) { const int j = __builtin_ctz(q), r = 16 * g + j; push_top(c + r * 32, k, v[j], p * 32 + n); th[r] = c[r * 32 + k - 1].v; } } });
        tm.bar();
        if (!tid) for (int t = 1; t < tm.T; t++) for (int r = 0; r < rows; r++) for (int i = 0; i < k; i++) { Cand x = cands[t * MR * 32 + r * 32 + i], *cr = &cands[r * 32]; if (x.v > cr[k - 1].v) push_top(cr, k, x.v, x.id); }
        tm.bar();
    }
    void greedy(int tid) {  // best[r] = argmax of the full head, by a 4-bit scan and exact rescoring of the top few
        Clock ck; top_scan(tid, head, ax, M, TOPC, nullptr);
        for (int r = tid; r < M; r += tm.T) { Cand b{-INFINITY, 0}; for (int i = 0; i < TOPC; i++) { int id = cands[r * 32 + i].id; float v = dot_embed(hA + r * H, id); if (v > b.v) b = {v, id}; } best[r] = b.id; }
        tm.bar(); if (!tid) tt.t[1] += ck.lap();
    }
    // keep tokens path[0..n) (path[i] has depth i): compact caches, conv states and taps; the cache then holds base + n tokens
    void commit(int tid, const int* path, int n) {
        alignas(64) int32_t it[16] = {}, is[16] = {}, ip[MR]; __mmask16 fs = 0; bool same = true;
        for (int j = 0; j < KW - 1; j++) { const int i = n - (KW - 1) + j; if (i >= 0) it[j] = path[i]; else is[j] = KW - 1 + i, fs |= 1 << j; }
        for (int i = 0; i < MR; i++) { ip[i] = i < n ? path[i] : 0; if (i < n) same &= path[i] == i; }
        const __m512i vt = _mm512_load_si512(it), vs = _mm512_load_si512(is), vp = _mm512_load_si512(ip);
        for (int l = tid; l < NL; l += tm.T) { Layer& y = L[l];
            if (y.conv) for (int f = 0; f < H; f++) { float* s = y.state + f * W; const float* t = y.gated + f * W; _mm512_store_ps(s, _mm512_mask_permutexvar_ps(_mm512_permutex2var_ps(_mm512_load_ps(t), vt, _mm512_load_ps(t + H * W)), fs, vs, _mm512_load_ps(s))); }
            else for (int i = 0; i < n; i++) if (path[i] != i) for (int g = 0; g < HKV; g++) y.kv.move(g, base + path[i], base + i); }
        if (has_draft && !same) { if (n > 16) die("a path longer than 16 tokens"); for (int t = 0; t < NTAP; t++) features(tid, H, [&](int f) { float* p = taps + ((size_t)t * GM * H + f) * W; _mm512_store_ps(p, _mm512_permutex2var_ps(_mm512_load_ps(p), vp, _mm512_load_ps(p + H * W))); }); }
        tm.bar();
    }

    // --- drafter ---------------------------------------------------------------------------------------------------
    // the first n tokens of taps (positions p0 ..) become context keys / values of every drafter layer
    void inject(int tid, int n, int p0) {
        Clock ck; const int G = (n + 15) / 16; Acc c; __m512 inv[GM];
        auto tap = [&](int g, int f) { return _mm512_load_ps(taps + ((size_t)(f / H * GM + g) * H + f % H) * W); };
        for (int g = 0; g < G; g++) features(tid, NTAP * H, [&](int f) { c.big(g, mulf(tap(g, f), ic(fc, f))); });
        c = reduce(tid, c); quant(tid, "fc", fc, afc, G, c.mx, nullptr, tap);
        matmul_rms(tid, fc, afc, n, xc, inv);
        auto ctx = [&](int g, int f) { return mulf(_mm512_load_ps(xc + (g * H + f) * W), enc_norm[f]); };
        c = Acc(); for (int g = 0; g < G; g++) features(tid, H, [&](int f) { c.big(g, mulf(ctx(g, f), ic(ctx_kv, f))); });
        c = reduce(tid, c); quant(tid, "ctx_kv", ctx_kv, ax, G, c.mx, inv, ctx);
        if (!tid) { int pos[MR]; for (int i = 0; i < n; i++) pos[i] = p0 + i; for (int g = 0; g < G; g++) rope_d.lanes(pos + 16 * g, std::min(16, n - 16 * g), rv_d.c[g], rv_d.s[g]); }
        matmul(tid, ctx_kv, ax, n, ff); tm.bar();
        for (int i = tid; i < DL * HKV; i += tm.T) for (int g = 0; g < G; g++) { const float* y = ff + ((size_t)g * ctx_kv.N + i / HKV * 2 * HKV * D) * W; const int hd = i % HKV;
            put_kv(DLs[i / HKV].kv, hd, p0 + 16 * g, std::min(16, n - 16 * g), y + hd * D * W, y + (HKV + hd) * D * W, DLs[i / HKV].kn.data(), rv_d.c[g], rv_d.s[g]); }
        tm.bar(); if (!tid) tt.t[2] += ck.lap();
    }
    // Block-local dynamic convolution with two taps: y[m] = (b0 + k0) x[m] + (b1 + k1) x[m - 1]; b = [2][H], k = [2][GROUPS][16 tokens]
    static __m512 dconv(__m512 x, const float* b, const float* k, int f) {
        const __m512i back = _mm512_setr_epi32(0, 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14);
        const __m512 a0 = _mm512_add_ps(_mm512_set1_ps(b[f]), _mm512_load_ps(k + f / 16 * W)), a1 = _mm512_add_ps(_mm512_set1_ps(b[H + f]), _mm512_load_ps(k + (GROUPS + f / 16) * W));
        return _mm512_fmadd_ps(a0, x, _mm512_mul_ps(a1, _mm512_maskz_permutexvar_ps(0xFFFE, back, x)));
    }
    void draft_block(int tid, int anchor, int p0) {  // tokens: anchor, then 15 masks, at positions p0 ..; leaves ax for the heads
        Clock ck; constexpr int B = BLOCK; __m512 inv[GM]; int id[B], pos[B]; for (int r = 0; r < B; r++) id[r] = r ? MASK_TOKEN : anchor, pos[r] = p0 + r;
        if (!tid) rope_d.lanes(pos, B, rv_d.c[0], rv_d.s[0]);
        embed_rows(tid, id, B, dh); Acc c = add_op(tid, 1, dh, nullptr, nullptr, DLs[0].in_norm.data(), DLs[0].aconv, nullptr);
        // x = norm(dh) -> convolution kernels kc -> xc = conv(x), quantized for `next`
        auto conv_in = [&](const std::string& site, const std::string& site2, const Mat& proj, const std::vector<float>& norm, const std::vector<float>& bs, const Mat& next) {
            c = reduce(tid, c); quant_h(tid, site, 1, dh, c, norm.data(), proj, inv); matmul(tid, proj, ax, B, kc); tm.bar();
            c = Acc(); features(tid, H, [&](int f) { const __m512 y = dconv(_mm512_mul_ps(_mm512_load_ps(dh + f * W), mulf(inv[0], norm[f])), &bs[0], kc, f); _mm512_store_ps(xc + f * W, y); c.big(0, mulf(y, ic(next, f))); });
            c = reduce(tid, c); quant(tid, site2, next, ax, 1, c.mx, nullptr, [&](int, int f) { return _mm512_load_ps(xc + f * W); }); };
        auto conv_out = [&](const std::vector<float>& bs, const std::vector<float>& norm, const Mat& next) {  // dh += conv(o)
            c = Acc(); features(tid, H, [&](int f) { const __m512 x = _mm512_add_ps(_mm512_load_ps(dh + f * W), dconv(_mm512_load_ps(o + f * W), &bs[2 * H], kc + 2 * GROUPS * W, f)); _mm512_store_ps(dh + f * W, x); c.sq(0, x); c.big(0, mulf(x, norm[f] * ic(next, f))); }); };
        for (int l = 0; l < DL; l++) { DLayer& y = DLs[l]; const std::string s = recording ? "D" + std::to_string(l) : "";
            conv_in(s + ".aconv", s + ".qkv", y.aconv, y.in_norm, y.abase, y.qkv);
            matmul(tid, y.qkv, ax, B, qk); tm.bar();
            c = reduce(tid, attention(tid, qk, y.qkv.N, B, rv_d, y.qn, y.kn, y.kv, p0, 0, [](int) { return 0; }, [](int) { return 0xFFFFu; }, false, y.o));
            quant(tid, s + ".o", y.o, ax, 1, c.mx, nullptr, [&](int, int f) { return _mm512_load_ps(att + f * W); }); matmul(tid, y.o, ax, B, o); tm.bar();
            conv_out(y.abase, y.ffn_norm, y.mconv);
            conv_in(s + ".mconv", s + ".w13", y.mconv, y.ffn_norm, y.mbase, y.w13);
            c = reduce(tid, swiglu(tid, y.w13, ax, B, ff, y.w2)); quant(tid, s + ".w2", y.w2, aff, 1, c.mx, nullptr, [&](int, int f) { return _mm512_load_ps(ff + f * W); });
            matmul(tid, y.w2, aff, B, o); tm.bar(); const bool last = l + 1 == DL; conv_out(y.mbase, last ? dfinal : DLs[l + 1].in_norm, last ? dhead : DLs[l + 1].aconv); }
        c = reduce(tid, c); quant_h(tid, "dhead", 1, dh, c, dfinal.data(), dhead, inv);
        if (!tid) tt.t[3] += ck.lap();
    }
    // Candidates per position, their transition scores, and the N likeliest tree nodes (best first). Fills tok / parent / depth from token 1.
    std::vector<float> lp = std::vector<float>(MR * SK * SK);
    void draft_tree(int tid, int anchor, int N) {
        Clock ck; constexpr int B = BLOCK; matmul(tid, sel_h, ax, B, hp); tm.bar();
        for (int f = 0; f < SR; f += 16) if (f / 16 % tm.T == tid) { __m512 x[16]; for (int j = 0; j < 16; j++) x[j] = _mm512_load_ps(hp + (f + j) * W); tr16(x); for (int r = 0; r < 16; r++) _mm512_store_ps(hpA + r * SR + f, x[r]); }
        Acc c; top_scan(tid, dhead, ax, B, SK, c.ss); c = reduce(tid, c); alignas(64) float mass[16]; _mm512_store_ps(mass, c.ss[0]);
        for (int r = 1 + tid; r < B; r += tm.T) { const Cand* cr = &cands[r * 32]; double top = 0; for (int i = 0; i < SK; i++) top += exp(cr[i].v - 32.); const float cm = log(top) - log(mass[r]);
            for (int pi = 0; pi < (r == 1 ? 1 : SK); pi++) { const f16* P = selP + (size_t)(r == 1 ? anchor : hot[cands[(r - 1) * 32 + pi].id]) * SR; alignas(64) float a[SR]; float s[SK], m = -INFINITY;
                for (int k = 0; k < SR; k += 16) _mm512_store_ps(a + k, _mm512_mul_ps(_mm512_cvtxph_ps(_mm256_loadu_ph(P + k)), _mm512_load_ps(hpA + r * SR + k)));
                for (int i = 0; i < SK; i++) { const f16* S = selS + (size_t)cr[i].id * SR; __m512 t = _mm512_setzero_ps(); for (int k = 0; k < SR; k += 16) t = _mm512_fmadd_ps(_mm512_load_ps(a + k), _mm512_cvtxph_ps(_mm256_loadu_ph(S + k)), t); s[i] = cr[i].v + _mm512_reduce_add_ps(t); m = std::max(m, s[i]); }
                double z = 0; for (float x : s) z += exp(x - m); for (int i = 0; i < SK; i++) lp[((size_t)(r - 1) * SK + pi) * SK + i] = s[i] - m - log(z) + cm; } }
        tm.bar();
        if (!tid) {
            struct F { float v; int parent, c; }; std::vector<F> f; for (int i = 0; i < SK; i++) f.push_back({lp[i], 0, i}); int pc[MR]; tok[0] = anchor; parent[0] = -1; depth[0] = 0; M = 1;
            while (M <= N) { auto b = std::max_element(f.begin(), f.end(), [](const F& a, const F& b) { return a.v < b.v; }); F x = *b; b->v = -INFINITY; if (!(x.v > -INFINITY)) break;
                const int d = depth[x.parent] + 1; tok[M] = hot[cands[d * 32 + x.c].id]; parent[M] = x.parent; depth[M] = d; pc[M] = x.c;
                if (d < B - 1) for (int i = 0; i < SK; i++) f.push_back({x.v + lp[((size_t)d * SK + pc[M]) * SK + i], M, i}); M++; }
            tt.t[4] += ck.lap();
        }
        tm.bar();
    }

    // --- generation --------------------------------------------------------------------------------------------------
    struct Result { std::vector<int> out; double prefill_s = 0, decode_s = 0; int passes = 0; };
    void reset() { base = 0; for (auto& y : L) if (y.conv) memset(y.state, 0, H * W * 4); }
    void chain(const int* t, int n) { M = n; for (int i = 0; i < n; i++) tok[i] = t[i], depth[i] = i, parent[i] = i - 1; }
    // nodes = 0: one token per pass. Otherwise a tree of `nodes` drafted tokens per pass.
    Result generate(const std::vector<int>& prompt, int max_new, int nodes, bool stop_eos = true) {
        Result R; reset(); tt = Timers(); int anchor = 0; bool stop = false; int path[MR], np = 0; Clock ck; int id[MR]; for (int i = 0; i < MR; i++) id[i] = i;
        if ((int)prompt.size() + max_new + MR >= cap) die("context too long");
        tm.run([&](int tid) {
            for (size_t i = 0; i < prompt.size(); i += MR) { const int n = std::min<size_t>(MR, prompt.size() - i);
                if (!tid) chain(&prompt[i], n); tm.bar(); fwd(tid); if (i + n == prompt.size()) greedy(tid);
                commit(tid, id, n); if (nodes) inject(tid, n, base);
                if (!tid) base += n; tm.bar(); }
            if (!tid) { anchor = best[M - 1]; R.out.push_back(anchor); R.prefill_s = ck.lap(); tt = Timers(); stop = (stop_eos && anchor == EOS_TOKEN) || max_new <= 1; }
            tm.bar();
            while (!stop) {
                if (nodes) { draft_block(tid, anchor, base); draft_tree(tid, anchor, nodes); }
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
            for (int v = v0; v < v1; v++) for (int r = 0; r < n; r++) lg[(size_t)r * (v1 - v0) + v - v0] = dot_embed(hA + r * H, v);
            for (int r = 0; r < n; r++) { auto b = std::max_element(&lg[(size_t)r * (v1 - v0)], &lg[(size_t)r * (v1 - v0)] + (v1 - v0)); m[tid * MR + r] = *b; am[tid * MR + r] = v0 + (b - &lg[(size_t)r * (v1 - v0)]); }
            tm.bar(); if (!tid) for (int r = 0; r < n; r++) { int bt = 0; for (int q = 1; q < tm.T; q++) if (m[q * MR + r] > m[bt * MR + r]) bt = q; mm[r] = m[bt * MR + r]; if (argmax) argmax->push_back(am[bt * MR + r]); } tm.bar();
            for (int r = 0; r < n; r++) { double s = 0; const float* q = &lg[(size_t)r * (v1 - v0)]; for (int v = 0; v < v1 - v0; v += 16) { const __mmask16 k = v1 - v0 - v >= 16 ? 0xFFFF : (1 << (v1 - v0 - v)) - 1; s += _mm512_mask_reduce_add_ps(k, exp512(_mm512_sub_ps(_mm512_maskz_loadu_ps(k, q + v), _mm512_set1_ps(mm[r])))); } z[tid * MR + r] = s; }
            tm.bar(); if (!tid) for (int r = 0; r < n; r++) if ((int)i + r + 1 < (int)t.size() && (int)i + r >= skip) { double s = 0; for (int q = 0; q < tm.T; q++) s += z[q * MR + r]; total -= dot_embed(hA + r * H, t[i + r + 1]) - mm[r] - log(s); count++; }
            tm.bar(); commit(tid, id, n); if (!tid) base += n; tm.bar(); } });
        has_draft = hd; return total;
    }
};
