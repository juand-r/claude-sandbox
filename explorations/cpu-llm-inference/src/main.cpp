// ember: command line for the engine. Reads token ids on stdin, one request per line; writes one JSON line per request.
//   ember [options] gen           line: "max_new id id id ..."   -> {"out": [...], timings}
//   ember [options] nll           line: "skip id id id ..."      -> {"nll": sum, "n": tokens}
//   ember [options] calibrate F   lines as for gen; measures activation ranges and writes them to F
#include <array>
#include <iostream>
#include <sstream>
#include "engine.h"
int PREFETCH = 4352, PREFETCH2 = 17408;
int main(int argc, char** argv) {
    std::string m, d, cal, freq, mode, out; int T = 4, nodes = 15, hot = 48000, cap = 8192; bool eos = true;
    for (int i = 1; i < argc; i++) { std::string a = argv[i]; auto v = [&] { if (i + 1 >= argc) die(a + " needs a value"); return std::string(argv[++i]); };
        if (a == "-m") m = v(); else if (a == "-d") d = v(); else if (a == "--calib") cal = v(); else if (a == "--freq") freq = v(); else if (a == "-t") T = stoi(v());
        else if (a == "--nodes") nodes = stoi(v()); else if (a == "--hot") hot = stoi(v()); else if (a == "--ctx") cap = stoi(v()); else if (a == "--ignore-eos") eos = false;
        else if (a == "--prefetch") PREFETCH = stoi(v()); else if (a == "--prefetch2") PREFETCH2 = stoi(v()); else if (a == "--balance") Engine::BALANCE = stof(v());
        else if (a == "gen" || a == "nll" || a == "bench") mode = a; else if (a == "calibrate") mode = a, out = v(); else die("unknown option " + a); }
    if (m.empty() || mode.empty()) die("usage: ember -m target.gguf [-d drafter.gguf --freq counts.npy] [--calib F] gen|nll|calibrate F");
    if (nodes > MR - 1) die("at most 31 nodes"); if (d.empty()) nodes = 0;
    Team tm(T); Clock ck; Engine e(tm, m, d, cal, freq, hot, cap); fprintf(stderr, "loaded in %.1f s\n", ck.lap());
    e.recording = mode == "calibrate";
    if (mode == "bench") {  // median time of a target pass; stdin lines: "rows prefetch prefetch2"; settings are interleaved
        std::vector<std::array<int, 3>> cf; for (int a, b, c; std::cin >> a >> b >> c;) cf.push_back({a, b, c}); std::vector<std::vector<double>> ms(cf.size());
        std::vector<int> t(256, 1000); e.generate(t, 1, 0, false);
        for (int rep = 0; rep < 25; rep++) for (size_t i = 0; i < cf.size(); i++) { PREFETCH = cf[i][1]; PREFETCH2 = cf[i][2]; e.tt = Timers(); tm.run([&](int tid) { if (!tid) e.chain(t.data(), cf[i][0]); tm.bar(); e.fwd(tid); }); ms[i].push_back(e.tt.t[0] * 1e3); }
#ifdef PROFILE
        for (auto& c : cf) { PREFETCH = c[1]; PREFETCH2 = c[2]; memset(PROF, 0, sizeof PROF); const uint64_t a = __rdtsc(); Clock w; const int R = 20;
            for (int r = 0; r < R; r++) tm.run([&](int tid) { if (!tid) e.chain(t.data(), c[0]); tm.bar(); e.fwd(tid); });
            const double ms_ = w.lap() * 1e3 / R, f = ms_ / ((__rdtsc() - a) / (double)R) / R; printf("rows %2d: pass %.2f ms; per thread (multiply waiting attention other):", c[0], ms_);
            for (int i = 0; i < T; i++) { double x[3]; for (int k = 0; k < 3; k++) x[k] = PROF[i].t[k] * f; printf("  [%.1f %.1f %.1f %.1f]", x[0], x[1], x[2], ms_ - x[0] - x[1] - x[2]); } puts(""); }
#endif
        for (size_t i = 0; i < cf.size(); i++) { auto& v = ms[i]; std::sort(v.begin(), v.end()); printf("rows %2d prefetch %5d + %6d: median %.2f ms, best quarter %.2f\n", cf[i][0], cf[i][1], cf[i][2], v[v.size() / 2], v[v.size() / 4]); }
        return 0;
    }
    for (std::string line; std::getline(std::cin, line);) { std::istringstream s(line); int first; if (!(s >> first)) continue; std::vector<int> t; for (int x; s >> x;) t.push_back(x);
        for (int x : t) if (x < 0 || x >= V) die("token id out of range");
        if (mode == "nll") { int n; std::vector<int> am; double x = e.nll(t, first, n, &am); printf("{\"nll\": %.6f, \"n\": %d, \"argmax\": [", x, n); for (size_t i = 0; i < am.size(); i++) printf("%s%d", i ? ", " : "", am[i]); puts("]}"); }
        else { auto r = e.generate(t, first, nodes, eos); printf("{\"n\": %zu, \"passes\": %d, \"prefill_s\": %.4f, \"decode_s\": %.4f, \"phases_ms_per_pass\": {", r.out.size(), r.passes, r.prefill_s, r.decode_s);
            const char* nm[] = {"target", "head", "inject", "draft_block", "draft_tree", "commit"}; for (int i = 0; i < 6; i++) printf("%s\"%s\": %.3f", i ? ", " : "", nm[i], e.tt.t[i] / std::max(1, r.passes) * 1e3);
            printf("}, \"out\": ["); for (size_t i = 0; i < r.out.size(); i++) printf("%s%d", i ? ", " : "", r.out[i]); puts("]}"); }
        fflush(stdout); }
    if (mode == "calibrate") { FILE* f = fopen(out.c_str(), "wb"); if (!f) die("cannot write " + out); for (auto& [k, v] : e.seen) { char nm[32] = {}; strncpy(nm, k.c_str(), 31); int n = v.size(); fwrite(nm, 1, 32, f); fwrite(&n, 4, 1, f); fwrite(v.data(), 4, n, f); } fclose(f); fprintf(stderr, "%zu sites written\n", e.seen.size()); }
}
