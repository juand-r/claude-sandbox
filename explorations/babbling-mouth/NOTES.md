# Work log

Times are UTC. Work started 2026-12-23 01:46.

## Decisions
- One-dimensional acoustic tube solved step by step in time, not a frequency-domain vocoder: voicing, noise and bursts then come out of one simulation instead of separate recipes.
- The learner never sees a recording of the sound it should copy. Its only feedback is a listener: a network trained on human speech that says which phoneme it heard and when.
- One movement plan per phoneme, used in every context. Overlap between neighbours comes from the plan itself (how strongly the phoneme insists on each articulator).
- Whisper is reserved for the final test. Nothing is tuned on it. Development uses wav2vec2 and Moonshine and other sentences.
- LibriSpeech gives practice material (phoneme strings with human timing). LJ Speech gives rhythm and pitch. Neither gives sound to the output.

## Checks of the engine (tests/test_engine.py)
| Check | Result |
|---|---|
| Hard uniform tube, 17.5 cm | 476, 1434, 2398, 3367 Hz; theory 480, 1440, 2401, 3361 |
| Two joined tubes | 713, 1156, 2593, 3096 Hz; theory 718, 1164, 2548, 3100 |
| Pitch asked for, 80 to 350 Hz | within 0.6% |
| Wild random movement, 96 voices | no blow-up |
| Browser build against native build | same samples |

## Problems met and how they were solved
- Blow-ups when tongue and soft palate moved together. The inertance of the opening to the nose lacked half of the throat cell. Added.
- Blow-ups at the teeth: the noise source fed on its own flow. The noise is now driven by smoothed flow and its pressure is capped.
- Tongue groove for "s" and "l" was sealed by the blade behind the tip. The groove now extends along the blade.
- Lip noise ("f") was 10 dB too weak against human averages. The noise share at the lips is 1.9 times that inside the mouth.

## Listener
Convolutional network, 3.4 million weights, sees 0.13 s to each side. Trained on 100 hours of LibriSpeech with published forced alignments.
Accuracy per 10 ms frame on held-out speakers: 0.51 after 14 h heard, 0.59 after 27 h, 0.62 after 41 h, 0.64 after 55 h.
