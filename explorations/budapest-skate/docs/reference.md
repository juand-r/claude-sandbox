# Reference study: "Off the Page" (Vancouver), and what it means for Pamacs

Written on 23 December 2026 for everyone who builds Pamacs.

The request says "exactly that, but for Budapest". This document says what "that" is: the rules, the movement, the
free walk, the interface, the picture and the sound of Dan Luu's browser game. It then says where that game is weak,
and what ours should do within 24 hours.

Ideas, rules and numbers are described in my own words. No code, text, picture or name was taken over, except the
title and the author, which we need for the credit. Section 10 lists what ours must keep away from.

## How to read this

Marks say how I know a statement about the reference. A mark at the head of a section or a list holds for all of it.

| Mark | Meaning |
|---|---|
| C | read in the code or data of the game, with the short file name; section 11.3 gives strings to search for |
| M | measured: I ran the game's own physics or scoring program without a browser and read the numbers |
| V | seen in the author's video, with the second |
| S | seen in a picture of my own run, with the file name |
| A | said by the author in his post |
| R | said by readers under the post |

Two labels separate opinions from facts. "Reading" starts my interpretation. "For ours" starts a recommendation.
Everything else in sections 2 to 7 is an observation.

Section 11 gives the full file names, the sources and the limits of the study. The page was still changing on the day
I copied it. All of this describes the copy of 22 December 2026, 23:03 UTC.

## 1. The short version

What the reference is:

1. **Two programs share one city.** One is a trick game with an end. The other is a free walk and flight. The city is
   about 4.7 by 4.9 km. The author counts more than 6,000 buildings.
2. **One rule carries the game.** The city is a pencil drawing, and every trick that is landed turns a circle around
   it into the real city. A simple trick paints a circle of 18 m radius, the best combination one of 60 m.
3. **38 short goals in six chapters.** One key is enough for all of them. Nothing can be lost for good. There is no
   health.
4. **Five drawing tools are the enemies.** They rub out what the player has painted. Each is beaten in its own way.
5. **The movement is quick, forgiving and weightless.** He turns by 90 degrees in 0.37 s without losing speed. A hill
   of 30 percent and a fall from 100 m cost him no speed. At cruise speed he runs 26 m up a wall. A reader wrote that
   there is no real weight. These numbers say the same.
6. **The picture is expensive.** The author says that it feels bad on an M1 Pro and uses too much memory for an
   iPhone. On our build machine, which has no graphics card, the game did not open within 2.5 GB of memory.
7. **The streets are empty of people.** This is a switch in the code, not an accident.
8. **Readers liked two things most:** going indoors and riding up walls. This is a small sample of about 30 comments.

What ours should make of it, in this order:

1. **Speed.** Play within seconds, and a steady frame rate on built-in graphics. This is the plainest way to be
   better.
2. **A goal that is always in sight, and an end.** Thirteen districts, three tasks each. A finished district turns
   real as a whole, in one wave that can be seen from far away.
3. **Weight.** Hills, ground and falls must matter. Section 8.3 gives numbers to aim for and to test against.
4. **Keep what works.** One key is enough, nothing is lost for good, and the first circle of colour comes within
   seconds.
5. **Be ourselves.** Their first enemy is an eraser too. Ours needs its own shape and behaviour.

## 2. The game

### 2.1 The rule

The whole city starts as a pencil drawing. The start page says this in one line (S none4_start.png). When the player
lands a trick, a circle around the landing place turns into the realistic city. The aim is to bring the city back, one
goal after the other.

The border between drawing and colour is wavy and moves. At one street corner a brick house fills with colour from the
pavement upwards while the skater is still in the air (V 26.8 to 27.6 s).

The sky, the land around the city and the harbour are separate layers. Each fades from drawing to colour as a whole,
in about 4 seconds (C goals, C real).

### 2.2 The chapters

The goals are stored inside the game's main program. I read the table out of it (C skate.wasm, `chapters_row`). It has
40 rows. Two of them have no start in this version, so 38 goals are offered. Goals that share a step number are open
at the same time, and the player may choose.

| Chapter | What one does | Enemy | What comes back at the end |
|---|---|---|---|
| 1, the start street | 1.0 five short tasks on one street; 1.1 jump from a roof with a view of the harbour; 1.2 eight places high up on the blocks around; 1.3 follow a guide light down to the beach; 1.4 race it home; 1.5 four goals side by side: hidden courtyards, a street won by slides, a line over a wall and a roof and off the edge, one very long combo; 1.6 five sails at the harbour, and beside it the only optional goal, ten hidden lights | 1.7 a small piece of the eraser | the start street and the harbour |
| 2, the beach | 2.0 chase a runaway light along the trolley wires; 2.1 four side by side: collect jellyfish on the way and lead them into the aquarium, a street won by two combos, nine lamps in one combo, two shy lights | 2.3 the eraser | 2.4 seventeen ships in the bay |
| 3, the seawall | 3.0 a combo of 200 m along a marina; 3.1 carry a flame across town before nine; 3.2 a street won by speed | 3.3 the ruler | 3.4 the far shore, in seven pieces |
| 4, the long street | 4.0 five tricks down a hill; 4.1 a small eraser again; 4.2 by rail to the top of a dome; 4.3 weather vanes that blow the dust away | 4.4 the blotter | 4.5 five mountains |
| 5, the roofs | 5.0 chase crows over the roofs; 5.1 three side by side: a shopping street by its walls and windows, the same street from above, roof to roof by wall, cable and jump; 5.2 letters on the roofs of a train | 5.3 the set square | the roofs stay real |
| 6, the drawing itself | no tasks before the last enemy | 6.0 the pair of compasses | 6.1 one long run down to the sea |

The two rows without a start are 2.2, a flight from a wave of pencil, and 5.4, whose name is empty.

Reading: the rhythm is good. A few short tasks come first, then an enemy, then a piece of the horizon that comes back
and can be seen from everywhere. The last step is the real reward, more than the points.

### 2.3 What a task looks like

Tasks wait at glowing rings. The code knows eight kinds (C tasks): two different tricks at once, through a window,
slide to the end of a rail, up a wall and jump off, one combo from ring to ring, onto an awning, hold the trick key
and let go in time, and jump over a bench. In the simple mode a task that asks for tricks accepts any trick.

Eight of the longer goals have a target time between 125 and 190 seconds (C tasks, `par`). Two of the eight are not
offered.

### 2.4 How painting spreads

I ran the painting program of the game with combinations of different size (M, C skate.wasm, `spread_done`). A
combination, or combo, is a row of moves without a break. The game gives it a size between 0 and 1.

| Size of the combo | Radius of the circle | Example |
|---|---|---|
| 0.02 | 15.2 m | |
| 0.06 | 15.7 m | climbing onto a roof |
| 0.12 | 16.6 m | jump with one trick, untidy landing |
| 0.22 | about 18 m | jump with one trick |
| 0.28 | about 19.5 m | the same with a perfect landing |
| 0.5 | 25.5 m | |
| 0.7 | 34.2 m | |
| 0.9 | 54.2 m | |
| 1.0 | 60.0 m | the largest circle |

Four rules follow from the measurements. A jump without a trick is no combo and paints nothing. A combo that ends in a
fall paints nothing. Speed does not change the radius. The same combo repeated paints the same circle again.

Some goals paint more (C goals): the trail of the guide light 18 m, a hidden light 13 or 20 m, a place on the blocks
around the start 45 m, each ship 170 m, the hill around the dome 190 m, each piece of the far shore 430 m.

Reading: most of the city stays a drawing. By my calculation the map of about 23 km2 would need about 22,000 simple
landings. The game never asks for that. It asks for chosen streets, and gives back the horizon as a whole.

### 2.5 The enemies

The enemies are drawing tools of giant size (C chapters, C said, C skate.wasm, functions that begin with `rivals_`).
What they do is taken from their short texts. I have not seen them move, except for one scene of the last one.

| Tool | What it does | How it is beaten |
|---|---|---|
| Eraser | drives around a block in lanes and rubs it out | combos landed near it or in its way break the lane and wear it down; more tricks wear it down faster |
| A small piece of it | rubs out part of a street | any combo of 150 points or more within 45 m |
| Ruler | flattens a long street into lines | jump on it and slide far along its edge until it snaps |
| Ink blotter | soaks up the colour of streets | one big combo right in front of it; it stops, then falls |
| Set square | takes the colour back from the roofs | up its long side and off the top, twice, and land |
| Pair of compasses | the last opponent; its arcs cut the world and open houses | combos near its needle at three places, a slide up its leg, a jump from a roof |

They share the same fair rules (C chapters):

- Before an enemy comes, its street is painted real, so there is something to lose.
- A camera shot of 2.6 s shows it.
- The longer it takes, the easier it gets. In the end any trick near it counts (C tasks, `fussy`).
- An enemy that the player does not reach for 60 s is passed (`kn = 60`), and so is one that was missed twice (`wn =
  2`).
- One good combo brings back what it took.

The strongest picture of the whole video belongs to the last enemy. A house front turns into a drawing, then into
paper, and folds down like a page within half a second. Behind it one sees the rooms of three floors (V 38.5 to 41.4
s). The legs of the compasses stand in the street right after that (V 42 to 44 s).

### 2.6 Points and combos

I ran the scoring program as well (M, C skate.wasm, `tally_move`).

| Group | Points |
|---|---|
| In the air | jump 10, spin 80, flip 60, grab 60, long jump 160, roof to roof 220, big drop 140, late landing 90 |
| Slides | rail 60, kerb 30, ledge 50, bench 40, awning 110, wire 140, train track 150, bridge 130 |
| Walls and roofs | wall ride 70, wall climb 60, corner 130, onto a roof 150 |
| Glass | through a window 120, in and out again 120, several windows in one flight 90 |
| On the ground | power slide 40, one skate 30, backward 40, turn on the spot 50, near miss 90, vault 45, spin on one hand 40 |

Each different move raises the multiplier: 1.0, 1.8, 2.8, 3.8, 5.0, 6.2, 7.3 and 8.0 for eight different moves. The
same move again pays 60, then 30, then 15 percent, then nothing, and does not raise the multiplier.

The landing decides what is paid. Normal pays all, perfect one and a half times, untidy half, sideways or a bump one
fifth, water or a fall nothing.

I found nothing that can be bought or opened with points.

In one of my runs I pressed only the forward key. The counter stood at 2,487 points afterwards (S ui_playui_back.png).
The page ran slowly, so I do not know how long the key was down for the game.

Reading: variety pays, which is right. But points come for free and lead to nothing. This explains part of the
question "where is the fun" below the post.

### 2.7 Losing, help and ease

There is no health and no end by failure. Every goal has a second, easier version after a failed try (C goals). A
player who is stuck for 9 seconds, or who has fallen far away, is put back on the street (C shapes). One key brings
him back at any time.

### 2.8 Saving, collecting, characters

The state is saved in the browser (C game, `skate-save`). The menu has a card for each chapter with the share that is
done, the time, the best combo and the points. The ten hidden lights are the only thing to collect that I found. There
are three characters to choose from, and they all skate alike (S none4_start.png, C shapes).

### 2.9 The first minutes

The game teaches four things, one after the other (C tasks): skate and steer, jump onto a glowing rail, jump and press
the trick key, and go straight at a wall and keep going. Each step is one short sentence with the keys drawn as keys.
Each exists in a version for keyboard, pad and touch (S ui_playui_back.png).

### 2.10 Length and ending

The length is not stated anywhere. My estimate is 1.5 to 2.5 hours: 38 goals of about 1.5 to 3 minutes, plus the ways
between them. Nobody has timed it.

The game ends with the compasses and then one long run from the roofs to the sea. I did not see what the page shows
after that.

### 2.11 An older game is hidden behind it

The address `?skate=all` opens an earlier version (C shapes). It has 17 districts with crews, duels, signs, secrets,
six characters and ranks. It takes points away for tricks at memorials, places of worship, burial places and
Indigenous art.

Reading: the author built the open, collecting kind of game first and then replaced it by a guided one with chapters.
That is a useful hint for us. A large city with things strewn over it was not enough.

## 3. Movement

### 3.1 Controls

Read from the code (C shapes, C input) and seen on the screen (S none4_keys.png).

| Action | Keyboard and mouse | Pad | Touch |
|---|---|---|---|
| Skate and steer | W A S D or arrows | left stick | a stick appears under the left thumb |
| Look | mouse | right stick | drag on the right side |
| Jump, longer when held | Space | A | button |
| Faster; twice for a boost | Shift | RT | button |
| Trick | F or right mouse button | X | button, with a slide for the direction |
| Style move | G or middle mouse button | Y | button |
| Spin | Q and E | LB and RB | button |
| Brake | X or Ctrl | B | button |
| Back to the street | R | LB and RB together | |
| View from the eyes | V | | button |
| Finish the combo | J | | |
| Menu | Esc, O or M | menu key | button |

The simple mode is the default. One key does the trick that fits the moment, and the landing is automatic. In the
advanced mode the player picks the trick, balances, and times the landing.

Key presses carry their time, and long frames are cut into steps of at least 1/60 s (C input, C shapes). A slow
machine therefore still feels the same rules.

### 3.2 Speeds, turns and jumps

Measured on an empty flat street with the default character, 120 steps per second (M, C skate.wasm, `body_step`).

| Situation | Result |
|---|---|
| Forward held | 4.0 m/s after 0.25 s, 9.0 after 1 s, steady 10.7 from 1.5 s (38 km/h) |
| Fast key held | 19.6 m/s after 1 s, 23.7 after 3 s, then 27 to 29 (about 100 km/h) |
| Brake from cruise speed | 0.64 s, 3.4 m |
| Nothing held from cruise speed | rolls 43.5 m, 8.6 s |
| Turn back from cruise speed | 0.31 s, 2.0 m |
| Turn by 90 degrees at cruise speed | 0.37 s, radius about 2.5 m, no speed lost |
| Turn by 90 degrees at 26 m/s | 0.52 s, radius 8.3 m, slows to 17.7 m/s |
| Short jump | 1.53 m high, 0.83 s, 8.9 m far |
| Held jump | 2.57 m high, 1.12 s, 12.0 m far |
| Jump at 26 m/s | 28 to 31 m far |
| Speed after a jump | 11.7 m/s, higher than before it |

### 3.3 Hills and ground

I gave the same program a sloping street and then different kinds of ground (M).

| Slope | Forward held, after 8 s | Nothing held, 5 s after cruise speed | Fast key, after 8 s |
|---|---|---|---|
| 30 percent up | 10.7 m/s | 0.0 m/s | 18.3 m/s |
| 20 percent up | 10.6 | 0.0 | 21.4 |
| 10 percent up | 10.6 | 0.2 | 24.4 |
| flat | 10.7 | 4.0 | 28.2 |
| 10 percent down | 14.5 | 7.9 | 28.9 |
| 20 percent down | 17.7 | 11.8 | 29.4 |

Hills count when he rolls, and with the fast key: there a hill of 30 percent takes him from 28 to 18 m/s. As long as
only the forward key is held, climbing costs nothing at all.

The kind of ground changed nothing in this test. I tried nine kinds, and also road against pavement. Speed and rolling
distance stayed the same to the last digit. The game uses the kind of ground for its sound (section 7).

### 3.4 Walls, rails, windows

- Straight at a wall with only the forward key: he is up a 6 m wall after 0.54 s, up 12 m after 1.08 s and up 20 m
  after 1.81 s. He reaches 26.4 m and then slips. With the fast key he gets only 16.2 m up (M).
- His speed alone would carry him about 3.4 m up. The game gives him eight times that.
- Along a wall he rides 64 to 66 m in about 6.3 s after a jump at a flat angle, and 32 m at 40 degrees (M).
- Slides work on ledges, wires, cables, rails, bridges, benches and kerbs. A rail pulls him in from about 1.1 m (C
  body).
- Glass breaks at 6.5 m/s or more (C). Then he is in a room and can leave through another window (V 57 to 58, 67, 74
  and 78 s).

### 3.5 Landing

I dropped him from 2 to 100 m at cruise speed (M). Up to 10 m the landing counts as perfect. From 15 m on it counts as
hard, but he never falls, not even from 100 m. The speed right after the landing is between 10.2 and 12.5 m/s, so
about the same as before.

The game knows seven reasons for a fall: trick held too long, late, early, too low, hit something, sideways, tipped
over (C body). Height is not among them.

The video shows the same. After more than two seconds in the air he lands at about 8.4 s, is in a handstand at 8.7 s
and jumps again at 9.0 s. After a drop of several storeys he crouches for about 0.4 s and goes on (V 22.0 s). A few
yellow and red drops mark the landing. I saw no dust and no movement of the camera.

### 3.6 Constants

The physics program lists 85 constants by name (C skate.wasm, `feel_names` and `feel_at`). These are the ones that
shape the feel.

| Group | Values |
|---|---|
| Speed | cruise 9.5, fast 16, limit 30 m/s; push 10; brake 15; turning back 26 |
| Curves | sharpness 7.5, less at speed (0.14); cost 0.05 |
| Gravity | 17 m/s2 going up, 12 percent more coming down, 5.5 less while the jump key is held; falling ends at 40 m/s |
| Jump | 6.9 m/s; still allowed 0.13 s after an edge; a key pressed 0.16 s too early counts |
| Slope | 8.5 |
| Walls | climb 11 m/s, hold 1.2 s, jump off with 5.6 m/s outwards |
| Slides | 8 m/s along the rail, 3 s, a small push at the start |
| Combo | 0.5 s until it closes, 2 s when a move on the ground links it |
| Boost | costs one fifth of the store, 0.75 s |
| Camera | 4.8 m behind, 3.4 m on walls |

I found no gliding, neither in the constants nor in the list of moves.

### 3.7 Camera

The camera follows 4.8 m behind and comes closer on walls. There are short camera shots of 1.9 to 3 s for big moments,
and any key ends them. Slow motion of about half speed marks great moves. A kick and a shake can be switched off.
There is a view from the eyes (C shapes, C skate.wasm).

Two faults are visible in the video. A lamp post fills a third of the picture (V 25.3 s). Pale ghosts appear behind
tree trunks when the camera moves fast (V 22.4 s).

## 4. The free walk

The second button on the start page opens the city without the game. All of the city is real there. Read from the code
(C visit, C transit) unless marked.

**Moving.** Walking 6 m/s, running 18, in rooms 3 and 7. Eye height 1.68 m. Flying 30 m/s, with the mouse wheel up to
250, and four times faster with Shift. Lifts with a choice of floors. Shop doors open by themselves.

**Rides.** One can board a train, the harbour ferry, the small boats and a seaplane that makes a round flight.

**Map and travel.** The map covers 4.7 by 4.9 km. A click anywhere takes you there. The change shows a blurred still
for 0.4 s and fades in 0.7 s. Below the map are a list of small things to try and a list of buildings to enter (S
ui_exploreui_map.png).

**Hour and season.** Eight times of day from dawn to night, a slider for the hour and one for the day of the year,
four seasons, and a button for the present weather and time in Vancouver (S ui_exploreui_weather.png). Trees follow a
calendar with flowering dates for each kind of cherry (C calendar). There are Christmas decorations.

**Weather.** Ten kinds: clear, sun and clouds, overcast, showers, rain, snow, clearing up, sun after rain, low cloud
from the sea, fog. In the game itself the clock stands still at a clear morning (C hour).

**Inside.** Offices, halls, shops, an aquarium, stations. The author speaks of thousands of rooms made after public
photos and floor plans (A). There are also a piano to play, arcade machines with about six small games (C games),
chairs to sit on, a kite and a flying disc.

**Traffic and water.** Cars, trolley buses with wires, trains with stations, signals. A passenger ferry, eight small
ferries, a large ship with two tugs, a barge, seaplanes and small boats (C transit, C fleet).

**Animals.** Gulls, ducks, geese, herons, crows, pigeons, swallows, a beaver, dogs, a horse cart, fish, sea lions and
jellyfish.

**People.** There are none. The code switches them off for this version and says so in its log (C world, `people`). I
saw no passer-by in 141 pictures of the video, one per second.

**Photo mode.** Lens, aperture, brightness, tilt, focus by a click, still traffic, a film look, a link to the view,
and saving as a picture with the credits (S ui_exploreui_photo.png).

## 5. Interface

### 5.1 Start page

A painted skyline, a large title and one line of text. Below are two large buttons, Play and Explore, with one
sentence each, then the three characters and the choice between simple and advanced (S none4_start.png).

The city loads while one reads. The bar names what is being loaded, and later it says how many seconds are left. A
click before the end is remembered (C start). In the run that opened soonest the bar promised about 20 seconds, and
the game was open 16 seconds later.

The page says that starting loads about 11 MB, and the first minute about 50 MB in all (C start). It keeps the city on
the device, up to 2 GB, and offers a button against that (S none4_start.png).

### 5.2 On the screen while skating

Seen in my own pictures (S none4_keys.png, S ui_playui_back.png):

- top centre: the current goal, a line with dots for the five places and a mark for the player
- below it: the present step in one sentence
- in the world: a tall light, a ring and a label with an arrow and the distance in metres
- top right: the points
- bottom centre: the boost store
- bottom left: the keys, in a long or a short version

A running combo appears in the middle with its last two moves. After a fall the reason is given in words (C screen).
Texts stay for 1.8 s plus the time to read them, and they never cover the touch buttons (C screen).

The state of the whole game is not on this screen. "Chapter 1 of 6" and the share of a goal stand in the menu only (S
ui_playui_pause.png).

### 5.3 Menu and settings

The menu has: go on, simple or advanced, all tricks, back to the street, start again, explore, character, settings,
credits.

The settings are (C settings): sharpness of the picture, bright screens, saving the battery (half the frames), field
of view, speed and direction of looking, less motion, frame rate shown, keeping the city on the device, volume and
music, and four steps from low to ultra for the graphics card and the processor.

### 5.4 For people with special needs

Less motion, higher contrast and forced colours are taken from the system. The texts grow with the window, up to 2.2
times. The older game also has palettes for colour blindness, holding instead of repeated presses, and a slower game
speed (C screen, C shapes).

### 5.5 Phones

The controls for touch are complete: a stick, six buttons with slides, vibration, full screen, and a pause when the
page is hidden (C shapes). But the page holds phones and tablets back. It says that the game plays on a computer
today, and offers the trailer and a link to send on. A small button lets one try anyway if the browser has WebGPU (C
phones, C start). One reader wrote that it ran fine on a Pixel 10 (R).

### 5.6 When something fails

There is a text of its own for each cause: no WebGPU in this browser, unsafe address, no graphics card, weak card,
drawing by software, card stopped, memory full, part of the city missing (C check). A lost file is asked for again
after 0.4, 1.5 and 4 s (C machine). A step that is silent for 20 s is tried again (C patience). The place of the
player is stored every 3 s and comes back after a crash. After more than two crashes in five minutes the page stops
going back by itself (C tiers).

Reading: this part is excellent work, and it was needed, because the game asks so much of a machine.

## 6. How the picture is made

This section stays at the level of ideas. All of it is read from the code (C world, C style, C tiers, C machine)
unless marked.

**What is ray traced.** What the camera sees directly is not ray traced. It is drawn the usual way, as triangles, with
hidden parts left out. Rays are used for light that bounces, for reflections, for small lamps and for sunbeams.

**How light is remembered.** Bounced light is stored in a table for the whole world, with half a million cells in the
high setting. Rooms have their own store. Each frame adds only a little.

**How noise is removed.** Rays run at half the resolution. The result is averaged over 5 to 24 frames, depending on
the kind of light, and then smoothed. Reading: the ghosts described in 3.7 are probably the price for this.

**Resolution.** The picture is drawn at 50 to 100 percent of each side, starting at 77 percent. It is then built up
from several frames with shifted positions. The program aims at 14.7 ms per frame. If it is too slow, it steps down
through seven levels, from 1080 lines to 432 lines, and from the full view distance to 40 percent. The last three
levels use no rays at all.

**When nothing moves,** it goes on collecting light for up to a minute, so photographs become very clean.

**The pencil look.** The brightness of the finished picture is turned into hatching. The first direction covers
everything, the second only dark parts. The pressure is uneven. There are smudges, a paper colour and lines at edges.
The same place can be drawn as pencil or real, so the border can run through a house. The drawing also hides that
surfaces are still loading.

**The character** is drawn on its own with flat colours and dark outlines. He takes his shadow from the city light.
Scarf and hair are simulated on the graphics card. Reading: a drawn figure in a photographic city looks good and is
always easy to see.

**Steps for slower machines:**

| | Low | Medium | High | Ultra |
|---|---|---|---|---|
| Largest picture | 1280 x 720 | 1600 x 900 | 1920 x 1080 | 3840 x 2160 |
| Largest drawing scale | 0.8 | 0.85 | 1 | 1 |
| Shadow map | 1024 | | | 4096 |
| Far detail distance | 0.7 | 0.7 | 1 | 1.5 |
| Workers | 1 | 2 | more | more |
| Building work per frame | 1 ms, 1.2 MB | 1.5 ms, 1.8 MB | | 3 ms, 4 MB |

**Memory.** Five sizes hold 24, 24, 10, 3.6 or 2 million triangles. The two smallest aim at 1.6 and 1.2 GB. The page
needs one block of about 130 MB on the graphics card and refuses to start without it (C check). A note in the page
says that Safari on a Mac held 6 to 9 GB.

**Size of the download.** The 262 files that I hold are 15.0 MB packed and 30.6 MB unpacked: 6.1 MB program text, 5.8
MB data and 3.1 MB compiled programs. This is not the whole city.

**Order of loading.** Map and streets first, then houses nearby, then the first picture, then colours, then the game,
then the pencil lines, then what one can skate on, then the character (C start).

### 6.1 What I could measure in a browser

The build machine has no graphics card. I ran the page with a software replacement at 960 x 540 on two processor
cores, while other jobs kept the machine busy.

| Run | Result |
|---|---|
| Lowest settings | stuck while preparing its programs; the graphics process took 3.8 GB; stopped after 175 s |
| Smallest phone version | the same with 3.1 GB; stopped |
| Simple drawn version | loaded to 90 percent in 70 s, then the graphics process took more than 2.5 GB; stopped after 132 s |
| Empty test card, high settings | the game was loading its last parts; the page itself took more than 2.5 GB; stopped after 54 s |
| Empty test card, as a machine with 4 GB | the game opened after 42 to 64 s; the page took up to 2.0 GB |

So I have no seconds per frame for the real picture at the start position. It could not be had within the memory rule
of this machine, 2.5 GB for each process.

The runs with the empty test card say something else. The page has this card built in (address `?gpu=none`). It draws
nothing of the real picture, only plain grey blocks. The page still needed 0.27 to 0.66 s for each picture by its own
count, on this busy machine. That is the work of the game itself: loading the city, physics, city life, and the plain
blocks.

For ours: run our page on the same two cores and compare the time that the page itself needs. That comparison is fair.
It says nothing about a real graphics card.

## 7. Sound

I read the sound code. I did not hear the game. The video was studied without its sound.

- About 145 recordings are named in the files that I hold (C sounds). Rolling has its own loop for ten kinds of
  ground: tile, carpet, asphalt, brick, wood, steel, glass, concrete, gravel and grass. The joints between slabs are
  heard.
- Rails, ledges, walls, wires, wet ground and the wind in the air have their own sounds. So have landing, sliding,
  falling, pushing, kerbs, glass and splashes.
- Reward sounds are placed on the beat of the music.
- Twelve songs of 2 to 5 minutes play in random order. They are by one musician and are free of rights (CC0). Music
  made by the program itself is left out of this version.
- Most recordings come from freesound under CC0 or CC BY. The sounds of things that touch are calculated for about 20
  materials.
- Rooms and floors have their own background sound. The volume starts at 80 percent.

Reading: sound carries the difference between grounds that the physics leaves out.

## 8. Where it is weak, and what ours should do better

### 8.1 What not to lose

These parts work, and ours should have them in some form:

- the first circle of colour within the first seconds of play
- one key that does the right trick
- nothing lost for good, and help after a failed try
- a drawn hero in a photographic city
- the drawing as a cloak for loading
- rooms behind the glass, and walls that can be climbed; readers praised these two most (R)
- honest messages, a click that is remembered, a place that comes back after a reload

### 8.2 Speed

Observations. The author says that the game runs badly without a good graphics card. It is fine for him on an M3 Max
and feels horrible on an M1 Pro. It needs too much memory for an iPhone (A). A reader asked for a choice between
quality and speed (R). The code confirms the size of the problem: seven automatic levels, four steps, five memory
sizes, and a page that holds phones back (section 6).

Reading: the rays are not the only cause. The last three levels work without rays, and even the simple drawn version
needed more than 2.5 GB here. The amount of geometry and the number of programs probably weigh as much.

For ours:

- Keep the decision in docs/PLAN.md: no ray tracing, light prepared in advance.
- Lower the budget for the first load. docs/ENGINE.md allows 18 MB before play, the reference needs about 11 MB. On a
  line of 20 Mbit/s that is 7.2 against 4.4 s. Ours should not be the slower one to start.
- Use the drawing for this. A pencil city needs walls, roofs and lines, but no pictures of surfaces. Those can load
  while the player rolls his first metres. Five megabytes for the first picture take 2 s on the same line.
- Let the resolution follow the frame time, and let the player see and change it.
- Prepare all graphics programs before the first jump. The reference spent the largest part of its start on them here.
- Measure memory as well as time. Under 1 GB for the whole page would be a clear win.

### 8.3 Weight

Observations. A reader wrote that there is no real weight and that he reacts to every surface as if it were flat (R).
Sections 3.2 to 3.5 show this in numbers.

Reading: four things together make him weightless. At cruise speed curves cost nothing, and neither does climbing. The
ground makes no difference. A landing leaves hardly a trace on him, on the camera or on the street.

For ours, these are targets. The middle column is measured. The right column is my judgement: the values fit together
by calculation, but nobody has played them yet.

| Situation | Reference | Target for ours |
|---|---|---|
| Forward held on the flat | 9 m/s after 1 s, then 10.7 | 9 m/s after 2 to 2.5 s, with visible strides |
| Fast key held on the flat | up to 28 m/s | 16 m/s; a short boost to 22 |
| Nothing held from 10 m/s | rolls 43 m | rolls about 100 m on asphalt |
| Turn by 90 degrees at 10 m/s | 0.37 s, radius 2.5 m | about 0.9 s, radius 6 m |
| Curve at 20 m/s | radius about 8 m at 26 m/s | radius about 24 m |
| Tighter curve | free | with a power slide that costs speed |
| 10 percent uphill, forward held | 10.6 m/s | about 6 m/s |
| 20 percent uphill, forward held | 10.6 m/s | about 3 m/s; a run-up helps |
| 10 percent downhill, nothing held | slows down | speeds up to about 21 m/s |
| Straight up a wall | 26 m at cruise speed, 16 m with the fast key | speed squared divided by 19: 5 m at 10 m/s, 13 m at 16, 25 m at 22 |
| Falling | 12 percent stronger than rising | 40 percent stronger than rising |
| Held jump | 2.6 m, 1.1 s | 1.8 m, 0.95 s |

The rules behind the curve and the rolling numbers are simple. The side force is limited to 17 m/s2. Rolling costs
0.35 m/s2 on asphalt, and the air costs 0.003 times the speed squared.

If the city feels too large at these speeds, raise the top speed and leave the side force alone. Weight comes from
what a change of direction costs, not from being slow.

A landing should be felt in proportion to the fall:

| Fall | Crouch and camera | Speed kept | What happens |
|---|---|---|---|
| up to 2 m | light | all | wheels click |
| 5 m | deep, camera dips 20 cm | 80 percent | dust, a dull sound |
| 10 m | full, camera dips 35 cm | 50 percent | needs a roll; in the simple mode the roll comes by itself |
| more than 15 m | | | he tumbles, loses the combo and is up again within a second |

Only the part of the speed that points into the ground should count. Then a landing on a sloping roof or on a hillside
is soft, and the player learns to look for slopes. Budapest has many of both.

Houses in the inner city are often about 20 m high, so a long fall needs an answer. **Pamacs can spread his cords.**
Holding the jump key in a long fall opens them like a mop and limits the fall to about 13 m/s. In the simple mode they
open by themselves. That fits a puli, it is not in the reference, and it turns a problem into a move.

Weight can also paint. If the circle grows with the force of the landing, a heavy landing is a big brush stroke. A
start value: 10 m, plus 1 m for each m/s into the ground, plus 3 m for each different trick, at most 60 m. A small
jump with one trick then paints 22 m, a drop of 5 m with three tricks 34 m. The range is that of the reference, and
now height has a reason: the careful player spreads his cords, the bold one dives.

The ground should differ. These are start values, by judgement:

| Ground (class in docs/CONTRACT.md) | Rolling cost | Cruise speed | Feel |
|---|---|---|---|
| road, parking, bridge_deck, concrete, court | 0.35 m/s2 | 9 m/s | quiet |
| sidewalk, plaza, path, yard | 0.5 | 8.5 | joints click |
| setts, tram_paved | 1.2 | 7 | rattle, small shake of the camera |
| ballast, dirt, playground, rock | 2.5 | 5 | crunch, dust |
| grass, forest, scrub, sand, pitch, tram_grass, garden, cemetery | 4.0 | 3.5 | soft, short steps |
| stairs | | | hops step by step, or slides the handrail |
| water | | | a splash, then back on the bank |

In rain and snow the side force should fall by about a third.

For the interface between the parts: the message `land` in docs/ENGINE.md carries one `speed`. Character, camera,
sound and painting all need the speed into the ground, not the speed along it. The document should say which one is
meant.

These checks can run without a graphics card, and I suggest them as tests for the physics:

1. From 10 m/s with nothing held he rolls 90 to 120 m on asphalt and 30 to 45 m on setts.
2. At 10 m/s no curve is tighter than 5.5 m without a power slide.
3. Held forward, he climbs a hill of 10 percent at 5 to 7 m/s.
4. On a hill of 10 percent he speeds up without any key.
5. A fall of 10 m costs between 40 and 60 percent of the speed on flat ground, and less than 20 percent on a slope of
   60 percent.
6. At 10 m/s he gets 4 to 6 m up a wall, not to the roof.
7. The answer to a key is visible within 0.1 s.

### 8.4 A clear goal

Observations. The same reader asked what the game is and what the fun is (R). The video is a montage without any
interface or goal in the pictures that I looked at (V). The game itself does have a goal line on the screen. The state
of the whole is hidden in the menu (section 5.2).

Reading: the small aim is always clear, the large one is not. A player knows that he must go through this window. He
does not see how much of the city he has won, or what happens when he has won it.

There is a second problem that only we have. Our city is ten times larger. One landing with a radius of 20 m covers
1,257 m2. The 230 km2 of our area would take about 180,000 of them. A share of the painted area would stand at zero
for hours.

For ours:

1. **Count districts, not square metres.** Thirteen districts, three tasks each, 39 tasks in all. That is the size of
   the reference with its 38 goals, and about 100 minutes of play at 8 minutes per district.
2. **A finished district turns real as a whole.** One wave runs from the last task to the border of the district, over
   streets, roofs and river. It is the moment to show off the city, and it makes the large area an advantage.
3. **Show the whole all the time.** A small map in the corner on which streets fill with colour, and a count such as
   "4 of 13". The large map shows the same.
4. **Give the game an end.** After the thirteenth district evening falls, the lights along the river go on, and one
   last run leads down from Gellért Hill. Then the finished city stays open.
5. **Let the first minute explain it.** Rolling leaves a thin trail of colour at once. The first jump makes the first
   circle within 20 seconds. The first task is done within a minute. The first district is real after about six
   minutes.
6. **Give points a use,** or leave them small. One use would be a larger brush for the next minute.

A proposal for the tasks, one leading idea for each district. The places are from my general knowledge. They must be
checked against the landmark research before anyone builds them. Margaret Island is run by the capital itself and lies
in no district; here it is counted with district XIII.

| District | Leading task |
|---|---|
| I | from the castle down to the Chain Bridge without stopping |
| II | up the steep lanes of Rózsadomb, then one long run to Margaret Bridge |
| III | a slalom between the pillars of the Roman aqueduct |
| V | the lower quay from the Chain Bridge to Liberty Bridge in one combo |
| VI | race the small underground line along Andrássy út to Heroes' Square |
| VII | through a chain of courtyards from street to street |
| VIII | from roof to roof behind the National Museum |
| IX | slide the quay by the Bálna, then over the roof of the Great Market Hall |
| X | old brewery and factory yards, rails and loading ramps |
| XI | over the iron arches of Liberty Bridge, and down Gellért Hill |
| XII | race the cogwheel train down from Széchenyi Hill |
| XIII | one full lap of Margaret Island |
| XIV | the sloping roof garden of the Museum of Ethnography as one giant ramp |

An idea for a story of our own, if the lead wants one. A puli is a herding dog. The colours of the city could have run
away as small blots, "pacák" in Hungarian, and Pamacs drives them home, a small flock for each district. Tricks still
paint. But the aim is then something that suits this hero alone.

### 8.5 The enemy

Observation. The first enemy of the reference is an eraser, and all others are drawing tools (section 2.5).
docs/PLAN.md calls ours Radír, which means eraser.

Reading: the same idea with the same object would look like a copy, even with new code and a new shape.

For ours: keep the rule that something takes the colour away, and change the thing itself. One proposal is the
whitewasher's brush, "meszelő" in Hungarian. It is the natural opposite of Pamacs, whose name means tuft or brush. It
walks along house fronts and leaves them white with only the lines showing, which is what the pencil look needs.
Tricks near it splash it with colour. When it is full of colour it changes sides and paints the street for a minute.

Whatever it is, take over the fair rules of the reference: something to lose before it comes, one clear way to beat
it, help after the first try, nothing lost for good.

### 8.6 Things that are missing in the reference

- **People.** Some simple walkers near the player would make our streets more alive than theirs.
- **Trams.** Budapest without its yellow trams would not be believed. They also give a moving rail and a moving edge
  to hold.
- **Hills.** Buda is made for the weight that the reference does not have.
- **Courtyards.** Many old houses in Pest have a courtyard with open galleries on every floor, reached through a
  gateway. The galleries are ledges and rails one above the other, a ladder to the roof. This could be our answer to
  the praised rooms, and much of the shape is already in the building data as courtyard walls.
- **Night.** The lit bridges, the castle and the Parliament are the best-known picture of the city.
- **A great hall.** Readers praised the indoor parts most, and about 50 of the 141 seconds of the video play indoors. So
  one real hall is worth more than many small extras. The train hall of a railway station is the easiest, because it is
  open on one side.

## 9. Feature table

"Must" means that without it the request is not met. "Should" means that it makes the game clearly better and fits
into the time if the musts are done. "Could" means only if time is left.

| Feature | How the reference does it | What ours should do in 24 hours | Priority |
|---|---|---|---|
| **The base** | | | |
| City | 4.7 x 4.9 km, a little over 6,000 buildings | 230 km2, about 98,000 buildings, every district reachable | must |
| Speed | seven levels, rays, heavy | steady 60 on a middle-class card, 30 on built-in graphics, resolution follows the frame time | must |
| Start | about 11 MB, named steps, click remembered | at most 11 MB, first picture after about 5 MB as a drawing | must |
| Failure | a text for each cause, retries | a text for: no WebGL2, card lost, file missing; three retries | must |
| Saving | progress and place in the browser | the same, with the painted map | must |
| **The game** | | | |
| Drawing becomes real | circle of 15 to 60 m for each landed combo | the same range, larger for heavier landings, a thin trail while rolling | must |
| Large aim | six chapters, state in the menu | 13 districts, always on the screen | must |
| Tasks | 38 goals, eight kinds | 39 tasks from about five kinds, stored as data | must |
| Reward | ships, shore and mountains come back | the whole district turns real in one wave | must |
| End | last enemy, then a run to the sea | evening lights and a last run, then a free city | must |
| First minutes | four steps, three input versions | three steps on one street, no text wall | must |
| One key | default | default | must |
| Advanced tricks | own mode with balance and timing | choose spin, flip or grab by direction | should |
| Points | multiplier up to 8 for different moves | the same principle with own values, and a use for them | must |
| Enemy | five drawing tools | one kind of our own, about three meetings | must |
| Last opponent | giant compasses that cut houses open | one big meeting before the end | could |
| Nothing lost for good | yes | yes | must |
| Hidden things | ten lights | one for each district | could |
| Places of respect | points taken away in the older game | no tasks, points or enemies at memorials, places of worship and cemeteries | must |
| **Movement** | | | |
| Weight in curves, hills, landings | none that I could measure | the targets in section 8.3 | must |
| Kinds of ground | heard, not felt | heard and felt | must |
| Slides | rails, kerbs, benches, wires, awnings | rails, kerbs, benches, ledges, tram wires | must |
| Walls | climbs 26 m, rides 65 m | height from speed, rides of 2 to 3 s | must |
| Long falls | never a problem | spread cords, roll, tumble | must |
| Breaking through glass | yes, with rooms behind | some shop windows and glass halls | could |
| Camera | 4.8 m behind, shots, slow motion | the same distance, dips when landing, wider with speed, never inside a post or wall | must |
| Stuck | back after 9 s or by key | back after 5 s or by key | must |
| **The city as a place** | | | |
| Walk and fly | 6 and 18 m/s, flight 30 with a wheel from 1 to 250 | the same | must |
| Map and travel | click anywhere | the same, with districts and painted streets | must |
| Rides | train, ferry, small boats, seaplane | ride on a tram; a boat or the cogwheel train later | could |
| Hour of the day | eight choices and a slider | slider and five choices; the lit night is a must | must |
| Weather | ten kinds | clear and cloudy first, then rain, snow, fog | should |
| Seasons | calendar for trees | leaves and light by date | could |
| Trams | trains and trolley buses | yellow trams on the real tracks | must |
| Cars | yes | light traffic near the player, parked cars | should |
| Boats | ferries, tugs, seaplanes | two or three kinds on the Danube | should |
| People | none | simple walkers near the player | should |
| Animals | about fifteen kinds | pigeons, perhaps dogs | could |
| Rooms behind windows | thousands of real rooms | drawn by the facade program everywhere | must |
| One great hall | aquarium, stations, halls of offices | the train hall of a station or the Great Market Hall, for skating through | should |
| Other places to enter | offices, shops, homes | courtyards with galleries in some houses | should |
| Small toys and arcade games | about a dozen | none | could |
| Photo mode | full | hide the interface and save the picture | should |
| **Interface** | | | |
| Screen | goal, step, distance, points, boost, keys | the same parts in our own design, plus the small map | must |
| Settings | about fifteen | quality, less motion, sound, keys, text size | must |
| Pad | yes | yes | should |
| Touch | complete, but phones are held back | simple touch controls; WebGL2 runs on phones | should |
| Special needs | contrast, less motion, text size | the same three | should |
| **Look and sound** | | | |
| Light | bounced light by rays, averaged over frames | prepared sky share, shadow maps, a good sky | must |
| Pencil | two directions of hatching, paper, lines | our own drawing style from the same information | must |
| Hero | flat colours, outlines, moving hair and cloth | Pamacs with cords that swing with every move | must |
| Skating sounds | ten grounds, rails, wind, landing | six grounds, landing by force, wind by speed | must |
| City sounds | by place and room | trams, bells, river, birds | should |
| Music | twelve free songs | our own or none, but not the same songs | should |

### 9.1 The order I would work in

1. Frame rate and first picture. Everything else suffers if this comes late.
2. Skating on flat ground and hills, with the tests of section 8.3.
3. Painting and the pencil look.
4. One district complete, with three tasks, the wave, the map and the enemy. This is the first moment when one can ask
   whether it is fun.
5. The other twelve districts as data.
6. Free walk, hour, map travel.
7. Trams, one great hall, people, boats, weather.
8. The coulds.

## 10. What ours must keep away from

These belong to the reference. Ours should not have them, even in changed form:

- its title, its three characters and their names
- the small light as a guide, a runaway or a thing to collect
- the row of drawing tools as enemies, and above all the compasses that cut houses open
- its set pieces: the flame carried from a steam clock to a cannon, the ships in the bay, the jellyfish in the street,
  the crows with their loot, the letters on the roofs of a train, the weather vanes, the dome
- its sentences, its own names for moves, and the names of its invented shops
- its twelve songs, although their licence would allow them
- the layout and colours of its screen: dark rounded boxes with a yellow accent

Free for everyone are the general ideas: painting a grey world, tricks and combos, rails and walls, a one-key mode, a
free walk through a real city, time and weather.

The README should name the game, the author and the address, and say that the idea is his and the work is ours.

## 11. How this was studied

### 11.1 Sources

| Source | Address | Date | Licence | What was used |
|---|---|---|---|---|
| The game | https://danluu.com/game/vancouver/ | copy of 22 December 2026, 23:03 UTC; more files at 23:30 | none stated for the program | read only; ideas, rules and numbers |
| The author's post and video | https://bsky.app/profile/danluu.com/post/3n5adfae2qs2f | 22 December 2026, 05:35 UTC | none stated | video of 141 s, words of the author |
| Comments under it | the same address | read on 22 December 2026, 23:44 UTC | public posts | opinions, in my own words and without names: 14 replies, 17 quotes |

Nothing from these sources is part of our game. The copies stay outside the repository.

### 11.2 Files

| Short name | File | What it holds |
|---|---|---|
| skate.wasm | skate-97eb850c74.wasm | physics, painting, points, chapters, enemies |
| goals | index-69645728ce.js | the default game and its goals |
| chapters | chapters-dd8e51a196.js | how chapters and enemies follow each other |
| tasks | aim-1a336c9b69.js | tasks at rings, first lessons, target times |
| said | said-c369bfead2.js | spoken lines |
| screen | screen-3c50ba9a0d.js | what is on the screen, menu |
| shapes | shapes-2f558a5818.js | start of the game, controls, falls, older game |
| body | body-48afd707db.js | connection to the physics |
| real | real-dd62e8cf9c.js | painting |
| input | input-f3b0d8d9a2.js | keys, pad, touch |
| hour | dogs-68c37ac272.js | light during the game |
| start | start-797887591e.js | start page and loading |
| phones | phones_page-19d1c83abe.js | page for phones |
| settings | settings-ba8deb4458.js | settings |
| check | check-ab7b90a058.js | tests of the machine, messages |
| patience | patience-f5455a7deb.js | repeated requests |
| tiers | tiers-20b6429751.js | low, medium, high, ultra |
| machine | machine-4d5b02bd76.js | memory sizes |
| world | world-5cf8a680ed.js | drawing program |
| style | style-346c6222dd.js | drawn looks |
| visit | visit-5e78264589.js | free walk |
| calendar | calendar-edcb50a67d.js | trees through the year |
| transit | transit-58e173117d.js | trains and buses |
| fleet | fleet_life-116a95a090.js | boats |
| games | games-00086422c9.js | arcade games |
| game | game-1ee5e32095.js | saving |
| sounds | listen-e648a13d4a.js, ears-e8324fbb1e.js, touch-9ac2712242.js, made-fcb5aeb9b7.js | sound and music |

### 11.3 Where to find the main numbers

Each of these strings stands in the original file as it is served. I checked every one of them with a script.

| Statement | File | Search for |
|---|---|---|
| the older game opens only by the address | shapes | `get('skate')` |
| chapters, painting, points, constants | skate.wasm, exported functions | `chapters_row`, `spread_done`, `tally_move`, `feel_names` |
| an enemy is passed after 60 s or two misses | chapters | `kn=60`, `wn=2` |
| the small eraser counts 150 points within 45 m | chapters | `ue=45`, `fe=150` |
| target times | tasks | `par:125` |
| first lessons in three versions | tasks | `to skate, and steer` |
| pieces of the far shore with 430 m radius | goals | `r:430` |
| 120 m in the text, 160 m on the counter | goals, screen | `120 METERS`, `*160)` |
| reading time and growing texts | screen | `1.8+`, `2.2,` |
| how the landing changes the size of a combo | real | `perfect:1.3` |
| seven reasons for a fall | body | `'tipped'` |
| walking and flying speeds | transit | `flyMost:250` |
| the clock stands still in the game | hour | `.pace=0` |
| 11 MB to start, 50 MB in the first minute | start | `Starting loads about 11 MB` |
| phones are held back | phones | `It plays on a computer today` |
| largest pictures | settings, tiers | `95e4`, `picture:[1280,720]` |
| seven automatic levels | world | `lines:1080` |
| building work per frame | tiers | `uploadBytes:12e5` |
| the place is stored every 3 s; crashes within 5 minutes | tiers | `A=3e3`, `M=3e5` |
| sizes of the memory | machine | `24e6`, `36e5` |
| repeated requests; 20 s of silence | machine, patience | `1500,4e3`, `2e4` |
| the block of 130 MB on the card (48 bytes each) | check | `27e5` |
| no people | world | `people are not in this release` |
| the direct view is drawn as triangles | world | `primary:'raster'` |
| twelve songs | sounds | `HoliznaCC0` |

### 11.4 The video, by seconds

For anyone who wants to compare our pictures with the reference.

| Seconds | What one sees |
|---|---|
| 0 to 19 | from roof to roof by day; along a wall at 15 to 16 |
| 20 to 22 | drop to the street with three flips |
| 23 to 31 | a pencil street that becomes real in part; a climb between drawing and brick at 28; a pencil harbour under a real sky at 29 to 31 |
| 32 to 35 | mirror maze, science building |
| 38 to 41 | a street turns into pencil, a house front folds down, rooms appear |
| 42 to 44 | legs of the giant compasses |
| 45 to 52 | curved white roof |
| 57 to 78 | offices; through windows at 57, 67, 74 and 78 |
| 79 to 81 | back street |
| 82 to 92 | aquarium |
| 93 to 105 | street at night; through a hall with a glass roof at 97 to 102; street again |
| 106 to 108 | rain |
| 109 to 112 | fog |
| 113 to 116 | snow |
| 117 to 121 | jump to the rail yard |
| 122 to 125 | slide on a bench at sunset |
| 126 to 130 | a roof and a jump over the city |
| 131 to 140 | look-out room above the city |

### 11.5 Method

- **Code.** I made the files readable with a formatter and read the parts named above. I did not read every file.
- **Measurements.** The main program of the game can run without a browser. I called its functions for one physics
  step, for painting and for scoring, and answered its questions about the city myself: an empty plane, boxes as
  walls, a slope. The real city was not there. Things that depend on it, such as traffic or awnings, were not
  measured.
- **Video.** I looked at one picture for each of the 141 seconds, and at up to six per second in four places. The
  sound was not studied.
- **Browser.** Eight short runs, about 17 minutes in all. The pictures named in the text lie in the study folder of
  the session, `ref/shots`, and not in the repository. The grey city in them comes from the empty test card and says
  nothing about the look of the game. The interface in them is real.

### 11.6 What I could not find out

- Seconds per frame of the real picture (section 6.1).
- How long the game takes, and what is shown at the very end.
- Whether the long combo of step 1.5 needs 120 m or 160 m. The text says one, the counter on the screen the other.
- How the enemies move. I read their rules and saw only the legs of the last one in the video.
- How the game sounds and how it feels in the hand on a fast machine. My judgement about weight rests on measurements,
  on the video and on one reader's words, not on playing.
