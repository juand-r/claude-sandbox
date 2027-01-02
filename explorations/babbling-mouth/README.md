# A mouth that learned to talk by babbling

A simulated throat, tongue, jaw, lips, nose and pair of vocal folds. It moves at random until something it does
sounds like speech to a listener, remembers what it did, practises, and ends up saying sentences it never practised.
All sound is computed from a physical simulation of the air and the vocal folds. No recording is played back and no neural network makes sound.

The report is `report/report.pdf`. The log, with everything that failed, is `NOTES.md`. The plan and the exam rules, with the time at which they
were fixed, are in `PLAN.md`.

## What is where

| Folder | Content |
|---|---|
| `engine/` | the physics in C++ (`voice.cpp`), its Python interface, and the build script for native code and WebAssembly |
| `listener/` | three networks that say which speech sound they hear. They judge; they never make sound |
| `learn/` | `babble.py` (random movement), `practice.py` (choosing the best accidents), `talk.py` (practice aloud), `inner.py` and `imagine.py` (the inner model and practice in the imagination), `motor.py` (from sounds to movements). `stages/` holds the learned movements after each stage |
| `speak/` | text to sounds, rhythm and pitch, and `say.py` |
| `sing/` | the Bach chorale |
| `evaluate/` | development tests, the final exam, phonetic measurements, and all results |
| `page/` | the interactive page |
| `film/` | the film of the learning, drawn by the code of the page |
| `report/` | the report and its figures |
| `docs/` | `PHYSICS.md`, `LEARNING.md`, `RELATED_WORK.md` |
| `tests/` | checks of the physics and of the page's code |

## Let it speak

Needs Linux on a processor with AVX-512, clang++, and Python 3.12 or later (3.13 was used here). The test of the browser build also needs Node.js.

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
cd explorations/babbling-mouth; export OMP_NUM_THREADS=1; WORK=/home/user/work; A=$WORK/models/listener_a.pt; B=$WORK/models/big.pt; B2=$WORK/models/big2.pt
mkdir -p $WORK/feat $WORK/models $WORK/babble $WORK/align $WORK/logs

# the listeners. report/collect.py reads their accuracies from the three logs
for i in 0 1 2 3; do python listener/prep.py $WORK/data $WORK/feat train-clean-100 $i 4 & done; wait; python listener/prep.py $WORK/data $WORK/feat dev-clean 0 1
OMP_NUM_THREADS=3 python listener/train.py $WORK/feat $A 75 320 0 | tee $WORK/logs/listener_a.log
python listener/big.py train $B 42 1 wav2vec2 | tee $WORK/logs/big.log
python listener/big.py train $B2 25 1 data2vec | tee $WORK/logs/big2.log

# words, letters, practice material, development sentences
(cd speak; python lexicon.py); python speak/letters.py speak/letters.json 12; python learn/contexts.py; python evaluate/devset.py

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
# sentences in its own rhythm; stopped after 34 minutes, to make room for the next idea (the inner model)
python talk.py $A,$B,$B2 $WORK/p_sent2/plans_14.json $WORK/p_long 240 4 sentences timing=own turns=1 sigma=0.07,0.035 step=0.4 average=0.97 bend=16,0.01 state=$WORK/p_sent2/state.npz save=15

# an inner model of its own mouth, and practice in the imagination. T: the large listeners judge the recordings as well
I=$WORK/inner; L=$WORK/p_long; T=teachers=$B,$B2
for i in 1 2 3 4; do python inner.py listen $L/plans_15.json $I/d1 5 $i & done; wait
python inner.py listen $L/plans_15.json $I/d2 14 11 & python inner.py listen $L/plans_16.json $I/t1 9 21 $T & OMP_NUM_THREADS=3 python inner.py learn $I/d1 $I/net1.pt 18 3; wait
OMP_NUM_THREADS=3 python inner.py imagine $I/net1.pt $A $L/plans_16.json $I/im1.json 4 3
for i in 31 32 33 34; do python inner.py listen $I/im1.json $I/t2 12 $i $T & done; wait
OMP_NUM_THREADS=4 python inner.py standin $I/t2,$I/t1 $A $I/ear2.pt 9 4
OMP_NUM_THREADS=4 python inner.py learn $I/t2,$I/t1,$I/d1,$I/d2 $I/net2.pt 14 4 from=$I/net1.pt
OMP_NUM_THREADS=4 python inner.py imagine $I/net2.pt $I/ear2.pt $I/im1.json $I/im2.json 9 4
OMP_NUM_THREADS=2 python inner.py imagine $I/net2.pt $I/ear2.pt $I/im2.json $I/im2a.json 9 2 pull=0.003
# one more round for the adult: eight minutes of recordings, then inner model, stand-in, imagination
NET=$I/net2.pt EAR=$I/ear2.pt DATA=$I/t2,$I/t1 ./rounds.sh adult $I/im2a.json $WORK/r_adult 3 3 "8 10 7 8" pull=0.005
# (the machine stopped here for ten days; the eight minutes of recordings were complete, the rest of this round ran again with 8, 7 and 8 minutes)
cp $WORK/r_adult/plans_3.json plans.json
```

## Repeat the measurements, the page, the film and the report

These commands need more data in `$WORK/data`: the Harvard sentences (`harvard/harvard.html`), the recordings of the Open Speech Repository (`osr/*.wav`) and the vowel measurements of Peterson and Barney
(`pb52/orig/PetersonBarney/verified_pb.data`). They also need eSpeak NG, LaTeX, and Node.js with Playwright. The path of Playwright is written in `film/film.mjs`; `report/shoot.mjs` finds it through `NODE_PATH`.
The dictionary of the page, `page/data/words.txt`, is not in git; `page/data.py` makes it.

```
cd explorations/babbling-mouth
python evaluate/osr_lists.py lists; python evaluate/osr_lists.py cuts                    # which human recording belongs to which sentence
python evaluate/final.py say learn/plans.json $WORK/exam                                  # the exam; the judge needs about half an hour
for m in medium.en small.en; do for s in mouth human_8k espeak mouth_8k espeak_8k; do python evaluate/final.py judge $WORK/exam $s $m 4; done; done
python evaluate/final.py report $WORK/exam
python evaluate/failures.py                                                               # which words went wrong, and which sounds they share
python evaluate/curve.py 100 $WORK/p_long/plans_16.json=aloud $WORK/r_adult/plans_3.json=final   # the learning curve (any list of plans). Plans that are already in evaluate/results/curve.jsonl are skipped: to measure them again, delete their lines there first. curve.py 100 human for the recordings of people
python evaluate/bodies.py words 100 child=learn/plans.json giant=learn/plans.json macaque=learn/plans.json small=learn/plans.json
python report/reach.py; for x in place vot vowels; do python report/postures.py $x learn/plans.json; done; python evaluate/onset.py human "$WORK/align/lj_*.json" 400
python sing/choir.py learn/plans.json $WORK/choir; python evaluate/hymn.py $WORK/choir; cp $WORK/choir/choir* page/data/
python page/data.py page/settings.json                                                    # then serve the folder page/
python film/script.py film/film.json; node film/film.mjs film/film.json film/film.mp4 $(python -c "import imageio_ffmpeg as f; print(f.get_ffmpeg_exe())")
python report/postures.py vowels $WORK/p_main/plans_00.json vowels_first; python report/figures.py discovery $WORK/babble/main_[1-4].npz
python report/figures.py learning; python report/figures.py vowels; python report/figures.py exam; python report/plate.py learn/plans.json report/fig/plate.png; python report/collect.py
cd report; pdflatex report.tex; pdflatex report.tex
```

## Ready but not run

- Practice in the other throats: `learn/rounds.sh macaque "$PWD/learn/plans.json" $WORK/r_macaque 1 1 "6 9 6 7" pull=0.005` with `NET=$WORK/r_adult/net_3.pt EAR=$WORK/r_adult/ear_3.pt`; the same for child, giant and small. About half an hour each. Give full paths, because the script changes into `learn/`.
- Practice in singing, for each part of the choir: the same with `song=Bass` in place of `macaque`. `sing/choir.py Soprano=A.json,Alto=B.json,Tenor=C.json,Bass=D.json OUT` then sings with them.

The babbling, the training of the three listeners and the training of the two small networks for rhythm and for unknown words use fixed random seeds. Practice, the training of the inner model and imagination take theirs from the clock, so a repetition gives similar movements and not identical ones.
