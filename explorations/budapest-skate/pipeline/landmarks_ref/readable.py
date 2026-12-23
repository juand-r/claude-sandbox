"""Text of docs/landmarks.md, made from the same data as docs/landmarks.json."""

INTRO = """# Landmarks of Budapest: reference for the modellers

This file is made by `pipeline/landmarks_ref/build.py`. Do not edit it. The same data for programs is in `docs/landmarks.json`. Sources, method and measured quality
are in `docs/sources/landmarks.md`.

## How to use an entry

Find your group in the table below. Then go to the section of your group. Every landmark there has the same parts.

- **Site line.** `Site(e, n, front)` goes into your script as it is. The origin is the middle of the outline. x runs to the right, y into the depth, and the main
  facade looks towards -y. `front` is a compass direction. All x and y in the texts use this frame.
- **Ground.** Give this altitude to `export(ground=...)`. It is the level in front of the main facade. Without it the kit takes the terrain at the origin, under the
  middle of the building, and on a slope your model floats or sinks by several metres. Read the number from `docs/landmarks.json` in your script
  (`landmarks.<key>.ground`), do not copy it: the terrain may still change. `site.ground(x, y)` counts from the terrain at the origin, so add
  `terrain - ground` from the JSON file to get z in your model. Let the walls reach 1.5 m below the lowest level round the outline.
  The terrain still has errors. In front of the hotels on the Pest bank it stands near 97 m, but the lowest laser points beside them are at 104 m. In front of the market
  hall on Batthyany ter it stands near 109 m, but the lowest laser points are at 102 to 104 m. Do not model slopes or steps that only the terrain shows and the
  photographs do not.
- **Bridges.** The front is the downstream side, so x runs along the bridge from Buda to Pest. With the given `ground` value z = 0 is the water. Levels in the texts that
  are "above sea level" become z when you take off 96.5. The surface of the road comes from the ground step, you model everything else. Tell the ground step
  how high the road is with `export(deck=...)`, see "Bridges" in `docs/LANDMARK_KIT.md`. The road levels that we know stand in the section of each bridge.
- **Replaces.** These OpenStreetMap buildings disappear from the generated city when your model is exported. Give the list to `export(replaces=...)`. Take out what
  you do not model. "In the park" names buildings that stay unless you model them.
- **Must have.** Without these details people from Budapest do not recognise the building. Make them first.
- **Looked up.** Values from a source that is named in brackets.
- **Estimated.** Values that we read off a photograph. We compared 13 of them with other sources. Half
  were right within about 5 percent, and the worst was 15 percent too high. Batthyany market is left out of this, because the ground there is not known well enough.
- **Colours.** Taken from daylight photographs. The number in brackets is the photograph. The light is not corrected: shade makes a colour too dark and too blue,
  evening sun makes it too yellow. Compare a few pictures before you decide.
- **Photographs.** They are in `/home/user/budapest-raw/ref/landmarks/<key>/`. Open `sheet.jpg` first, it shows all of them with their numbers. `plan.png` shows the
  outline, the two axes, the streets and, where it is known, where the photographs were taken. The photographs are only for modelling. Do not copy them into the game.

- **Letters in brackets inside the texts** name the source: W Wikipedia or Wikidata, O OpenStreetMap, D bridge album of the Danube Commission, N press,
  L satellite laser, E height data set EUBUCCO, P estimated from a photograph, M from memory and not checked.

When two values do not agree, trust them in this order: a looked-up value with two sources, the outline in OpenStreetMap, the satellite laser, one looked-up value,
an estimate from a photograph, a value from memory.
"""

SOURCE_NAMES = {"W": "Wikipedia", "O": "OpenStreetMap", "D": "Danube Commission album", "N": "press", "L": "laser", "E": "EUBUCCO", "P": "photograph", "M": "from memory, not checked"}
RANKS = {"A": "Rank A, seen by every player", "B": "Rank B, full model", "C": "Rank C, small or simple model"}
LOOKED_UP = set("WODNLE")
TEXTS = (("far", "From far"), ("street", "From the street"), ("night", "At night"), ("skate", "For the skater"), ("build", "How to build it"), ("now", "State today"))


def number(v):
    if isinstance(v, list):
        return " / ".join(number(x) for x in v)
    return "%d" % v if v == int(v) else "%s" % round(v, 2)


def ticks(ids):
    return ", ".join("`%s`" % i for i in ids)


def dimension(d):
    return "- %s m: %s (%s)" % (number(d["value"]), d["what"], ", ".join(SOURCE_NAMES[s] for s in d["source"]))


def heights(e):
    out = []
    if e["laser"]:
        z = e["laser"]
        out.append("- Laser: middle %s m, high parts %s m, top %s m above the ground in front (%s, %s and %s m above sea level; %d points)" % (
            z["middle"], z["high"], z["top"], *z["sea"], z["photons"]))
    if e["city_model"] and e["gaps"]:
        c = e["city_model"]
        out.append("- The generated city has eaves at %s m and the ridge at %s m here (%s). Use it only when nothing better is known." % (
            number(c["eaves"]), number(c["ridge"]), c["from"]))
    return out


def section(key, e):
    s = e["size"]
    ground = ", ground=%s (%s)" % (e["ground"], "the water; the river stands at 96 to 97 m" if key.endswith("bridge") else "in front of the main facade")
    around = "" if "back" not in e["levels"] else " Terrain round the outline: " + ", ".join("%s %s" % (k, v) for k, v in e["levels"].items()) + "."
    out = ["### %s (`%s`)" % (e["en"], key), "", "%s. %s. Work: %s points. Built: %s. By: %s. Style: %s." % (
        e["hu"], RANKS[e["tier"]], number(e["work"]), e["year"], e["by"], e["style"]), "",
        "`Site(%.2f, %.2f, %.1f)`%s.%s" % (e["e"], e["n"], e["front"], ground, " Outline: %s m along x, %s m along y." % (
        number(s["x"]), number(s["y"])) if s["area"] else ""), "Metres above sea level: terrain at the origin %.1f.%s" % (e["terrain"], around)]
    if e["replaces"]:
        out.append("Replaces: %s." % ticks(e["replaces"]))
    if e["on_site"]:
        out.append("In the park: %s." % ticks(e["on_site"]))
    if e["extras"]:
        out.append("Places (x, y): " + "; ".join("%s (%s, %s) `%s`" % (n, number(p["x"]), number(p["y"]), p["id"]) for n, p in e["extras"].items()) + ".")
    if e["parts"] and e["parts"][0]["height"]:
        out.append("OpenStreetMap has %d building parts here, the highest %s m. Their boxes and heights are in the JSON file." % (len(e["parts"]), number(e["parts"][0]["height"])))
    out += ["", "**Must have**", ""] + ["%d. %s" % (i + 1, m) for i, m in enumerate(e["must"])]
    found = [d for d in e["dimensions"] if LOOKED_UP & set(d["source"])]
    guess = [d for d in e["dimensions"] if not LOOKED_UP & set(d["source"])]
    if found or e["laser"] or (e["city_model"] and e["gaps"]):
        out += ["", "**Looked up**", ""] + [dimension(d) for d in found] + heights(e)
    if guess or e["measured"]:
        out += ["", "**Estimated**", ""] + [dimension(d) for d in guess] + ["- %s m: %s (photograph %s)" % (number(m["value"]), m["what"], m["picture"][:2]) for m in e["measured"]]
    if e["gaps"]:
        out += ["", "**Not known**", ""] + ["- " + g for g in e["gaps"]]
    out += ["", "**Look**", ""] + ["- %s: %s" % (name, e[f]) for f, name in TEXTS]
    out += ["- Materials: " + "; ".join("%s: %s" % (m["part"], m["text"]) for m in e["materials"])]
    if e["colours"]:
        out.append("- Colours: " + "; ".join("%s `%s` (%s)" % (c["part"], c["colour"], c["picture"][:2]) for c in e["colours"]))
    out += ["- Photographs: %d pictures%s" % (len(e["photos"]), ", and a drawing with levels in `drawing.png`" if e["drawing"] else "")]
    if e["articles"]:
        out.append("- Articles: " + " , ".join(e["articles"]))
    out.append("")
    return out


def table(rows):
    return ["| " + " | ".join(str(c) for c in rows[0]) + " |", "|" + "---|" * len(rows[0])] + ["| " + " | ".join(str(c) for c in r) + " |" for r in rows[1:]]


def document(data):
    marks = data["landmarks"]
    total = sum(g["work"] for g in data["groups"])
    out = [INTRO, "## Division among %d modellers" % len(data["groups"]), "",
           "There are %d landmarks with %s points of work together. The points only compare the landmarks with each other. They are our estimate. "
           "Each group has 34 to 38 points and lies in one part of the city, so that one modeller learns one place and one style." % (len(marks), number(total)), "",
           "Inside a group the order is the order of importance. When time runs out, leave out the last ones: the generated city then shows a plain building there.", ""]
    rows = [("Group", "Part of the city", "Points", "Landmarks (points)")]
    rows += [(g["group"], g["title"], number(g["work"]), ", ".join("%s %s" % (k, number(marks[k]["work"])) for k in g["keys"])) for g in data["groups"]]
    out += table(rows) + ["", "## What nobody may forget", "", "The few details without which a landmark is not recognised, all on one page.", ""]
    out += table([("Group", "Landmark", "Details")] + [(e["group"], k, "; ".join(e["must"])) for k, e in marks.items()])
    unknown = [(k, "; ".join(e["gaps"])) for k, e in marks.items() if e["gaps"]]
    out += ["", "## What is not known", "", "%d landmarks have a gap. All others have texts, dimensions, photographs and colours." % len(unknown), ""]
    out += table([("Landmark", "Gap")] + unknown) + [""]
    for g in data["groups"]:
        out += ["## Group %d: %s" % (g["group"], g["title"]), ""]
        for k in g["keys"]:
            out += section(k, marks[k])
    return "\n".join(out) + "\n"
