# Readings of houses and estates from photographs (28 December 2026)

Photographs were looked at by eye and described in words; no photograph and nothing cut out of one is here. The rules for photographs (years, licences) are in `../round6/common.md`.

**What these readings are for:** to find the right photograph and to sort the houses. They do not decide how a house with a photograph looks: it is designed with the photograph open (`../round6/houses.md`, the box at the top).

State on 2 January 2027, 02:00 UTC:

| part | read | still to read | results |
|---|---|---|---|
| `read/`, batches 0 to 5: houses about which the map says nothing | all 1,594 houses; about 100 photographs do not show the front | nothing | `out_0.tsv` to `out_5.tsv` |
| `read26/`, batch 6: houses that had been read from photographs older than 2016, read again from newer ones | all 174 | nothing | `out_6.tsv`; `compare_6.tsv` has the old letters beside the new ones |
| blind second readings: 40 houses of batches 3 to 5 and 40 of batches 0 to 2, by the reader of the other half | 80 | | `second_a.tsv`, `second_b.tsv` |
| `estates/`: housing estates | 3 of 23 on 28 December, the others are being read now | | `out_*.json` |

How far to trust them: the second readers chose the same letter for the style in 75 and 80 percent of the houses, the same letter for the colour in 68 percent (83 percent if neighbouring pale shades count as one), and the same number of storeys within one in all houses where both counted. This is agreement between two readers with the same guide, not truth. Where a reader wrote that he was not sure (1), the style alone should decide nothing. What both readers learned about quarters, about words that the program misunderstands and about houses that deserve a model of their own is in `notes_a.md` and `notes_b.md`.

How to go on:

1. `read/README.md`, `read26/README.md` and `estates/README.md` are the briefs for the readers: letters, phrases and the form of the files. The paths in them and in the scripts point to the folder of the old container (`.../scratchpad/v6/`); put the three folders there again or change the paths.
2. `list.json` holds the houses with the titles of their photographs on Wikimedia Commons, `plan.json` which sheets belong to which batch. `fetch.py` loads the pictures (one a second) and makes the sheets. It writes `plan.json` anew when it is started again.
3. `orders.py <batch>` checks a file of results and says what is missing.
4. `described.py <out file>` puts all readings into one table, `pipeline/facades_ref/houses_described.txt`. The state of 28 December (905 houses with a front that shows enough, 215 without) is already there. It needs the lists of makers and licences from Wikimedia Commons (`v6/cc0/*.tsv`, made with `cc0/ql.sh`: SPARQL queries to QLever), which are not in the repository.

Nobody has checked the readings yet: a second reader should read at least every tenth house again before the game uses them. No program of the game reads `houses_described.txt` so far; that is the task of the area `houses` (`../round6/houses.md`).
