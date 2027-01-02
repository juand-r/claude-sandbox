# How the mouth learns

This describes what is stored, how it becomes movement, and how it is found. The programs are in `learn/`.

## What is stored: one motor plan per sound

English is written with 40 speech sounds (`listener/ears.py`: 16 vowels, 24 consonants, plus silence). Each sound has a plan with three parts.

| Part | Content | Size |
|---|---|---|
| T | Where each of the 11 articulators and the vocal folds should be. Sounds that glide ("eye", "ch") have a second position for their end. | 12 or 24 numbers |
| W | How strongly the sound insists on each of them (stored as a logarithm). | 12 numbers |
| D | Shifts in time: start and end of the mouth gesture, start and end of the fold gesture, each at most 60 ms. | 4 numbers |

A consonant has two plans. One is used before a vowel ("tea"), the other everywhere else ("eat").

Two things are shared by all sounds:

- F, the reach: how quickly the pull of a sound fades outside its own time, one number per articulator.
- C, the bending table (used only late in practice): how each plan shifts with the sound before it, the sound after it and
  the time available. Each sound has 16 numbers as "previous neighbour" and 16 as "next neighbour". Their sum, passed through a
  tanh, is multiplied by a table that belongs to the plan being bent.

## From plans to movement

The position of an articulator at time t is a weighted average over the sounds of the utterance:

    position(t) = sum_s  exp(W_s) * closeness_s(t) * target_s(t)  /  sum_s exp(W_s) * closeness_s(t)

`closeness` is 1 while the sound lasts and falls off outside it at the rate F. A final smoothing of about 8 ms stands for inertia.
Overlap between neighbouring sounds is a consequence of this formula. If a sound insists on nothing but the lips, its neighbours
decide what the tongue does.

Lung pressure follows a fixed rule: it rises when an utterance starts and falls when it ends.

## Finding the plans

1. **Babble** (`babble.py`). Strings of eight random plans are spoken. The small listener says, for each piece of the noise, how much it
   resembles each of the 40 sounds. For every sound the 40 best accidents are kept.
2. **Second look** (`practice.py` with 0 rounds, then `relook.py`). An accident may depend on its surroundings. The 32 best accidents of each sound are tried again in
   simple syllables beside other sounds, and the most dependable one becomes the first plan of that sound. `relook.py` repeats this later, inside words, for sounds that are stuck.
3. **Practice** (`talk.py`). A whole utterance is spoken 16 times. Once it is spoken with the plans as they are. In the other 15, every sound
   gets its own small random variation. The variations come in opposite pairs. The listeners give a verdict on every sound, and on every word if the utterance
   has words. Each variation is therefore judged by what happened at its own place in the utterance. After 16 utterances the verdicts on each plan
   are pooled, and the plan moves toward the variations that did best. The shape of the variations adapts as well (the rank-mu
   covariance update of CMA-ES, Hansen).
   The bending table is trained by gradient ascent (Adam) on the same directions.
   What is saved is a running average of the plans over the last few minutes, because single updates are noisy.
   `practice.py` contains an older way: one sound at a time in short contexts, with a complete CMA-ES. It was too slow (`NOTES.md`).
   `toy.py` is a made-up problem on which the settings were chosen.

4. **An inner model, and practice in the imagination** (`inner.py`, `imagine.py`, `rounds.sh`). Practice aloud only says which of 16 tries was better. It does not say in which direction to
   move. The idea of Jordan and Rumelhart (1992) solves this: first learn a model of your own body. One round goes as follows.
   - Speak for some minutes with small and large variations of the present plans. Keep the movements, the sound spectra, and what a large listener heard (one of the two, drawn for every utterance).
   - Train a network (the inner model, 5.4 million weights) to predict the spectrum from the movements.
   - Train a copy of the small listener to give the answers of the large ones when it hears this voice (the stand-in). It works on spectra, and the large ones need real sound.
   - Imagine thousands of sentences: plans, movements, expected spectrum, expected verdict. Every step is a formula that can be differentiated, so one can compute how each number of each plan
     should change. The goal is the mean log probability of the intended sounds. Neighbours and the readability of words, which count in practice aloud (below), play no part. A weak pull keeps the plans near
     the old ones (`pull=`; it does not act on the reach of the articulators or on the influence of neighbours), extreme postures cost a little, and so does an open soft palate (`PALATE`, set by hand, the same for all sounds).
     In the imagination every plan is also missed a little, by chance, so that plans are preferred which still work when they are not hit exactly.
   - Speak with the new plans, with the real physics, and compare (`evaluate/compare.py`).

   No sound that anybody hears comes from the inner model. `inner.py check` measures how well it knows which of two variations will be understood better.

The stages of the final system, in order: five-syllable nonsense (`talk.py ... syllables`), sentences with the durations of the human reader
(`timing=human`), sentences with the rhythm of the learned model (`timing=own`), which is how it speaks in the end, and rounds of imagination, also in its own rhythm.
The plans after each stage are kept in `learn/stages/`.

The verdict on a sound is the logarithm of the probability that the listeners give to the intended sound in the middle of its
time span, plus 0.35 times the same quantity for its neighbours, plus 0.7 times the readability of its word, minus a small cost
for extreme postures. The readability of a word is the log likelihood per letter under the listener's own written output, computed in
the time window of the word only; letters of neighbouring words that fall into the window cost nothing. The listeners hear the voice through random background noise, 12 to 30 dB below it.

## The listeners

| Name | What it is | Trained on | Role |
|---|---|---|---|
| small | convolutional network, 3.4 million weights, trained here | LibriSpeech train-clean-100, 100 hours | babbling and practice |
| big | wav2vec 2.0 base (published by Facebook AI) with a new output layer for sounds, trained here | the same; the published part had 960 hours | practice, sounds and words |
| third | data2vec-audio base (published by Facebook AI) with a new output layer for sounds, trained here | the same; the published part had 960 hours | practice on sentences, sounds and words |

On held-out human speech they name the right sound in 75%, 83% and 78% of the 10 ms steps. The small one judges every utterance, the other two take turns.
`fast.py` computes the first layers of the two big ones faster, with the same result.

Never used in practice: Moonshine (development scores), Whisper (the final exam only).

## Another throat

`body=child`, `giant` or `macaque` lets `babble.py`, `practice.py`, `talk.py` and `relook.py` learn in a throat of other proportions (`page/settings.json`).
