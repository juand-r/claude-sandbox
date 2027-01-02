# Round 6 (from 28 December 2026)

Wish: the four points of the roadmap, and three faults that the person found on an iPad (word for word in common.md). Result: version 6, online since 2 January 2027; its second part is merged and waits for the packing (`second_part.md`). The list below shows the state of 29 December.

- [x] First pass over version 5: 40 tasks played by a robot (39 won), 39 chance views at tier low, causes of the false walls and of the misplaced signs found, memory measured in WebKit.
- [x] Areas map and memory: published as version 5.1 on 28 December, 18:00 UTC (report: ../reports/round6_tablet.txt).
- [x] Areas river and ground: finished and joined (../reports/round6_land.txt); the city is not packed with them yet.
- [ ] Areas kadar, places and rooms: joined as "shops" (../reports/round6_shops.txt); somebody else still has to check Kádár étkezde (kadar.md, with the correction by the person about the entrance) and twenty shop fronts.
- [ ] Well-known buildings with models of their own (known.md, workflow in ../known.js, reports ../reports/round6_known_*.txt, sources in ../../sources/known_*.md): first versions; nobody has compared them with the photographs yet except their makers.
- [ ] Areas roofs and yards (roofs.md, yards.md): begun, cut off by the usage limit at 07:05 UTC, notes in ../reports/round6_roofs_state.txt and round6_yards_state.txt; the code is joined and changes nothing in the game yet, except the paving of the squares.
- [ ] Area houses (houses.md): tools, guide (design_houses.md) and twenty finished houses for the designers, offices of 1957 to 1990, painted blocks of flats, blank walls counted, rule of the styles counted again: done. The lists 1 to 7 are still to be designed.
- [ ] Areas street and checks (street.md, checks.md): not begun when this line was written.
- [x] Readings of houses and estates from photographs, in words: all 1,768 houses and 28 estates (../readings/README.md).
- [ ] Pack the whole city, tests (units, tasks, long rides, pages, WebKit).
- [ ] Reviewers with fresh eyes at new places, also at tier low; repair what they find.
- [ ] Publish version 6; HANDOVER.md, issues.md and the documents of the parts up to date.

## Seen by the lead on the way, for after the merge

- The square before the Dohány utca synagogue (Herzl Tivadar tér) is paved in red brick with pale lines; the game shows it grey. Compare raw/ref/landmarks/dohany_synagogue/01.jpg with `--at 1503.0,142.2,275.5 --look 33.6,-14.9 --fov 86.5 --hour 14.3 --day 158 --weather broken --size 1280x960` (the camera of
  that photograph, fitted). `pipeline/squares.py` says that no photograph at hand shows the ground of Vörösmarty tér, Váci utca, Deák Ferenc tér, Erzsébet tér and Zrínyi utca: the list of 52,685 photographs with coordinates (houses.md) has some.
- The two houses beside the synagogue have the wrong roofs and colours in the same picture (Dohány utca 4-6 and the salmon-coloured block with arcades to the right).
