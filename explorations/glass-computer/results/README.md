# Results of the checks and experiments

Every number about checking that the page or the report shows comes from a file in this folder, and every
file here is written by a program or filled in from the output of one. `build/` is not in git; this folder is.

| file | what | made by |
|---|---|---|
| `checks.json` | one entry for each check: what was compared with what, how much, and how many differences | the lead, from the output of the command in the entry |
| `presses.json` | what becomes of the picture if one key press is taken out | `experiments/without_each_press.mjs` |

## checks.json

    { "date", "final": false while parts are still changing,
      "checks": [ { "id",            short name, stays the same
                    "title",         a few words
                    "text",          one plain sentence: what is compared with what
                    "amount",        a number
                    "unit",          what it counts, in the plural
                    "differences",   how many were found in the final run. Null if the check does not count them
                    "command",       how to repeat it
                    "date" } ] }

The page shows `title`, `text`, `amount`, `unit` and `differences`. It leaves out entries with `amount` null: these
have not been run yet.
