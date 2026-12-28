# Round 6: what every owner has to know (28 December 2026)

You are one of a team that builds "Pamacs", a skating game in the browser set in a faithful, realistic Budapest: the whole inner city, Buda and Pest (districts I to III and V to XIV).
The wish of the person who ordered it: "I want it realistic, and I want it to cover the entire city (except not suburbs). Both Buda and Pest. And it should be fast."
Pamacs is a puli dog on inline skates whose cords paint a city that is a pencil drawing; tricks make it real; the Meszelő, a whitewasher's brush as tall as a house, turns it back into a drawing.
There is also a free mode for walking and flying at any hour and in any weather.

Version 5 is published. This round makes version 6. What the person wrote today, word for word:

> Hi! I'd like you to continue with the game. You have a list of things here (I copied it from your message above)
> 1. Finish checking version 5. I have not replayed the 40 tasks, run the in-page tests or looked over 30 views across the city. One spot in the Széchenyi Bath seems to have a hole in the floor.
> 2. Ground: wavy pavements beside slopes, the hilly quay below Liberty Bridge, and one far too steep street in the east.
> 3. Houses: where the map gives no style, my guess is right only about half the time. Offices from 1957 to 1990 all share one window type.
> 4. Smaller things: the Oktogon jam, perhaps too many people in ordinary streets, trees that all stand perfectly upright, and shadows that end after about 1.3 km.
>
> There may be other things to add or fix, though it's quite close to being done (as far as the city is concerned.. we a lay over new game mechanics later).
> A few things I noticed:
> - when I click on the map I immediately get "the picture is gone" pop up and the game closes back to main menu page
> - some details are off. For example, Hotel Memories is not exactly in the right location (it is slightly off), and e.g., Kadar Etkezde is a restaurant but through the windows it looks like a clothing store.
> - Are these walls actually here? I don't remember them. Also, there is the issue that the plank/boardwalk to the boat is not accessible since it hits the wall (see image)

The image is a screenshot from a large iPad (2732x2048 pixels, very probably 1366x1024 CSS pixels) in Chrome, which is WebKit there:
/root/.claude/uploads/5b749c27-a268-5920-884b-8228672184cd/df493969-image.png . The game gives every touch device the tier `low`, so **this person sees the tier low**. Judge every repair there as well
(`--tier low --size 1366x1024`), not only at tier high.

The person knows Budapest well and looks at single houses and shops. So true places, true names and true kinds of things count more than general prettiness. Nothing changes in the rules, the controls,
the enemies, the tasks or the way of skating; new game mechanics come later. The things of today (cars, clothes, shops) must stay exchangeable for those of another time: docs/ERAS.md.

## Your work

You own one area; your brief is the file with its name beside this one. Three steps:

1. **Look.** See each fault with your own eyes in the renderer, beside a photograph where there is one. Order them by what a player notices first.
2. **Repair**, in that order. Find the cause before you change anything, change one thing at a time, look again. Prefer a cause that repairs a hundred places over a patch for one place. Think hard about
   the design first: a table that is decided once and read by everyone is better than the same rule in three places. A fault outside your brief goes into the report.
3. **Prove it**: pictures before and after from the same place, counts over the whole city and not only the examples, tests, numbers for the cost. Then try to break your own result: look at ten places that
   you did not repair on purpose, chosen by chance. Report what is still wrong.

A small thing done well is better than a large one half done, but the faults that the person named must be solved, not lessened.

## Repository

/home/user/claude-sandbox/explorations/budapest-skate, main line `claude/gallant-galileo-egxsnh`. You work in your own git worktree; create the branch `round6-<area>` there from the main line.
Commit after every repair, with these two lines at the end of each message:

    (the two lines at the end of a commit message that the session itself prescribes)
    Claude-Session: https://claude.ai/code/session_01A4TuTi3LwzXEe3xoQ42sg8

Do not push, do not merge, open no pull request. The lead merges.

Read first: docs/HANDOVER.md, docs/handover/issues.md, docs/ENGINE.md (the parts of your area), the document of your area in docs/, and the reports of the owners before you in docs/handover/reports/
(named in your brief). Do not try again what is said there to have failed, unless you know why it will work now.

## Data

- Raw sources: /home/user/budapest-raw (map extract bp.osm.pbf, terrain, photographs in ref/). Read only. New downloads go into your own folder.
- Built data: /home/user/budapest-build; the packed city is web2/ in it. **Shared and read only**: nobody but the lead runs a packing step on it.
- web/data (models, textures, people) lies only in the main checkout and is not in git; tools/serve.mjs finds it by itself.
- Your own build costs no room and cannot hurt the others:

      S=/tmp/claude-0/s/116568036333/scratchpad
      eval "$($S/bin/own_build <area>)"        # sets BUDAPEST_BUILD and DATA_DIR to a private copy (overlay); say it again in every new shell
      BUDAPEST_REGIONS="0,0 1,0" /home/user/budapest-raw/venv/bin/python pack_ground.py       # writes only into your copy
      $S/bin/own_build <area> off              # at the very end

  A region is 1024 m wide: `x // 1024, (-z) // 1024`. pipeline/pack_all.sh lists all steps, their order, and which step needs which.
- Coordinates: x metres east, y metres above the sea, z metres south, from the centre of the city. The pipeline uses e, n (n = -z). The Danube lies at about 96 m, the lower quay at 102, the upper quay at 104.5 to 106.
- Work files go to $S/r6/<area>/ (not into the repository). The disk has about 19 GB left for everybody: keep yours below 1 GB.

## Pictures

    node tools/shot.mjs out.png --at 1522,+1.7,150 --look 200,4 --hour 14 --size 1366x1024 --tier low
    node tools/shot.mjs --list list.json outdir --size 800x600 --tier low     # list of {name, at, look, hour, day, weather, fov, js, frames}: one browser for all, much cheaper

y may be "+1.7": metres above the ground. `--query "parts=City,Nearby,..."` loads only some features (names in web/src/features.js). The export of DATA_DIR above makes the pictures use your own packed regions.
Contact sheets: `/home/user/budapest-raw/venv/bin/python $S/film/sheet.py out.png 4 "dir/*.png"`; joined at full size: `$S/v6/grid.py out.png 2 a.png b.png`.
`python pipeline/where.py "<street>"` gives a place in a street. `$S/v6/poi.py`, `osmname.py`, `near.py`, `signs.py` (run them inside pipeline/ with the venv python) look up named things, map names,
what is around a place, and signs. Logs of the browser contain thousands of `[pid` and `[warning]` lines: filter them.

39 views at chance addresses in all 13 districts, tier low, version 5: $S/v6/views/low/*.png, places in $S/v6/views/list.json. Use them for "before".

Photographs: /home/user/budapest-raw/ref/facades (photos.json, houses.json, img/, sheets/), /home/user/budapest-raw/ref/landmarks/<key>/ . More from Wikimedia Commons through the proxy
(User-Agent "budapest-game-data/1.0", a few requests a second). They are for looking only; nothing of them goes into the game.

## Years and licences of photographs (rule of the person who ordered the game, 28 December, 05:33 UTC; it takes the place of the stop of 05:29)

"Use the newest ones when available but if not use older ones, back to say 2016."

- **Landmarks are free of the limit** (the person, 28 December, 05:45 UTC: "if a landmark has a photo older than 2016 that is fine. I was referring to houses and other stuff"). Photographs of the 106 landmarks may be of any year, and finished landmarks need no new check because of the years of their photographs.
- For everything else (houses, shops, rooms, squares, paving, quays, street furniture, traffic): the city of the game is the one of the map, December 2026. For every building, shop front, square or quay take the newest photograph that shows it. Go back year by year only where there is none, and never behind 2016. Photographs from before 2016, Fortepan and postcards are no model.
- Write down with everything that you build or read from photographs: title of the photograph, year in which it was taken (not the year of the upload), licence. No year known: treat it as too old, unless something in it dates it.
- If two photographs contradict each other, the newer one is right (a house was painted, a shop has moved, a square was paved anew).
- What was already built from a photograph of before 2016: look for a newer one and compare; name in the report what could not be compared.
- **Licences, settled with the person on 28 December, 06:00 UTC** ("I suggest using only CC0 and CC BY for anything that goes into the game, and CC BY-SA just for looking." "I agree"). Whatever goes into the game as a picture, or is made from a picture: only CC0, public domain or CC BY (then with a line for the credits: maker, address, licence with a link to its text, "changed"). Nothing else.
- **For looking every licence will do, CC BY-SA too** (Commons, KartaView, Panoramax), **and looking means more than writing a description.** The person, 28 December, 06:13 UTC: "Yes you can look at it, and even use that as a guide for the shape as an artist would--just don't copy paste the texture in. This means using more than a description." And: "for houses, don't just use a description. You can actually look at the image while designing, just don't copy it."
  So have the photograph open beside the picture of the game while you design, compare the two, and correct shape, proportions, rows and spacing of windows, balconies, gables, ground floor and colours until the house is recognisable. (This takes the place of the narrower rule of 05:55 UTC, photograph to words to design. Descriptions in words stay useful as a table for many houses at once.)
  What stays forbidden: copying. No cut-out, no texture or pattern taken from the pixels, no picture projected on a wall or traced by a program, no photograph in the game or in the repository. Write down title, year, maker and licence of what you looked at.
- The photographs of housing estates of the University of Edinburgh (CC BY 4.0, 2015 to 2019) may be used although most are from 2015 (the person: "it's only one year off. So use all of them"). Its site shuts out programs of Anthropic by name, so do not load them; the person has been told and may bring them.
- **The city from straight above** (CC BY 4.0, Lechner Knowledge Center): 2016 with 40 cm for each pixel, 2025 with 2.5 m. The person: "sounds useful!". `pipeline/ortho.py` gives any part of it in our coordinates (`crop()`, and `ortho.py view x z size out.png` with the outlines of the houses); licence and credit in docs/sources/aerial.md.
  Useful for everybody who wants to know what a roof, a courtyard, a square or a quay looks like from above. Owners of the roofs and the courtyards are two agents of their own (roofs.md, yards.md).

## The machine

4 cores and 16 GB for six owners at a time, no graphics card. So:

- Pictures and page tests queue by themselves in tools/shot.mjs (three browsers at most). Never start a browser another way, except the WebKit one in your brief.
- Everything else that takes more than about 20 seconds of a core or 1 GB runs as `$S/bin/turn <command>`: it waits for one of two places. Start it in the background and go on reading or writing meanwhile.
- A script that checks something should finish in about a minute; split long ones into parts.
- Stop only programs that you started, by process id. Leave none running at the end.
- Pictures are right here, speed is not: speed is judged by counted work (draws, triangles, texture reads, bytes, passes).

Budgets: 600 draws, 2 million triangles, 350 MB of textures and 5 ms of main thread per frame at tier high; at tier low today 238 MB of textures and 124 MB of buffers, which must fall and not grow
(owner `memory`); 7.6 MB until the title can be left; the whole game at most 256 MiB on the page, now 236.5 MB, so all owners together may add about 8 MB.

## Rules

Plain English in texts and comments, no emojis, no italics, few dashes. Errors must be loud: no silent fallbacks, no try/except that hides a fault. Define things once; explain numbers. Small readable
modules. Unit tests stay green (`DATA_DIR=/home/user/budapest-build/web2 node --test tests/<file>.test.mjs`, several at once in parts); add tests for rules that you change. Update the document of your
part when behaviour changes. Copy no text, code, picture or name from the reference game. Change files of other areas only where your repair needs it, and name them in the report.
No personal data in requests to other servers. No accounts, no paid services.

Time: about two to three hours. Keep a list of faults and what is done in $S/r6/<area>/notes.md as you go, so that a restart loses little.
Your final answer is data for the lead: only what you verified, what you did not check, and an honest "open" with the cause where something is not solved.
