# The rules of the game

Pamacs skates through a city that has lost its colour. His tricks bring it back. This file describes the rules as they are built: how points
and paint work, what a task is, what happens when a district is finished, how the game begins and ends, and what the other parts of the game
can read. The design behind it stands in PLAN.md, the messages between the parts in ENGINE.md, the sources of all facts in sources/game.md.

| File | What it does |
|---|---|
| `web/src/game/score.js` | points, combos, the circles and the trail of colour, the pot |
| `web/src/game/districts.js` | the thirteen districts, places of respect, the wave when a district is finished |
| `web/src/game/missions.js` | offers, starts, watches and closes the tasks |
| `web/src/game/mission_steps.js` | the eight kinds of steps |
| `web/src/game/mission_marks.js` (`g.missionMarks`), `mission_shapes.js` | what is seen of a task in the world: hoops, strokes, blots, rails, rivals |
| `web/src/game/mission_rivals.js` | the vehicles of the races |
| `web/src/game/mission_end.js` | evening, last run, night |
| `web/src/core/save.js` | progress in the browser's storage |
| `pipeline/pack_game.py`, `pipeline/game/` | the data: outlines, places of respect, tasks, and the check of every task against the map |

## Points and combos

A combo is a row of moves without a longer pause. Each move brings the points that the skating gives it (`base` in the message `trick`).

- Every different move raises the multiplier by one, up to 10.
- The same move again brings a half of its points, then a third, a quarter and so on. It does not raise the multiplier.
- After a new move the combo stays open for 2.4 seconds of rolling, after a repeated one for 1.5 seconds, and for 0.12 seconds less for each move
  before it, down to 0.9 seconds. So a long row has to get quicker, and ends some day. This clock stands still in the air, on a rail and on one
  pair of wheels.
- What is done in the air is worth what the landing is worth: 40 % for the worst landing, 120 % for a perfect one.
- A fall, or a fall into the river, takes the open combo. Points that are already counted stay.

The reason for these rules is variety. Without the falling value of repeated moves one single move is the best answer to everything.

## Paint

The paint does not wait for the end of a combo. Every landing leaves its circle at once, so cause and effect are seen together.

| Event | Radius |
|---|---|
| landing after at least one move | 10 m + 1 m for each m/s into the ground + 3 m for each different move so far, at most 60 m |
| landing of a plain jump | 4 m + 0.7 m for each m/s into the ground; nothing below 2.5 m/s |
| end of a slide | the same as a landing, and 0.12 m more for each metre of the slide |
| rolling | a trail: 1.5 m and 0.07 m more for each m/s |
| one pair of wheels | a trail: 2.4 m and 0.08 m more for each m/s |
| sliding on a rail, riding on a wall | a trail of 5 m |
| gliding | drops of 1.6 m every 7 m |

**The pot** gives the points one use. 25,000 points fill it; a gate or a blot of a task gives a sixtieth. The next landing after a move pours a
full pot out: a flood of 75 m, and then for 25 seconds circles that are 1.35 times as large and a trail that is 2.2 times as wide.

The size of the pot was set with the real skating: a robot that jumps every three seconds and keeps its combos closes them at 15,000 to 48,000
points and fills the pot three times in four minutes. Most combos of a person will be far smaller. A move is worth 40 to 400 points.

## Places of respect

Memorials to people who were killed or fell, places of worship and cemeteries are quiet: no tasks begin there, no goals lie there, the enemy
does not go there, tricks give no points and leave no circles. One line says why, once for each place and at most every 45 seconds. Rolling
through still leaves the thin trail. There are 283 of them in the map: 207 places of worship, 58 memorials, 18 cemeteries.

## Districts

There are thirteen: I, II, III, V to XIV. Margaret Island belongs to XIII. The outlines share their borders, so every point of the city lies in
exactly one district or outside all of them. A district is finished when its three tasks are done. Then this happens:

| Seconds | What |
|---|---|
| 0 | last task done |
| 0 to 2.4 | the wave starts at the place of the player and runs to the border with 120 m/s or more, so that it needs at most 9 s |
| at least 1.1 | the camera shows the most beautiful place of the district from above, 1.3 s before the front of the wave arrives there |
| until 3.6 s after the front has passed | the picture stays, with the name of the district and how many are done; any key ends it and gives the control back at once |

The start of the wave is delayed or the picture comes later, depending on how far the place is, so the front is always seen crossing it.
From then on the enemy never comes into this district. While the last missing task of a district runs, the city around the place of the picture
is loaded in advance (`g.city.also`).

The state of the districts is not stored. It follows from the finished tasks. If the saved map of the paint was lost, finished
districts get their colour back when the game starts.

## Tasks

A task starts when Pamacs rolls into its mark, a ring of brush strokes on the ground with a run of colour above it, 4.5 m in radius. Marks are listed
within 400 m and announced when he comes within 70 m. A finished task keeps a thin mark; it starts again when somebody stops in it.

- **Leaving** is no failure. More than 260 m away from everything that belongs to the step for 6 seconds, and the task closes. Its mark stays.
- **Falling off** the way (more than 3.5 m below it for 4 seconds, not in a race): the sign of the task names the reset key, which brings Pamacs back up to the last place on the way.
- **A failed step** begins again after 1.3 seconds, and only this step. Every try is easier: 25 % more time, a fifth fewer things to do, a
  rival that is 8 % slower, a combo that stays open 0.8 s longer. After three failed tries the clock is gone. The enemy only has to leave after two.
- **The result** is the time from the start to the end: three stars up to the par time, two up to 1.3 times that, otherwise one. The best
  time and the best number of stars are kept.

### Kinds of steps

A step is an object in `missions.json` with `kind`, `text` and the fields of its kind. `time` (seconds) is allowed in all of them except `enemy`.

| Kind | Fields | Done when |
|---|---|---|
| `go` | `gates` [[x, y, z, yaw]], `path`, `r`, `up`, `strict`, `combo`, `speed` | all gates are reached in their order. A shortcut may leave out up to three gates, unless the step is `strict`, wants `speed` (m/s at each gate) or one `combo` from first to last. In such a combo every gate gives the clock of the combo its full time back |
| `tricks` | `area` [x, y, z, radius], `want` one of `jumps`, `tidy`, `moves`, `points`, `drop`, `group` + `n` | so many landings, clean landings with a move, different moves in one combo, points in one combo, metres of fall, moves of one group |
| `slide` | `lines`, `edge`, `metres`, `up`, `once` | so many metres on these lines, in all or in one go |
| `collect` | `spots`, `need`, `path` | so many blots are gathered; they hop behind Pamacs until the end of the task |
| `race` | `rival` {`path`, `speed`, `stops`, `wait`, `grip`, `push`, `name`, `vehicle`}, `goal`, `want` `beat` or `catch` | first at the goal, or within reach of the rival before it arrives |
| `paint` | `path`, `width`, `share` | 90 % of the street has colour; it is washed white at the start |
| `enemy` | `enemy`: a line for its walk | the Meszelő is full of colour |
| `find` | `at`, `near`, `r` | the place is found; the words get warmer, and after 45 s it shows itself |

Texts name keys as `{move}`, `{jump}`, `{grab}`, `{trick}`, `{grind}`, `{sprint}`; they become the names for the keyboard, the gamepad or the touch screen.

### The tasks

Par is the time in seconds that gives three stars.

| Id | Title | Place | Steps | Par |
|---|---|---|---|---|
| v1 | The Korzó | Dunakorzó | reach, show, show, slide | 60 |
| v2 | Tram 2 | Eötvös tér to Fővám tér | race | 131 |
| v3 | Váci utca | Fővám tér to Vörösmarty tér | gather, show | 125 |
| i1 | The western wall | Tóth Árpád sétány | reach, slide, reach | 100 |
| i2 | Seven towers | Halászbástya | gather, show | 83 |
| i3 | Faster than the Sikló | Szent György tér to Clark Ádám tér | race, show | 67 |
| ii1 | Down the hill of roses | Vérhalom tér to Margit híd | reach | 120 |
| ii2 | The current of Ganz | Millenáris park | reach, show, show | 75 |
| ii3 | Sunflower street | Napraforgó utca | paint, show | 62 |
| iii1 | Between the pillars | Szentendrei út | reach, reach | 62 |
| iii2 | Under umbrellas | Fő tér, Óbuda | find, show, show | 70 |
| iii3 | The house as long as a village | Faluház | enemy | 87 |
| vi1 | A show in three acts | Nagymező utca | show, show, show | 53 |
| vi2 | The small underground | Opera to Hősök tere | race | 169 |
| vi3 | Half a circus | Kodály körönd | reach, reach | 50 |
| vii1 | Painted walls | Erzsébetváros | gather | 114 |
| vii2 | Ruin bars by day | Kazinczy utca | paint, show | 64 |
| vii3 | The busiest tram | Blaha Lujza tér to Oktogon | race | 109 |
| viii1 | A garden made of music | Múzeumkert | gather, show | 59 |
| viii2 | The new promenade | Corvin sétány | reach, show, reach | 60 |
| viii3 | The eastern station | Baross tér | enemy | 87 |
| ix1 | The whale on the bank | Bálna | reach, slide, reach | 107 |
| ix2 | Tables on the street | Ráday utca | paint, reach | 94 |
| ix3 | The sunken theatre | Bajor Gizi park | gather, show, reach | 85 |
| x1 | Against Nuvolari | Népliget | race | 123 |
| x2 | Traffic school | KRESZ-park, Óhegy park | reach, show, show | 58 |
| x3 | The old main road | Kőrösi Csoma sétány | enemy | 87 |
| xi1 | The silver rivet | Szabadság híd | reach, reach, reach | 56 |
| xi2 | The bottomless lake | Feneketlen-tó | gather, reach | 99 |
| xi3 | To the end of the dam | Kopaszi-gát | reach, show | 78 |
| xii1 | The cogwheel railway | Adonis utca to Városmajor | race | 160 |
| xii2 | The highest point | Erzsébet-kilátó | reach, reach | 229 |
| xii3 | Casta diva | Normafa | gather | 60 |
| xiii1 | The island of hares | Margitsziget | reach | 144 |
| xiii2 | Modern times | Szent István park | gather, show, show | 67 |
| xiii3 | The market ship | Lehel Csarnok | enemy | 87 |
| xiv1 | The bent roof | Néprajzi Múzeum | reach, show, reach | 59 |
| xiv2 | Warm water | Városligeti-tó | gather, show | 70 |
| xiv3 | A lap of honour | Puskás Aréna | reach | 95 |
| last | Last run | Citadella to the Danube | reach, reach | 81 |

## What is seen of a task

- A **gate** is a hoop of brush strokes in the colour of the district. The next one is bright and turns slowly. The goal is a double hoop with a run of colour above it.
- **Strokes** on the street lead along the way for the next 150 metres. A wave runs along them in the direction of travel. When the next gate lies
  behind Pamacs, they lead back to it.
- A dashed circle shows where tricks count. **Blots** of paint hop in place. Lines to slide on are drawn as a rail with posts, a ledge, or a painted edge.
- **Rivals** are simple bodies in the right size and colour: a yellow tram (short, or long for lines 4 and 6), the small underground, the cogwheel train, the car of
  the Sikló, a racing car of 1936. They run on the real tracks, except for the underground, which runs above its tunnel. A tram gains and loses 1.6 m/s²
  and waits at its stops.

## The first minutes

A new game begins on the Danube Promenade, in the task "The Korzó", with the river, the castle and the Chain Bridge in view.

1. "Hold W and roll along the river. What Pamacs touches gets its colour back." The trail begins with the first metre. The gate stands after 48 metres.
2. "Jump with Space. The landing makes a splash of colour."
3. "Now press K while you fly. A trick makes the splash larger."
4. "Jump at the railing beside the tram and hold L. Slide 12 metres."

There is never more than one line of text. The scripted player finishes in 13 seconds; it makes no mistakes and reads nothing. Whether a person makes
the first circle within 20 seconds and the first task within a minute has to be tried with people.

## The end

After the thirteenth district the camera looks from Gellért Hill over the river to the Chain Bridge while evening falls: the clock runs to 20:36 in 12 seconds.
Then the last run begins below the Citadella and leads down to the river and onto Szabadság híd. During the run it gets dark, until 21:42. At the middle of the bridge
the camera shows the river with its lights, one more wave runs over the whole map, also over the parts outside the thirteen districts, and the credits open.
The city stays open and real after that. The last run can be done again like every other task.

## Saving

`g.save` keeps values as JSON in `localStorage` under `pamacs.<key>`: `score`, `missions` (results), `hushed` (places of respect that were explained), `place`
(where he skated last), what the interface stores, and the painted map under `pamacs.paint`, which `paint.js` writes itself. Changes are written
after two seconds, when the page is hidden, and the map when Pamacs stands still.

- When the browser refuses storage, or it is full, the game says so once and goes on.
- Two tabs: the one that wrote last goes on; the other one hears it (`storage` event), stops saving and says so. Before, each overwrote the tasks of the other.
- `pamacs.version` is 1. A saved game of another version, or one that cannot be read, is never overwritten. The game says so once and saves
  nothing until the player clears it.
- `clear()` starts everything from the beginning and sends the message `save {what: 'cleared'}`.

## What other parts can read and call

This adds to the table in ENGINE.md.

| Object | What |
|---|---|
| `g.score` | `refresh()` gives the running combo its full time back; `points`, `best`, `combo` null or {points, mult, moves, left}; `pot` 0..1, `full`; `wide` seconds left of the broad brush, `brush` its factor |
| `g.districts` | `list`, `at(x, z)`, `count`; `of(taskId)` index of a district; `respect(x, z)` null or {name, kind}; `open(x, z)` may the enemy be here; `hush([x, y, z])` says why a place is quiet; `show` not null while the wave runs |
| `g.missions` | `list` of the 39, `all` with the last run, `count` of finished ones, `results` {id: {time, grade, n}}; `offers` marks within 400 m; `next` the nearest open task; `last` {id, time, grade, best, first, fact} for the card after a task; `start(id)`, `cancel()`, `travel(id)` puts Pamacs on the mark of a task |
| `g.missions.active` | null or {id, title, place, steps, step, kind, text, hint, target, count, total, unit, left, rival}; `unit` is the word for what is counted (hoops, blots, m, moves ...), `rival` has `name` and `rest`, the metres it still has to go; `hint` is a second, shorter line that changes while one plays, for example "Warm." or "8 of 11 m/s. Come back faster." |
| `g.missionMarks` | draws what is seen of the tasks. Not to be mixed up with `g.marks`, the paint on the ground (`world/marks.js`) |
| `g.end` | `scene` null, `'evening'`, `'wait'`, `'night'` |

| Message | Data |
|---|---|
| `pot` | {what: `'full'`, `'poured'`, pos, radius} |
| `mission` | {id, what: `'offer'`, `'start'`, `'step'`, `'failed'`, `'done'`} |
| `district` | {index, what: `'enter'`, `'task'`, `'real'`, `'shown'`} |
| `pickup` | {pos, what: `'gate'`, `'blot'`} |
| `save` | {what: `'cleared'`} |

The rules need from the others: `g.player`, `g.skate.place`, `g.skate.hold`, `g.chase.shot`, `g.paint.splat`, `erase`, `at`, `wave`, `g.enemy.call`, `dismiss`, `colour`, `g.edges.add`, `remove`,
`g.ui.say`, `open`, `g.solid.heightAt`, `g.city.also`, and the messages `trick`, `land`, `grindEnd`, `bail`, `splash`, `enemy`, `mode`. `g.chase.shot()` has to answer with a promise that is kept when the picture is over, also when a
key ended it.

## The data

    cd pipeline
    python game/osm.py          BUILD/game/osm.pkl: streets, tracks, areas and names from the map (about two minutes, 1.3 GB)
    python game/districts.py    BUILD/game/districts.json: outlines, simplified to about 10 m
    python game/respect.py      BUILD/game/respect.json
    python pack_game.py         checks all tasks and writes web/data/game/{districts,respect,missions}.json (160 kB)
    python pack_game.py --only v1 xi2     the same, but checks only these tasks
    python pack_game.py --out DIR         writes there instead; needed in a git worktree, which reads the data of the main checkout and must not overwrite them
    python game/tasks.py --draw v1 --out DIR    draws a task on the map, to look at it

The tasks are written in `game/tasks.py` with the small words of `game/author.py`. Places are named by map coordinates or by names in the map, and every way is a route
along streets and paths of OpenStreetMap, so nobody has to type a line by hand. Times come from a player who only holds "forward"; a limit is 1.25 times as long as his ride, and 4 s more.

Heights are those of the packed city (`Terrain` in `packlib.py`, `decks.py` for bridges). `with over():` says that the places inside lie on the bridge that covers them, `with over("ethnography_museum"):` that they lie
on the roof of this landmark; its height is read from the body that the game collides with. Run `pack_game.py` again when the terrain, the bridges or that roof change.

`game/check.py` looks at every task before it is packed. Nothing is written when one of these is true:

- a start, gate, blot or area lies in a house, in water or in a place of respect, or cannot be reached from the start. Reachable means: connected over free ground in a grid of
  one metre around the task. Houses count as solid even where the real one has a gateway;
- a way runs through houses, a place is more than 25 m from every street or path, or the task lies in another district than it says;
- a rival is faster than its real model, or needs less than 90 % or more than 112 % of the time of a player who only holds "forward" (above 103 % only where the way is full of things);
- a time limit is too short, there is less to gather or to slide on than is asked for, or a shortcut could end a lap at its start;
- a text is too long, has no full stop, or names an unknown key; two marks are closer than 45 m.

Slopes are printed as notes and do not stop anything, because the terrain was still being rebuilt.

## Tests

`node --test tests/score.test.mjs tests/districts.test.mjs tests/missions.test.mjs tests/missions_data.test.mjs` runs 58 tests in about a minute on the busy machine.

`tests/missions_stage.mjs` holds small stand-ins for the skating, the paint, the enemy, the camera and the interface. They keep to ENGINE.md. A scripted player acts through the same messages as the real
skating. The tests win and lose every kind of step, save and load, refuse storage, break the version, finish a district and look at the wave, and finish the whole game.

`tests/missions_data.test.mjs` plays the real data: all 40 tasks are won at the first try by a slow player (8.5 m/s, 10 m/s in races, slower uphill as in the movement table), within 1.45 times the par time;
the rivals need the time that was planned for them; and the game goes from the first task to the end and survives a reload.

`node tests/missions_play.mjs v1 i1` lets a robot play tasks with the real skating, camera, enemy and collision data of the city and of the landmarks, still without a browser. It needs the
packed regions of the city (`DATA_DIR=/home/user/budapest-build/web2`); `--all` plays all 40, `VERBOSE=1` prints every second.
The robot rides like a careful beginner in the simple mode. It finds its ways with `tests/missions_way.mjs`: a search over the real ground in cells of one metre, which knows walls, water, steps and bridges,
and since 26 December also lamps, benches, parked cars, fences and trees (`tests/street_world.mjs`).

`node tests/play_page.mjs tests/play_ride.mjs /tmp/ride --size 480x270 --tier low --fps 30` skates through the real page for four minutes with everything in it: streets, traffic, people, trams and the enemy who comes
on his own. Any error ends it, and after each minute it prints the memory. Run it after every change that concerns more than one part.

A scene of `play_page.mjs` can also be played as a visitor plays it: `hands` are clicks, or touches of real fingers on a page with `touch`, on named things of the page, and `tests/play_hands.mjs` has a player
who only knows what the screen shows: he presses the keys of the hints, rides to the sign and does the moves that the sentence of the task names. `task(id)` makes a scene of one task with a picture at its start, in the
middle and when it is done. He is no good skater and gets stuck at benches; that is wanted.
With `--url http://127.0.0.1:8391/` the same plan is played on a release that a plain static server shows (`python3 -m http.server`); a file that is missing there is an error.

`node tests/missions_play.mjs --reach --all` does not play. It asks for every place of every task whether there is a way over the real ground from the place before, how long it is, and whether the ground lies more than
1.5 m beside the height in the data, and it names places that lie in water. This is the check to run after each packing of the city.

On the city of 26 December, with the landmarks and everything that stands in the streets, all places of all 40 tasks are reached. The robot jumps over gates and fences up to 1.3 m. `--reach` also names marks that
lie in a bench, a bus stop or a parked car. On the city of 2 January 2027 five of them lay in parked cars, which are placed anew in each packing. Since then `pack_game.py` runs before `pack_props.py`, and that step
parks no car within 1 m of a start, a gate or a blot (`task_places()`), so none is left.

Seconds of the robot / par time on that city, all 40 won. The seconds of tasks that failed first include the lost tries. The robot tries no short cuts and rides slowly round corners, so a player who knows his way is
faster; it makes its combos at once, so in tasks of tricks (vi1, iii2, x2) a beginner is slower:

v1 12/60, v2 107/131, v3 129/125, i1 129/100, i2 88/84, i3 99/66, ii1 127/120, ii2 77/75, ii3 58/62, iii1 67/62, iii2 22/70, iii3 71/87, vi1 17/53, vi2 121/168, vi3 82/50, vii1 140/114, vii2 45/64, vii3 85/109, viii1 78/59, viii2 99/60, viii3 62/87, ix1 98/107, ix2 104/94, ix3 104/87, x1 118/123, x2 37/58, x3 55/87, xi1 80/56, xi2 148/117, xi3 75/78, xii1 159/154, xii2 290/232, xii3 61/60, xiii1 118/144, xiii2 61/67, xiii3 68/87, xiv1 79/59, xiv2 89/70, xiv3 75/95, last 98/80

iii3, viii3, x3 and xiii3 were won against the real enemy. Two tasks failed once before they were won (i3 against the Sikló, viii2).

`tests/missions_marks/stage.html` shows the marks and the rivals on a bare stage, without the city and with little memory; the command for the pictures stands at its top.

Measured with the scripted player:

| What | Value |
|---|---|
| score, districts, missions, marks and end together | 0.11 to 0.12 ms per frame on average, 0.14 to 0.19 ms in the most expensive task (Node, machine with a load of 47 to 75 on 4 cores) |
| rivals, seconds in the game / planned | tram 2: 157.8 / 158, Sikló 49.2 / 49, small underground 215.4 / 216, tram 4 and 6: 135.9 / 136, Nuvolari 155.9 / 156, cogwheel train 153.4 / 154 |
| slowest and fastest task for the scripted player | xii2 249 s; the four tasks with the enemy 3 s, because the stand-in for the enemy does not fight back |

## What was tried and changed

- A lap that ends where it begins could be finished in no time, because later gates were allowed to count from the start. Now a shortcut can leave out three gates at most, and
  the check looks for laps that are too short for this.
- The goal of the lap against Nuvolari (x1) lies 18 m behind the start, so whoever turned round won at once. The goal of a race counts only for a player who has been at least 0.7 times as far away from it as the way leads.
- The strokes on the street led forward even when a gate had been missed. Now they lead back to it. The scripted player lost 74 seconds this way in "Tables on the street".
- The strokes on the street and round the mark of a task were so narrow that the first pictures showed almost nothing of them. They are twice as wide now. The same pictures showed that the bodies of the trams, the blots and half
  of the bars were turned inside out; a test looks after this now.
- One combo from gate to gate over 130 m could only be won by somebody who knows many moves, because the time between two moves gets shorter. So a gate gives the full time back.
- A step that wants a combo of a certain size counts only when Pamacs is back on the ground. Otherwise a fall on the landing would not matter.
- Several of the first routes ran through houses or water (ii2, ix1, xi1 and the last run), and one blot was walled in (vii1). The check found them; the routes were changed.
- The lake of the packed city reaches up to 7 m farther than on the map. The round of the bottomless lake (xi2) went through the water in ten places, and the robot could not finish it. The way keeps 8 m from the lake now and goes
  round the restaurant on the shore (`past=` in `shore()`).
- The views for the picture from above were first set by eye, and some pointed up to 130 m beside their building. Now they are found by the names in the map, and none of them stands in a house.
- "Paint" was first timed like a ride along the street. Painting takes 1.6 to 2 times as long, because one has to jump on the way, so the par times were raised.

## Open points

- Nobody has played the tasks by hand yet. The par times rest on the movement table, the scripted player and the robot. The wish was 1.5 to 4 minutes for a task; the short ones have a par of 50 to 60 s.
- The vehicles of the races are simple bodies. When the traffic has its own models, `mission_rivals.js` can use them.
- The marks have been seen on the bare stage, and in the city only in two tasks (v1, vi3) by day.
- `check.py` prints a note for every way that lies on the side of a slope or is steep. What is left: the quay beside the Bálna (ix1), the path at the lake of Vajdahunyad (xiv2), the ramps of Szabadság híd (xi1, last run).
  The way search reaches all their gates.
