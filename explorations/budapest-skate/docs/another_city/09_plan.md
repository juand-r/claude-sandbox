# 9. The plan for another city

This is the order in which I would do it again, with everything that came too late the first time moved to its right place. It is written for the AI that leads the work. "Inferred" means: it follows from what happened in Budapest, but nobody has done it for a second city.

## What is different this time

In Budapest the engine, the game, the tools and the scripts of the pipeline were written while the city grew. You have all of them. What remains, with the hours that agents spent on it in Budapest and my estimate for you:

| Work | Budapest | Another city of the same size (inferred) |
|---|---|---|
| Engine, skating, rules, enemy, hero, interface, sound | 45 h | 8 h: names, numbers, districts, tasks |
| Data of the city | 30 h | 15 h: new sources for heights and buildings, new constants, checks |
| House fronts and styles | 17 h, and more in every round | 15 h: three to six styles of its own |
| Landmarks | 68 h for 145 | 45 h for about 100 |
| Street things, vehicles, people, signs | 32 h | 12 h |
| Rounds of comparison and repair | 27 h to version 5, 39 h more for version 6 with its photographs | 25 h |
| **Together** | about 260 h | **about 120 h of agents, about 12 h of the lead** |

With eight agents at a time that is two to three days by the clock. A smaller city needs less of everything except styles, street things and checks.

## Rules that hold in every phase

- One owner for each file. Contract before work. Not more than nine agents, not more than three heavy programs at once ([02_method.md](02_method.md)).
- Do not begin a phase before the conditions of the one before it hold. Research is the exception: it can always run beside something else.
- After every phase: commit, push, update `docs/HANDOVER.md`. Imagine that the machine disappears in the next minute. It happened four times.
- Every phase ends with pictures that you, the lead, have looked at yourself.
- Tell the person in two sentences what is done and what comes next. Then go on without waiting.

## Phase 0. One message to the person, one hour of reading

1. Read [README.md](README.md), this page, and [02_method.md](02_method.md).
2. Ask which hosts answer ([03_data.md](03_data.md), section 1, a minute), load the map extract and run the survey (section 4 there): it says how complete the map of the city is. That decides what you can promise.
3. Send the person one message with all questions. A text ready to copy is in [02_method.md](02_method.md), "One message at the very start". The answers that change most: border of the area, device, year, licences of photographs, where it is published, allowance, ten to twenty places they know.
4. Do not wait. Begin with the defaults of that message.

Decide yourself, by these rules:

| If the city ... | then ... |
|---|---|
| is larger than about 230 km2 of dense houses, the size that was published here | take the part inside a border that people know, such as a ring road or old districts. The host allows 256 MiB, enough for 260 km2 at most (inferred). |
| lies by the sea, below the sea or above 400 m | add one constant to all heights, so that the lowest street lies at about 100 m in the numbers of the game ([07_engine_game.md](07_engine_game.md), "Decide first: the zero of the heights"). |
| drives on the left | plan this work in phase 6; there is no switch ([06_streets_life.md](06_streets_life.md), "Traffic on the left"). |
| writes its signs in another script than Latin | plan the fonts in phase 6 and names in two scripts for the map page. |
| has no open timetable | make lines from the relations in the map ([06_streets_life.md](06_streets_life.md), "No timetable"). |
| has no free building heights | use storeys from the map, then the satellite sources of [03_data.md](03_data.md), then a rule for each quarter. Expect more work in phase 4. |
| has a map with few building outlines | stop and tell the person. No other source gives a real city. |

## Phase 1. Machine, sources, numbers of the city

**Aim:** all sources are on the disk with their licences, and the numbers that define the city stand in one place.

| Step, in this order | Where it is described |
|---|---|
| Set up the machine, compile the small programs | [04_pipeline.md](04_pipeline.md), "The machine from nothing" |
| Borders of the districts from the map extract; then origin, core, grid, windows, boxes, zero of the heights. The downloads of the next step depend on them | [03_data.md](03_data.md), 3.1; [04_pipeline.md](04_pipeline.md), "The numbers that define a city" |
| Fetch heights, buildings, timetable, typefaces; write down address, licence, date, checksum of each on the same day. Two sources of Budapest have gone since: where one does not answer, put an empty raster | [03_data.md](03_data.md), sections 3 and 5 |
| Look for laws: may landmarks be shown (freedom of panorama), coats of arms, parliament, bridges with lights | [03_data.md](03_data.md), section 6.5 |
| Take Budapest out: landmarks, lists made by hand, names. First what stops a run, then what gives a wrong city without a message | [04](04_pipeline.md), 5.1 and 5.2; [05](05_houses_landmarks.md), 5.7; [06](06_streets_life.md), 1.3, 2.1 and 10; [07](07_engine_game.md), 7.10; [08](08_checks_publishing.md), 3.4 |
| Make the models that belong to no city: `web/data` is empty in a fresh checkout. They need the typefaces and the result of `transit.py` | [04_pipeline.md](04_pipeline.md), 3.1 and 3.4 |

**Who:** the lead, with one agent for the sources of heights and buildings.

**Done when:** every source was opened once by a program; the core is one piece and at most about 230 km2; `docs/PLAN_<city>.md` holds all decisions; `grep` finds no list of Budapest that still acts in the scripts you will run.

## Phase 2. One square kilometre that can be played

**Aim:** the whole chain works once, from the map to a link. This is the most important change against Budapest, where the first link came after eleven hours.

Take one region of 1,024 m in the middle of the old town, with water in it if the city has any. No landmarks, no styles, no tasks. Follow "The first square kilometre" in [04_pipeline.md](04_pipeline.md): 4.1 gives a picture from the map alone in minutes, 4.2 runs the whole chain in the order of 3.1 with a core of one region. Only the second can be played. The chain has never run from nothing, so repairs belong to this phase. Then look at the square from six places, by day and by night, and publish it as a private page ([08_checks_publishing.md](08_checks_publishing.md), section 6).

**Who:** the lead alone.

**Done when:** a robot skated through it for five minutes in the real page without an error; the person has the link and knows what is missing; the page was tried in WebKit, the family of the iPad browser.

## Phase 3. The ground of the whole city, then freeze it

**Aim:** heights, slopes, quays, bridges, stairs and water are right, because everything else will stand on them.

**Who:** two agents: one for heights, water and bridges, one for pavements, squares, steps and fences.

**Done when:**

- at least twenty known heights fit within half a metre on flat ground and within two metres on hills. Take them from bench marks, stations, bridges, squares: Wikipedia, city documents, railway profiles. In Budapest the foot of the Castle Hill was five to seven metres too high. It was noticed when the landmarks already stood on it, and all of them had to be set again.
- one rode along every bank of the water, over and under every bridge, and up the three steepest streets
- the tests of the ground in [08_checks_publishing.md](08_checks_publishing.md) pass
- you wrote "the ground is frozen" with the date into the plan. From now on a change of heights needs a reason, a list of what stands there, and a new export of the landmarks concerned.

## Phase 4. Research, while the ground is being made

Four agents, about two hours each. Each result is a table that a program or a modeller can use, not an essay.

| Agent | Brings |
|---|---|
| Houses | the family of styles of the city, with rules by year, quarter, use and storeys; colours and materials; ten photographs for each style; a test set of 150 houses read from photographs that the rules may not see. Brief ready to copy: [05_houses_landmarks.md](05_houses_landmarks.md), "How the styles of a city are found" |
| Landmarks | a list of about 100, with priority, main dimensions, map ids, photographs with licence and year. Include the second row: theatres, cafés, hotels, stations, market halls, and every place that the person named. In Budapest these were forgotten until the last day. |
| Streets | lamps, benches, bins, stops, masts, kiosks, bollards, manhole covers, road signs, paint on the road, paving of squares; trams, buses, taxis, boats; what grows in the streets. List and way: [06_streets_life.md](06_streets_life.md) |
| Life | how shops, signs and plates look and which words stand on them; opening hours; clothes by month; birds; bells; climate; twelve or more districts with their character, their places of respect and forty ideas for tasks |

## Phase 5. Houses and landmarks

**Houses first,** because they fill nearly every picture. One owner for the rules, one or two for new pieces of house fronts. Pack four regions of different character after each step and look at streets, not at single houses.

Done when: the rules fit at least 60 of 100 houses of the test set for style and 70 for the number of storeys within one (Budapest reached 54.5 percent for style); in ten streets drawn by chance, somebody who did not build them can say which photograph belongs to which picture.

**Landmarks** after the freeze of the ground. Three or four modellers at a time, each with three or four buildings; a second agent compares each with photographs from the same spot and repairs. Order: first what is seen from everywhere, then what stands on the tasks, then the rest. The way of one model, with the checklist of details that people miss, is in [05_houses_landmarks.md](05_houses_landmarks.md).

Done when, for each building: picture and photograph side by side; collision mesh closed; three levels; the neighbours fit; the list "still missing" is written down.

## Phase 6. Streets and life

Three agents: street things and signs; transport, cars, boats; people, trees, birds, rooms behind windows. Order of work in [06_streets_life.md](06_streets_life.md). Here belongs driving on the left, another script, other vehicles.

Done when: every kind of thing was drawn beside its photograph; no vehicle runs through a house, a tree or a platform; the places that the person named have their true front, sign and room.

## Phase 7. The game in the new city

One agent for districts and tasks, one for interface, map, names, sound and credits ([07_engine_game.md](07_engine_game.md)).

Done when: a scripted player wins every task on the packed city; the title flight, the map and the places to see show this city; no word of Budapest is left on the screen or in the sound tables; every source stands in the credits.

## Phase 8. The first whole city

The lead packs everything (`pack_all.sh`, [04_pipeline.md](04_pipeline.md), 3.5: one to two hours for 278 regions), runs all tests, a long ride of the robot, the count of memory and draws at fourteen places, and publishes version 1. The person tries it on their device.

Done when: the conditions of [08_checks_publishing.md](08_checks_publishing.md) hold.

## Phase 9. Rounds of comparison

Each round is one day or less: five or six owners look at the whole game beside photographs, write a list of faults, repair the worst, prove it with the same picture before and after. Then merge, pack, test, publish.

| Round | Owners |
|---|---|
| 1 | houses; ground; streets; light and weather; play; speed and memory |
| 2 | night; shops and rooms; landmarks of the first row; first load; a visitor who knows nothing and only plays |
| 3 | landmarks of the second row; water and bridges; people and small things; trees; famous views |

Between the rounds the person sends what they noticed. Their list goes first: what they found on a tablet in one evening, no team had found in five rounds.

Stop when a round finds only small things, or when the person says so. Then finish `docs/HANDOVER.md`.

## Who works when

| Hours | Lead | Agents (at most nine) |
|---|---|---|
| 0 to 3 | phases 0 and 1 | 1 sources; from hour 1: 4 research |
| 3 to 8 | phase 2: first square kilometre online | 4 research, 2 ground |
| 8 to 16 | freeze of the ground, merging | 2 houses, 2 ground until the freeze, then 4 modellers, 1 critic |
| 16 to 30 | packing trial regions, merging | 2 houses, 4 modellers and critics, 3 streets and life |
| 30 to 36 | merging, full pack | 2 game and interface, 4 modellers |
| 36 to 40 | tests, version 1 | none while the city is packed |
| 40 to 70 | three rounds | 5 or 6 owners in each |

The hours are inferred and assume that the account allows so much work. If it does not, keep the order and use fewer agents.

## If you have to stop early

Any state can be handed over if these five things are true: everything is committed and pushed; the big data are packed into one file for the person or can be made again by a script; `docs/HANDOVER.md` says what is done, what is half done and what the next command is; the list of known faults is honest; no program is left running.
