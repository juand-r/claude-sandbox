// Target + drafter, greedy tree speculative decoding, one stream. Model shapes: arch.h.
// Everything inside fwd() / draft() / verify() is executed by all threads of the team together (SPMD).
#pragma once
#include <array>
#include <chrono>
#include <map>
#include <memory>
#include "kern.h"

constexpr int GROUPS = H / 16;                                    // DFlash2's convolution kernels are shared by 16 features
constexpr int QKVG = HQ * D + 2 * HKV * D + (LFM ? 32 : 0);      // q | k | v | gate (LFM3 only: 16, padded to 32)
constexpr int TOPC = 8, TOPC_PEN = 24;                           // candidates per row kept by the 4-bit head for exact rescoring; with a repetition penalty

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
    std::vector<Layer> L; std::vector<float> final_norm; f16* embed; Rope rope_full, rope_swa;
    // drafter
    struct DLayer { Mat aconv, qkv, o, mconv, w13, w2; std::vector<float> in_norm, ffn_norm, qn, kn, abase, mbase; KV kv; };
    std::vector<DLayer> DLs; Mat fc, ctx_kv, sel_h; std::vector<float> enc_norm, dfinal; f16 *selP, *selS; Rope rope_d;
    bool has_draft = false;
    // Output head, shared by target and drafter, in two parts: hot (frequent) and cold (rare) tokens. With a sketch (py/fit_sketch.py) the
    // target scores the cold tokens by a low-rank approximation A (B h), except where that is risky: when RARE_MIN cold tokens occurred among the
    // last RARE_WINDOW tokens, or when the last shortlisted cold token comes within GAP of the winner. The drafter only looks at the cold
    // tokens in the first of these cases.
    struct Part { Mat m; std::vector<int> id; } vocab[2]; std::vector<char> is_cold; static constexpr int RARE_WINDOW = 64;
    long seen = 0, n_rare = 0, rare_at[64]; void note(int t) { seen++; last_at[t] = seen; if (is_cold[t]) rare_at[n_rare++ % 64] = seen; } bool rare() const { return seen - rare_at[(n_rare - RARE_MIN + 64) % 64] < RARE_WINDOW; }  // at least RARE_MIN cold tokens in the window
    // Repetition penalty, as in llama.cpp: the logit of every token that occurs among the last PEN_WINDOW ones is divided by `penalty` if
    // positive, else multiplied. 1 = off.
    float penalty = 1; static constexpr int PEN_WINDOW = 64; std::vector<long> last_at = std::vector<long>(V, -PEN_WINDOW);  // position (from 1) of each token's last occurrence
    float penalized(float v, int t, int ahead) const { return seen + ahead - last_at[t] >= PEN_WINDOW ? v : v > 0 ? v / penalty : v * penalty; }  // ahead: drafted tokens after the last accepted one
    int SKR = 0; Mat cold_head; f16* skB = nullptr; Act az{512}; float* z = huge<float>(GM * 512 * W); static constexpr int TOPS = 16;
    // buffers; [G] = token / 16, last index = token % 16 unless the name ends in A (then [token][feature])
    static constexpr int W = 16, GM = MR / W;
    Act ax{H}, aat{HA}, aff{IFF}, afc{NTAP * H};
    float *h = huge<float>(GM * H * W), *o = huge<float>(GM * H * W), *ff = huge<float>((size_t)GM * IFF * W), *qk = huge<float>(GM * QKVG * W), *att = huge<float>(GM * HA * W), *cx = huge<float>((size_t)GM * DL * 2 * HKV * D * W);
    float *attA = huge<float>(MR * HA), *hA = huge<float>(MR * H), *hS = huge<float>(GM * H * W), *taps = huge<float>((size_t)NTAP * GM * H * W);
    float *dh = huge<float>(H * W), *xc = huge<float>(GM * H * W), *kc = huge<float>(512 * W), *hp = huge<float>(SR * W), *hpA = huge<float>(W * SR);
    int8_t* Q = huge<int8_t>(HKV * QPK * MR * D); alignas(64) float Qs[HKV][QPK * MR];  // queries [kv head][token][QPK heads][D] and their scales
    std::vector<Cand> cands = std::vector<Cand>(64 * MR * 32);    // [thread][token][up to 32]
    // the batch
    int short_[MR][64], nshort = 0; float score[MR][64], floor_[MR], hot_floor[MR]; int M = 0, base = 0; int tok[MR], depth[MR], parent[MR]; uint32_t anc[MR]; int best[MR]; float best_v[MR];
    struct Win { __m512i tok, st; __mmask16 from_state; } win[KW - 1][GM];   // where each token's conv inputs come from
    struct RopeV { __m512 c[GM][64], s[GM][64]; } rv_full, rv_swa, rv_d;
    Timers tt;
    FILE* dump = nullptr;  // when set: hidden states before the heads, records {int32 kind (0 target, 1 drafter), int32 best token or -1, fp16[H]}
    void dump_row(int kind, int id, const float* x) { f16 v[H]; for (int i = 0; i < H; i++) v[i] = (f16)x[i]; fwrite(&kind, 4, 1, dump); fwrite(&id, 4, 1, dump); fwrite(v, 2, H, dump); }

    Engine(Team& tm, const std::string& tp, const std::string& dp, const std::string& freq_path, int hot_n, const std::string& sketch_path, int cap_) : tm(tm), cap(cap_) {
        GGUF g(tp);
        auto vec = [](const GTensor& t) { int64_t n = t.ne[0] * t.ne[1] * t.ne[2]; std::vector<float> v(n); if (t.type != G_F32) die(t.name + " is not F32"); memcpy(v.data(), t.data, n * 4); return v; };
        auto stack = [&](GGUF& f, std::vector<std::string> names, int interleave = 0) {  // rows of several matrices; interleave = 2: panels alternate between them, 3: one matrix cut in 3 blocks, alternating
            std::vector<const GTensor*> ts; int N = 0; for (auto& n : names) { ts.push_back(&f[n]); N += (f[n].ne[1] + PN - 1) / PN * PN; }
            if (ts[0]->type == G_I8) {  // N4: two codes per byte, low half first; scales in NAME.scale
                if (interleave > 2) die("N4: three-way interleaving is not supported"); std::vector<const GTensor*> sc; for (auto& n : names) sc.push_back(&f[n + ".scale"]); const int K = ts[0]->ne[0] * 2;
                return pack_n4(N, K, [ts, sc, interleave, K](int n, uint8_t* q, float* s) { size_t t = 0; int r = n; if (interleave == 2) t = n / PN % 2, r = n / PN / 2 * PN + n % PN; else for (; t < ts.size(); t++) { const int pad = (ts[t]->ne[1] + PN - 1) / PN * PN; if (r < pad) break; r -= pad; }
                    if (r >= ts[t]->ne[1]) return false; const uint8_t* b = ts[t]->row(r); for (int i = 0; i < K / 2; i++) q[2 * i] = b[i] & 15, q[2 * i + 1] = b[i] >> 4; memcpy(s, sc[t]->row(r), K / 512 * 4); return true; }); }
            return pack(N, ts[0]->ne[0], [ts, interleave](int n, Q4Row& r) { const int p = n / PN, k = interleave;
                if (k == 2) { q4_from_gguf(*ts[p % 2], p / 2 * PN + n % PN, r); return true; }
                if (k == 3) { q4_from_gguf(*ts[0], p % 3 * (ts[0]->ne[1] / 3) + p / 3 * PN + n % PN, r); return true; }
                for (auto t : ts) { int pad = (t->ne[1] + PN - 1) / PN * PN; if (n < pad) { if (n >= t->ne[1]) return false; q4_from_gguf(*t, n, r); return true; } n -= pad; }
                return false; });
        };
        L.resize(NL);
        for (int l = 0; l < NL; l++) {
            Layer& y = L[l]; const std::string b = "blk." + std::to_string(l) + ".";
            y.conv = LFM && g.t.count(b + "shortconv.conv.weight"); y.sliding = LFM && !y.conv && l % 4 == 0;
            if (y.conv) { y.in = stack(g, {b + "shortconv.in_proj.weight"}, 3); y.out = stack(g, {b + "shortconv.out_proj.weight"}); y.cw = vec(g[b + "shortconv.conv.weight"]);
                y.state = huge<float>(H * W); y.gated = huge<float>(GM * H * W);
                std::vector<float> t(y.cw); for (int c = 0; c < H; c++) for (int j = 0; j < KW; j++) y.cw[j * H + c] = t[c * KW + j]; }
            else { std::vector<std::string> in{b + "attn_q.weight", b + "attn_k.weight", b + "attn_v.weight"}; if (LFM) in.push_back(b + "attn_gate.weight"); y.in = stack(g, in); y.out = stack(g, {b + "attn_output.weight"});
                y.qn = vec(g[b + "attn_q_norm.weight"]); y.kn = vec(g[b + "attn_k_norm.weight"]); y.kv.init(cap); }
            y.w13 = stack(g, {b + "ffn_gate.weight", b + "ffn_up.weight"}, 2); y.w2 = stack(g, {b + "ffn_down.weight"});
            y.op_norm = vec(g[b + "attn_norm.weight"]); y.ffn_norm = vec(g[b + "ffn_norm.weight"]); if (LFM) y.op_post = vec(g[b + "post_attention_norm.weight"]), y.ffn_post = vec(g[b + "post_ffw_norm.weight"]);
        }
        final_norm = vec(g["output_norm.weight"]); rope_full.init(cap, 1e6, LFM ? 32 : 64); rope_swa.init(cap, 1e4, 64);
        const GTensor& e = g["token_embd.weight"]; embed = huge<f16>((size_t)V * H);
        tm.run([&](int t) { std::vector<float> r(H); for (int i = t; i < V; i += tm.T) { e.row_f32(i, r.data()); for (int k = 0; k < H; k++) embed[(size_t)i * H + k] = (f16)r[k]; } });
        auto emb_row = [this](int id, Q4Row& r) { static thread_local std::vector<float> x(H); for (int k = 0; k < H; k++) x[k] = (float)embed[(size_t)id * H + k]; q4_from_f32(x.data(), H, r); return true; };
        std::vector<int>&hot = vocab[0].id, &cold = vocab[1].id; is_cold.assign(V, 1);
        if (!sketch_path.empty()) load_sketch(sketch_path); else if (!freq_path.empty()) hot = hot_tokens(freq_path, hot_n); else { hot.resize(V); for (int i = 0; i < V; i++) hot[i] = i; }
        for (int i : hot) is_cold[i] = 0; for (int i = 0; i < V; i++) if (is_cold[i]) cold.push_back(i);
        for (auto& v : vocab) if (v.id.size()) v.m = LFM ? pack(v.id.size(), H, [&](int n, Q4Row& r) { return emb_row(v.id[n], r); })
                                                         : pack_n4(v.id.size(), H, [&](int n, uint8_t* q, float* s) { float x[H]; for (int k = 0; k < H; k++) x[k] = (float)embed[(size_t)v.id[n] * H + k]; for (int z = 0; z < H / 512; z++) s[z] = n4_from_f32(x + z * 512, q + z * 512); return true; });
        if (SKR) { cold_head = pack(cold.size(), SKR, [&](int n, Q4Row& r) { std::vector<float> a(SKR); for (int k = 0; k < SKR; k++) a[k] = dot_embed(&skP[(size_t)k * H], cold[n]); q4_from_f32(a.data(), SKR, r); return true; }); skP.clear(); }
        if (dp.empty()) return;
        has_draft = true; GGUF d(dp); DLs.resize(DL); rope_d.init(cap + BLOCK, 1e6, 64);
        std::vector<std::string> ck;
        for (int l = 0; l < DL; l++) {
            DLayer& y = DLs[l]; const std::string b = "blk." + std::to_string(l) + ".";
            if (LFM) { y.aconv = stack(d, {b + "attn_conv_proj.weight"}); y.mconv = stack(d, {b + "ffn_conv_proj.weight"}); y.abase = vec(d[b + "attn_conv_base"]); y.mbase = vec(d[b + "ffn_conv_base"]); }
            y.qkv = stack(d, {b + "attn_q.weight", b + "attn_k.weight", b + "attn_v.weight"}); y.o = stack(d, {b + "attn_output.weight"});
            y.w13 = stack(d, {b + "ffn_gate.weight", b + "ffn_up.weight"}, 2); y.w2 = stack(d, {b + "ffn_down.weight"});
            y.in_norm = vec(d[b + "attn_norm.weight"]); y.ffn_norm = vec(d[b + "ffn_norm.weight"]); y.qn = vec(d[b + "attn_q_norm.weight"]); y.kn = vec(d[b + "attn_k_norm.weight"]);
            y.kv.init(cap + 64); ck.push_back(b + "attn_k.weight"); ck.push_back(b + "attn_v.weight");
        }
        fc = stack(d, {"fc.weight"}); ctx_kv = stack(d, ck); if (LFM) sel_h = stack(d, {"selector_hidden.weight"});
        enc_norm = vec(d["enc.output_norm.weight"]); dfinal = vec(d["output_norm.weight"]);
        selP = huge<f16>((size_t)V * SR); selS = huge<f16>((size_t)V * SR); std::vector<float> r(SR);
        for (auto [name, to] : {std::pair(LFM ? "selector_predecessor.weight" : "markov_w1.weight", selP), std::pair(LFM ? "selector_successor.weight" : "markov_w2.weight", selS)}) for (int i = 0; i < V; i++) { d[name].row_f32(i, r.data()); for (int k = 0; k < SR; k++) to[(size_t)i * SR + k] = (f16)r[k]; }
    }

    void load_sketch(const std::string& path) {
        FILE* f = fopen(path.c_str(), "rb"); if (!f) die("cannot open " + path); auto rd = [&](void* p, size_t n) { if (fread(p, 1, n, f) != n) die("truncated " + path); };
        int hd[3]; rd(hd, 12); if (hd[1] != H || hd[0] % 64 || hd[0] > 512 || hd[2] % 32) die("bad sketch file"); SKR = hd[0]; vocab[0].id.resize(hd[2]); rd(vocab[0].id.data(), hd[2] * 4);
        std::vector<float> B((size_t)SKR * H); skP.resize(B.size()); rd(B.data(), B.size() * 4); rd(skP.data(), B.size() * 4); fclose(f);
        skB = huge<f16>(B.size()); for (size_t i = 0; i < B.size(); i++) skB[i] = (f16)B[i];
    }
    std::vector<float> skP;  // A = E_cold P^T
    static std::vector<int> hot_tokens(const std::string& path, int n) {  // special tokens, then the most frequent ones (counts: 1-D float64 .npy, one per id)
        FILE* fp = fopen(path.c_str(), "rb"); if (!fp) die("cannot open " + path);
        uint8_t hd[10]; if (fread(hd, 1, 10, fp) != 10 || memcmp(hd, "\x93NUMPY", 6)) die("not a .npy file: " + path);
        std::string h(hd[8] | hd[9] << 8, 0); if (fread(h.data(), 1, h.size(), fp) != h.size() || h.find("'<f8'") == h.npos) die("token counts must be float64");
        const int len = atoi(h.c_str() + h.find("'shape': (") + 10); if (len < 1 || len > V) die("bad token count length");
        std::vector<double> f(V, 0.0); if (fread(f.data(), 8, len, fp) != (size_t)len) die("truncated token counts"); fclose(fp);
        std::vector<int> id(V); for (int i = 0; i < V; i++) id[i] = i;
        for (int i = SPECIAL0; i < SPECIAL1; i++) f[i] = INFINITY;
        std::stable_sort(id.begin(), id.end(), [&](int a, int b) { return f[a] > f[b]; }); id.resize(n / PN * PN); std::sort(id.begin(), id.end()); return id;
    }

    // --- building blocks -----------------------------------------------------------------------------------------
    // Per-token statistics gathered by each thread over the features it handled, then combined.
    // Sums of squares are kept per block of 64 features, the unit in which `features` divides the work, and added in the order of the blocks,
    // so that results do not depend on the number of threads.
    // ss before `reduce`: a thread's own sum that is not kept by block (the drafter's probability mass); after it: the total.
    struct Acc { __m512 ss[GM], sb[GM][H / 64], mx[GM][SEGMAX]; Acc() { memset(this, 0, sizeof *this); }  // mx: largest |x| per segment of inputs
        void sq(int g, int f, __m512 x) { __m512& b = sb[g][f / 64]; b = _mm512_fmadd_ps(x, x, b); }
        void big(int g, int f, __m512 x) { __m512& m = mx[g][f / (64 * SEG)]; m = _mm512_max_ps(m, _mm512_abs_ps(x)); } };
    struct alignas(64) Slot { Acc a; }; std::vector<Slot> slots = std::vector<Slot>(2 * 64); struct alignas(64) Ph { int v = 0; }; Ph phase[64];
    Acc reduce(int tid, const Acc& a, int K = H) { SPAN(5);  // contains a barrier; two alternating sets of slots, so nobody overwrites what others still read
        auto first = [&](int t) { return K == H ? H / 64 * t / tm.T : 0; };  // blocks of thread t; only sums over the H features of the residual are kept by block
        const int p = phase[tid].v ^= 1, G = GM, ns = (K / 64 + SEG - 1) / SEG; Acc& mine = slots[p * 64 + tid].a; for (int g = 0; g < G; g++) { mine.ss[g] = a.ss[g]; for (int b = first(tid); b < first(tid + 1); b++) mine.sb[g][b] = a.sb[g][b]; for (int i = 0; i < ns; i++) mine.mx[g][i] = a.mx[g][i]; }
        tm.bar(); Acc r;
        for (int t = 0; t < tm.T; t++) for (int g = 0; g < G; g++) { const Acc& x = slots[p * 64 + t].a; r.ss[g] = _mm512_add_ps(r.ss[g], x.ss[g]); for (int b = first(t); b < first(t + 1); b++) r.ss[g] = _mm512_add_ps(r.ss[g], x.sb[g][b]); for (int i = 0; i < ns; i++) r.mx[g][i] = _mm512_max_ps(r.mx[g][i], x.mx[g][i]); }
        return r;
    }
    static __m512 inv_rms(__m512 ss, int n) { return _mm512_div_ps(_mm512_set1_ps(1), _mm512_sqrt_ps(_mm512_fmadd_ps(ss, _mm512_set1_ps(1.f / n), _mm512_set1_ps(EPS)))); }
    static __m512 mulf(__m512 x, float f) { return _mm512_mul_ps(x, _mm512_set1_ps(f)); }
    template <class F> void features(int tid, int n, F f) { const int s = n / 64; for (int i = s * tid / tm.T * 64, e = s * (tid + 1) / tm.T * 64; i < e; i++) f(i); }

    // a = src(g, f) * unit[g], where c.mx bounds |src|. Contains a barrier.
    template <class F> void quant(int tid, int K, Act& a, int G, const Acc& c, const __m512* unit, F src) {
        SPAN(4); const int st = K / 64; const __m512 one = _mm512_set1_ps(1);
        for (int k = st * tid / tm.T; k < st * (tid + 1) / tm.T; k++) for (int g = 0; g < G; g++) {
            const __m512 s = mulf(_mm512_max_ps(c.mx[g][k / SEG], _mm512_set1_ps(1e-20f)), 1.f / 127), q = _mm512_div_ps(one, s); if (k % SEG == 0) a.s[k / SEG][g] = unit ? _mm512_mul_ps(s, unit[g]) : s;
            __m512i sum = _mm512_setzero_si512();
            for (int e = k * 64, i = 0; i < 16; i++, e += 4) { const __m512i y = quad(_mm512_mul_ps(src(g, e), q), _mm512_mul_ps(src(g, e + 1), q), _mm512_mul_ps(src(g, e + 2), q), _mm512_mul_ps(src(g, e + 3), q));
                _mm512_store_si512(a.q + (size_t)k * XS + g * 1024 + i * 64, y); if (!LFM) sum = _mm512_dpbusd_epi32(sum, _mm512_set1_epi8(8), y); }
            if (!LFM) _mm512_store_si512(&a.sum[k * 2 + g], sum); }
        tm.bar();
    }
    // out[G][N][16] = W x. Sums of squares are kept per panel, so that adding them up does not depend on which thread did what:
    // results are reproducible bit for bit, and equal for plain and tree decoding. The caller passes the barrier.
    static constexpr int PMAX = 512; std::vector<std::array<__m512, GM>> pss = std::vector<std::array<__m512, GM>>(PMAX);  // by panel
    void matmul(int tid, const Mat& m, const Act& a, int rows, float* out) {
        const int G = (rows + 15) / 16; if (m.panels() > PMAX) die("matmul: too many panels");
        tm.loop(tid, m.panels(), [&](int p, int nx) { __m512 Y[GM * 32]; gemm_panel(m, p, a, rows, Y, m.panel(nx)); SPAN(8);
            for (int g = 0; g < G; g++) { __m512 ss = _mm512_setzero_ps(); for (int n = 0; n < 32; n++) { const __m512 y = mulf(Y[g * 32 + n], m.rs[p * 32 + n]); ss = _mm512_fmadd_ps(y, y, ss); _mm512_store_ps(out + ((size_t)g * m.N + p * 32 + n) * W, y); } pss[p][g] = ss; } });
    }
    // matmul, barrier, and 1 / rms of each token's output
    void matmul_rms(int tid, const Mat& m, const Act& a, int rows, float* out, __m512* inv) {
        matmul(tid, m, a, rows, out); tm.bar();
        for (int g = 0; g < (rows + 15) / 16; g++) { __m512 s = _mm512_setzero_ps(); for (int p = 0; p < m.panels(); p++) s = _mm512_add_ps(s, pss[p][g]); inv[g] = inv_rms(s, m.N); }
    }
    // m = w1 | w3 interleaved by panels: out = silu(w1 x) * (w3 x); gathers the largest |out|
    Acc swiglu(int tid, const Mat& m, const Act& a, int rows, float* out) {
        Acc c; const int G = (rows + 15) / 16, n2 = m.N / 2;
        tm.loop(tid, m.panels() / 2, [&](int i, int nx) { __m512 Y1[GM * 32], Y3[GM * 32]; const int p = 2 * i;
            gemm_panel(m, p, a, rows, Y1, m.panel(p + 1)); gemm_panel(m, p + 1, a, rows, Y3, m.panel(2 * nx)); SPAN(7);
            for (int g = 0; g < G; g++) { __m512 mx = _mm512_setzero_ps(); for (int n = 0; n < 32; n++) {
                const __m512 u = mulf(Y1[g * 32 + n], m.rs[p * 32 + n]), v = mulf(Y3[g * 32 + n], m.rs[p * 32 + 32 + n]);
                const __m512 y = _mm512_mul_ps(_mm512_mul_ps(u, sigmoid512(u)), v); mx = _mm512_max_ps(mx, _mm512_abs_ps(y)); _mm512_store_ps(out + ((size_t)g * n2 + i * 32 + n) * W, y); } c.big(g, i * 32, mx); } });
        return c;
    }
    // hh += o * inv[g] * post (when post is given); gathers the statistics of hh needed to quantize rms_norm(hh) * next
    Acc add_op(int tid, int G, float* hh, const float* post, const __m512* inv, const float* next, float* tap) {
        SPAN(6); Acc c;
        if constexpr (!LFM) { const bool add = inv; for (int g = 0; g < G; g++) features(tid, H, [&](int f) { float* p = hh + (g * H + f) * W; __m512 x = _mm512_load_ps(p);  // no norm after the block
            if (add) { x = _mm512_add_ps(_mm512_load_ps(o + (g * H + f) * W), x); _mm512_store_ps(p, x); } if (tap) _mm512_store_ps(tap + (g * H + f) * W, x); c.sq(g, f, x); c.big(g, f, mulf(x, next[f])); }); return c; }
        for (int g = 0; g < G; g++) features(tid, H, [&](int f) { float* p = hh + (g * H + f) * W; __m512 x = _mm512_load_ps(p);
            if (post) { x = _mm512_fmadd_ps(_mm512_load_ps(o + (g * H + f) * W), mulf(inv[g], post[f]), x); _mm512_store_ps(p, x); }
            if (tap) _mm512_store_ps(tap + (g * H + f) * W, x);
            c.sq(g, f, x); c.big(g, f, mulf(x, next[f])); });
        return c;
    }
    void quant_h(int tid, int G, const float* hh, const Acc& c, const float* next, __m512* inv) {
        for (int g = 0; g < G; g++) inv[g] = inv_rms(c.ss[g], H);
        quant(tid, H, ax, G, c, inv, [&](int g, int f) { return mulf(_mm512_load_ps(hh + (g * H + f) * W), next[f]); });
    }
    void embed_rows(int tid, const int* id, int n, float* hh) {
        for (int g = 0; g * 16 < n; g++) for (int f = H / 64 * tid / tm.T * 64; f < H / 64 * (tid + 1) / tm.T * 64; f += 16) { __m512 x[16];  // divided as in `features`: add_op follows without a barrier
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
        __m512 x[D], y[D]; head_prep(k, kn, 1, C, S, x); for (int d = 0; d < D; d++) y[d] = _mm512_load_ps(v + d * W); kv.put(hd, slot, n, x, y);
    }
    // y [G][N][16] holds q | k | v (| gate). Tokens go to slots slot0 .. of the cache; first(r): first visible slot; vis(r): visible tokens of this batch
    template <class First, class Vis> Acc attention(int tid, const float* y, int N, int rows, const RopeV& rv, const std::vector<float>& qn, const std::vector<float>& kn, KV& kv, int slot0, int lo, First first, Vis vis, bool gate) {
        SPAN(9);
        const int G = (rows + 15) / 16;
        for (int hd = tid; hd < HKV; hd += tm.T) for (int g = 0; g < G; g++) { const float* b = y + (size_t)g * N * W; const int n = std::min(16, rows - 16 * g);
            put_kv(kv, hd, slot0 + 16 * g, n, b + (HQ + hd) * D * W, b + (HQ + HKV + hd) * D * W, kn.data(), rv.c[g], rv.s[g]);
            for (int j = 0; j < QPK; j++) { __m512 x[D]; head_prep(b + (hd * QPK + j) * D * W, qn.data(), 1 / sqrtf(D), rv.c[g], rv.s[g], x);
                const __m512 sc = KV::scale(x), is = _mm512_div_ps(_mm512_set1_ps(1), sc); for (int r = 0; r < n; r++) Qs[hd][(16 * g + r) * QPK + j] = ((const float*)&sc)[r];
                for (int d = 0; d < D; d += 16) { for (int i = d; i < d + 16; i++) x[i] = _mm512_mul_ps(x[i], is); tr16(x + d);
                    for (int r = 0; r < n; r++) _mm_storeu_si128((__m128i*)(Q + ((size_t)hd * QPK * MR + (16 * g + r) * QPK + j) * D + d), _mm512_cvtepi32_epi8(_mm512_cvtps_epi32(x[d + r]))); } } }
        tm.bar();
        const int hi = slot0 + rows, groups = (rows * QPK + 31) / 32;
        tm.dyn(tid, HKV * groups, [&](int i, int) { const int hd = i / groups, q0 = i % groups * 32, n = std::min(32, rows * QPK - q0); float* out[32];
            for (int j = 0; j < n; j++) { const int r = (q0 + j) / QPK, qh = hd * QPK + (q0 + j) % QPK; out[j] = attA + r * HA + qh * D; }
            attend(kv, hd, Q + ((size_t)hd * QPK * MR + q0) * D, Qs[hd] + q0, n, lo, hi, [&](int j, float* s, int s0, int Lx) { const int r = (q0 + j) / QPK; const uint32_t v = vis(r); const int f = first(r);
                for (int k = s0; k < f; k++) s[k - s0] = -INFINITY;
                for (int k = std::max(slot0, s0); k < s0 + Lx; k++) if (k - slot0 >= 32 || !(v >> (k - slot0) & 1)) s[k - s0] = -INFINITY; }, out); });
        Acc c;
        for (int q = HQ * tid / tm.T; q < HQ * (tid + 1) / tm.T; q++) for (int g = 0; g < G; g++) { __m512 gt = _mm512_set1_ps(1); if (gate) gt = sigmoid512(_mm512_load_ps(y + ((size_t)g * N + (HQ + 2 * HKV) * D + q) * W));
            for (int d = q * D; d < q * D + D; d += 16) { __m512 x[16]; for (int r = 0; r < 16; r++) x[r] = 16 * g + r < rows ? _mm512_loadu_ps(attA + (16 * g + r) * HA + d) : _mm512_setzero_ps();
                tr16(x); for (int j = 0; j < 16; j++) { x[j] = _mm512_mul_ps(x[j], gt); c.big(g, d + j, x[j]); _mm512_store_ps(att + (g * HA + d + j) * W, x[j]); } } }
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
            __m512 Y[3][GM * 32];
            for (int j = 0; j < 3; j++) gemm_panel(m, 3 * i + j, ax, M, Y[j], j < 2 ? m.panel(3 * i + j + 1) : m.panel(3 * nx));
            __m512 mx[GM]; for (auto& x : mx) x = _mm512_setzero_ps();
            for (int n = 0; n < 32; n++) { const int f = i * 32 + n; __m512 t[GM], cg[GM]; t[1] = _mm512_setzero_ps(); const __m512 st = _mm512_load_ps(y.state + f * W);
                for (int g = 0; g < G; g++) { __m512 v[3]; for (int j = 0; j < 3; j++) v[j] = mulf(Y[j][g * 32 + n], m.rs[(3 * i + j) * 32 + n]);
                    t[g] = _mm512_mul_ps(v[0], v[2]); cg[g] = v[1]; _mm512_store_ps(y.gated + (g * H + f) * W, t[g]); }
                for (int g = 0; g < G; g++) { __m512 s = mulf(t[g], y.cw[(KW - 1) * H + f]);
                    for (int j = 0; j < KW - 1; j++) { const Win& w = win[j][g]; s = _mm512_fmadd_ps(_mm512_mask_permutexvar_ps(_mm512_permutex2var_ps(t[0], w.tok, t[1]), w.from_state, w.st, st), _mm512_set1_ps(y.cw[j * H + f]), s); }
                    s = _mm512_mul_ps(s, cg[g]); mx[g] = _mm512_max_ps(mx[g], _mm512_abs_ps(s)); _mm512_store_ps(att + (g * H + f) * W, s); } }
            for (int g = 0; g < G; g++) c.big(g, i * 32, mx[g]);
        });
        return c;
    }
    void fwd(int tid) {  // leaves the normed residual in hA (by token) and in ax (quantized for the head)
        Clock ck; if (!tid) prepare(); tm.bar(); const int G = (M + 15) / 16; __m512 inv[GM];
        embed_rows(tid, tok, M, h); Acc c = add_op(tid, G, h, nullptr, nullptr, L[0].op_norm.data(), nullptr);
        int tp = 0;
        for (int l = 0; l < NL; l++) {
            Layer& y = L[l]; c = reduce(tid, c); quant_h(tid, G, h, c, y.op_norm.data(), inv);
            if (y.conv) c = conv_layer(tid, y);
            else { matmul(tid, y.in, ax, M, qk); tm.bar();
                c = attention(tid, qk, QKVG, M, y.sliding ? rv_swa : rv_full, y.qn, y.kn, y.kv, base, y.sliding ? std::max(0, base - WINDOW + 1) : 0,
                              [&](int r) { return y.sliding ? std::max(0, base + depth[r] - WINDOW + 1) : 0; }, [&](int r) { return anc[r]; }, LFM); }
            constexpr int AW = LFM ? H : HA; Act& aw = LFM ? ax : aat; c = reduce(tid, c, AW); quant(tid, AW, aw, G, c, nullptr, [&](int g, int f) { return _mm512_load_ps(att + (g * AW + f) * W); });
            matmul_rms(tid, y.out, aw, M, o, inv);
            c = reduce(tid, add_op(tid, G, h, y.op_post.data(), inv, y.ffn_norm.data(), nullptr)); quant_h(tid, G, h, c, y.ffn_norm.data(), inv);
            c = reduce(tid, swiglu(tid, y.w13, ax, M, ff), IFF); quant(tid, IFF, aff, G, c, nullptr, [&](int g, int f) { return _mm512_load_ps(ff + ((size_t)g * IFF + f) * W); });
            matmul_rms(tid, y.w2, aff, M, o, inv);
            float* tap = has_draft && tp < NTAP && TAPS[tp] == l ? taps + (size_t)tp++ * GM * H * W : nullptr; const bool last = l + 1 == NL;
            c = add_op(tid, G, h, y.ffn_post.data(), inv, last ? final_norm.data() : L[l + 1].op_norm.data(), tap);
        }
        c = reduce(tid, c); quant_h(tid, G, h, c, final_norm.data(), inv);
        for (int g = 0; g < G; g++) for (int f = H / 16 * tid / tm.T * 16; f < H / 16 * (tid + 1) / tm.T * 16; f += 16) { __m512 x[16];
            for (int j = 0; j < 16; j++) x[j] = _mm512_mul_ps(_mm512_load_ps(h + (g * H + f + j) * W), mulf(inv[g], final_norm[f + j])), _mm512_store_ps(hS + (g * H + f + j) * W, x[j]);
            tr16(x); for (int r = 0; r < std::min(16, M - 16 * g); r++) _mm512_storeu_ps(hA + (16 * g + r) * H + f, x[r]); }
        tm.bar(); if (!tid) tt.t[0] += ck.lap();
    }
    float dot_embed(const float* x, int id) const { const f16* e = embed + (size_t)id * H; __m512 s = _mm512_setzero_ps(), t = s;
        for (int i = 0; i < H; i += 32) { s = _mm512_fmadd_ps(_mm512_loadu_ps(x + i), _mm512_cvtxph_ps(_mm256_loadu_ph(e + i)), s); t = _mm512_fmadd_ps(_mm512_loadu_ps(x + i + 16), _mm512_cvtxph_ps(_mm256_loadu_ph(e + i + 16)), t); } return _mm512_reduce_add_ps(_mm512_add_ps(s, t)); }
    // The k largest outputs over some matrices for every token, in cands[0][token] with vocabulary ids. mass (optional): this thread's sum of exp(y - 32) per token.
    void top_scan(int tid, std::initializer_list<std::pair<const Mat*, const int*>> parts, const Act& a, int rows, int k, __m512* mass, int limit = 1 << 30) {  // limit: outputs of each matrix to look at
        const int G = (rows + 15) / 16; Cand* c = &cands[tid * MR * 32]; for (int r = 0; r < rows; r++) for (int i = 0; i < k; i++) c[r * 32 + i] = {-INFINITY, 0};
        alignas(64) float th[MR]; for (float& x : th) x = INFINITY; for (int r = 0; r < rows; r++) th[r] = -INFINITY;
        for (auto [mp, id] : parts) { const Mat& m = *mp;
            tm.loop(tid, std::min(m.panels(), limit / PN), [&](int p, int nx) { __m512 Y[GM * 32]; gemm_panel(m, p, a, rows, Y, m.panel(nx));
                for (int g = 0; g < G; g++) for (int n = 0; n < 32; n++) { const __m512 y = mulf(Y[g * 32 + n], m.rs[p * 32 + n]);
                    if (mass) mass[g] = _mm512_add_ps(mass[g], exp512(_mm512_sub_ps(y, _mm512_set1_ps(32))));
                    uint32_t q = _mm512_cmp_ps_mask(y, _mm512_load_ps(th + 16 * g), _CMP_GT_OQ); if (!q) continue;
                    alignas(64) float v[16]; _mm512_store_ps(v, y); for (; q; q &= q - 1) { const int j = __builtin_ctz(q), r = 16 * g + j; push_top(c + r * 32, k, v[j], id[p * 32 + n]); th[r] = c[r * 32 + k - 1].v; } } });
            tm.bar(); }
        if (!tid) for (int t = 1; t < tm.T; t++) for (int r = 0; r < rows; r++) for (int i = 0; i < k; i++) { Cand x = cands[t * MR * 32 + r * 32 + i], *cr = &cands[r * 32]; if (x.v > cr[k - 1].v) push_top(cr, k, x.v, x.id); }
        tm.bar();
    }
    // hot tokens, plus the cold ones if asked for
    void scan_vocab(int tid, bool all, const Act& a, int rows, int k, __m512* mass, int limit = 1 << 30) {
        const std::pair<const Mat*, const int*> h{&vocab[0].m, vocab[0].id.data()}, c{&vocab[1].m, vocab[1].id.data()};
        if (all && vocab[1].id.size()) top_scan(tid, {h, c}, a, rows, k, mass); else top_scan(tid, {h}, a, rows, k, mass, limit);
    }
    void shortlist(int tid, int at, int k) { if (!tid) for (int r = 0; r < M; r++) for (int i = 0; i < k; i++) short_[r][at + i] = cands[r * 32 + i].id; tm.bar(); }
    void rescore(int tid, int n) {  // best[r], best_v[r]: exact fp16 scores of the first n shortlisted tokens
        for (int r = tid; r < M; r += tm.T) { Cand b{-INFINITY, 0}; for (int i = 0; i < n; i++) { const int id = short_[r][i]; const float v = score[r][i] = id == ban ? -INFINITY : dot_embed(hA + r * H, id); if (v > b.v) b = {v, id}; } best[r] = b.id; best_v[r] = b.v; }
        tm.bar(); if (!tid) nshort = n; tm.bar();
    }
    // best[r] = argmax over the vocabulary: 4-bit scan (all tokens, or hot tokens plus sketch of the cold ones), then exact rescoring of the top few
    void greedy(int tid) {
        const int G = (M + 15) / 16; const bool full = !SKR || rare(); const int k0 = penalty != 1 ? TOPC_PEN : TOPC; int n = k0; scan_vocab(tid, full, ax, M, k0, nullptr); if (!tid) for (int r = 0; r < M; r++) hot_floor[r] = cands[r * 32 + k0 - 1].v; shortlist(tid, 0, k0);
        if (full) { if (!tid) std::fill(floor_, floor_ + M, -INFINITY); }
        else {
            Acc c; for (int g = 0; g < G; g++) for (int k = SKR / 8 * tid / tm.T * 8; k < SKR / 8 * (tid + 1) / tm.T * 8; k += 8) { __m512 s[8]; for (auto& x : s) x = _mm512_setzero_ps();
                for (int f = 0; f < H; f++) { const __m512 x = _mm512_load_ps(hS + (g * H + f) * W);
#pragma GCC unroll 8
                    for (int j = 0; j < 8; j++) s[j] = _mm512_fmadd_ps(x, _mm512_set1_ps((float)skB[(size_t)(k + j) * H + f]), s[j]); }
                for (int j = 0; j < 8; j++) { _mm512_store_ps(z + (g * SKR + k + j) * W, s[j]); c.big(g, k + j, s[j]); } }
            c = reduce(tid, c, SKR); quant(tid, SKR, az, G, c, nullptr, [&](int g, int f) { return _mm512_load_ps(z + (g * SKR + f) * W); });
            top_scan(tid, {{&cold_head, vocab[1].id.data()}}, az, M, TOPS, nullptr); if (!tid) for (int r = 0; r < M; r++) floor_[r] = cands[r * 32 + TOPS - 1].v;
            shortlist(tid, k0, TOPS); n += TOPS;
        }
        rescore(tid, n);
    }
    // Bounded acceptance: a drafted token is also taken when its target logit is within `slack` of the best one, i.e. when its
    // probability is at least exp(-slack) times that of the target's first choice. 0 = exact greedy decoding.
    float slack = 0;
    int ban = -1;  // a token that is never generated, e.g. the start of a reasoning block when a direct answer is wanted
    struct Walk { int path[MR], out[MR], n, relaxed; bool stop, risky; } wk;  // the accepted nodes, and the token chosen after each
    // with a repetition penalty: the best token after node r, whose `ahead` drafted predecessors are the last ones of wk.path
    float pen_on_path(float v, int t, int ahead) const { for (int i = wk.n - ahead; i < wk.n; i++) if (wk.out[i] == t) return v > 0 ? v / penalty : v * penalty; return penalized(v, t, ahead); }
    void penalize(int r, int ahead) {
        Cand b{-INFINITY, 0}; for (int i = 0; i < nshort; i++) { const float v = pen_on_path(score[r][i], short_[r][i], ahead); if (v > b.v) b = {v, short_[r][i]}; }
        if (b.v < hot_floor[r] + .5f) { unlisted++; for (int t = 0; t < V; t++) if (t != ban) { const float v = pen_on_path(dot_embed(hA + r * H, t), t, ahead); if (v > b.v) b = {v, t}; } }  // a token outside the shortlist could win: score them all
        best[r] = b.id; best_v[r] = b.v;
    }
    int unlisted = 0;
    void walk(int start, int left, int eos) {
        wk.n = wk.relaxed = 0; wk.stop = wk.risky = false;
        for (int r = start, ahead = 0; r >= 0; ahead++) { if (penalty != 1) penalize(r, ahead); int t = best[r], nx = -1; const float bv = best_v[r]; wk.risky |= bv - floor_[r] < GAP; auto child = [&](int t) { for (int c = r + 1; c < M; c++) if (parent[c] == r && tok[c] == t) return c; return -1; };
            nx = child(t);
            if (slack > 0 && nx < 0) { float lim = bv - slack; for (int c = r + 1; c < M; c++) if (parent[c] == r && tok[c] != ban) { const float v = pen_on_path(dot_embed(hA + r * H, tok[c]), tok[c], ahead); if (v >= lim) lim = v, t = tok[c], nx = c; } wk.relaxed += nx >= 0; }
            wk.path[wk.n] = r; wk.out[wk.n++] = t; if (t == eos || wk.n >= left) { wk.stop = true; break; } r = nx; }
    }
    // choose the tokens that follow node `start`: fills wk. Scores the cold tokens in full if the sketch could have missed one on the way.
    void choose(int tid, int start, int left, int eos) {
        Clock ck; greedy(tid); if (!tid) walk(start, left, eos); tm.bar();
        if (wk.risky) { top_scan(tid, {{&vocab[1].m, vocab[1].id.data()}}, ax, M, TOPC, nullptr); const int at = penalty != 1 ? TOPC_PEN : TOPC; if (!tid) for (int r = 0; r < M; r++) hot_floor[r] = std::max(hot_floor[r], cands[r * 32 + TOPC - 1].v); shortlist(tid, at, TOPC); rescore(tid, at + TOPC); if (!tid) std::fill(floor_, floor_ + M, -INFINITY), walk(start, left, eos), rescans++; tm.bar(); }
        if (!tid) tt.t[1] += ck.lap();
    }
    int rescans = 0;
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
        for (int g = 0; g < G; g++) features(tid, NTAP * H, [&](int f) { c.big(g, f, tap(g, f)); });
        c = reduce(tid, c, NTAP * H); quant(tid, NTAP * H, afc, G, c, nullptr, tap);
        matmul_rms(tid, fc, afc, n, xc, inv);
        auto ctx = [&](int g, int f) { return mulf(_mm512_load_ps(xc + (g * H + f) * W), enc_norm[f]); };
        c = Acc(); for (int g = 0; g < G; g++) features(tid, H, [&](int f) { c.big(g, f, ctx(g, f)); });
        c = reduce(tid, c); quant(tid, H, ax, G, c, inv, ctx);
        if (!tid) { int pos[MR]; for (int i = 0; i < n; i++) pos[i] = p0 + i; for (int g = 0; g < G; g++) rope_d.lanes(pos + 16 * g, std::min(16, n - 16 * g), rv_d.c[g], rv_d.s[g]); }
        matmul(tid, ctx_kv, ax, n, cx); tm.bar();
        for (int i = tid; i < DL * HKV; i += tm.T) for (int g = 0; g < G; g++) { const float* y = cx + ((size_t)g * ctx_kv.N + i / HKV * 2 * HKV * D) * W; const int hd = i % HKV;
            put_kv(DLs[i / HKV].kv, hd, p0 + 16 * g, std::min(16, n - 16 * g), y + hd * D * W, y + (HKV + hd) * D * W, DLs[i / HKV].kn.data(), rv_d.c[g], rv_d.s[g]); }
        tm.bar(); if (!tid) tt.t[2] += ck.lap();
    }
    // Block-local dynamic convolution with two taps: y[m] = (b0 + k0) x[m] + (b1 + k1) x[m - 1]; b = [2][H], k = [2][GROUPS][16 tokens]
    static __m512 dconv(__m512 x, const float* b, const float* k, int f) {
        const __m512i back = _mm512_setr_epi32(0, 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14);
        const __m512 a0 = _mm512_add_ps(_mm512_set1_ps(b[f]), _mm512_load_ps(k + f / 16 * W)), a1 = _mm512_add_ps(_mm512_set1_ps(b[H + f]), _mm512_load_ps(k + (GROUPS + f / 16) * W));
        return _mm512_fmadd_ps(a0, x, _mm512_mul_ps(a1, _mm512_maskz_permutexvar_ps(0xFFFE, back, x)));
    }
    void draft_block(int tid, int anchor, int p0) {  // tokens: anchor, then masks, at positions p0 ..; leaves ax for the heads
        Clock ck; constexpr int B = BLOCK; __m512 inv[GM]; int id[B], pos[B]; for (int r = 0; r < B; r++) id[r] = r ? MASK_TOKEN : anchor, pos[r] = p0 + r;
        if (!tid) rope_d.lanes(pos, B, rv_d.c[0], rv_d.s[0]);
        embed_rows(tid, id, B, dh); Acc c = add_op(tid, 1, dh, nullptr, nullptr, DLs[0].in_norm.data(), nullptr);
        // x = norm(dh) -> convolution kernels kc -> xc = conv(x), quantized
        auto conv_in = [&](const Mat& proj, const std::vector<float>& norm, const std::vector<float>& bs) {
            c = reduce(tid, c); quant_h(tid, 1, dh, c, norm.data(), inv); matmul(tid, proj, ax, B, kc); tm.bar();
            c = Acc(); features(tid, H, [&](int f) { const __m512 y = dconv(_mm512_mul_ps(_mm512_load_ps(dh + f * W), mulf(inv[0], norm[f])), &bs[0], kc, f); _mm512_store_ps(xc + f * W, y); c.big(0, f, y); });
            c = reduce(tid, c); quant(tid, H, ax, 1, c, nullptr, [&](int, int f) { return _mm512_load_ps(xc + f * W); }); };
        auto conv_out = [&](const std::vector<float>& bs, const std::vector<float>& norm) {  // dh += conv(o)
            c = Acc(); features(tid, H, [&](int f) { const __m512 x = _mm512_add_ps(_mm512_load_ps(dh + f * W), dconv(_mm512_load_ps(o + f * W), &bs[2 * H], kc + 2 * GROUPS * W, f)); _mm512_store_ps(dh + f * W, x); c.sq(0, f, x); c.big(0, f, mulf(x, norm[f])); }); };
        if constexpr (!LFM) for (int l = 0; l < DL; l++) { DLayer& y = DLs[l]; const bool last = l + 1 == DL;
            c = reduce(tid, c); quant_h(tid, 1, dh, c, y.in_norm.data(), inv); matmul(tid, y.qkv, ax, B, qk); tm.bar();
            c = reduce(tid, attention(tid, qk, y.qkv.N, B, rv_d, y.qn, y.kn, y.kv, p0, 0, [](int) { return 0; }, [](int) { return (1u << B) - 1; }, false), HA);
            quant(tid, HA, aat, 1, c, nullptr, [&](int, int f) { return _mm512_load_ps(att + f * W); }); matmul(tid, y.o, aat, B, o); tm.bar();
            c = reduce(tid, add_op(tid, 1, dh, nullptr, inv, y.ffn_norm.data(), nullptr)); quant_h(tid, 1, dh, c, y.ffn_norm.data(), inv);
            c = reduce(tid, swiglu(tid, y.w13, ax, B, ff), DIFF); quant(tid, DIFF, aff, 1, c, nullptr, [&](int, int f) { return _mm512_load_ps(ff + f * W); });
            matmul(tid, y.w2, aff, B, o); tm.bar(); c = add_op(tid, 1, dh, nullptr, inv, last ? dfinal.data() : DLs[l + 1].in_norm.data(), nullptr); }
        else for (int l = 0; l < DL; l++) { DLayer& y = DLs[l];
            conv_in(y.aconv, y.in_norm, y.abase);
            matmul(tid, y.qkv, ax, B, qk); tm.bar();
            c = reduce(tid, attention(tid, qk, y.qkv.N, B, rv_d, y.qn, y.kn, y.kv, p0, 0, [](int) { return 0; }, [](int) { return 0xFFFFu; }, false));
            quant(tid, H, ax, 1, c, nullptr, [&](int, int f) { return _mm512_load_ps(att + f * W); }); matmul(tid, y.o, ax, B, o); tm.bar();
            conv_out(y.abase, y.ffn_norm);
            conv_in(y.mconv, y.ffn_norm, y.mbase);
            c = reduce(tid, swiglu(tid, y.w13, ax, B, ff), DIFF); quant(tid, DIFF, aff, 1, c, nullptr, [&](int, int f) { return _mm512_load_ps(ff + f * W); });
            matmul(tid, y.w2, aff, B, o); tm.bar(); const bool last = l + 1 == DL; conv_out(y.mbase, last ? dfinal : DLs[l + 1].in_norm); }
        c = reduce(tid, c); quant_h(tid, 1, dh, c, dfinal.data(), inv);
        if (dump && !tid) for (int r = 1; r < B; r += 3) { float x[H]; for (int f = 0; f < H; f++) x[f] = dh[f * W + r] * ((float*)&inv[0])[r] * dfinal[f]; dump_row(1, -1, x); }
        if (!tid) tt.t[3] += ck.lap();
    }
    // Candidates per position, their transition scores, and the N likeliest tree nodes (best first). Fills tok / parent / depth from token 1.
    std::vector<float> lp = std::vector<float>(MR * SK * SK);
    void draft_tree(int tid, int anchor, int N) {
        Clock ck; constexpr int B = BLOCK;
        if constexpr (LFM) { matmul(tid, sel_h, ax, B, hp); tm.bar();
            for (int f = 0; f < SR; f += 16) if (f / 16 % tm.T == tid) { __m512 x[16]; for (int j = 0; j < 16; j++) x[j] = _mm512_load_ps(hp + (f + j) * W); tr16(x); for (int r = 0; r < 16; r++) _mm512_store_ps(hpA + r * SR + f, x[r]); } }
        Acc c; scan_vocab(tid, rare(), ax, B, SK, c.ss, SKR && DRAFT_HOT ? DRAFT_HOT : 1 << 30); c = reduce(tid, c); alignas(64) float mass[16]; _mm512_store_ps(mass, c.ss[0]);
        for (int d = 1 + tid; d <= DEPTHS; d += tm.T) { const int r = d - 1 + SLOT0; Cand* cr = &cands[r * 32]; if (penalty != 1) for (int i = 0; i < SK; i++) cr[i].v = penalized(cr[i].v, cr[i].id, d - 1); double top = 0; for (int i = 0; i < SK; i++) top += exp(cr[i].v - 32.); const float cm = log(top) - log(mass[r]);
            for (int pi = 0; pi < (d == 1 ? 1 : SK); pi++) { const f16* P = selP + (size_t)(d == 1 ? anchor : cands[(r - 1) * 32 + pi].id) * SR; alignas(64) float a[SR]; float s[SK], m = -INFINITY;
                for (int k = 0; k < SR; k += 16) { const __m512 x = _mm512_cvtxph_ps(_mm256_loadu_ph(P + k)); _mm512_store_ps(a + k, LFM ? _mm512_mul_ps(x, _mm512_load_ps(hpA + r * SR + k)) : x); }
                for (int i = 0; i < SK; i++) { const f16* S = selS + (size_t)cr[i].id * SR; __m512 t = _mm512_setzero_ps(); for (int k = 0; k < SR; k += 16) t = _mm512_fmadd_ps(_mm512_load_ps(a + k), _mm512_cvtxph_ps(_mm256_loadu_ph(S + k)), t); s[i] = cr[i].v + _mm512_reduce_add_ps(t); m = std::max(m, s[i]); }
                double z = 0; for (float x : s) z += exp(x - m); for (int i = 0; i < SK; i++) lp[((size_t)(d - 1) * SK + pi) * SK + i] = s[i] - m - log(z) + cm; } }
        tm.bar();
        if (!tid) {
            struct F { float v; int parent, c; }; std::vector<F> f; for (int i = 0; i < SK; i++) f.push_back({lp[i], 0, i}); int pc[MR]; tok[0] = anchor; parent[0] = -1; depth[0] = 0; M = 1;
            while (M <= N) { auto b = std::max_element(f.begin(), f.end(), [](const F& a, const F& b) { return a.v < b.v; }); F x = *b; b->v = -INFINITY; if (!(x.v > -INFINITY)) break;
                const int d = depth[x.parent] + 1; tok[M] = cands[(d - 1 + SLOT0) * 32 + x.c].id; parent[M] = x.parent; depth[M] = d; pc[M] = x.c;
                if (d < DEPTHS) for (int i = 0; i < SK; i++) f.push_back({x.v + lp[((size_t)d * SK + pc[M]) * SK + i], M, i}); M++; }
            tt.t[4] += ck.lap();
        }
        tm.bar();
    }

    // --- generation --------------------------------------------------------------------------------------------------
    struct Result { std::vector<int> out, steps; double prefill_s = 0, decode_s = 0; int passes = 0, relaxed = 0, full_heads = 0, rescans = 0, unlisted = 0; };
    void reset() { base = 0; seen = n_rare = 0; std::fill(rare_at, rare_at + 64, -(long)RARE_WINDOW); rescans = unlisted = 0; std::fill(last_at.begin(), last_at.end(), -(long)PEN_WINDOW); for (auto& y : L) if (y.conv) memset(y.state, 0, H * W * 4); }
    void chain(const int* t, int n) { M = n; for (int i = 0; i < n; i++) tok[i] = t[i], depth[i] = i, parent[i] = i - 1; }
    // nodes = 0: one token per pass. Otherwise a tree of `nodes` drafted tokens per pass.
    Result generate(const std::vector<int>& prompt, int max_new, int nodes, bool stop_eos = true) {
        Result R; reset(); tt = Timers(); bool stop = false; Clock ck; const int eos = stop_eos ? EOS_TOKEN : -1; int id[MR]; for (int i = 0; i < MR; i++) id[i] = i;
        if (prompt.empty()) die("empty prompt"); if ((int)prompt.size() + max_new + MR >= cap) die("context too long (see --ctx)");
        auto take = [&] { for (int i = 0; i < wk.n; i++) { R.out.push_back(wk.out[i]); note(wk.out[i]); } R.relaxed += wk.relaxed; stop = wk.stop; };
        tm.run([&](int tid) {
            for (size_t i = 0; i < prompt.size(); i += MR) { const int n = std::min<size_t>(MR, prompt.size() - i);
                if (!tid) { chain(&prompt[i], n); for (int k = 0; k < n; k++) note(prompt[i + k]); } tm.bar(); fwd(tid); if (i + n == prompt.size()) choose(tid, n - 1, max_new, eos);
                commit(tid, id, n); if (nodes) inject(tid, n, base);
                if (!tid) base += n; tm.bar(); }
            if (!tid) { take(); R.prefill_s = ck.lap(); tt = Timers(); } tm.bar();
            while (!stop) {
                const int anchor = R.out.back();
                if (nodes) { draft_block(tid, anchor, base); draft_tree(tid, anchor, nodes); }
                else { if (!tid) chain(&anchor, 1); tm.bar(); }
                if (!tid) R.full_heads += !SKR || rare();
                fwd(tid); choose(tid, 0, max_new - (int)R.out.size(), eos);
                if (!tid) { R.passes++; R.steps.push_back(wk.n); if (dump) for (int i = 0; i < wk.n; i++) dump_row(0, best[wk.path[i]], hA + wk.path[i] * H); }
                Clock c2; commit(tid, wk.path, wk.n); if (!tid) tt.t[5] += c2.lap(); if (nodes) inject(tid, wk.n, base);
                if (!tid) { base += wk.n; take(); } tm.bar();
            }
        });
        R.rescans = rescans; R.unlisted = unlisted;
        R.decode_s = ck.lap(); return R;
    }
    // Logits under the exact fp16 head for a plain token sequence; row(i, logits) is called by several threads, for different i.
    void logits(const std::vector<int>& t, int skip, const std::function<void(int, const float*)>& row) {
        reset(); int id[MR]; for (int i = 0; i < MR; i++) id[i] = i; const bool hd = has_draft; has_draft = false; std::vector<float> lg((size_t)MR * V);
        tm.run([&](int tid) { for (size_t i = 0; i < t.size(); i += MR) { const int n = std::min<size_t>(MR, t.size() - i); if (!tid) chain(&t[i], n); tm.bar(); fwd(tid);
            if ((int)i + n > skip) { for (int v = (long)V * tid / tm.T; v < (long)V * (tid + 1) / tm.T; v++) for (int r = 0; r < n; r++) lg[(size_t)r * V + v] = dot_embed(hA + r * H, v);
                tm.bar(); for (int r = tid; r < n; r += tm.T) if ((int)i + r >= skip) row(i + r, &lg[(size_t)r * V]); }
            tm.bar(); commit(tid, id, n); if (!tid) base += n; tm.bar(); } });
        has_draft = hd;
    }
};
