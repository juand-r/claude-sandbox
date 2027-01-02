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

## Trial run of the learning (02:18 to 02:33), with an unfinished listener
Purpose: find out whether the idea works before the listener is ready. One core.
- Babbling: 3.8 hours of simulated noise in 4 minutes. Every phoneme except "zh" (0.24) and "oo" as in "book" (0.41) was hit at least once with confidence above 0.5.
- Sentences made only from the best accidents: word error rate 1.00, letter error rate 0.70 (wav2vec2, 16 development sentences).
- Accidents that also worked in fresh contexts: 0.94 and 0.65.
- After one round of practice (12 generations per phoneme): 0.87 and 0.60. "in this position she remained until a gentle hand was laid upon her shoulder" was transcribed as "sin less posicions heri min since en intle hind is lad upon her shender".
- Conclusion: the pipeline works end to end. Continue with the finished listener.
- Lesson: never run more threads than cores. Training slowed threefold when five threads shared four cores.

## Changes before the main run (02:40 to 03:20)
- Wall constants were my guess (1.6 g, 1100, 60,000 per square centimetre). Replaced by measured values for a relaxed cheek
  (2.1 g, 800, 84,500; Birkholz 2005, table 3.1). My guess had pushed the first resonance of "ee" and "oo" up to 325 and 334 Hz;
  it is now 305 and 315 Hz. A search over postures reaches the average male vowels of Peterson and Barney (1952) within 2%
  for the "oo", "er", "aw" and "a" (as in "bat") tested; for "ee" the first two resonances are within 5% and the third is 15% too high.
- Each consonant now has two plans: one before a vowel ("tea"), one elsewhere ("eat"). They start equal.
- Second listener: wav2vec 2.0 (published, frozen) with a phoneme head trained here. Because it now judges practice, wav2vec2 can no
  longer serve as an independent development test. Development uses Moonshine from here on. Whisper stays untouched.
- New way to practise, learn/talk.py: every sound of a sentence is varied at once and each variation gets its own local verdict.
  One sentence of 30 sounds teaches something about 30 plans instead of one.
- Exam material: 19 lists of the Open Speech Repository have a usable human recording (one file is damaged on the server, five lists
  are recorded twice). The recordings were matched to their lists and cut into sentences with wav2vec2, not with the judge.
- Macaque: three size factors and one posture were fitted to the only published area function (Fitch and others 2016, fig. 1C, digitised
  by script). Pharynx 0.27, mouth 0.92, cross dimensions 0.88 of an adult man. Mean error of the areas 16%. The length at rest is 10.9 cm;
  the paper gives 11.4 cm as the mean of 99 shapes. The paper has no data on the vocal folds, so the voice of the macaque is my choice.

## The engine against measured vowel shapes (03:20)
`tests/test_story.py` compares the engine with a separate calculation (chain of matrices in the frequency domain) on the area
functions of eleven vowel shapes: ten measured by Story and others (1996), and a modified "oo" that comes with LeTalker. The first comparison differed by up to 5.4%, in the first
resonance of "ee". The matrices had no friction and heat loss while the engine has both. With the textbook laws for both added to the
matrices, the first three resonances agree to 0.1% (median over vowels) and 0.9% (worst case).

## Average spectrum of the voice (03:11)
`evaluate/spectrum.py`: the trial voice against 16 low-voiced readers of LibriSpeech dev-clean, third-octave bands from 100 Hz to 6.3 kHz. All
bands lie within 5 dB of the readers' mean, except the band at 178 Hz (-11 dB), which falls between the first two harmonics of the
fixed pitch used in that trial. So I add no tone correction to the output.

## Listeners (03:19)
Small listener: 74.6% of 10 ms frames right on unheard speakers after 75 minutes of training (246 h of speech presented, 100 h distinct).
Big listener: 83.1% of 20 ms frames right after 42 minutes (6.2 h of speech presented to its new output layer).

## Main babbling (03:19 to 03:30)
Four babblers, 27 hours of noise in 7 minutes. All 40 sounds were heard; for the sound in "vision" one babbler of four did not find it
(`report/fig/discovery.pdf`). Picking the accidents that work again in fresh syllables took 4 minutes.

## Practising one sound at a time is too slow (03:30 to 03:45)
I gave the older way of practising (`practice.py`, 22 generations for each of the 40 sounds, 6 contexts each) 15 minutes. It did not finish one round, and the
program saves only after a full round, so there is no result to compare. I should have tested the time it needs before the run.
From here on only `talk.py` is used.

## Settings chosen on a made-up problem (03:40 to 03:45)
`learn/toy.py` replaces the throat and the listeners by a rule with a known answer: every plan has a best posture that shifts with its neighbours, and
verdicts are noisy. 3000 utterances take 15 seconds. Verdicts after practice (0 is perfect; before practice -11.3; the best possible without bending -5.3), noise 1.5:

| variation | table | pairs | verdict |
|---|---|---|---|
| 0.10 | 8 numbers, rate 0.0005 (my first guess) | no | -5.4 |
| 0.10 | 16, rate 0.01 | no | -3.1 |
| 0.10 | 16, rate 0.01 | yes | -2.4 |
| 0.15 | 16, rate 0.01 | yes | -1.9 |

With my first guess the plans would not have learned to bend at all. "Pairs" means that the variations come as opposites (z and -z), paired anew for each sound;
this costs nothing and is now part of `talk.py`. A second idea, a network that learns to predict the verdicts and is then used to improve the plans, was slower
on the same problem and was dropped.

## The listeners were the slow part (03:48 to 03:55)
One practice utterance (16 versions of 1.9 s) cost 2.7 s of processor time: physics 0.24 s, small listener 0.10 s, big listener 2.34 s. Two thirds of the big
listener went into its first seven layers, plain convolutions over the waveform, for which the library does not use the processor's matrix unit well.
`listener/fast.py` computes the same layers as matrix products. The big listener now takes 0.93 s instead of 2.1 s, the third listener (data2vec) 0.89 s
instead of 3.3 s. Checked on 16 pieces of human speech: the filters' output differs from the exact 32-bit result by 0.95% (the library's own 16-bit version:
2.3%), and verdicts on the simulated voice correlate at 0.9999 (sounds) and 0.998 (words) with the ones before. From the sentence stage on the third listener takes part.

## Syllables, all sounds at once (03:45 to 03:59)
14 minutes on four cores, 960 utterances of five random syllables, 16 versions each, 8.3 hours of sound. "Sounds understood" (geometric mean of the
probability that the listeners give to the intended sound) rose from 0.115 to 0.222.
Development score with Moonshine, 30 sentences, durations of the human reader: word error rate 1.02 before, 0.79 after (95% interval 0.68 to 0.90).
It had practised no sentence. One of the four printed answers was fully right: "their fingers sear me like fire".

## The choir was short of breath (04:08 to 04:14)
With the first settings (10 cm of water for all) only 45% of the soprano's and 46% of the alto's long notes were within half a semitone. Held vowels were in tune,
so the pitch control was fine. In the song the voice stopped altogether after some consonants, for whole notes: the folds, stretched for a high note, stayed
shut and the pressure below them could not open them again. More pressure and a slightly wider opening cure it. Notes in tune for the soprano: 47% at 10 cm of
water, 87% at 14, 95% at 18. New settings: soprano 18, alto 16, tenor 14, bass 12. All sixteen singers now have 93 to 100% of their long notes in tune.
In speech the same thing hardly happens: vowels are silent for 0.4% of their time.

## It talks (04:00 to 04:32)
Practice on sentences (three to nine words of LibriSpeech text, durations of the human reader), three cores. Development sentences were never practised.
Moonshine, 60 sentences, durations of the human reader: word error rate 0.40 (0.34 to 0.47) after 27 minutes of sentences. Before sentences it was 0.79, before syllables 1.02.
Examples (said / heard):
"i dare say it's quite true that there's never been any one else" / "but they're saying it's quite true that there's never been anyone else";
"alexander slipped his arm about her" / "alexander sipped his arm about her";
"his vision of truth had grown so intense that the sound of a strange voice failed to rout it this time" / "visiting a true head brown so intense that the sound of a trainer was ..."

`evaluate/heard.py` compares intended and heard sounds. Mean probability that the two training listeners give to the intended sound: 0.63 for the human recordings,
0.30 for the mouth after 9 minutes of sentences, 0.38 after 18. Weakest: final "g", "v", "th", "j", "k" at the end of words.

## A bug in the reading score, found at 04:30
The practice also rewards words that can be read letter by letter by the two published recognisers. That score did not improve while everything else did.
Test on human speech: perfectly read words got terrible scores too (-9.6 per letter for "in"). Cause: the score looks at the time of the word plus 60 ms on both sides, and
when a letter of the neighbouring word falls into this window, the alignment has to pay for it. So for 30 minutes this part of the reward was mostly noise.
Now a joker at both ends of the window absorbs foreign letters. Human words score about 0, the mouth's about -1.

## Tried and dropped: air pushed by moving walls (04:20 to 04:28)
When the tongue or the larynx moves, the volume of the cavity changes, and that pushes air. The engine leaves this out. Speakers use it to keep the voice alive while the mouth is closed (b, d, g).
I added the term in a copy of the engine. A thorough search for a good final "g" did not succeed with it either (0.02), and the piecewise straight movements (one step every 5 ms)
turned it into audible clicks. The published engine stays without it. In this mouth the voice goes on for 30 to 110 ms after the lips close, and for 0 to 60 ms behind a closed "g".

## More accidents do not help a stuck sound
`learn/relook.py` tries all remembered accidents of a sound again, in real words, against its practised movement. For the final "g" none of 222 candidates was better.

## Rhythm and melody (04:33 to 04:52)
6,550 clips of the LJ Speech reader were aligned to their phonemes with the big listener. A small convolutional network then learned, from the text alone, the duration of
each sound and three numbers that describe the pitch. Error of the durations on held-out clips: 0.23 in natural-log units, correlation 0.78. Pitch correlation 0.5 to 0.55.
From here on the mouth needs nothing but text.

## Reading aloud with its own rhythm (04:52)
Moonshine, 60 development sentences, plans after 68 minutes of practice in total (14 syllables, 54 sentences):

| rhythm | word error rate |
|---|---|
| durations of the human reader | 0.277 (0.220 to 0.336) |
| learned rhythm | 0.198 (0.147 to 0.256) |
| learned rhythm, 0.85 of the speed | 0.189 (0.137 to 0.248) |
| the same with a flatter melody (0.7) | 0.206 (0.160 to 0.260) |

The human readers of LibriSpeech speak faster and swallow more, which probably explains why the learned rhythm is easier to understand.

## How good is it by the training listeners' own measure? (05:26)
Geometric mean of the probability that the three listeners give to the intended sound, 1501 sounds of 40 development sentences, human durations:

| speaker | probability |
|---|---|
| mouth, 04:22 | 0.469 |
| 04:32 | 0.499 |
| 04:46 | 0.548 |
| 04:56 | 0.575 |
| 05:06 | 0.590 |
| 05:16 | 0.611 |
| the human readers themselves | 0.678 |

Most vowels, "m", "n", "b", "dh", "t" are now recognised as well as in the human recordings or better. What remains are the closing sounds that need voice behind a shut mouth
("d", "g", "b" after a vowel: 0.28, 0.12, 0.27 against 0.70, 0.73, 0.66), "v" and "z", "th", and "ch" and "j".

## Where does the noise in the verdicts come from? (05:05 to 05:15)
For one sound in one sentence, the spread (variance) of its verdict over the 15 variations:

| what varies | variance |
|---|---|
| only the turbulence | 0.21 |
| only this sound | 1.82 |
| only the other sounds | 2.30 |
| everything (as in practice) | 3.07 |

So chance hardly matters, and larger variations would not make the lessons clearer. A sound's best variation in one sentence is often not the best one in another (correlations -0.29 to 0.73
for four sounds), which is why many different sentences are needed. On the made-up problem, taking only 0.4 of the recommended step gave better plans in the long run
(verdict -0.96 instead of -1.12 after 24,000 utterances); 0.2 and 0.1 were equal to 0.4. The long run uses 0.4.

## Voice settings (05:30 to 05:45)
UTMOS22 is a network trained to predict what people would answer when asked how natural a voice sounds (1 to 5). I use it only to choose settings. Human recordings get 4.2, eSpeak 1.9.
The mouth, 16 development sentences: 3.43 at 118 Hz and 8 cm of water. Lower pitch and more breath help: 3.64 at 104 Hz and 10 cm. Speed and liveliness of the melody make no difference.
Twenty changes of the folds, the walls, the noise and the larynx tube change it by at most 0.02 upward, so they stay as they were.
Moonshine understands both settings equally well (0.142 and 0.139 on 100 sentences). From now on practice covers 88 to 132 Hz and 7.5 to 11 cm.

## Where it stands after two hours of practice (05:55)
Moonshine, 100 development sentences, learned rhythm. Human recordings of the same sentences: 4.8% of the words wrong, 73% of the sentences fully right. The mouth: 13.9% and 47%.
Part of the human errors are spellings ("mister" / "mr", "honor" / "her"). `evaluate/results/curve.jsonl` has every stage: 97% wrong with the best accidents, 66% after 14 minutes of
syllables, 25% after 27 minutes of sentences, 14% after 97 minutes.

## The long run, first look (05:37 to 06:12)
Counted by the momentary plans in the log, the long run did not seem to improve. The saved averages did: `evaluate/compare.py` compares plans sound by sound on the same sentences, which is far more
precise than counting words. 15 minutes of practice in the learned rhythm gave +0.025 +- 0.006 log units per sound (probability 0.748 to 0.767). Averages over several saved plans are not better.
The momentary plans are worse than their average (about 0.57 against 0.77 in another measure of the same thing), because every update carries chance with it.

## An inner model (started 06:04)
Practice aloud is slow because a verdict only says "better" or "worse", and because a sound's best movement differs from sentence to sentence. Jordan and Rumelhart (1992) proposed a way around this for exactly
this problem: learn a model of one's own body first, and use it to compute in which direction to move. `learn/inner.py` records the mouth's own varied speech, trains a network that predicts the
spectrum from the movements, and `learn/imagine.py` then improves the plans on imagined sentences by gradient descent through this network and the small listener.
The network never makes a sound that anybody hears. Every result is tested aloud with the real physics. The long run was stopped after 34 minutes to make room for this.

## Second round of imagination (06:35 to 07:31)
| plans | wrong words, Moonshine, 100 development sentences | predicted naturalness (UTMOS22, 24 sentences) |
|---|---|---|
| after practice aloud (p_long, 30 minutes) | 11.5% (8.6 to 14.7) | 3.67 |
| after 4 minutes of imagination with the small listener | 9.3% (6.7 to 12.2) | 3.77 |
| after 9 more minutes, with the stand-in for the large listeners | 6.3% (4.4 to 8.4) | 3.90 |
| human recordings of the same sentences | 4.8% (3.2 to 6.6) | 4.2 |

The imagination never tried to improve the predicted naturalness. The two large listeners took no part in the first round and still liked its result better (0.794 to 0.848 and 0.789 to 0.831).
How well the imagination knows which of 16 variations will be understood better: correlation 0.77 with the small listener, 0.68 with the large ones judging real sound.
The inner model predicts the spectrum of new sentences to within 2.0 dB on average (94% of the variance), with everything more than 36 dB below the voice
counted as silence (2.5 dB in the audible part alone).
Two further trials from there, a weaker pull toward the old plans and a bending table of 48 instead of 16, gained 0.006 and 0.004 log units: the adult has nearly converged by this measure.

## Interruption
The machine stopped at 07:44 UTC on 23 December, about six hours after the start, in the middle of the last round for the adult. I do not know why. It came back on 2 January 2027 at 03:12 UTC.
Nothing on the disk was lost. So this was not a 24-hour run: six hours of work, a gap of ten days, and then the rest.

## Independent review before the exam (2 January 2027, 03:14 to 03:45)
Four reviewing agents read the exam program, the learning code, the physics claims and the report. What they found and what changed:
- Exam: one human recording contained a false start and two more sentences, which would have charged the human voice with 14 extra errors. Fixed before the exam; PLAN.md has the list.
- The fall from 13.9% to 9.3% had been credited to four minutes of imagination. Thirty minutes of practice aloud lay between the two numbers. The right "before" value is 11.5%.
- The hours of practice were overwritten in every round instead of added up. Fixed; the counts in the saved networks were repaired.
- The held-out sentences of the inner model changed whenever a folder was added. They are now chosen by name.
- The vowel measurement took resonances of the nose for resonances of the mouth. It now shuts the nose for the measurement and reports its opening separately. This showed something real: several vowels are spoken
  with an open nose ("father" most of all). The listeners hardly punish it, because no two English words differ by it. From the last adult round on, the imagination charges a small cost for an open soft palate, the same for all sounds.
- I had written that the throat cannot reach the third resonance of "see". A better search (`report/reach.py`) reaches all ten average vowels of American men within 2%.
- The report did not mention the pitch reflex, the air that a moving tongue pushes, the bias of the babbling, or earlier work that plans speech through a learned model (PAULE, Howard and Huckvale 2005, Bailly 1996).
- The caption of the macaque claimed more than one digitised shape supports.

## The final movements (2 January 2027, 03:45)
One more round for the adult (`r_adult/plans_3.json`). The three listeners find it as good as the plans before it (+0.002 +- 0.002 log units per sound on 40 sentences). Moonshine: 6.7% of the words wrong
(4.7 to 8.9) against 6.3% for `inner/im2.json`, which is the same within the uncertainty. I take the new plans because the soft palate now stays shut where it should: the nose is open 0.30 instead of 0.81 cm2 in "father",
0.03 instead of 0.25 in "cat". They are frozen as `learn/plans.json` before the exam.
The user asked for a good stopping point within an hour. Separate practice for the other throats and for the four parts of the choir (eight runs of half an hour, scripts ready) is left out.

## The exam (2 January 2027, 03:46 to 04:24 UTC)
Held once, 190 Harvard sentences, 1503 words, movements frozen before. Percent of words wrong, 95% interval in brackets.

| Voice | Whisper medium (main judge) | Whisper small |
|---|---|---|
| This mouth | 4.5 (3.4 to 5.7) | 5.6 (4.3 to 7.1) |
| This mouth, telephone quality | 5.0 (3.8 to 6.3) | 6.3 (4.8 to 8.0) |
| eSpeak NG | 5.0 (3.7 to 6.4) | 10.0 (7.8 to 12.3) |
| eSpeak NG, telephone quality | 19.0 (16.1 to 22.0) | 27.0 (23.7 to 30.3) |
| People, telephone quality | 2.9 (2.0 to 3.9) | 3.3 (2.2 to 4.5) |

- In telephone quality the mouth is worse than people by 2.1 words in 100 (0.6 to 3.7). At full quality the main judge cannot tell it from eSpeak (difference -0.5, -2.1 to 1.1); the second judge finds the mouth better (-4.4, -6.9 to -1.9).
- Words with the sound "k" go wrong in 10% of cases, against 3.6% for all words (`evaluate/failures.py`). This is not special to the mouth: for the recordings of people it is 7.8% against 2.5%.
  A "k" at the end of a sentence is special to it: in 7 of 15 such sentences Whisper heard an extra syllable, such as "hookah" for "hook". For people and for eSpeak this never happened. Not investigated.
- In 16 of the 18 sentences that begin with "A" it wrote "The", and in ten sentences it put "Just", "Let's" or "It" in front. For people it wrote "The" once, for eSpeak never. Something happens when this voice starts. Not investigated.

## Other throats and the choir, with the adult's movements
- Moonshine, 100 development sentences, words wrong: child 11.1%, giant 27.7%, macaque proportions 23.5%, human throat shrunk to the macaque's length 9.8%. The adult has 6.7%.
- Choir: 93 to 100% of each singer's long notes (longer than half a second, 180 of 320) are within half a semitone; the largest median error is 8 hundredths of a semitone. The shorter notes were not measured. Words wrong line by line: soprano 100%, alto 88%, tenor 70%, bass 60%, whole choir with echo 70%.
- Consonants: place as in the textbook for 14 of 23, nose for 22, voice for 20. Vowels: 7 of 10 within the range of 33 men (3 before practice).
- Voice onset measured from the sound alone misses the weak bursts of this mouth, so its values are read from the simulation (`report/postures.py vot`).
- The babble on the page and in the film is random movement, but I picked its seed from a handful of tries (`film/babble_scene.py`).

## Check of the finished texts (2 January 2027, 04:19 to 04:30)
Four agents compared report, page, README and log with the raw results, and four others tried to refute what they found. The recomputed error rates agree with `exam.json`.
Corrected: I had called "k" the one weak sound of the mouth, which people share; the page now says who the teachers were, that the practice times are computing times, and that the other throats did not practise.
