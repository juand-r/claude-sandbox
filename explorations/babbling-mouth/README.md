# A mouth that learned to talk by babbling

A simulated throat, tongue, jaw, lips, nose and pair of vocal folds. It moves at random until something it does
sounds like speech to a listener, remembers what it did, practises, and ends up saying sentences it never practised.
All sound is computed from the physics of air and tissue. No recording is played back and no neural network makes sound.

The report is `report/report.pdf`. The log, with everything that failed, is `NOTES.md`. The plan and the exam rules, with the time at which they
were fixed, are in `PLAN.md`.

## What is where

| Folder | Content |
|---|---|
| `engine/` | the physics in C++ (`voice.cpp`), its Python interface, and the build script for native code and WebAssembly |
| `listener/` | three networks that say which speech sound they hear. They judge; they never make sound |
| `learn/` | `babble.py` (random movement), `practice.py` (choosing the best accidents), `talk.py` (practice), `motor.py` (from sounds to movements). `stages/` holds the learned movements after each stage |
| `speak/` | text to sounds, rhythm and pitch, and `say.py` |
| `sing/` | the Bach chorale |
| `evaluate/` | development tests, the final exam, phonetic measurements, and all results |
| `page/` | the interactive page |
| `film/` | the film of the learning, drawn by the code of the page |
| `report/` | the report and its figures |
| `docs/` | `PHYSICS.md`, `LEARNING.md`, `RELATED_WORK.md` |
| `tests/` | checks of the physics and of the page's code |

## Let it speak

Needs Linux on a processor with AVX-512, clang++ and Python 3.11 or later.

```
python3 -m venv venv && . venv/bin/activate && pip install -r requirements.txt
engine/build.sh
python tests/test_engine.py
python speak/say.py learn/plans.json hello.wav "Hello. I taught myself to speak."
```

## Repeat the learning

All programs look for data and models in `/home/user/work` (`WORK` below). Put a link there or replace the path.
They need LibriSpeech train-clean-100 and dev-clean (as parquet files) with forced alignments, LJ Speech, and the CMU dictionary.
Times are those on four processor cores without a graphics card.

```
cd explorations/babbling-mouth; export OMP_NUM_THREADS=1; A=$WORK/models/listener_a.pt; B=$WORK/models/big.pt; B2=$WORK/models/big2.pt

# the listeners
for i in 0 1 2 3; do python listener/prep.py $WORK/data $WORK/feat train-clean-100 $i 4 & done; wait; python listener/prep.py $WORK/data $WORK/feat dev-clean 0 1
OMP_NUM_THREADS=3 python listener/train.py $WORK/feat $A 75 320 0
python listener/big.py train $B 42 1 wav2vec2
python listener/big.py train $B2 25 1 data2vec

# words, letters, practice material, development sentences
python speak/lexicon.py; python speak/letters.py speak/letters.json 12; python learn/contexts.py; python evaluate/devset.py

cd learn
# seven minutes of babbling by four babblers, then the best accidents
for i in 1 2 3 4; do python babble.py $A $WORK/babble/main_$i.npz 7 $((100+i)) & done; wait; python babble.py merge $WORK/babble/main.npz $WORK/babble/main_[1-4].npz
python practice.py $A,$B $WORK/babble/main.npz $WORK/p_main 0 10 4 simple
# syllables, then sentences with the durations of human readers
python talk.py $A,$B $WORK/p_main/plans_01.json $WORK/p_talk 14 4 syllables sigma=0.15,0.07 save=5
python talk.py $A,$B,reader $WORK/p_talk/plans_04.json $WORK/p_sent 45 3 sentences turns=1 sigma=0.12,0.08 bend=16,0.01 state=$WORK/p_talk/state.npz save=9      # stopped after 37 minutes, to repair the reading score (NOTES.md)
python talk.py $A,$B,$B2 $WORK/p_sent/plans_08.json $WORK/p_sent2 60 3 sentences turns=1 sigma=0.09,0.07 bend=16,0.01 state=$WORK/p_sent/state.npz

# rhythm and melody, from one human reader
cd ..; python speak/align.py $A $WORK/align/lj_0.json 0 2; python speak/prosody.py train "$WORK/align/lj_*.json" speak/rhythm.json 18; cd learn
# sentences in its own rhythm
python talk.py $A,$B,$B2 $WORK/p_sent2/plans_14.json $WORK/p_long 240 4 sentences timing=own turns=1 sigma=0.07,0.035 step=0.4 average=0.97 bend=16,0.01 state=$WORK/p_sent2/state.npz save=15
```

Practice is shared among processes that finish in varying order, so a repetition gives similar movements and not identical ones.
