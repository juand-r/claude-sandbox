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
