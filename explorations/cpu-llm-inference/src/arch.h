// Shapes of the models. One source, one binary per model: `ember` (LFM3-1.7B, DFlash2 drafter) and, with -DQWEN3, `ember-qwen3`
// (Qwen3-0.6B, DSpark drafter). Differences in structure are selected with `if constexpr (LFM)`.
//   LFM3:  layers are attention (gated, some with a 256-token window) or gated convolutions over 7 tokens; norms before and after each block.
//   Qwen3: every layer is attention + SwiGLU; norms only before each block.
//   DFlash2: the drafter's slot 0 holds the last token, slots 1 .. 15 predict the next 15; a "selector" scores pairs of neighbouring tokens.
//   DSpark:  slot 0 predicts too, so 7 slots predict 7 tokens; a "Markov" table scores pairs of neighbouring tokens. Same formula without a
//            contribution of the hidden state.
#pragma once
#ifdef QWEN3
constexpr bool LFM = false;
constexpr int H = 1024, HQ = 16, HKV = 8, D = 128, V = 151936;   // shared by target and drafter
constexpr int NL = 28, IFF = 3072, KW = 7, WINDOW = 0;           // target
constexpr int DL = 5, DIFF = 3072, BLOCK = 7, NTAP = 5, SR = 128; // drafter
constexpr int TAPS[NTAP] = {1, 7, 13, 19, 25};                   // the drafter reads the residual after these target layers
constexpr int MASK_TOKEN = 151669, EOS_TOKEN = 151645, SPECIAL0 = 151643, SPECIAL1 = 151669;  // special tokens always get an exact score
constexpr float EPS = 1e-6f;
constexpr int RARE_MIN = 4;                                      // this many rare tokens among the last 64 switch the output layer to the full vocabulary
constexpr float GAP = 6;                                         // it is also scored in full when the best sketched token that was dropped comes this close to the winner
constexpr int DRAFT_HOT = 16384;                                 // the drafter scores this many of the most frequent tokens (0: all frequent ones)
#else
constexpr bool LFM = true;
constexpr int H = 2048, HQ = 16, HKV = 4, D = 128, V = 128000;
constexpr int NL = 24, IFF = 7680, KW = 7, WINDOW = 256;
constexpr int DL = 5, DIFF = 6144, BLOCK = 16, NTAP = 5, SR = 256;
constexpr int TAPS[NTAP] = {2, 6, 10, 18, 22};
constexpr int MASK_TOKEN = 124893, EOS_TOKEN = 124900, SPECIAL0 = 124893, SPECIAL1 = 124910;
constexpr float EPS = 1e-5f;
constexpr int RARE_MIN = 1;
constexpr float GAP = 12;
constexpr int DRAFT_HOT = 0;
#endif
constexpr int QPK = HQ / HKV, HA = HQ * D;                       // queries per key / value head; width of all query heads together
constexpr int DEPTHS = LFM ? BLOCK - 1 : BLOCK;                  // tokens the drafter predicts; the token at depth d comes from slot d - 1 + SLOT0
constexpr int SLOT0 = LFM ? 1 : 0;
constexpr int SK = 16;                                           // candidates per drafted position
