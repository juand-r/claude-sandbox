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
python people/make.py            # 40 s; people.bin (373 KB). Names of parts as arguments: only these anew
python pack_walks.py [k/n]       # needs the parts "props" and "sky" and props/library.bin; about 5 s for a region
python pack.py                   # puts "walks" into the near files with everything else
```

`pack_walks.py` reads heights through `surface.py`. When the ground or the street furniture changes, run it again.

## The models

A body is a distance function made of soft balls and tubes (`shape.py`). Marching cubes turns it into triangles, then they are thinned to the wanted number. Clothes are
shells round the same body. So a coat always fits, and a new piece needs only a shape.

There are three figures: man 1.78 m, woman 1.67 m, child 1.27 m. Each has a wardrobe: heads with hair, tops, trousers and skirts with shoes, and things such as hats, scarves
and bags. Somebody is a choice of parts, eight colours, a size, a stoutness and a pattern. Triangles that clothes hide are left out.

Each part has three levels. A dressed person has about 2,300, 480 and 120 triangles.

A corner holds a place, a slot (skin, hair, top, bottom, shoes, extra, inner, sole, metal), baked shade, a normal, and four bones with weights: 20 bytes. The slot decides
which of the eight colours it gets. The shader paints what is too fine for the mesh: eyes, brows, lips, beards, buttons, zips, stripes, checks, denim, knitting.

## The movements

A movement is a function from 0..1 to a pose. Hips, back and head turn by angles. Feet and hands have goals, and knees and elbows follow from them. A foot that stands on
the ground moves back exactly as fast as the body moves on. The phase of a walk goes on with the way walked, not with time, so feet do not slide at any speed.

All movements of all figures are written into one texture: a row for each moment, two texels for each bone. The shader mixes neighbouring rows, and two movements for a
third of a second when somebody begins something else.

## The net of lines

`pack_walks.py` draws pavements, squares, paths and stairs into a picture of 0.4 m per pixel. It takes out everything that stands there: props, trees, fences, walls. The
middle lines of what is left are the net, and the distance to the next obstacle is the room to both sides. Carriageways are opened at mapped crossings and at the mouths of
small streets. The lines of the bridges are made the same way.

Two kinds of carriageway belong to walkers too: paved ground inside a street or square that the map calls pedestrian, whatever its stones, and old streets paved with setts
that have no pavement within 5 m (Castle hill). Without this rule Szentháromság tér was empty.

How many people belong on a line follows from shops, stops, stations and the class of the street, plus a short list of places every visitor knows. **These numbers are a
guess, and so are the curves for the hours. No counts were at hand.**

## The crowd

- Up to 250 people at tier high (90, 150, 320 at low, medium, ultra), in three rings round the camera. A third of them may be people who stay: at tables, on benches, at stops,
  in talking groups.
- Walkers appear and go where one does not see it. Where that is not possible they fade in, farther than about 50 m away.
- On squares they spread over the whole width. Elsewhere they keep to the right most of the time, look 1.1 m ahead, avoid each other, and wait at crossings while `g.traffic` shows green for the cars.
- Somebody farther than 80 m away moves in every third picture only.
- Clothes follow the temperature, which is computed from day and hour (`warmth`). In rain most of those without a full hand open an umbrella, and the benches are empty.
- They look at the player when he comes near, step aside, or jump when he is fast. When he touches one, he loses half of his speed (message `knock`, never hard) and they stagger. Some
  applaud tricks. Nobody falls or is hurt.

## Cost

Measured with the real net of four regions in the inner city, a camera that moves at 5 m/s, node on the busy build machine, without the filling of the texture: 0.4 ms of CPU
for a picture, middle value 0.2 ms. Every 15 m the lists of lines and tables are made anew; that picture costs about 1.2 ms more. In a full street the page draws 65,000 to 145,000
triangles in all views together (picture and two shadow maps) with 3 draws, 4 with a leash in the picture. The table of movements is computed once at the start; it took about 0.5 s
in node on that machine.

## For other parts

- `g.people.around(x, z, r, f)` calls `f({x, y, z, yaw, who})` for everybody within `r` metres.
- Message `crowd`: `{kind: 'cheer', pos, count}`, `{kind: 'startled', pos}`, `{kind: 'birds', pos, count}` (a flock flies up).
- `g.people.cost`: milliseconds of the main thread for each picture, a running mean.

## Checking

```
node --test tests/people_moves.test.mjs tests/people_crowd.test.mjs
node tests/people_sheet.mjs outdir summer winter faces moves sitting reactions things animals birds hats far       # a bare stage, no city needed
```
