"""Shops, restaurants and houses with a look of their own: reads places_own.json, the one table for what somebody has looked up about a single place.

houses    key: id of the house in buildings.pkl.
  look      fields of the table of houses (facade_table.FIELDS) that replace what the rules gave it: metres, shares of 1, colours as #rrggbb, names of pieces (modules/*.py; null: none)
            paintedFoot: the lowest `plinth` metres of the wall are not of stone but painted over in grey
places    key: id of the shop in the map ("osm" in objects.pkl)
  house     where it stands
  fronts    the window axes that belong to it, counted from the left end of the wall as one sees it from the street: axis; axes: how many (1); trade: its room (web/src/world/facade/trades.js and outfits.js);
            second: it has the second shop front of the house (shopB) instead of the first (shop).  Left out: its windows and its door are those of the rules, only its signs are its own
  signs     everything that hangs outside.  form: names_rules.FORM_OF; axis, x: metres from the middle of this axis to the right; z: height of its middle above the pavement; w, h; colour: names_rules.COLOURS;
            text, sub, third: the name and smaller lines below it; out: how far its face stands out from the wall, for a canopy over a door: a box of this depth with the name on its front
Beside such a place the rules go on as everywhere; "shopShare": 0 in the look of its house keeps invented shops away.
Nothing else hangs on the fronts of such a place: no name on the wall, no board, no sign at right angles.  Lettering on the glass belongs to its room.

To add a place: look at photographs of its front and of its room (docs/STREET.md, "Places of their own"), write the entry, give it a trade with a room; then run facade_table.py, pack_buildings.py, pack_shops.py,
pack_names.py words, pack_names.py and pack.py, for a new thing in the room also pack_rooms.py.
"""
import functools
import json
from pathlib import Path

FILE = Path(__file__).resolve().with_suffix(".json")
KEYS = {"houses": {"name", "look"}, "places": {"name", "house", "fronts", "signs"}, "fronts": {"axis", "axes", "trade", "second"}, "signs": {"form", "axis", "x", "z", "w", "h", "colour", "text", "sub", "third", "out"}}


def checked(table):
    """The table itself; a word that nobody reads is an error."""
    for part in ("houses", "places"):
        for key, entry in table[part].items():
            for what, d in [(part, entry)] + [(k, x) for k in ("fronts", "signs") for x in entry.get(k, [])]:
                if set(d) - KEYS[what]:
                    raise ValueError(f"{FILE.name}, {key}: nobody reads {sorted(set(d) - KEYS[what])}")
    return table


@functools.lru_cache(1)
def table():
    return checked(json.loads(FILE.read_text()))


def look(house):
    """What the table says about the front of a house, {} for all others."""
    return table()["houses"].get(house, {}).get("look", {})


def place(osm):
    """Entry of a shop of the map, None for all others."""
    return table()["places"].get(osm)


def fronts(osm):
    """The axes of the wall that the table gives to a shop of the map, [] where the rules decide."""
    return table()["places"].get(osm, {}).get("fronts", [])

