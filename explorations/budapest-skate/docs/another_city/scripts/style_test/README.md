# How often is the guessed style of a house right?

Kept as used on 26 December for Budapest, with the paths of the old machine; for another city take it as a pattern. `order.json` holds the houses with the photographs that were looked at, `lab0.txt` and `lab1.txt` what the eye saw on each (a letter for the style, one for the colour; the letters stand in `lab.py`), `bad_*.json` the photographs that showed something else. `base.py` runs the style rules without the house's own photograph, `evfinal.py` compares. `evfinal.log` is the result: 85 of 156 houses that nobody had used while changing the rules.

The point that must not be lost: put these houses aside before the first rule is written, and look at them only at the end.

`readings.py` (2 January 2027) works with the paths of the repository and needs nothing of the old machine. It judges the houses read from photographs in five rounds, and the 156 houses once at the end.
