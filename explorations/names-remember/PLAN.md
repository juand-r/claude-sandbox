# Plan: what the names remember

Started 2026-12-22 23:40 UTC, finished 2026-12-23 at about 02:40 UTC. At 02:14 the user asked to finish within an hour.

## Question

The names of 3,331 townlands in the Republic of Ireland contain an Irish word for
a ringfort or fort (lios, rath, cathair, caiseal, dun). In 733 of them the state's
monument register shows no ringfort or enclosure in or beside the townland. Is the
name evidence that a fort was once there, and can we still find it in open
airborne laser scans?

A second question grew out of the first: do numbers about the land carry the
meaning of place-name words at all? (H5, registered in amendment 2.)

## Stages

- [x] 0. Data, licences, versions, common grid. True valid scan area: 10,605 km2.
- [x] 1. Names against the register (H2 supported as registered, weaker under a stricter check)
  - [x] matching test with blind readers (H5, leak check failed; H5b, also not clean by its own rule)
  - [ ] estimate of how many fort townlands the register misses (dropped for time)
- [x] 2. Ring detector, spatial cross-validation, scan of all valid LiDAR
- [x] 3. Blind test: H4 no support; H3 significant as registered but caused by golf greens; third look no support
- [x] 4. Vetting of candidates: 151 places rated 50 or more (private)
- [x] 5. Report (PDF), private site list for the user, interactive page
- [x] 6. Adversarial review of numbers, claims, prose, privacy; H6 re-implemented independently
- [x] 7. Test across 55 languages (H6, supported)

Not done: a test on languages of the Americas, Africa and India; scans for the other puzzling townlands.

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
