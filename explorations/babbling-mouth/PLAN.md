# Plan: a simulated mouth that learns to talk by babbling

Started 2026-12-22 19:30 (US Central). Deadline: 2026-12-23 19:30.

## Goal
One system that goes from raw physics to sentences it never practised, and then to song:
lungs, vibrating vocal folds and a moving throat, tongue, jaw, lips and nose. All sound is
computed from the physics. No recorded audio in any output. No neural speech generator:
networks may listen, and may decide rhythm and pitch, but they never produce sound.

## Deliverables
- [ ] Recordings of the learning, from first noises to sentences
- [ ] Interactive page: moving cross-section, type a sentence, drag the tongue
- [ ] Altered anatomy: child, giant, and a macaque if usable measurements exist
- [ ] Four-part choir singing Bach, each singer with a different throat
- [ ] PDF report and reproducible code

## Steps
1. [ ] Physics engine (C++): tube acoustics, vocal folds, noise, nose, lips. Tests against
       known answers (tube resonances) and measured data.
2. [ ] Mouth geometry: articulator positions -> cross-section along the tract.
3. [ ] Listener: a phone recogniser trained on human speech. It plays the caregiver.
4. [ ] Babble at random; find accidental successes; practise syllables, words, sentences.
5. [ ] Rhythm and pitch of sentences, learned from human recordings.
6. [ ] Evaluation (rules fixed below, before any result is seen).
7. [ ] Anatomies, choir, page, report.

## Evaluation rules, fixed in advance
- Judge: OpenAI Whisper. It is never used for training, tuning or model selection.
- Test material: Harvard sentences (IEEE 1969). They are never practised, and never used to
  choose anything. Development uses other sentences and other recognisers.
- Report word error rate with baselines (human recordings, eSpeak formant synthesis) and
  list failures.

## Rules for myself
- State what was learned and what was set by hand.
- I cannot hear. Say so wherever a judgement of sound quality would need ears.
