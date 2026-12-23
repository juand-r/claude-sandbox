# Test design, fixed before looking

Written 2026-12-22, 23:56 UTC (first committed in f0fb865; a later commit only corrected this line).

What I had seen when I wrote this: the share of townlands with a recorded ring
by English name prefix (NOTES.md), which fields the register has and how often
they are filled, and LiDAR images of two tiles showing recorded ringforts. I had
not looked at LiDAR for any fort-named townland without a recorded ring, and I
had not split any outcome in H2, H3 or H4 by name.

## Definitions

**Ring record.** A register entry whose class starts with Ringfort, Enclosure,
Hillfort, Hilltop enclosure, Cliff-edge fort or Promontory fort.

**Fort name.** The official Irish form (field GAEILGE), lower-cased and without
accents, contains one of these words: lios, liosa, leasa, lisin, liosan; rath,
ratha, raithin, raithini; cathair, cathrach, cathracha, cathairin; caiseal,
caisil; dun, duin, duinin. Where no Irish form exists, the English name starts
with LIS (not LIST), RATH, RAHEEN, CAHER, CAHIR, CASHEL, DOON or DUN (not
DUNG). `caislean` (castle) does not count.

**Ambiguous names.** English names containing FORT, MOAT or MOTE as a word are
left out of both groups.

**Name cluster.** Touching townlands that share a base name once a final
qualifier is removed (upper, lower, north, south, east, west, middle, more, beg,
big, little, demesne, glebe, commons, part, numerals). If any member of a cluster
has a ring record the name counts as explained for all members.

**Explained / unexplained.** A fort-named townland is unexplained if no ring
record lies inside its cluster or within 100 m of it.

## H2. The names knew first (no LiDAR)

Take townlands where the Ordnance Survey maps show no ring: every ring record in
the townland, if there are any, has a known value in both map fields and both say
not indicated or not marked. Townlands with a ring record on a map, or with an
unknown map field, are left out.

Outcome: the townland has at least one ring record, that is, one found by other
means after the maps. Comparison: fort-named townlands against the townlands that
touch them and are neither fort-named nor ambiguous. Statistic: odds ratio from
conditional logistic regression by matched set, with log area as covariate, 95%
interval by bootstrap over sets. Prediction: odds ratio above 1, one-sided.

## H3 and H4. The blind test on LiDAR

**Named group.** Unexplained fort-named townlands whose area is covered by valid
LiDAR to at least 60%. If fewer than 100 qualify, use 40%.

**Controls.** For each, the three nearest townlands (centroid distance, at most
15 km) that are neither fort-named nor ambiguous, have no ring record inside or
within 100 m, meet the same coverage rule, and have an area within a factor of
two. No control is used twice.

**Recorded sites are not finds.** Anything within 75 m of any register entry of
any class, or inside a register zone, is ignored in both groups.

**H3, detector.** A network trained only on terrain and the positions of recorded
rings scores every place using a model that never saw that part of the country.
The threshold is set on control-type land only, at 0.10 detections per km2.
Statistic: rate ratio of detections per valid km2, conditional on matched set;
one-sided test; 95% interval by bootstrap over sets.

**H4, raters.** Every townland in both groups, plus a set of townlands with
recorded ringforts as a sensitivity check, is rendered in one fixed style under a
random code. Three independent raters see only the images and the code. They are
not told about names or groups. A townland is positive if at least two raters mark
a ring-shaped enclosure within 25 m of the same spot with mean confidence of 50 or
more. Statistic: odds ratio from conditional logistic regression by matched set
with log valid area as covariate; one-sided; bootstrap interval.

H3 and H4 are the two primary tests, with Holm correction at 0.05. H2 stands
alone at 0.05.

## What would count against the idea

An odds or rate ratio at or below 1, or an interval that includes 1, will be
reported as no support, in the abstract and not only in the body. The order is
fixed: H4 ratings are collected and frozen before any join with names. The result
is reported whichever way it falls.

## Not covered here

The national scan for unrecorded rings, the word-learning analysis and the
estimate of missing forts are exploratory and will be labelled so.

## Amendment 1, 2026-12-22 23:58 UTC, before any outcome in H2 to H4 was computed

A spot check of names (not outcomes) showed that the word list missed inflected
forms of the same words. "An Chathair" is cathair after the article. Added:
chathair, chathrach, chathraigh, caithrin, chaithrin; chaiseal, chaisil,
gcaiseal, gcaisil; dhun, dhuin, duna, dunta, dunaibh, duinini; lis, leasanna,
liosanna, lisini; raith, rathanna.

Forms that may or may not be the fort word are treated as ambiguous and left out
of both groups: dunan, dunain, dhunain, dunog, liosach, liosachan, liosain,
leasan, leasain, liosar, raithe, raithineach, raithineacha, rathain, rathunach,
rathanain. So are townlands whose English spelling looks like a fort name while
the official Irish form says otherwise.

## Amendment 2, 2026-12-23 00:23 UTC: a new test, H5, added before any of its numbers were computed

H5. Numbers about the land carry the meaning of place-name words.

- Words: the 57 words in `src/lexicon.py`, chosen by the rule written there. Meanings
  come from the glossary of the Placenames Database of Ireland, not from me.
- Signature of a word: for each of about 30 measurements of a townland (terrain from the
  Copernicus 30 m model, land cover from ESA WorldCover, monuments from the register),
  the mean difference between townlands whose Irish name has the word and the townlands
  within 8 km of them, in standard deviations of that difference over all townlands. For
  monuments, observed over expected given area and local density.
- Matching: five independent readers (language model agents) get the 57 signatures under
  random codes in random row order, and the list of 57 meanings in random order. They are
  told that these are place-name words of one country, not which country, and not how
  common any word is. Each returns a one-to-one assignment. They may not open other files,
  search the web or run programs.
- Statistic: mean number of words given a correct meaning over the five readers. Equal
  meanings (lios and rath are both "ring-fort") are interchangeable.
- Null: 100,000 random reassignments of the true meanings among the words, the same one
  for all five readers. One-sided, 0.05. H5 is a separate question from H3 and H4 and is
  not in their Holm family.
- Leak check: three more readers get signatures computed after names have been shuffled
  among townlands within 10 km blocks. They should score at chance.
- Secondary: the number of words put in the right class (high ground, hollow, water and
  wet land, trees, farmland, forts, church, buildings).

## Amendment 3, 2026-12-23 00:30 UTC: details of H4 fixed after calibration, before the test sample was drawn

- Calibration used 48 townlands with recorded forts that cannot enter the test
  (results/calibration.json). Two picture styles, two raters each. The grey style
  (height above the local mean) found slightly more recorded upstanding rings, 47%
  against 42% when both raters agree with confidence of 50 or more, with fewer marks
  away from register entries (2 against 4). The test uses the grey style.
- A mark counts for a townland if it lies inside its outline or within 15 m of it (the
  outlines are simplified to about 20 m), and not within 75 m of a register entry or
  inside a register zone.
- Known-fort townlands used for calibration are left out of the hidden known cases.
- Whether raters opened anything but their pictures will be checked in their
  transcripts, and any that did will be reported and rated again.

## Amendment 4, 2026-12-23 01:30 UTC: a new test, H6, added before any land was measured outside Ireland

H6. A word for a kind of landscape can be read from the land alone, by a reader that has
only seen the land around such words in languages of other families.

What has been looked at so far: the word lists, the number of places per word and random
examples of matched names. No terrain or land cover of any place has been read.

- Languages: the 55 in `src/world_lists.py`, each standing for the places of the regions
  where it is the main language of place names. Places are the localities of the Overture
  Maps release of 16 December 2026, which come from OpenStreetMap (for Irish: the townlands
  with an official Irish name; for Japanese also quarters).
- Words: I choose none. They are the translations in the English Wiktionary (as extracted by
  kaikki.org) of the English words and senses listed in `src/world_lists.py`. The lists were
  fixed for 27 kinds of landscape; two kinds were merged when ten or more languages have a
  word listed under both, which leaves 24. A word listed under two of the 24 in one language
  is left out. The words are in `results/world_forms.json`.
- Which places have a word: the rules in `src/world_names.py`. They depend on how a language
  builds names (general word last, general word first, no spaces), never on the land. A word
  of fewer than three letters is not used, except in Chinese, Japanese, Korean and Vietnamese.
- One case is one kind of landscape in one language, with at least 25 places. There are
  610 cases.
- Measures of the land at a place, 28 of them. From the Copernicus 90 m terrain model:
  height; height above the mean of the square reaching 300 m, 1, 3 and 8 km in each
  direction; mean slope within 300 m; standard deviation of height within 1 and 3 km; height
  above the lowest and below the highest point within 1 and 3 km. From ESA WorldCover 2021,
  within 500 m and 2 km: the shares of trees, grass or shrub, crops, buildings, bare ground,
  wetland, fresh water and sea.
- Each measure is turned into a rank among the place and its 100 nearest places of the same
  language, from 0 to 1, ties in the middle. The signature of a case is the mean rank over
  its places.
- Reader: linear discriminant analysis with equal priors and automatic (Ledoit-Wolf)
  shrinkage, as in scikit-learn, with no settings to choose. For a case in a given language it
  is trained on the signatures of the languages of all other top-level families (Glottolog),
  so Hungarian is read by a reader that knows neither Finnish nor Estonian, and German by one
  that knows no Indo-European language. Only kinds of landscape found in at least three of the
  training languages can be answered.
- German, Finnish and Irish are for building and checking the program. They train the reader
  for the others and are not counted as test cases.
- Statistic: the share of test cases whose true meaning is ranked first.
- Null: the meanings are shuffled among the cases of each language, in all languages at once,
  the readers are trained again and the statistic is computed again, 10,000 times. One-sided,
  0.05. H6 is a separate question and is in no Holm family.
- Secondary, all to be reported: the share ranked among the first three; the mean over
  languages; results per kind of landscape and per language; terrain only and land cover only;
  readers that may also use the other languages of the family.
- Exploratory: reading frequent name elements with no dictionary at all.

What would count against the idea: a share of first places no higher than under shuffling, or
a result that comes only from land cover (forest words among trees, water words by water) with
nothing from the shape of the ground.

## Amendment 5, 2026-12-23 02:00 UTC: H5 repeated with a cleaner design (H5b), after the result of H5 was known

H5 as registered came out far above chance: 34.4 of 57 meanings right on average, 1.3
expected. But its leak check failed. Readers of the shuffled sheets got 8.7 right and not
about 1.3. The words they got right point to two causes. First, names were shuffled only
within 10 km blocks, so words for coasts and mountains stayed near coasts and mountains.
Second, a word with many townlands has numbers closer to zero, and the readers, who
recognised Ireland from the kinds of monument, know which Irish words are common. All eight
said something of the kind in their notes.

H5b, fixed before its sheets were made:

- Every word is represented by 100 of its townlands, drawn at random (the rarest word has
  103), so all rows are equally noisy and the number of townlands cannot be read off.
- The column "distance from the sea", which was wrong in H5, is the corrected one.
- Seven sheets with new codes and new orders, numbered at random: three real; two with
  names shuffled within 10 km blocks, as in H5; two in which every word gets 100 random
  townlands with an Irish name from the whole country.
- The same instructions, statistic and null as in H5, for each kind of sheet.
- Main comparison: the real sheets against the null, one-sided, 0.05.
- Second comparison: real against block-shuffled sheets. The statistic is the difference in
  the mean number right; the null swaps the two scores word by word, 100,000 times.
- Prediction: real above both; random at chance. If the random sheets are above chance, the
  procedure itself leaks, and neither H5 nor H5b counts as evidence.

## Amendment 6, 2026-12-23 02:07 UTC: a third blind look at the names, planned after H3 and H4 were known

This is exploratory, because it was designed after seeing both results. Its rule is fixed here
so that I cannot choose it later.

What is known: H4 gave no support. H3 came out significant by the letter of the plan, but 21
of its 31 detections in the named group lie on golf courses, whose greens the network takes
for forts; without golf land the ratio is 1.40 [0.67, 2.67].

- Three blind raters judge close-up pictures of single places, by docs/vet_protocol.md. They
  see mixed together: (a) all detections in the country with a score of 0.9965 or more (the
  threshold of H3), (b) all detections with a score of 0.95 or more in the 631 townlands of
  the test, (c) the places that two of the H4 raters marked, (d) recorded forts that the
  network found, (e) random spots. Golf land is left out of a and b.
- The third look uses b: places with a mean rating of 50 or more, per km2 of land that counts,
  in unexplained fort-named townlands against their controls. Rate ratio conditional on set
  and bootstrap interval as in H3. The p-value comes from moving the name at random within
  the sets, not from the Poisson formula, because detections cluster.
- The rest serves the list of candidates and the estimate of how many are real.
