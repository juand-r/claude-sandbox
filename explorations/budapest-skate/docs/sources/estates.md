# Housing estates: what was looked at (2 January 2027)

Three readers described 28 estates in words from photographs of 2015 to 2026 (`docs/handover/readings/estates/`: one file for each estate with the titles of its photographs; `used_C.tsv` has title, year, maker and licence for the part of the third reader). `pipeline/estates_read.py` turns the words into numbers, `pipeline/facades_ref/estates.json`; `pipeline/estates.py` gives every block its look; `web/src/world/facade/painted.js` puts the second colour on the fields of the walls.

What the descriptions give: 1,372 blocks are named with their id of the map. Of 1,059 of them the main colour is known, and these look as described; 876 of those are in the style "panel" and 183 in the style "slab60". For the others, and for blocks that nobody described, the shares of their estate count: how many are painted, the main colours, the second colours, and the places that carry the second colour. Blocks in one square of 170 m look alike in three of four cases (an estimate).

Ways to use the second colour, with the number of described blocks: strips of single window columns 207, parapets of loggias only 169, whole columns of loggias 110, staircases 97, whole bays of three axes 94, single fields 49, top storey 33, bands 24, lower storeys 20. 110 blocks have one colour, and for 146 the words name no place.

Before the ways were drawn, these pictures of the readers were open again, besides overview sheets of about 90 others:

| title | year | maker, licence | what it shows |
|---|---|---|---|
| Lajos Straße 142-144, 2021 Óbuda.jpg | 2021 | Globetrotter19, CC BY-SA 3.0 | white with pale blue columns of windows and a blue top storey |
| Raktár Straße 8, 2021 Óbuda.jpg | 2021 | Globetrotter19, CC BY-SA 3.0 | orange fields, blue ground floor |
| Striped ten-story Plattenbau, Gergely utca, 2018 Kőbánya.jpg | 2018 | Globetrotter19, CC BY-SA 3.0 | narrow end in tan with one pale strip in the middle; behind it grey with a green wave |
| Színes panelházak, Gergely utca, 2018 Kőbánya.jpg | 2018 | Globetrotter19, CC BY-SA 3.0 | orange and yellow fields |
| Füredi Straße Brücke, Gvadányi Straße 64, 2025 Zugló.jpg | 2025 | not noted | salmon with darker narrow end, brown parapets |
| Vezér Straße 28B, NW, 2025 Rákosfalva.jpg | 2025 | maker not noted, CC BY-SA 4.0 | long block behind it: blue, orange and grey bays over the full height |
| Kántorné Promenade 9, NW, 2025 Rákosfalva.jpg | 2025 | Globetrotter19, CC BY-SA 4.0 | block behind it: two greens, in bands |
| Juhász Gyula Straße 8, Sportstätte, 2023 Békásmegyer.jpg | 2023 | not noted | brick red slabs, orange band, blue ground floor |
| Viziorgonastrasse 2, SO, 2023 Békásmegyer.jpg | 2023 | not noted | brick red slabs over the full height beside grey ones |
| Nándorfejérváristrasse 13, 2024 Kelenföld.jpg | 2024 | Globetrotter19, CC BY-SA 4.0 | white with dark blue frame of the entrance |
| Barossstrasse 103 und 111, von Präterstrasse 56, 2024 Józsefváros.jpg | 2024 | not noted | bays in pastel colours, amber parapets |

Not in the game: figures painted over a whole narrow end (waves, letters, numbers), glass parapets, lift heads in the second colour, blocks with more than two colours.
