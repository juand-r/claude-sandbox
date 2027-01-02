# 1. What was done, when, and at what cost

This document tells the whole course of the project, from the first message to the pause on 28 December 2026. On 2 January 2027 the work went on, towards version 6; that is not in it. Times are UTC. They come from the log of the session, from git and from the reports of the teams, not from memory.
Words used here: the **lead** is the AI that talks with the person and joins the work; an **agent** is a helper AI that the lead starts with a written brief; a **run** is a group of agents started together.

## In one minute

- The person asked for a realistic, fast skating game that covers all of Budapest, after a model by another author. They wanted it done autonomously.
- Fifteen minutes later there were a plan, a contract between the parts, and the first data. After 35 minutes a first engine drew a stand-in city, four squares cut from the real map. After seven hours and a half the whole city existed, but nothing moved in it and there was no link to play it.
- Three days later work went on. That day brought five published versions, each after a round of comparison with photographs and tests. A trailer followed, then a second one.
- After the person had played on a tablet, a sixth round began. One part of it, the repaired town map, is published as version 5.1. The rest is half finished.
- All this took about 26 active hours of the lead and about 260 hours of agents, spread over 34 hours of clock time.

## The order, word for word

> I want you to do exactly that, but for Budapest. Use as many team agents or subagents as you need. I want it realistic, and I want it to cover the entire city (except not suburbs). Both Buda and Pest. And it should be fast. You have 24 hours. Work autonomously.

"That" was Dan Luu's browser game "Off the Page: skate through Vancouver": a real city as a pencil drawing that turns real where one does tricks on skates.

From these few lines the lead derived everything else. What the person decided later is listed in [02_method.md](02_method.md), section on working with the person.

## The first forty minutes

They decided most of what followed, so they are worth copying.

| Time | What | Why it mattered |
|---|---|---|
| 23:12 | The order arrives. | |
| 23:13 to 23:25 | The model game is opened, its files listed, its video looked at frame by frame. | The size of its download, its number of houses (a little over 6,000) and the complaint of its author that it is slow without a good graphics card gave the first aims. Later an agent measured it in detail: [../reference.md](../reference.md). |
| 23:20 to 23:28 | Map extract, timetable and borders of the districts are fetched; the area is fixed: the inner thirteen districts, 228 km2, 98,000 houses, 278 squares of 1,024 m. | Everybody works in the same coordinates from the first minute. |
| 23:28 | Plan and contract are committed ([../PLAN.md](../PLAN.md), [../CONTRACT.md](../CONTRACT.md)). The contract names every file between the parts, its fields and its owner. | Without it, nine agents could not have begun at once. |
| 23:28 | First run: nine agents for data and research (terrain, buildings, roofs, ground, objects, transit; reference game, landmarks, house fronts, surfaces). Brief: [briefs/day1_1_city-data.js](briefs/day1_1_city-data.js). | Data take longest, so they start first. |
| 23:28 to 23:50 | Meanwhile the lead writes the core of the engine alone: graphics layer, light, shadows, file format, streaming, collision, the tool that takes pictures without a screen. | One mind for the core. The others build on it. |
| 23:43 to 23:52 | A stand-in city is ready: four regions of the real map, with heights and fronts from a few simple rules. First picture at 23:47. | Teams for the look and the game can start before the real data exist. |
| 23:54 | Second run: five agents for independent parts (sky and weather, trees, hero, pencil look, sound). Brief: [briefs/day1_2_independent-parts.js](briefs/day1_2_independent-parts.js). | |
| 00:22 | Third run: skating, rules and tasks, enemy, interface. Brief: [briefs/day1_3_game-systems.js](briefs/day1_3_game-systems.js). | |

## The whole course

| When | Work | Agents | What came out | What stopped or changed it |
|---|---|---|---|---|
| 22 Dec 23:13 to 23 Dec 01:06 | Data, research, engine, independent parts, game systems | 18 in three runs | First engine, sky, pencil look, trees, hero, sound, skating, enemy, tasks. Stage 1 of the data half done. | 01:06: the container restarts. All agents die, the disk survives. |
| 23 Dec 01:07 to 03:25 | The same agents are taken up again with their memory; landmarks, first half; house fronts | up to about 25 | Houses, roofs, terrain, surfaces, first half of the landmarks, facade shader | 03:25: second restart. Everything stops again. |
| 23 Dec 04:01 to 07:05 | Ten unfinished parts are finished by new agents who read the state of the branches; street life (first half); landmarks, second half (49) | 24 in three runs | 111 model files (version 5 lists 110 landmarks), 155 kinds of street things, 39 tasks, the whole city packed for the first time | 06:55: the person is low on tokens. Everything is saved, the data (245 MB) are handed to the person as a zip file. |
| 26 Dec 04:40 to 10:57 | Merging what was left, street life (second half: trams, traffic, people, signs, wires, roofs), landmarks set on repaired ground, 72 landmarks compared with photographs, 62 of them for the first time | 21 | Version 1 (07:31), version 2 (10:57) | Heights of the ground had been wrong in places (the foot of Castle Hill stood five to seven metres too high). A repair meant: new terrain, all landmarks set again, everything packed again. |
| 26 Dec 08:16 to 14:09 | Round 1: six owners compare the whole game with photographs and repair (houses, light, play, street, land, speed) | 7 | Version 3 (14:09) | |
| 26 Dec 13:16 to 19:23 | Rounds 2 to 4: night, shops, first load; ground, old faults, famous views, a visitor; trees and squares | 9 | Version 4 (19:23) | |
| 26 Dec 17:43 to 20:39 | Round 5, graphics only: light and water, bridges, people and small things, ordinary houses. Long tests. | 4 | Version 5 (20:39) | The person makes the page public. |
| 26 Dec 20:52 to 27 Dec 04:31 | Trailer of 57 seconds; after criticism a second one of 67 seconds with an orchestral score | none | Two films | |
| 28 Dec 04:01 to 07:05 | Round 6: nine owners (map, memory, river, places, rooms, ground, houses, street, checks); a search for free photographs; readings of 1,120 houses (of 1,768 planned) and of 3 of 23 housing estates; roofs and courtyards from the aerial photograph | up to about 25 at once | The false walls found and removed, map redrawn, 905 of the 1,120 houses could be described in words | 07:05: usage limit of the account. All teams stop at once, for nine hours. |
| 28 Dec 16:14 to 18:57 | Three teams finish map, land and shops; four modellers build 35 well-known buildings, four others check | 12 | Version 5.1 (18:00): map and memory. The rest waits for version 6. | The person is low on tokens and asks for a pause. |
| 28 Dec 18:56 to 29 Dec 00:39 | This record: seven helpers wrote, one read documents 05 to 08 a second time | 8, not counted below | [README.md](README.md) and the nine documents | 28 Dec 19:12: the allowance is used up again. The writers go on after five hours. |

Where version 6 stands and how to go on: [../HANDOVER.md](../HANDOVER.md).

## The published versions

| Version | Time | Files, size | New in it |
|---|---|---|---|
| 1 | 26 Dec 07:31 | 426 files, 224.7 MB | City, landmarks, skating, enemy, tasks. No traffic, no people. It could stop after a minute with an error when the enemy first came. |
| 2 | 26 Dec 10:57 | 445 files, 221 MB | Trams, buses, cars, boats, people, landmarks repaired beside photographs |
| 3 | 26 Dec 14:09 | 446 files, 221.8 MB | Houses, streets, quays, lawns, speed |
| 4 | 26 Dec 19:23 | 452 files, 236.2 MB | Night, shops, smaller first load, solid railings, calmer trees |
| 5 | 26 Dec 20:39 | 453 files, 236.5 MB | Light on stone and water, bridges, people, house styles, no more freezing under vaults |
| 5.1 | 28 Dec 18:00 | 462 files, 236.6 MB | Map drawn on the canvas of the game, less memory on tablets |
| 5.1.1 | 29 Dec 03:08 | 462 files, 236.6 MB | Repair of one file: 5.1 stopped at its start on the tablet of the person |
| 6 | 2 Jan 03:54 | 471 files, 242.7 MB | The four faults of the person's list, 35 more buildings, bridges |

## What exists at the end

| Thing | Amount |
|---|---|
| Program of the game | 28,000 lines of JavaScript, shaders and styles in `web/src` |
| Pipeline | 161,000 lines, almost half of them (77,000) models of landmarks in 165 scripts |
| Tests and tools | 11,600 lines |
| Landmarks | 110 in version 5, 35 more waiting for version 6; 142 scripts make these 145 models |
| Tasks in the game | 40; a scripted player won all of them at noon on 26 December, and 39 since version 4, where railings stop him |
| Commits | about 1,090 in this folder |
| Data | 8 GB of sources, 7 GB of results between the steps, 0.24 GB in the published game |

## What it cost

| | Lead | 161 agents |
|---|---|---|
| Active hours (pauses over ten minutes left out) | 26 | 260 |
| Calls of the model | 2,100 | 23,000 |
| Tokens written | 3.0 million | 37 million |
| Tokens read for the first time | 13 million | 183 million |
| Tokens read again from the cache | 0.54 billion | 5.3 billion |

The 161 agents have 201 logs, because 40 of them were taken up again after a restart of the machine. Their logs repeat what was before; it is counted once here.

Reading again is by far the largest number: an agent reads its whole memory again at each step. Long-lived agents with a full memory are therefore expensive, and a brief that lets an agent begin without searching is worth much more than it costs to write.

Hours of agents by kind of work:

| Work | Agents | Hours |
|---|---|---|
| Landmarks: 110 models in two halves (40), set on new ground (2), 72 compared with photographs (8), closed collision meshes (6), 35 more buildings (12) | 30 | 68 |
| Engine parts, hero, sound, skating, rules, enemy, interface | 29 | 45 |
| Rounds 1 to 5: the whole game beside photographs | 19 | 27 |
| Street life: 156 kinds of things, trams, cars, boats, people, trees, signs | 22 | 32 |
| City data and research | 9 | 30 |
| Round 6: map, memory, river, shops, rooms, ground, checks | 13 | 22 |
| House fronts | 7 | 17 |
| Photographs: search for free ones, 1,120 houses and three estates read, roofs and yards from the air, one restaurant | 23 | 17 |
| Single jobs, publishing | 9 | 3 |

## Looking back

What paid off, with the evidence:

1. **Contract first.** Data agents, engine agents and game agents began within an hour and their results fitted together, because the files between them had been written down before anybody started.
2. **A stand-in city.** The look, the hero and the skating were developed on four squares with simple rules while the real city was still being computed.
3. **A tool that takes pictures without a screen, in the first hour.** Every later decision about the look rests on it.
4. **Scripts instead of files.** Every model, every surface and every table is made by a script in git. Two restarts and a pause of three days cost time but no work.
5. **Somebody else checks.** The rounds in which an agent compared other people's work with photographs found the most faults (72 landmarks, houses, streets, famous views).

What was done too late or in the wrong order. The plan in [09_plan.md](09_plan.md) changes all of these:

1. **Heights of the ground.** Errors of five to seven metres at the foot of Castle Hill were found after hours of building on top of them. All landmarks had to be set again and the city packed again. Check heights against known facts before anything stands on them.
2. **The first link.** The person could play only after eleven hours of work. One square kilometre could have been online on the first evening, and the fault that ended version 1 after a minute would have been found then.
3. **The device.** That the person plays on a large tablet became known on the seventh day, through a crash. The memory of a tablet is the tightest limit of the whole project. Ask for the device in the first message.
4. **Photographs.** Which licences, which years, for what use: this was settled only on the seventh day, after more than a thousand photographs had been used for landmarks. It belongs into the first message too.
5. **Ordinary houses.** They fill nearly every picture, yet the first look at them beside photographs came in round 1. Their styles are right in only about half of the cases where the map says nothing.
6. **Well-known buildings below the rank of a landmark.** People look for the houses they know: a theatre, a café, a hotel. The first list of landmarks did not have them. They came on the last day.
7. **Too many agents at once.** The first two restarts of the machine came while about 25 agents were at work and its 16 GB of memory were full (whether that was the cause is not known). The usage limit of the account came after two and a half hours with about 25 agents. With nine or fewer there was neither until 28 December. On 2 January 2027 the machine restarted again, with about eight helpers beside a full pack of four processes.
