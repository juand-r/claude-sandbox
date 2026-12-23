import re, subprocess, sys
w = sys.argv[1]; F = "explorations/budapest-skate/web/src/features.js"; git = lambda *a: subprocess.run(["git", "-C", w, *a], capture_output=True, text=True).stdout
main, own = git("show", "MERGE_HEAD:" + F), git("show", "HEAD:" + F)
imp = lambda s: dict((m[2], (m[1], m[0])) for m in re.finditer(r"import \{ (\w+) \} from '([^']+)';", s)) and {m[2]: m[1] for m in re.finditer(r"import \{ (\w+) \} from '([^']+)';", s)}
lst = lambda s: re.search(r"FEATURES = \[(.*?)\]", s, re.S)[1].replace("\n", " ").split(",")
a, b = imp(main), imp(own)
L = [x.strip() for x in lst(main)]
O = [x.strip() for x in lst(own)]
AFTER = {"Trees": "Solid", "Grass": "Trees", "Edges": "Landmarks", "Skate": "Lights", "Chase": "Skate", "Pamacs": "Explore", "Paint": "Explore", "Pencil": "Paint", "Audio": "Explore", "Score": "Explore", "Districts": "Score", "Missions": "Districts", "MissionMarks": "Missions", "End": "MissionMarks", "Enemy": "Explore", "Save": None, "Ui": None}
lines = []
for path, name in b.items():
    if path in a: continue
    alias = "MissionMarks" if (name, path) == ("Marks", "./game/mission_marks.js") else name
    lines.append(f"import {{ {name if alias == name else name + ' as ' + alias} }} from '{path}';")
    at = AFTER[alias]
    L.insert(0 if at is None else L.index(at) + 1, alias)
out = re.sub(r"\nexport const FEATURES", "\n".join(lines) + "\n\nexport const FEATURES", main, count=1)
out = re.sub(r"FEATURES = \[.*?\]", "FEATURES = [" + ", ".join(L) + "]", out, flags=re.S)
open(f"{w}/{F}", "w").write(out); print("  ", ", ".join(L))
