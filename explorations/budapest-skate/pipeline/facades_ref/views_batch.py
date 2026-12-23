"""Makes the rectified views that were read off by eye (see measures.py). Already existing views are kept.

usage: views_batch.py [group ...]
"""
import sys

import commons as C
import view as V


def listed(sheet, i):
    """File name of picture i of a contact sheet."""
    rows = [r.split("\t") for r in (C.HERE / "sheets" / f"{sheet}.txt").read_text().split("\n")]
    return {r[0]: r[-1] for r in rows}[str(i)]


GROUPS = {
    "eclectic": [("a9", "st_andrassy", 7), ("a17", "st_andrassy", 15), ("a31", "st_andrassy", 27), ("a74", "st_andrassy", 51),
                 ("t13", "st_terez", 6), ("t27", "st_terez", 17), ("f12", "st_ferenc", 3), ("f16", "st_ferenc", 7),
                 ("f18", "st_ferenc", 9), ("f28", "st_ferenc", 19), ("f32", "st_ferenc", 24), ("f34", "st_ferenc", 26),
                 ("b19", "st_duna", 11), ("b21", "st_duna", 13), ("b23", "st_duna", 15), ("e4", "st_erzs", 3), ("e28", "st_erzs", 26),
                 ("e36", "st_erzs", 32), ("e35", "st_erzs", 30), ("j36", "st_jozsef", 13), ("t11", "st_terez", 4), ("t33", "st_terez", 28),
                 ("t45", "st_terez", 42), ("t41", "st_terez", 62), ("j9", "st_jozsef", 4), ("j27", "st_jozsef", 8)],
    "secession": [("b17", "st_duna", 9), ("b26", "st_duna", 18), ("b22", "st_duna", 14), ("b24", "st_duna", 16), ("b16", "st_duna", 8),
                  ("b1315", "st_duna", 7), ("bb42", "st_bartok", 7), ("bb50", "st_bartok", 10), ("bb54", "st_bartok", 16)],
    "baroque": [("fo4", "st_var", 51), ("fo6", "st_var", 52), ("fo12", "st_var", 57), ("ur18", "st_var", 9), ("ur19", "st_var", 10),
                ("or13", "st_var", 68), ("or9", "st_var", 84), ("or16", "st_var", 85), ("or7", "st_var", 89), ("fo21", "st_var", 63),
                ("ta7", "st_var", 48), ("or26", "st_var", 87)],
    "modern30": [("b2", "st_duna", 1), ("b34", "st_duna", 2), ("at53", "sty_modern30", 32), ("at57", "sty_modern30", 33),
                 ("at61", "sty_modern30", 34), ("at69", "sty_modern30", 36), ("pa42", "sty_modern30", 44), ("bb52", "st_bartok", 14),
                 ("va45", "st_duna", 3)],
    "socreal": [("po1", "sty_socreal", 25), ("po2", "sty_socreal", 26), ("wa", "sty_socreal", 9), ("bb124", "sty_socreal", 19),
                ("inb", "sty_socreal", 34), ("fe46", "sty_socreal", 39), ("po11", "sty_socreal", 51), ("ul124", "sty_socreal", 58)],
    "slab60": [("lotto", "sty_slab60", 3), ("gyor", "sty_slab60", 1), ("fuge", "sty_slab60", 10), ("etele", "sty_slab60", 9)],
    "panel": [("beke", "sty_panel", 4), ("viva", "sty_panel", 9), ("madz", "sty_panel", 20), ("nepf", "sty_panel", 31),
              ("lajos", "sty_panel", 52), ("falu", "sty_panel", 47), ("kapo", "sty_panel", 27), ("reme", "sty_panel", 14)],
}


def main(groups):
    for g in groups:
        for short, sheet, i in GROUPS[g]:
            if (V.VIEWS / f"{short}.jpg").exists():
                continue
            try:
                V.view(short, listed(sheet, i))
            except (FileNotFoundError, ValueError) as err:         # reported, the picture is then replaced by hand
                print(f"{short}: {err}", flush=True)


if __name__ == "__main__":
    main(sys.argv[1:] or list(GROUPS))
