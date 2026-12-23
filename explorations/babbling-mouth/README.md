# A mouth that learned to talk by babbling

A simulated throat, tongue, jaw, lips, nose and pair of vocal folds. It moves at random until something it does
sounds like speech to a listener, remembers what it did, practises, and ends up saying sentences it never practised.
All sound is computed from the physics of air and tissue. No recording is played back and no neural network makes sound.

Work log: `NOTES.md`. Plan and exam rules: `PLAN.md`. The physics: `docs/PHYSICS.md`.

## What is where
| Folder | Content |
|---|---|
| `engine/` | the physics in C++ (`voice.cpp`), its Python interface, and the build script for native code and WebAssembly |
| `listener/` | two networks trained on human speech that say which phoneme they hear; they judge, they never make sound |
| `learn/` | `babble.py` (random movement), `practice.py` (trial and error), `motor.py` (from phonemes to movements) |
| `speak/` | text to phonemes, rhythm and pitch, and `say.py` |
| `sing/` | the Bach chorale |
| `evaluate/` | development tests and the final exam |
| `page/` | the interactive page |
| `tests/` | checks of the physics and of the page's code |

## Run it
```
python3 -m venv venv && . venv/bin/activate && pip install -r requirements.txt
engine/build.sh wasm                       # needs clang++
python tests/test_engine.py
python speak/say.py learn/plans.json hello.wav "Hello. I taught myself to speak."
```

## Repeat the learning
Data: LibriSpeech train-clean-100 with forced alignments (listeners, practice material) and LJ Speech (rhythm and pitch).
```
python listener/prep.py ... && python listener/train.py FEATURES listener.pt 75
python listener/big.py train big.pt 42
python learn/contexts.py
python learn/babble.py listener.pt babble.npz 8 1
python learn/practice.py listener.pt,big.pt babble.npz OUT 3 60 4 simple
python learn/practice.py listener.pt,big.pt OUT/plans_04.json OUT 6 60 4 real
```
