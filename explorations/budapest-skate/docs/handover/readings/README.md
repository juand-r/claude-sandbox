# Readings of houses and estates from photographs (28 December 2026)

Photographs were looked at by eye and described in words; no photograph and nothing cut out of one is here. The rules for photographs (years, licences) are in `../round6/common.md`.

**What these readings are for:** to find the right photograph and to sort the houses. They do not decide how a house with a photograph looks: it is designed with the photograph open (`../round6/houses.md`, the box at the top).

State on 2 January 2027, 02:00 UTC:

| part | read | still to read | results |
|---|---|---|---|
| `read/`, batches 0 to 5: houses about which the map says nothing | all 1,594 houses; about 100 photographs do not show the front | nothing | `out_0.tsv` to `out_5.tsv` |
| `read26/`, batch 6: houses that had been read from photographs older than 2016, read again from newer ones | all 174 | nothing | `out_6.tsv`; `compare_6.tsv` has the old letters beside the new ones |
| blind second readings: 40 houses of batches 3 to 5 and 40 of batches 0 to 2, by the reader of the other half | 80 | | `second_a.tsv`, `second_b.tsv` |
| `estates/`: housing estates | all 28 | nothing | `out_*.json`; `used_C.tsv`: photographs of the third reader with makers and licences |

How far to trust them: the second readers chose the same letter for the style in 75 and 80 percent of the houses, the same letter for the colour in 68 percent (83 percent if neighbouring pale shades count as one), and the same number of storeys within one in all houses where both counted. This is agreement between two readers with the same guide, not truth. Where a reader wrote that he was not sure (1), the style alone should decide nothing. What both readers learned about quarters, about words that the program misunderstands and about houses that deserve a model of their own is in `notes_a.md` and `notes_b.md`.

How to go on:

1. `read/README.md`, `read26/README.md` and `estates/README.md` are the briefs for the readers: letters, phrases and the form of the files. The paths in them and in the scripts point to the folder of the old container (`.../scratchpad/v6/`); put the three folders there again or change the paths.
2. `list.json` holds the houses with the titles of their photographs on Wikimedia Commons, `plan.json` which sheets belong to which batch. `fetch.py` loads the pictures (one a second) and makes the sheets. It writes `plan.json` anew when it is started again.
3. `orders.py <batch>` checks a file of results and says what is missing.
4. `described.py <out file>` puts all readings into one table, `pipeline/facades_ref/houses_described.txt` (1,457 houses with a front that shows enough, 312 readings without; state of 2 January 2027). It needs the lists of makers and licences from Wikimedia Commons (`v6/cc0/*.tsv`, made with `cc0/ql.sh`: SPARQL queries to QLever), which are not in the repository.

What the game does with them, since 2 January 2027:

- Houses: style and class of colour of `houses_described.txt` (readings that are sure or probable) go into `seen_houses()` of `facade_rules.py`, so they decide the style of the house and help to guess that of its neighbours. This is the start. How the front looks is designed with the photograph open (`../round6/design_houses.md`), and the design goes before the reading. The words and the number of storeys are shown to the designers and are used by no program.
- Estates: `pipeline/estates_read.py` turns the words into `pipeline/facades_ref/estates.json`, and `pipeline/estates.py` gives the blocks their colours and the places of the second colour (`../../sources/estates.md`).

Storeys: of 1,049 readings with a count that is sure or probable, 645 agree with the map, 284 differ by one, 88 by two and 32 by more.
