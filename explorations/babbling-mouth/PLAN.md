# Plan: a simulated mouth that learns to talk by babbling

Started 2026-12-22 19:46 (US Central). Deadline: 2026-12-23 19:30.

The deadline was not kept. The machine stopped on 23 December at 07:44 UTC, six hours after the start, and came back on 2 January 2027 at 03:12 UTC. The rest was done then.

## Goal
One system that goes from raw physics to sentences it never practised, and then to song:
lungs, vibrating vocal folds and a moving throat, tongue, jaw, lips and nose. All sound is
computed from the physics. No recorded audio in any output. No neural speech generator:
networks may listen, and may decide rhythm and pitch, but they never produce sound.

## Deliverables
- [x] Recordings of the learning, from first noises to sentences
- [x] Interactive page: moving cross-section, type a sentence, drag the tongue
- [x] Altered anatomy: child, giant, and a macaque if usable measurements exist (with the adult's movements; practice in each throat was prepared and not run)
- [x] Four-part choir singing Bach, each singer with a different throat (in tune; the words are hard to understand; practice in singing was prepared and not run)
- [x] PDF report and reproducible code

## Steps
1. [x] Physics engine (C++): tube acoustics, vocal folds, noise, nose, lips. Tests against
       known answers (tube resonances) and measured data.
2. [x] Mouth geometry: articulator positions -> cross-section along the tract.
3. [x] Listener: a phone recogniser trained on human speech. It plays the caregiver.
4. [x] Babble at random; find accidental successes; practise syllables, words, sentences.
5. [x] Rhythm and pitch of sentences, learned from human recordings.
6. [x] Evaluation (rules fixed below, before any result is seen).
   Not in the first plan: an inner model of its own mouth, and practice in the imagination (docs/LEARNING.md, section 4).
7. [x] Anatomies, choir, page, report.

## Evaluation rules, fixed in advance
- Judge: OpenAI Whisper. It is never used for training, tuning or model selection.
- Test material: Harvard sentences (IEEE 1969). They are never practised, and never used to
  choose anything. Development uses other sentences and other recognisers.
- Report word error rate with baselines (human recordings, eSpeak formant synthesis) and
  list failures.

Details, written down on 2026-12-23 at 02:43 UTC, before the judge has heard anything:
- Sentences: the Harvard sentences for which the Open Speech Repository has a human recording. All systems
  say the same ones. (Corrected at 02:48 UTC, still before any test: I had assumed 25 files with 25 different
  lists, 250 sentences. One file is damaged on the server and five lists were recorded twice, which leaves
  19 lists, 190 sentences. Where a list was recorded twice, the first file is used.)
- Judge: `openai/whisper-medium.en`, greedy decoding, each sentence on its own, no prompt. The smaller
  `whisper-small.en` is reported beside it. Text is lower-cased, punctuation removed, numbers spelled out.
- Main number: word error rate over all 190 sentences, with a 95% interval from resampling sentences.
- The test is run once on the final system. If it has to be run again, both runs are reported and the
  reason is given.
- Human recordings are telephone quality (8 kHz sampling). The simulated voice and eSpeak are therefore
  judged twice: at full quality, and reduced to the same telephone band.

Corrections of 2 January 2027, 03:33 UTC, after an independent review of the exam program and still before the judge has heard anything:
- One human recording (list 23, sentence 9) begins with a false start and then contains three utterances. Only the complete reading is used (38.6 to 42.6 s of that file).
- Five spellings count as equal: junk yard / junkyard, drug store / drugstore, mouldy / moldy, grey / gray, ax / axe. They were collected from the sentences alone.
- The human recordings of lists 1 to 5 contain much more background noise than the others. Their error rate is also reported separately.
- The differences between voices are computed on the same sentences, with their own 95% intervals.
- Every run records which plans were examined and when, and refuses to overwrite an earlier run.

## Rules for myself
- State what was learned and what was set by hand.
- I cannot hear. Say so wherever a judgement of sound quality would need ears.
