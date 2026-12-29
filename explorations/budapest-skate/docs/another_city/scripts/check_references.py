"""Prints what stands at every `file:line` that a document names, and every path or link that does not exist.  Also italics and long dashes.

    python3 -I docs/another_city/scripts/check_references.py docs/another_city/*.md          from the root of the game
    ... | grep -v "^ *[0-9]* .*|"                                                            only what is missing

Line numbers move when code is edited: run it after every change of the code that the documents describe, and read the lines beside the text.
"""
import collections
import re
import sys
from pathlib import Path

GAME = Path(__file__).resolve().parents[3]
BASES = [GAME, *(GAME / d for d in """pipeline web/src docs web tools tests pipeline/game pipeline/facades_ref pipeline/props pipeline/landmarks web/src/world web/src/ui web/src/game web/src/render web/src/core web/src/audio
    web/src/world/facade docs/another_city docs/handover docs/handover/round6/scripts""".split())]          # folders that a short name may mean, in this order
ENDINGS = "py|js|mjs|cpp|css|html|json|txt|md|sh|glsl|tsv"

by_name = collections.defaultdict(list)
for p in GAME.rglob("*"):
    if "web/data" not in str(p):
        by_name[p.name].append(p)


def find(name):
    for b in BASES:
        if (b / name).exists():
            return b / name
    c = by_name[Path(name).name]
    c = [p for p in c if str(p).endswith("/" + name)] or (c if "/" not in name else [])
    return c[0] if len(c) == 1 else None


def check(document):
    lines, code = document.read_text(encoding="utf8").split("\n"), False
    print(f"######## {document.name}: {len(lines)} lines")
    for n, line in enumerate(lines, 1):
        if line.lstrip().startswith("```"):
            code = not code
        if not code:
            for m in re.finditer(r"\]\(([^)#\s]+)(#[^)]*)?\)", line):
                if not m[1].startswith("http") and not (document.parent / m[1]).exists():
                    print(f"LINK {n}: {m[1]}")
            if re.search(r"(?<![\w*`])\*[^*\s][^*]*\*(?![\w*])", re.sub(r"`[^`]*`", "", line)):
                print(f"ITALIC {n}: {line[:120]}")
            if "\u2014" in line:
                print(f"DASH {n}: {line[:120]}")
        for m in re.finditer(r"`([^`\s]+)`", line):
            if re.fullmatch(rf"[\w./-]+\.({ENDINGS})", m[1]) and not find(m[1]):
                print(f"PATH {n}: {m[1]}")
        for m in re.finditer(rf"([\w./-]+\.(?:{ENDINGS})):(\d+)(?:-(\d+))?((?:, ?`?:?\d+(?:-\d+)?)*)", line):
            p = find(m[1])
            if p is None:
                print(f"FILE {n}: {m[1]}")
                continue
            text = p.read_text(encoding="utf8", errors="replace").split("\n")
            for k in (int(k) for k in [m[2], *re.findall(r"\d+(?=-|,|$|`|\b)", m[4] or "")]):
                print(f"{n:4d} {m[1]}:{k} | {text[k - 1].strip()[:170] if 0 < k <= len(text) else '*** no such line ***'}")


if len(sys.argv) < 2:
    sys.exit(__doc__)
for f in sys.argv[1:]:
    check(Path(f).resolve())
