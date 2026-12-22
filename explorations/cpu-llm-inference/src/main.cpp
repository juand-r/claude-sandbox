// ember: command line for the engine. Reads token ids on stdin, one request per line; writes one JSON line per request.
//   ember [options] gen           line: "max_new id id id ..."   -> {"out": [...], timings}
//   ember [options] pick          line: "k c1 .. ck id id id ..." -> which of the k candidate tokens is likeliest next
//   ember [options] kl F          F: log-probabilities saved by llama-perplexity --save-all-logits. Compares ours at the same positions
//                                 (--bos when llama.cpp replaced each chunk's first token by the start token; this GGUF turns that off by default)
#include <array>
#include <iostream>
#include <sstream>
#include "engine.h"
int PREFETCH = 4352, PREFETCH2 = 17408;
int main(int argc, char** argv) {
    std::string m, d, freq, sketch, dump, mode, out; int T = 4, nodes = 15, hot = 48000, cap = 8192, ban = -1; bool eos = true, bos = false; float slack = 0, pen = 1;
    for (int i = 1; i < argc; i++) { std::string a = argv[i]; auto v = [&] { if (i + 1 >= argc) die(a + " needs a value"); return std::string(argv[++i]); };
        if (a == "-m") m = v(); else if (a == "-d") d = v(); else if (a == "--freq") freq = v(); else if (a == "--sketch") sketch = v(); else if (a == "--slack") slack = stof(v()); else if (a == "--repeat-penalty") pen = stof(v()); else if (a == "--ban") ban = stoi(v()); else if (a == "-t") T = stoi(v());
        else if (a == "--nodes") nodes = stoi(v()); else if (a == "--hot") hot = stoi(v()); else if (a == "--ctx") cap = stoi(v()); else if (a == "--ignore-eos") eos = false; else if (a == "--dump-hidden") dump = v(); else if (a == "--bos") bos = true;
        else if (a == "--prefetch") PREFETCH = stoi(v()); else if (a == "--prefetch2") PREFETCH2 = stoi(v());
        else if (a == "gen" || a == "bench" || a == "pick") mode = a; else if (a == "kl") mode = a, out = v(); else die("unknown option " + a); }
    if (m.empty() || mode.empty()) die("usage: ember -m target.gguf [-d drafter.gguf] [--sketch FILE | --freq counts.npy] gen|kl F|bench");
    if (nodes > MR - 1) die("at most 31 nodes"); if (d.empty()) nodes = 0;
    Team tm(T); tm.run([](int) { _mm_setcsr(_mm_getcsr() | 0x8040); });  // flush denormals: unused token lanes are full of them
    Clock ck; Engine e(tm, m, d, freq, hot, sketch, cap); fprintf(stderr, "loaded in %.1f s\n", ck.lap());
    e.slack = slack; e.penalty = pen; e.ban = ban;
    if (!dump.empty() && !(e.dump = fopen(dump.c_str(), "wb"))) die("cannot write " + dump);
    if (mode == "kl") {
        FILE* f = fopen(out.c_str(), "rb"); if (!f) die("cannot open " + out); auto rd = [&](void* p, size_t n) { if (fread(p, 1, n, f) != n) die("truncated " + out); };
        char mg[8]; int nc, nv, nch; rd(mg, 8); rd(&nc, 4); rd(&nv, 4); rd(&nch, 4); if (memcmp(mg, "_logits_", 8) || nv != V) die("not a matching log-probability file"); std::vector<int> t((size_t)nc * nch); rd(t.data(), t.size() * 4);
        const int first = nc / 2, rows = nc - 1 - first; const size_t w = 2 * ((V + 1) / 2) + 4; std::vector<uint16_t> lp(w * rows); std::vector<double> nll, nll0, kl, same;
        for (int c = 0; c < nch; c++) {
            rd(lp.data(), lp.size() * 2); std::vector<int> x(t.begin() + (size_t)c * nc, t.begin() + (size_t)(c + 1) * nc); if (bos) x[0] = 124894; std::vector<std::array<double, 4>> q(rows);
            e.logits(x, first, [&](int i, const float* l) { if (i >= nc - 1) return; const uint16_t* r = &lp[(i - first) * w]; float sc, mn; memcpy(&sc, r, 4); memcpy(&mn, r + 2, 4); r += 4;
                float mx = *std::max_element(l, l + V); double z = 0; for (int v = 0; v < V; v++) z += expf(l[v] - mx); const double lz = log(z) + mx; double k = 0; int a = 0, b = 0;
                for (int v = 0; v < V; v++) { const float p = sc * r[v] + mn; if (r[v]) k += exp((double)p) * (p - (l[v] - lz)); if (r[v] > r[a]) a = v; if (l[v] > l[b]) b = v; }
                q[i - first] = {lz - l[x[i + 1]], -(double)(sc * r[x[i + 1]] + mn), k, a == b ? 1. : 0.}; });
            for (auto& y : q) nll.push_back(y[0]), nll0.push_back(y[1]), kl.push_back(y[2]), same.push_back(y[3]);
        }
        auto ms = [](const std::vector<double>& v) { double m = 0, s = 0; for (double x : v) m += x; m /= v.size(); for (double x : v) s += (x - m) * (x - m); return std::pair(m, sqrt(s / v.size() / (v.size() - 1))); };
        std::vector<double> d(nll); for (size_t i = 0; i < d.size(); i++) d[i] -= nll0[i];
        printf("%zu positions: ppl %.3f, reference %.3f; nll difference %+.4f +- %.4f; KL(reference || ours) %.4f +- %.4f; same top token %.2f%%\n", nll.size(), exp(ms(nll).first), exp(ms(nll0).first), ms(d).first, ms(d).second, ms(kl).first, ms(kl).second, 100 * ms(same).first);
        return 0;
    }
    if (mode == "bench") {  // time of a target pass; stdin lines: "tokens prefetch prefetch2"; settings are interleaved
        std::vector<std::array<int, 3>> cf; for (std::array<int, 3> x; std::cin >> x[0] >> x[1] >> x[2];) cf.push_back(x); std::vector<std::vector<double>> ms(cf.size());
        std::vector<int> t(256, 1000); e.generate(t, 1, 0, false);
        for (int rep = 0; rep < 25; rep++) for (size_t i = 0; i < cf.size(); i++) { auto& c = cf[i]; PREFETCH = c[1]; PREFETCH2 = c[2];
            for (int warm = 0; warm < 2; warm++) { e.tt = Timers(); tm.run([&](int tid) { if (!tid) e.chain(t.data(), c[0]); tm.bar(); e.fwd(tid); }); } ms[i].push_back(e.tt.t[0] * 1e3); }
#ifdef PROFILE
        for (auto& c : cf) { PREFETCH = c[1]; PREFETCH2 = c[2]; memset(PROF, 0, sizeof PROF); const uint64_t a = __rdtsc(); Clock w; const int R = 20;
            for (int r = 0; r < R; r++) tm.run([&](int tid) { if (!tid) e.chain(t.data(), c[0]); tm.bar(); e.fwd(tid); });
            const double ms_ = w.lap() * 1e3 / R, f = ms_ / ((__rdtsc() - a) / (double)R) / R; printf("%2d tokens, prefetch2 %d: pass %.2f ms; per thread (multiply waiting attention other):", c[0], c[2], ms_);
            for (int i = 0; i < T; i++) { double x[3]; for (int k = 0; k < 3; k++) x[k] = PROF[i].t[k] * f; printf("  [%.1f %.1f %.1f %.1f]", x[0], x[1], x[2], ms_ - x[0] - x[1] - x[2]); } puts(""); }
#endif
        for (size_t i = 0; i < cf.size(); i++) { auto& v = ms[i]; auto& c = cf[i]; std::sort(v.begin(), v.end()); printf("%2d tokens, prefetch %5d, then %6d: median %.2f ms, best quarter %.2f\n", c[0], c[1], c[2], v[v.size() / 2], v[v.size() / 4]); }
        return 0;
    }
    for (std::string line; std::getline(std::cin, line);) { std::istringstream s(line); int first; if (!(s >> first)) continue; std::vector<int> t; for (int x; s >> x;) t.push_back(x);
        for (int x : t) if (x < 0 || x >= V) die("token id out of range");
        if (mode == "pick") { std::vector<int> x(t.begin() + first, t.end()); int b = 0; e.logits(x, x.size() - 1, [&](int i, const float* l) { if (i + 1 == (int)x.size()) for (int k = 1; k < first; k++) if (l[t[k]] > l[t[b]]) b = k; }); printf("{\"pick\": %d}\n", b); }
        else { auto r = e.generate(t, first, nodes, eos); printf("{\"n\": %zu, \"passes\": %d, \"relaxed\": %d, \"full_heads\": %d, \"rescans\": %d, \"unlisted\": %d, \"prefill_s\": %.4f, \"decode_s\": %.4f, \"phases_ms_per_pass\": {", r.out.size(), r.passes, r.relaxed, r.full_heads, r.rescans, r.unlisted, r.prefill_s, r.decode_s);
            const char* nm[] = {"target", "head", "inject", "draft_block", "draft_tree", "commit"}; for (int i = 0; i < 6; i++) printf("%s\"%s\": %.3f", i ? ", " : "", nm[i], e.tt.t[i] / std::max(1, r.passes) * 1e3);
            printf("}, \"steps\": ["); for (size_t i = 0; i < r.steps.size(); i++) printf("%s%d", i ? ", " : "", r.steps[i]);  // tokens gained per pass
            printf("], \"out\": ["); for (size_t i = 0; i < r.out.size(); i++) printf("%s%d", i ? ", " : "", r.out[i]); puts("]}"); }
        fflush(stdout); }
    if (e.dump) fclose(e.dump);
}
