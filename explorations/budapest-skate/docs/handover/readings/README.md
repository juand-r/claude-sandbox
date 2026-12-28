# Readings of houses and estates from photographs (28 December 2026)

Photographs were looked at by eye and described in words; no photograph and nothing cut out of one is here. The rules for photographs (years, licences) are in `../round6/common.md`.

State when the work was paused on 28 December, 19:00 UTC:

| part | read | still to read | results |
|---|---|---|---|
| `read/`, batches 0 to 5: houses about which the map says nothing | 1,015 lines for 1,594 houses | about 580 | `out_0.tsv` to `out_5.tsv` |
| `read26/`, batch 6: houses that had been read from photographs older than 2016 | 105 of 174 | 69 | `out_6.tsv` |
| `estates/`: housing estates | 3 of 23 | 20 | `out_01.json`, `out_02.json`, `out_57.json` |

How to go on:

1. `read/README.md`, `read26/README.md` and `estates/README.md` are the briefs for the readers: letters, phrases and the form of the files. The paths in them and in the scripts point to the folder of the old container (`.../scratchpad/v6/`); put the three folders there again or change the paths.
2. `list.json` holds the houses with the titles of their photographs on Wikimedia Commons, `plan.json` which sheets belong to which batch. `fetch.py` loads the pictures (one a second) and makes the sheets. It writes `plan.json` anew when it is started again.
3. `orders.py <batch>` checks a file of results and says what is missing.
4. `described.py <out file>` puts all readings into one table, `pipeline/facades_ref/houses_described.txt`. The state of 28 December (905 houses with a front that shows enough, 215 without) is already there. It needs the lists of makers and licences from Wikimedia Commons (`v6/cc0/*.tsv`, made with `cc0/ql.sh`: SPARQL queries to QLever), which are not in the repository.

Nobody has checked the readings yet: a second reader should read at least every tenth house again before the game uses them. No program of the game reads `houses_described.txt` so far; that is the task of the area `houses` (`../round6/houses.md`).
