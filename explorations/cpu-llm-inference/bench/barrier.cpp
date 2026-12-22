// Cost of one barrier of the engine's thread team when no thread is late. A target pass of ember-qwen3 has about 364 of them.
// build: g++ -std=c++20 -O3 -march=sapphirerapids -Isrc -o build/barrier bench/barrier.cpp -lpthread      usage: barrier 2 4 8 16
#include "kern.h"
int PREFETCH = 4352, PREFETCH2 = 17408;
int main(int argc, char** argv) {
    constexpr int N = 100000, ROUNDS = 9;
    for (int i = 1; i < argc; i++) {
        Team tm(atoi(argv[i])); std::vector<double> us;
        for (int r = 0; r < ROUNDS; r++) {
            const auto t0 = std::chrono::steady_clock::now(); tm.run([&](int) { for (int k = 0; k < N; k++) tm.bar(); });
            us.push_back(std::chrono::duration<double>(std::chrono::steady_clock::now() - t0).count() / N * 1e6);
        }
        std::sort(us.begin(), us.end()); printf("%2d threads: %.2f us per barrier (median; %.2f to %.2f)\n", tm.T, us[ROUNDS / 2], us[0], us[ROUNDS - 1]);
    }
}
