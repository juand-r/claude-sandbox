# Sources of the interface

## Fonts
Two free fonts, cut to the letters the game needs (Western Europe, every Hungarian letter, some letters of the neighbours) by `pipeline/pack_ui.py`.
Changed fonts must not carry the names of the originals, so they are called "Pamacs Sign" and "Pamacs Hand". The full text of the licence lies beside
each font as `web/data/ui/sign-licence.txt` and `hand-licence.txt`. Downloaded on 23 December 2026 from the repository of Google Fonts.

| Used for | Original | Address | Authors | Licence |
|---|---|---|---|---|
| Signs, headings, numbers | Voltaire Regular 1.010 | https://raw.githubusercontent.com/google/fonts/main/ofl/voltaire/Voltaire-Regular.ttf | Copyright 2011 The Voltaire Project Authors (https://github.com/SorkinType/Voltaire): Yvonne Schüttler, Eben Sorkin, Emma Marichal | SIL Open Font License 1.1 |
| Sentences | Klee One SemiBold 1.100 | https://raw.githubusercontent.com/google/fonts/main/ofl/kleeone/KleeOne-SemiBold.ttf | Copyright 2020 The Klee Project Authors (https://github.com/fontworks-fonts/Klee): Fontworks Inc. | SIL Open Font License 1.1 |

Klee One has no ő, ű, Ő, Ű. `pack_ui.py` composes them from the base letters and the double acute of the same font, at the height of its single acute.

## Everything else is our own
Pencil lines, the ring, hatching, washes, paper and the painted title are computed by `pipeline/pack_ui.py`. The stills behind the demo page
(`web/src/ui/demo/`) are pictures of the game itself.

## Sunrise and sunset
Computed (`web/src/render/atmosphere.js`), and checked in `tests/ui_logic.test.mjs` against the usual almanac values for Budapest: 4:46 and 20:45 on
21 June, 7:28 and 15:55 on 21 December, within three minutes.
