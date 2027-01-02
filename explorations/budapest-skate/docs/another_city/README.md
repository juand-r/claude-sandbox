# The same game for another city: start here

This folder is the record of how "Pamacs: skate through Budapest" was made, written so that an AI that was not there can make the same game for another city, alone or nearly alone.

The game: the whole of a real city, true to scale, with its houses, landmarks, streets, trees, trams, people and shops, in a web page. The city is a pencil drawing at first; a dog on inline skates turns it real by doing tricks. One can also walk or fly through it at any hour, day and weather. It runs in an ordinary browser, needs no server program and no library, and weighs about 237 MB in all, of which about 8 MB are loaded before one can start.

You do not start from nothing. The engine, the game, the tools and most of the scripts that turn open data into a city are in this repository and work for any city. What you have to make anew is what gives a city its face: the styles of its houses, its landmarks, its street furniture and vehicles, its words on signs, its tasks. This record says which is which, down to file and line.

## If you are the person who wants another city

Give an AI access to this repository and this message, with your own answers in the brackets:

> On the branch `claude/gallant-galileo-egxsnh` of this repository is a finished game in `explorations/budapest-skate`. Make the same game for [city]. Read `docs/another_city/README.md` first and follow the plan in `09_plan.md`. The area is [for example: the city without its suburbs; at most about 230 km2]. I will play it on [computer, tablet, phone: which model]. Publish it at [a private link]. You may use [so many helpers, so many tokens, until this date]. Send me the questions you have in one message at the start; after that work on your own and show me the first square kilometre as soon as it can be opened.

Before you start it, prepare three things:

- **The branch.** On 2 January 2027 the game was only on the branch named in the message, not on `main`. If it has been merged since, leave the branch out.
- **The network.** The AI has to load the map, heights, timetable and textures. If it works in a container that lets only chosen addresses through, allow the hosts of [03_data.md](03_data.md), section 1. It cannot open them itself.
- **The machine.** Budapest was made on 4 cores and 16 GB of memory. One city needs about 25 GB of disk: 8 for the sources, 8 for the results, the rest free while packing. Less memory will not do.

The questions that will come back are in [09_plan.md](09_plan.md), phase 0. Ten places in the city that you know well are the most useful thing you can add: a café, a corner, the house where a friend lives. They show faults that no test finds.

## If you are the AI

Read in this order. Do not read everything at once: documents 03 to 08 are for the moment when you need them.

| Read | When | What it gives you |
|---|---|---|
| This page | now | the rules and the map of the repository |
| [09_plan.md](09_plan.md) | now | what to do, phase by phase, with briefs for your helpers and conditions for being finished |
| [02_method.md](02_method.md) | before you start helpers | how to brief them, how many, what went wrong and why, how to talk with the person |
| [03_data.md](03_data.md) | first hour | which sources exist for your city, a script that says how good its map is, licences |
| [04_pipeline.md](04_pipeline.md) | first hours | the numbers that define a city, every step from the sources to the packed game, everything in the scripts that is only true for Budapest |
| [05_houses_landmarks.md](05_houses_landmarks.md) | when the houses stand | how to find the styles of a city, how one landmark is made |
| [06_streets_life.md](06_streets_life.md) | when the ground stands | pavements, water, street things, transport, people, trees, shops |
| [07_engine_game.md](07_engine_game.md) | when you touch the program | what the engine knows about the city, limits of memory and speed, the game itself |
| [08_checks_publishing.md](08_checks_publishing.md) | from the first picture on | how to see that something is right, conditions for publishing, how to publish |
| [01_story.md](01_story.md) | when you wonder how long things take | the course of the project, what it cost, what came too late |
| [briefs/](briefs/) | when you write briefs | the original briefs of the first day and of the rounds with photographs; later ones are in [../handover/](../handover/) |

Three marks are used in all documents:

- **KEEP**: works for any city as it is.
- **VALUE**: change a number, a name or a table. The document says which file and line.
- **NEW**: has to be researched, written or modelled anew.

Line numbers are those of 28 December 2026, in 03 and 04 those of 2 January 2027. If a line does not fit any more, search for the name that stands beside it.

## State of this record

Written on 28 and 29 December 2026 by the AI that led the work and seven helpers, from the code, the logs and the reports. Work on it ended early, because the allowance was running out. What that means for you:

- **Every document went to a second reader**, who compared it with the code, the logs and the packed city: 05 to 08 on 29 December, 01 to 04, 09 and this page on 2 January 2027. What these readers could not settle is in [open_points.md](open_points.md). If a number or a line does not fit, believe the code.
- **Nobody has yet begun a city with this record alone.** The writers tried single scripts on Porto; the whole chain from nothing has never run in one piece. This is the weakest part of the record: expect repairs in phases 1 and 2.

The missing check is `cold` in [briefs/check_the_record.js](briefs/check_the_record.js): an AI that begins Prague with nothing but this folder. Its paths belong to the old machine. The person wants to test the record later: do not start it without being asked.

## Ten rules that cost us the most to learn

1. **Settle everything with the person in one message at the start.** Area, device, licences of photographs, where it is published, how much it may cost.
2. **One square kilometre online on the first day.** It finds the faults of the whole chain, and the person sees where it is going.
3. **Prove the heights of the ground before anything stands on them.** Everything has to be made again when they change.
4. **Write the contract between the parts before you start helpers,** and give every file one owner.
5. **Compare with photographs from the same spot,** and let somebody do it who did not build the thing.
6. **Ordinary houses fill nearly every picture.** Their style matters more than the tenth landmark.
7. **Everything is made by a script in git.** What was done by hand is lost with the machine.
8. **Not more than about nine helpers at once,** and not more than three heavy programs.
9. **Memory of a tablet is the tightest limit.** Count textures from the beginning.
10. **Say what you do not know.** There was no graphics card, no tablet and no ear here: speed, the touch of glass and the sound were never tried by us, and the person was told so each time.

## Map of the repository

| Folder | What is in it |
|---|---|
| `web/` | the game: `index.html`, `src/core` (graphics layer, loading, settings), `src/render` (light, sky, water, pencil look), `src/world` (houses, ground, trees, traffic, people), `src/game` (hero, skating, enemy, tasks), `src/ui`, `src/audio`. `web/data` is made by the pipeline and is not in git. |
| `pipeline/` | Python scripts from the sources to the packed city; `landmarks/` one script per building, `kit/` the parts they are built from, `modules/` pieces of house fronts, `props/` street things, `vehicles/`, `people/`, `trees/`, `rooms/`, `game/` tasks |
| `tools/` | picture without a screen, server, release, speed and memory counts, trailer |
| `tests/` | tests of the program, of the packed city and of the pages |
| `docs/` | one document per area (list in [../../README.md](../../README.md)), `sources/` where everything comes from, `handover/` briefs and reports of the teams, `another_city/` this record |

## Words

| Word | Meaning |
|---|---|
| lead, agent, run | the AI that joins everything; a helper with a written brief; a group of helpers started together |
| RAW, BUILD | folder of the downloaded sources; folder of the results between the steps (both outside git) |
| core, outer area | the part of the city where one can skate; the ring around it that is only seen from afar |
| region, tile | square of 1,024 m, the unit of packing and loading; a sixteenth of it, 256 m |
| packing | turning the results in BUILD into the small files that the browser loads |
| tier | one of the levels of quality of the picture: low, medium, high, ultra; tablets start at low |
| level 0, 1, 2 | the same model with fewer triangles for greater distance |
| piece | a ready part of a house front, for example a window with its frame |
| style | the family a house belongs to, such as an apartment house of 1890 or a panel block of 1975; it decides which pieces are used |
| landmark | a building with a model of its own |
| place of its own | a shop or restaurant whose front and room follow the real one |
