# Plan: what the names remember

Started 2026-12-22 23:40 UTC. Check-in due 2026-12-23, 5:30 (local time of the user).

## Question

About 2,600 townlands in the Republic of Ireland have names that begin with an
Irish word for a ringfort or fort (lios, rath, cathair, caiseal, dun). In
roughly 750 of them the state's monument register shows no ringfort or
enclosure. Is the name evidence that a fort was once there, and can we still
find it in open airborne laser scans?

## Stages

- [ ] 0. Data, licences, versions, common grid. True valid scan area.
- [ ] 1. Names against the register
  - [ ] learn from monument positions alone which name parts go with which monument
  - [ ] effect of fort names against neighbouring townlands (same soil, same surveyors)
  - [ ] retrospective test: where the old maps showed no fort, did the name predict later finds?
  - [ ] estimate of how many fort townlands the register misses, with its assumptions
- [ ] 2. Ring detector trained on recorded forts, spatial cross-validation, scan of all valid LiDAR
- [ ] 3. Blind test (design fixed in PREREGISTRATION.md before looking)
- [ ] 4. Vetting of candidates by independent raters with hidden known forts and hidden background
- [ ] 5. Report (PDF), private site list for the user, interactive atlas
- [ ] 6. Adversarial review of numbers, claims and prose

## Rules for this project

- The repository is public. Coordinates or townland names of unrecorded sites
  never go into git. They live in `private/` (ignored) and are given to the user
  directly. Irish law protects recorded monuments; unrecorded ones are exposed.
- "Candidate", never "discovery", until an archaeologist has looked.
- No site is reported to anyone by me. That is the user's decision.
- Respect access rules: no working around bot challenges, blocks or robots.txt.

## Rejected directions

- Computing inside a cellular automaton: the user has already done this.
- Undeciphered historical letters: the main public list is being cleared weekly.
- Schools' Collection folklore (duchas.ie, 1937-39) as the witness instead of
  names: the site challenges scripts, the API is closed, bulk data is by request
  to UCD. A good follow-up if the user asks them for the data.
