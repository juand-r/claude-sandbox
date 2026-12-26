# Public transport: lines, vehicles, rails and overhead wires

This step makes two files. `BUILD/transit.pkl` says where every tram, train, trolleybus and bus is at each second of a
normal weekday. `BUILD/rails.pkl` holds all rails and the wires above them.

Run it with `python transit.py` in `pipeline/`. Add `--fresh` to forget stored results and start from the raw files. Add
`--photos` to download the reference photographs as well.

## Result and measured quality

The files cover 35 tram lines, the cogwheel railway (60), 5 HEV lines, 14 trolleybus lines, 48 bus lines (the
40 most important by day and 8 by night), the castle funicular and the Children's Railway. The metro has stations and entrances only.
The browser gets 1.48 MB before compression (0.82 MB with gzip). The limit was 1.5 MB.

| Check | Compared with | Result |
|---|---|---|
| Smooth rails | points of the rails on the map | half of them within 1.5 cm, 99 % within 15 cm, the worst 35 cm |
| Lines on rails | routes in OpenStreetMap, not used for trams | 99.5% of the length lies on tracks of the same line, 99.3% also in the same direction |
| Tram network | 149.0 km published | 148.3 km of streets and tracks with trams |
| Single lines | published lengths | line 60 3.68 km (3.7), H7 6.59 km (6.7), Children's Railway 11.11 km (11.2) |
| Squares and stations | coordinates on Wikipedia | 21 of 23 have a stop of that name within 170 m; half of them within 41 m |
| Departures in the browser file | every stop of every trip in the timetable | 375,047 compared: half of them within 18 s after the printed minute, 98 % between -27 and 82 s, the largest 297 s. 1,655 are missing (0.4%), none is too many |
| Vehicles that appear or vanish while driving | border of the drawn area | 3,086 times a day at the border, never elsewhere |
| Direction in one-way streets and roundabouts | streets of the raw map | 8 of 104,686 km a day go against the traffic, mostly line 169E at one place |
| Braking and starting | a vehicle stands at every stop | it moves at most 1.1 m in the last second before a stop or the first after it |
| Browser code | reader in Python | the same vehicles, positions equal to 0.1 mm |

How many vehicles are out. The first number is all vehicles that are seen, the second those on a trip, the third those on a
trip in the timetable between two stops in the drawn area. The rest wait at a terminus or move to another track. The second
and the third number differ a little, because our vehicles leave up to 25 s after the printed minute and may arrive later.

| Clock | Trams | Trolleybuses | Buses of the chosen lines | HEV |
|---|---|---|---|---|
| 08:00 | 305 / 252 / 249 | 111 / 93 / 94 | 376 / 308 / 312 | 24 / 18 / 18 |
| 14:00 | 228 / 183 / 181 | 88 / 66 / 69 | 287 / 216 / 220 | 20 / 14 / 14 |
| 23:30 | 93 / 71 / 70 | 28 / 19 / 20 | 102 / 78 / 72 | 9 / 8 / 7 |

No published number of trams in service was found. So this compares our picture with its own source. The independent test is
weaker: at no time of the three does a type go out more often than the companies own it.

## Sources

| Source | Address | Licence | Date | What was used |
|---|---|---|---|---|
| BKK timetable (GTFS) | https://go.bkk.hu/api/static/v1/public-gtfs/budapest_gtfs.zip | CC BY 4.0, see below | version 2918.20261223, valid 21 Dec 2026 to 1 Feb 2027 | lines, colours, stops, shapes, all trips of Wednesday 13 January 2027 with their vehicle blocks |
| OpenStreetMap | `RAW/bp.osm.pbf`, cut from the BBBike extract of Budapest | ODbL 1.0, © OpenStreetMap contributors | 22 Dec 2026 | rails, switches, streets, platforms, metro entrances, masts, houses for wall anchors |
| Hungarian Wikipedia | https://hu.wikipedia.org | CC BY-SA 4.0 | 23 Dec 2026, page versions below | which vehicles run on which line, their sizes and numbers, published lengths, coordinates of squares |
| Children's Railway | https://gyermekvasut.hu/menetrend/ctst2/ | facts only | page of 9 Dec 2026 | the 14 trains of 13 January 2027 |
| Wikimedia Commons | https://commons.wikimedia.org | each picture has its own, see the lists | 23 Dec 2026 | photographs in `RAW/ref/vehicles/<type>/` with author and licence in `sources.json`. They are for modelling only and are not passed on |

The licence of the timetable stands on https://opendata.bkk.hu/data-sources (read on 26 December 2026; the page needs a browser that runs scripts): "The above datasets published by BKK
are available under the Creative Commons 4.0 International (CC BY 4.0) license", with the source named as "Data source: BKK Zrt., CC BY 4.0". The credits in the game say so.

Wikipedia pages and the versions that were read:
tram network 29623846, trolleybus network 29623732, bus network 29624595, Ganz CSMG 29470857, Ganz KCSV-7 29565564,
Tatra T5C5 29569332, TW 6000 29534202, Combino Supra 29490769, CAF Urbos 29620717, LEW MX and MXA 29510580,
MÁV-HÉV 29503301, BHÉV MIX/A 29446854, cogwheel railway 29434857, castle funicular 29396285, Children's Railway 29541918,
Ikarus 412T 29107519, Ikarus 280T 28882044, Solaris Trollino 12 29170620 and 18 29434567, Citaro G 29597138,
Volvo 7900A 29152023, Van Hool A330 28626822, Modulo M168D 28870199, BYD eBus 29419189, Karsan Atak 29133424, Taxi 29149850,
fleets of the BKK operators 29270799, FLIRT 29443942, KISS 29352879, MÁV 815 29137856,
metro lines 29595148, 29507999, 29495481, 29624961.

## How it works

**Rails.** The map gives points on the rails, a few centimetres off and with corners between them. The step joins the
pieces to long tracks and draws a smooth curve through the points of each track. Every tram line then follows these curves.

**Lines on rails.** For each line and direction the timetable has a rough line on the map. The step looks for the way over
the rails and switches that fits this rough line best and that a tram can drive. For the HEV railways this is not enough,
because the timetable draws both directions on the same track. There the routes in OpenStreetMap decide, which exist for
each direction. The result: H5, H6 and H7 run on the right, H8 and H9 on the left.

**Buses and trolleybuses.** They are fitted to the streets in the same way. Then the line moves from the middle of the
street into the right-hand lane. Before a left turn it moves to the left lane. At a stop it moves to the kerb. Corners are
rounded so that a bus can drive them. Three short streets that buses use are missing on the map. They are taken from the
timetable.

**Time.** The timetable gives whole minutes only. The step computes the quickest run between two stops from the speed limit,
the curves, and the power and brakes of the vehicle. Then it spreads the printed minutes over the stops so that the times
between are kept to within half a minute. Three rules make the picture natural. Vehicles leave the first stop up to 25
seconds after the printed minute, so that they do not all start at once. A departure may wait up to 45 seconds more for a
free track. A tram may be held up to 240 seconds at its last three stops if its terminus is full.

**Turning round.** The timetable names the vehicle of each trip. So the step knows what a vehicle does next. It finds the way
over the switches or round the block. It gives each waiting vehicle its own place: another track, or a place behind the bus
in front. If no place is free the vehicle leaves the picture and comes back for its next trip.

**Which vehicle.** The timetable does not name the type. Each vehicle gets one of the types that run on all its lines, and no
type is used more often than the companies own it.

**Overhead wires.** Only 572 of about 22,100 masts are on the map, all on main railway lines. All others are placed by rules: a mast
between the tracks where there is room, a mast beside the track, or a wire across the street from house to house or from
mast to mast. Masts keep away from carriageways, tracks and houses. So the masts are plausible, not surveyed.

## Contents of transit.pkl

A dict. `header` and `body` are for the browser. The rest repeats the same data in readable form for other steps.

| Key | Content |
|---|---|
| `header` | dict that becomes JSON: units, table of arrays, lines, texts of the destination signs, stops, vehicle types |
| `body` | bytes with all arrays, little endian, each starting at a multiple of 4 |
| `paths` | list of dict(kind, xy in metres, s = distance along, levels = [(from, to, kind, layer)]) |
| `patterns` | list of dict(line, mode, dir, head, path, points = distances of the front, stops, side, with_passengers) |
| `stops` | stop number of BKK -> dict(name, e, n) |
| `types`, `line_types`, `taxi` | sizes, bodies, doors and sRGB colours of all vehicle types; the types of each line; taxis |
| `metro` | dict(lines with colours, stations, entrances with position, stairs or lift, direction of the stairs) |
| `standing_trains` | trains at the platforms of the big stations: type, and line from rear to front |
| `feed` | version of the timetable |

Kinds of level: 1 bridge, 2 tunnel, 3 under a building. Heights are not stored. Take the height of the ground, and on a
bridge the height of its deck.

### Rules that are easy to miss

- All distances belong to the front of the vehicle. If flag 8 of a pattern is set, its first distance is that of the rear:
  add the length of the vehicle. This happens where a tram turns back on the spot, because trams of different length stand there.
- Flags of a pattern: 1 the line comes in from outside the drawn area, 2 it goes out, 4 no passengers (a movement at the
  terminus), 8 see above, 16 the vehicle runs backwards (cogwheel railway and funicular going down).
- The day repeats. Look for vehicles at the second `t` and also at `t + 86400`, because night trips run on after midnight.
- A body of a vehicle has two guides: distances from the front at which it follows the track. Its axis goes through these two
  points of the path. A body without guides hangs between its neighbours.
- `side` of a stop: -1 the platform is on the right, 1 on the left, 0 not known.
- Colours of a type: `body` is the paint below the windows, and all of the wall if there is no `upper`. `upper` is the paint
  around and above the windows, `band` a stripe below them.

### Decoder for the browser

`transit_check.py` takes this code from here, runs it in node, and compares it with `transit_pack.Reader`.

```js
class Transit {
  // header: the parsed JSON. buffer: ArrayBuffer with the arrays.
  constructor(header, buffer) {
    const kinds = { u1: Uint8Array, i1: Int8Array, u2: Uint16Array, i2: Int16Array, u4: Uint32Array, i4: Int32Array };
    const a = this.a = {}, u = this.u = header.units;
    for (const name in header.arrays) {
      const [kind, offset, count] = header.arrays[name];
      a[name] = new kinds[kind](buffer, offset, count);
    }
    this.types = header.types;
    this.polylines = [];
    this.seconds = Uint32Array.from(a.profile_pattern, (p, k) => {      // how long each profile takes
      let t = 0, i = a.profile_first[k];
      for (let n = a.pattern_first[p + 1] - a.pattern_first[p] - 1; n > 0; n--, i++) t += a.run[i] + a.dwell[i] * u.dwell;
      return t;
    });
    const n = a.chain_type.length;
    this.slots = Array.from({ length: 2 * 288 + 1 }, () => []);         // the vehicles of every five minutes of two days
    this.from = new Float64Array(n);                                    // when each vehicle is seen first and last
    this.to = new Float64Array(n);
    const flags = leg => a.pattern_flags[a.profile_pattern[a.leg_profile[leg]]];
    for (let c = 0; c < n; c++) {
      const i = a.chain_first[c], j = a.chain_first[c + 1] - 1;
      this.from[c] = a.leg_start[i] * u.start - (flags(i) & 1 ? 0 : u.linger);
      this.to[c] = a.leg_start[j] * u.start + this.seconds[a.leg_profile[j]] + (flags(j) & 2 ? 0 : u.linger);
      for (let k = Math.max(0, Math.floor(this.from[c] / 300)); k * 300 < this.to[c]; k++) this.slots[k].push(c);
    }
  }

  // Polyline of a path in metres: x east, y north, s distance along.
  path(k) {
    if (this.polylines[k]) return this.polylines[k];
    const a = this.a, x = [], y = [];
    for (let i = a.path_first[k]; i < a.path_first[k + 1]; i++) {
      const piece = a.path_piece[i] >> 1, px = [a.piece_start[2 * piece]], py = [a.piece_start[2 * piece + 1]];
      for (let j = a.piece_first[piece]; j < a.piece_first[piece + 1]; j++) {
        px.push(px[px.length - 1] + a.delta[2 * j]);
        py.push(py[py.length - 1] + a.delta[2 * j + 1]);
      }
      if (a.path_piece[i] & 1) { px.reverse(); py.reverse(); }
      for (let j = x.length ? 1 : 0; j < px.length; j++) { x.push(px[j] / this.u.cm); y.push(py[j] / this.u.cm); }
    }
    const s = new Float64Array(x.length);
    for (let i = 1; i < s.length; i++) s[i] = s[i - 1] + Math.hypot(x[i] - x[i - 1], y[i] - y[i - 1]);
    return this.polylines[k] = { x: Float64Array.from(x), y: Float64Array.from(y), s };
  }

  // Point of a path at a distance, and the direction there. Beyond its ends the path goes straight on.
  at(k, distance) {
    const { x, y, s } = this.path(k);
    let lo = 0, hi = s.length - 1;
    while (hi - lo > 1) { const m = (lo + hi) >> 1; if (s[m] <= distance) lo = m; else hi = m; }
    const d = s[hi] - s[lo], dx = (x[hi] - x[lo]) / d, dy = (y[hi] - y[lo]) / d, q = distance - s[lo];
    return { x: x[lo] + dx * q, y: y[lo] + dy * q, dx, dy };
  }

  // null, or { kind, layer } where the path is on a bridge (1), in a tunnel (2) or under a building (3).
  level(k, distance) {
    const a = this.a, cm = distance * this.u.cm;
    for (let i = a.level_first[k]; i < a.level_first[k + 1]; i++)
      if (cm >= a.level_from[i] && cm <= a.level_to[i]) return { kind: a.level_kind[i], layer: a.level_layer[i] };
    return null;
  }

  // Part of the way between two stops that is done after x of the 16 equal steps of time. A smooth curve without overshoot.
  // comes, goes: true where the line crosses the border of the drawn area. There the vehicle is moving. At a stop it stands.
  share(section, x, comes, goes) {
    const n = this.u.knots, o = section * (n - 1) - 1, knots = this.a.knots;
    const f = k => k <= 0 ? 0 : k >= n ? 1 : knots[o + k] / this.u.fraction, d = k => f(k + 1) - f(k);
    const slope = k => {
      if (k === 0) return comes ? d(0) : 0;
      if (k === n) return goes ? d(n - 1) : 0;
      const p = d(k - 1), q = d(k);
      return p * q <= 0 ? 0 : 2 * p * q / (p + q);
    };
    const i = Math.min(Math.floor(x), n - 1), t = x - i, m0 = slope(i), m1 = slope(i + 1), e = d(i);
    return f(i) + t * (m0 + t * (3 * e - 2 * m0 - m1 + t * (m0 + m1 - 2 * e)));
  }

  // Distance of the front along the path, some seconds after the start of a profile.
  front(profile, seconds, length) {
    const a = this.a, u = this.u, pattern = a.profile_pattern[profile];
    const first = a.pattern_first[pattern], last = a.pattern_first[pattern + 1] - 1, flags = a.pattern_flags[pattern];
    let t = seconds, i = a.profile_first[profile];
    for (let k = first; k < last; k++, i++) {
      const x0 = a.point_dist[k] / u.cm + (k === first && flags & 8 ? length : 0), x1 = a.point_dist[k + 1] / u.cm;
      if (t <= 0) return { front: x0, stands: true };
      if (t < a.run[i]) {
        const comes = k === first && (flags & 1) !== 0, goes = k === last - 1 && (flags & 2) !== 0;
        return { front: x0 + (x1 - x0) * this.share(a.point_section[k], t / a.run[i] * u.knots, comes, goes), stands: false };
      }
      t -= a.run[i];
      if (t <= a.dwell[i] * u.dwell) return { front: x1, stands: true };
      t -= a.dwell[i] * u.dwell;
    }
    return { front: a.point_dist[last] / u.cm, stands: true };
  }

  // All vehicles at a second of the day (0 to 86400, fractions allowed).
  vehicles(clock) {
    const a = this.a, u = this.u, out = [];
    for (let t = clock; t <= clock + 86400; t += 86400) for (const c of this.slots[Math.floor(t / 300)]) {
      if (t < this.from[c] || t >= this.to[c]) continue;
      const end = a.chain_first[c + 1];
      let leg = a.chain_first[c];
      while (leg + 1 < end && a.leg_start[leg + 1] * u.start <= t) leg++;
      // In a break the vehicle stands where its next leg begins.
      if (leg + 1 < end && a.leg_start[leg] * u.start + this.seconds[a.leg_profile[leg]] <= t) leg++;
      const profile = a.leg_profile[leg], start = a.leg_start[leg] * u.start, pattern = a.profile_pattern[profile];
      const { front, stands } = this.front(profile, t - start, this.types[a.chain_type[c]].length);
      out.push({
        chain: c, type: a.chain_type[c], line: a.pattern_line[pattern], head: a.pattern_head[pattern], path: a.pattern_path[pattern],
        front, stands, turned: (a.pattern_flags[pattern] & 16) !== 0,
        trip: t >= start && t < start + this.seconds[profile] && !(a.pattern_flags[pattern] & 4),
      });
    }
    return out;
  }
}
```

## Contents of rails.pkl

A dict with `tracks` and `overhead`.

`tracks` is a list of dicts, one for each piece of track between two switches: `kind` (tram, hev, rail, cog, metro,
narrow_gauge, funicular), `state` (active, disused, construction), `gauge` in mm, `service` (None for main tracks, or yard,
siding, crossover, spur, slipway), `bridge`, `tunnel`, `covered`, `layer`, `electrified`, `voltage`, `xy` in metres, `length`,
`ways` (OpenStreetMap numbers), `zone` (core or outer). Metro tracks in tunnels are included and have `tunnel` True. Leave
them out when drawing. `embedded` should say if the rails lie in paving, but the map knows it for 3 tracks only. Better
decide by the ground: rails inside a carriageway lie in paving.

`overhead` has three parts. Heights are metres above the rail.

- `masts`: record array (e, n, height, direction in radians, what, kind). what: 0 on the map, 1 between the tracks, 2 beside
  the track, 3 carries a wire across the street, 4 leg of a portal.
- `cross`: record array of straight pieces (e0, n0, h0, e1, n1, h1, what, kind). what: 0 arm, 1 wire across, 2 beam of a portal.
- `wires`: list of dict(kind, what, xyz). what: 0 contact wire, 1 carrying cable above it.
- `kinds`: names for the numbers in `kind`.

Contact wires are 5.5 m high for trams, HEV and the cogwheel railway, 5.6 m for trolleybuses and 6.0 m for main railways.
Trolleybus wires are pairs, 0.6 m apart.

`objects.pkl` has masts and span wires of its own (`mast`, `span`). They follow the same lines but stand in other places. Draw
only one of the two sets. The set here fits the smooth rails, and its arms and wires end at the masts and house walls.

## What is estimated

- Masts and wires, except the 572 masts from the map.
- Which vehicle gets which type. The timetable does not say it. The types per line are those that Wikipedia names. For
  the night lines 905 and 917 it names none.
- Lengths of the single modules of Combino and CAF, places of the bogies of CSMG and TW 6000, length of the cogwheel
  train (28.6 m), of a funicular car (6.6 m) and of the train of the Children's Railway (57.4 m), some sizes of buses.
- Colours without a RAL number. They were measured on photographs. Light and camera change them, so they are only near.
- Trains at the platforms of the big stations: 60 % of the tracks that end there and 20 % of the others have one.
- Seconds. The timetable has whole minutes.

## What is still wrong

- 1,170 of 15,168 breaks at a terminus (7.7%) found no free place or no way. In these the vehicle disappears 20 s after
  its arrival and comes back 20 s before its next trip. This happens most often at the bus terminus at Újpalota (145
  times a day), the trolleybus terminus at Örs vezér tere (114), Széll Kálmán tér (buses, 77), Csepel (HEV, 57),
  Batthyány tér (buses, 48) and Deák Ferenc tér (buses, 47).
- Vehicles do not look at each other. In 1055 of 64,734 looks at a vehicle (every ten minutes from 6 to 24 h) it stood
  or drove inside another one (1.6%). Traffic lights are not in the plan either. The game must keep distances itself if
  this shows.
- The missing departures belong to lines that leave the drawn area and come back, or only touch it: 114 (1,352), 168E
  (278), H8 (17), H9 (5), 169E (3). Only the longest part of such a line is drawn.
- On five patterns of the H8 the timetable file gives wrong distances for the stops. They are measured from the
  positions of the stops instead.
- When a new trip begins, the standing vehicle can jump a little. The day has 23,060 such changes. In half of them the
  middle of the vehicle moves by less than 1 cm, in 144 by more than 3 m, at most by 4.6 m (lines 105, 221 and 81).
- Five times a day an empty bus of line 112 makes a round trip of 7.6 km at Keleti pályaudvar instead of a short loop. A
  short trip shares the path of the long line, and `RoadTurns.plans` in `transit_turns.py` looks for the stop only on
  the first or last three streets of the path. It should look where the stop lies on the path.
- Some bus corners are tighter than a bus can drive: line 111 with 1.7 and 2.2 m, trolleybus 83 with 2.3 m, line 16 with
  3.4 m.
- Speeds follow the signs on the map. Where the printed time is tight a run is up to 10 % quicker. So a few buses reach
  81 km/h and HEV trains 72 km/h.
- No picture of the Karsan Atak was found. The pictures of the BYD buses show them in other cities.
- The map does not say where tram rails lie in paving and where in grass or gravel.
