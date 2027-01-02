# People, dogs, birds

Everybody in the street is built by formulas. No person was scanned or copied.

| File | What it does |
|---|---|
| `pipeline/people/shape.py`, `figure.py`, `wardrobe.py`, `animals.py`, `make.py` | the models: bodies, heads, clothes, dogs, birds, pram, umbrella, suitcase -> `web/data/people/people.bin` |
| `pipeline/pack_walks.py` | the net of walking lines, places to wait, places for birds -> part `walks` of the near files |
| `web/src/world/people_moves.js` | how they move: formulas, computed once at the start into a table |
| `web/src/world/people_wear.js` | who they are and what they wear in which weather |
| `web/src/world/people_actor.js`, `people_draw.js`, `people_shaders.js` | the picture |
| `web/src/world/people_walks.js` | the net in the browser, and the share of people for every hour |
| `web/src/world/people_crowd.js` | where they are and what they do |
| `web/src/world/birds.js` | pigeons, crows, gulls |
| `web/src/world/people.js` | puts it together |

## Making the data

From `pipeline/`:

```
python people/make.py            # 1.5 minutes; people.bin (390 KB). When no script of pipeline/people changed, it takes the parts from kit_cache/people
python pack_walks.py [k/n]       # needs ground, decks.pkl, the parts "props" and "sky" and props/library.bin; 5 to 9 s for a region
python pack.py near              # puts "walks" into the near files with everything else
```

`pack_walks.py` reads heights through `surface.py`. When the ground or the street furniture changes, run it again.

## The models

A body is a distance function made of soft balls and tubes (`shape.py`). Marching cubes turns it into triangles, then they are thinned to the wanted number. Clothes are
shells round the same body. So a coat always fits, and a new piece needs only a shape.

There are three figures: man 1.78 m, woman 1.67 m, child 1.27 m. Each has a wardrobe: heads with hair, tops, trousers and skirts with shoes, and things such as hats, scarves
and bags. Somebody is a choice of parts, eight colours, a size, a stoutness and a pattern. Triangles that clothes hide are left out.

Each part has three levels. A dressed person has about 2,300, 480 and 120 triangles.

A corner holds a place, a slot (skin, hair, top, bottom, shoes, extra, inner, sole, metal), baked shade, a normal, the distance to the next hem or edge (`rim`), and four bones with weights: 20 bytes. The slot decides
which of the eight colours it gets. The shader paints what is too fine for the mesh: eyes, brows, lips, beards, buttons, zips, stripes, checks, denim, knitting.

Three things keep people within some 25 m from looking like dolls (`people_cloth.js`, `people_shaders.js`). Cloth has creases where a body bends or pulls it: round the elbow, above the cuff, from the
arm pit, over the waist, from the crotch, about the knee, over the shoe. They are ridges of noise computed from the place on the undressed figure; they tilt the normal and shade the valleys.
Seams, hems, pockets and ribs of cuffs come from the same place and from `rim`. Skin has the shade that sleeve, collar and chin throw on it, and the hairline and the outline of hair are ragged.
Heights of grown-ups spread by 3.7 % (standard deviation), as in life; `TALL` in `people_wear.js`. Every head and every pair of shoulders is a few per cent wider or narrower than the next.

## The movements

A movement is a function from 0..1 to a pose. Hips, back and head turn by angles. Feet and hands have goals, and knees and elbows follow from them. A foot that stands on
the ground moves back exactly as fast as the body moves on. The phase of a walk goes on with the way walked, not with time, so feet do not slide at any speed.

All movements of all figures are written into one texture: a row for each moment, two texels for each bone. The shader mixes neighbouring rows, and two movements for a
third of a second when somebody begins something else.

## The net of lines

`pack_walks.py` draws pavements, squares, paths and stairs into a picture of 0.4 m per pixel. It takes out everything that stands there: props, trees, fences, walls. The
middle lines of what is left are the net, and the distance to the next obstacle is the room to both sides. Carriageways are opened at mapped crossings and at the mouths of
small streets.

A line has a further point wherever the ground differs by more than 10 cm from the straight line between two points. Where it is steeper than 0.55 (stairs and bridges 1.1),
with a step of more than 35 cm, it is cut: there is a wall that the map does not know.

The lines of the bridges are made the same way, layer by layer, from the list of all bridges (`decks.pkl`). The region files name a bridge only in the region that holds its
middle, so they are not enough. The ends of a bridge are joined to the nearest line within 7 m that lies less than 0.5 m higher or lower. On the Chain Bridge the girders stand on
the mapped footway; there the walkers keep to the footway line of the model.

Two kinds of carriageway belong to walkers too: paved ground inside a street or square that the map calls pedestrian, whatever its stones, and old streets paved with setts
that have no pavement within 5 m (Castle hill). Without this rule Szentháromság tér was empty.

How many people belong on a line follows from shops, stops, stations and the class of the street, plus a short list of places every visitor knows. Those of them in `LATE` are fullest in the evening (course `night`).
The lists stand at the top of the file: `HUBS` and `SPOTS` (big stations and stops of the outer districts too), `PARKS` (well-loved parks), `BRIDGES`. These lists are guesses; the numbers for ordinary streets (`SIDE`, `MAIN`) were fitted to a count.

**The count** (2 January 2027). 287 street photographs of KartaView, most of them taken from a driving car, whose place, direction, date and hour are known; a small detector (D-FINE) counted the people on them. Thirty of them were counted by eye
too: it finds nearly everybody who can be seen and sees five people who are none (a poster, a sign, a shadow). Only photographs count that look along a street, that are not blurred or covered, and that were not taken in the pandemic (March 2020 to May 2021):
98. The game was asked for the same places, directions, days and hours, and only people within 60 m whom no house and no parked car hides were counted. People on one view, in brackets the range in which the mean lies in eight of ten draws:

| Streets | Views | Photographs | Game before | Game now |
|---|---|---|---|---|
| all | 98 | 1.1 (0.7 to 1.5) | 3.3 | 1.5 |
| small streets, up to 1.5 km from Deák tér | 13 | 1.2 (0.5 to 1.9) | 3.9 | 2.4 |
| main roads, 1.5 to 3 km | 17 | 3.2 (1.5 to 5.1) | 7.5 | 4.0 |
| small streets, 1.5 to 3 km | 9 | 1.4 (0.7 to 2.3) | 2.0 | 1.1 |
| main roads, beyond 3 km | 18 | 0.4 (0.3 to 0.6) | 4.9 | 0.8 |
| small streets, beyond 3 km | 41 | 0.4 (0.2 to 0.5) | 1.0 | 0.6 |
| 7 to 10 h | 33 | 0.8 (0.5 to 1.1) | 4.0 | 1.6 |
| 10 to 15 h | 22 | 2.1 (0.8 to 3.5) | 4.7 | 2.7 |
| 15 to 18 h | 22 | 0.8 (0.4 to 1.1) | 2.8 | 1.2 |
| 18 to 21 h | 21 | 0.8 (0.4 to 1.2) | 1.2 | 0.5 |

- Main roads outside the inner town were ten times too full. A shop there draws drivers, not walkers. So the share of a main road is 1.35 up to 1.6 km from Deák tér, where the ring is, and falls to 0.18 at 3.5 km (`MAIN`); a small street has 0.45 (`SIDE`).
- The ring and the centre stay as full as they were. One photograph of József körút (14 August 2023, 11 h) shows 25 people, the game 18 there, before and now. Two of Szent István körút were left out, because a queue of cars hides the pavements.
- The hours: the curves were left as they are. Those who walk fit the photographs at every hour within what so few views can tell; in the morning those who wait at stops come on top, and in the evening the game is rather too empty. More photographs of the evening would decide that.
- Where nobody walks by, a stop had 0.2 of the people of a full one and now has 0.08 (`LONE` in `people_crowd.js`); in streets there are half as many talking groups for each walker as before (`TALK`).
- Tier low shows nearly the same there as tier high (1.5 in the mean of all views, 3.7 instead of 4.0 on main roads of 1.5 to 3 km): its limit of 90 people is reached on full squares only.
- Nobody counted places without cars: pedestrian streets (`ALLEY`), squares, parks and quays are still guesses. Moving cars hide some people on the photographs, so the game may rightly be a little fuller than they are.

On the grass of parks with a weight of 3 or more there are places for groups who sit on the lawn (kind 2 in `ws`, weight 25 times that of the park). The browser fills them on dry, warm
afternoons.

## The crowd

- Up to 250 people at tier high (90, 150, 320 at low, medium, ultra), in three rings round the camera. Where at least twice as many belong, on the fullest squares, it is up to 1.4 times
  as many (`FULL`, `ENOUGH`). A third of them may be people who stay: at tables, on benches, at stops, in talking groups.
- A square is a single line with much room beside it, where a street has two narrow ones. A line on open ground (a square or a pavement with more than 3.2 m to each side) therefore counts
  for as many ways as people can walk there side by side (`ways`), a narrow one for 0.7: the squares take people from the streets behind them. Before that the middle of Hősök tere was
  almost empty (45 walkers on open ground at 12:30, now 171; Kossuth tér 128, now 242; Deák tér 73, now 160). One talking group stands on every 90 square metres of open ground, but they
  take at most a quarter of the places of those who stay, so that enough people are left for the stops and the benches.
- Walkers appear and go where one does not see it. Where that is not possible they fade in, farther than about 50 m away.
- On squares they spread over the whole width. Elsewhere they keep to the right most of the time, look 1.1 m ahead, avoid each other, and wait at crossings.
- At a crossing with lights they look at the light for people on foot that stands at one of its ends and looks along it. They start while it is green and enough time is left to get
  across at 1.5 m/s. At 12 of the 281 such crossings round Oktogon no light stands near enough; there, and at crossings without lights, they look at the cars.
- Somebody who walks over a carriageway waits up to 5 s before a car that stands in his way, then he squeezes past. In a test in node (real lanes, 45 cars, three minutes at the busiest
  crossings at x 1985, z -672) a walker was inside a car in 12 of 11,847 samples; when the cars do not see the walkers it is 49 of 12,037.
- Within 45 m of the camera the feet are set on the solid ground, one group for each picture in turn, because landmarks bring steps and terraces that the net does not know.
- Nobody is drawn nearer than 0.45 m to the camera, and up to 1 m he is thin. The camera behind the skater goes through people.
- Somebody farther than 80 m away moves in every third picture only.
- Clothes follow the temperature, which is computed from day and hour (`warmth`). In rain most of those without a full hand open an umbrella, and the benches are empty.
- They look at the player when he comes near, step aside, or jump when he is fast. When he touches one, he loses half of his speed (message `knock`, never hard) and they stagger. Some
  applaud tricks. Nobody falls or is hurt.

## Cost

Measured on 26 December 2026 in node on the busy build machine (CPU time), Oktogon at 17 h with 255 people: 0.20 ms for a picture for the crowd and the birds, 0.23 ms for the table of the
draws, middle values lower. Not measured on a real graphics chip. Every 15 m the lists of lines and tables are made anew; that picture costs about 1.2 ms more. In a full street the page
draws 20,000 to 117,000 triangles in all views together (picture and two shadow maps) with 3 draws, 4 with a leash in the picture. This needs the extension `WEBGL_multi_draw`; without it
each kind of clothes is a draw of its own, 100 to 190 in all. With the fuller squares (336 to 365 people) a step of the crowd costs 0.19 to 0.24 ms (middle value in node, 12:30). The table of movements takes 0.1 to 0.25 s of CPU at the start, in slices of 4 ms.

## For other parts

- `g.people.around(x, z, r, f)` calls `f({x, y, z, yaw, who})` for everybody within `r` metres.
- `g.movers` holds a box `{kind: 'person', center, half, velocity}` for everybody who is on a carriageway or waits for the cars at a crossing without lights. The cars stop for these.
- Message `crowd`: `{kind: 'cheer', pos, count}`, `{kind: 'startled', pos}`, `{kind: 'birds', pos, count}` (a flock flies up).
- `g.people.cost`: milliseconds of the main thread for each picture, a running mean.

## Checking

```
node --test tests/people_moves.test.mjs tests/people_crowd.test.mjs tests/people_walks.test.mjs       # the last one reads the near files of the city
node tests/people_sheet.mjs outdir summer winter faces moves sitting lawn reactions things animals birds hats packs bags near near_cold far       # a bare stage, no city needed
```
