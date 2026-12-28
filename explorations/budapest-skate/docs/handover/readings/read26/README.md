# Batch 6: houses that were read from photographs older than 2016, or of an unknown year

Read `../read/README.md` first: the same work, the same letters, phrases and file form. Differences:

- Sheets `sheets/6_<nnn>.jpg` here, results into `out_6.tsv` here, check with `/home/user/budapest-raw/venv/bin/python orders.py 6` (this folder).
- 174 houses, all since 2016. The first sheets hold the 24 houses whose old photograph dates from before 2016.
- `NEAR` above a photograph: nobody has a photograph since 2016 that names this house. The picture was taken within 60 m of it; the house may be in it, at the edge or not at all. Look for it (address signs, neighbours, the map: `../orto/polys.pkl` holds the outlines, `/home/user/claude-sandbox/explorations/budapest-skate/pipeline/ortho.py view x z size out.png` shows the aerial photograph with outlines; `list.json` has the place `xy` in metres east and north).
  If you find the house, describe it. If not, look on Commons for a better one (search by street name in `../cc0/titles.pkl`, `../cc0/commons.tsv`; load with `commons.fetch(title, 960)` of pipeline/facades_ref/commons.py, at most one picture a second), at most five minutes for each house. Then `x`.
- Kossuth Lajos utca 2 (w385408527) is missing in the list; candidate: "Budapest, Paris Passage and house 2 Kossuth Lajos utca.jpg" (2024). Load it, read it, and write its line with the number 999. The same for Marczibányi tér 6-7 (w270998703, number 998) if you find a photograph since 2016.
- After you have written your reading of a house, and only then, compare it with the old label (`pipeline/facades_ref/seen_colours.txt` in the repository, by id): write `compare_6.tsv`: number, id, address, old label, new label, what you think is the reason for the difference (painted since, light, mistake then, mistake now), year of the new photograph.
