# Sound

Everything one hears is computed in the browser with the Web Audio API. There are no recordings and nothing is downloaded.
**Nobody has listened to these sounds yet.** They were built on a machine without loudspeakers and judged by measuring only (see below). The first person with headphones should open the listening room.

```
node tools/serve.mjs 8080           # http://localhost:8080/sound_room.html : every scene and every single sound at a click
node tools/sound.mjs out strides    # renders scenes of web/src/audio/scenes.js in Chromium into WAV files (--list shows them)
python tools/sound_report.py --png sheet.png out/*.wav    # loudness, peaks, clicks, constant part, spectrograms
node --test tests/audio.test.mjs    # what needs no browser
node tests/audio.page.mjs           # the running game: start, refusal, menu, volumes, other tab, cost
```

## For the other parts

| Call | What it does |
|---|---|
| `g.audio.source(kind)` | a moving sound: `setPosition(x, y, z)` every frame, `setSpeed(v)` in m/s (else it follows from the positions), `signal(name)`, `stop()`. Works before the sound has started. Only the six loudest at the ear are played |
| kinds and signals | `tram` (doors, gong, brake), `car` (horn), `bus` and `trolley` (doors, brake, horn), `moto`, `boat` (horn), `brush` (step, creak: the enemy); also `truck train hev funicular taxi van ship ferry motorbike` |
| `g.audio.setVolume(name, v)`, `.volume` | `master effects city music`, 0..1; kept with `g.save` |
| `g.audio.setMute(on)`, `.setMusic(on)` | keys B and N |
| `g.audio.state` | `asleep` (waits for a click or a key), `on`, `hidden` (another tab is in front), `refused` (the browser says no; `.why`) |

A wrong kind, signal or volume throws. The messages that make a sound are listed in `MESSAGES` in `engine.js`; besides those in `docs/ENGINE.md` there is `lightning {distance}` in metres, which lets a flash be followed by its thunder.
From `g.player` the sound reads `vel state surf stride lean slide brake facing heading spin flip glide grind`; behind menus it looks at `g.paused`. The material under the wheels follows from the codes in `city/index.json` and from the names of the things in the street (tables at the top of `skate.js`).

## How it works

- `recipes_*.js` compute about 200 sounds as plain arrays; a worker does it (`bank.js`): skating, points and music after the city has loaded, everything else when somebody asks for it. The same name always gives the same sound.
- `skate.js`, `city.js`, `birds.js`, `bells.js`, `sources.js`, `walk.js`, `music.js` and `game.js` play them. `engine.js` holds them together, so that the same code runs in the game, in the listening room and in the measurements.
- `mixer.js`: buses for effects, city and music, echo of the street or of a hall (only while there is one), limiter, soft clipper at -1.3 dBFS. Every parameter glides (`Knob`); nothing jumps.
- A surface is stored over distance, not over time: speed plays it faster, while the resonances of boot and frame stay where they are.
- `space.js` sends two rays a frame through the collision world: one feels how close the houses stand, one asks whether a house hides a source.
- `places.js` (made by `pipeline/audio_places.py`) knows the noise of the streets and the green in cells of 128 m, 60 churches and the banks of the Danube.
- The music is composed bar by bar (`composer.js`): five modes that occur in Hungarian folk music, own melodies, 70 to 105 beats a minute. A combo adds instruments, standing still takes them away, the free walk has none. Points are played in its key and on its beat.
- The door signal of the trams is an invented motif, not the operator's.

## What was checked, and how

All scenes of `scenes.js` were rendered by Chromium's own audio engine (`OfflineAudioContext`, 48 kHz, 23 December 2026) and measured with `tools/sound_report.py`. All volumes at 1; the game starts with 0.8 for the whole and for the music, which takes 4 dB each.
In the free walk the city is 4 dB louder than while skating.

| Scene | Loudness, LUFS | Loudest 0.4 s | True peak, dBFS |
|---|---|---|---|
| strides: from standing to 10 m/s on asphalt | -23.3 | -20.4 | -9.7 |
| grounds: eleven surfaces at 9 m/s | -21.6 | -17.3 | -3.7 |
| faster: slabs from 1 to 23 m/s | -18.6 | -13.4 | -2.7 |
| jumps, landings after up to ten metres | -19.4 | -12.9 | -2.8 |
| slides | -18.2 | -12.8 | -3.5 |
| grinds: rail, ledge, bench, wire, roof | -21.6 | -15.9 | -3.8 |
| dive: a long fall, cords spread | -16.0 | -12.1 | -2.4 |
| wall ride and fall | -22.5 | -18.3 | -3.8 |
| wet road | -18.4 | -18.0 | -7.7 |
| square in the afternoon, free walk | -29.6 | -23.6 | -11.9 |
| City Park before sunrise in May | -30.7 | -24.2 | -12.7 |
| hills on an August night | -32.9 | -31.0 | -20.9 |
| heavy rain in a street, thunder | -22.2 | -17.9 | -7.2 |
| rain, heard under a roof | -27.5 | -25.9 | -14.3 |
| the Danube bank | -27.0 | -21.4 | -12.4 |
| footsteps on a pavement, then on a path | -31.8 | -29.8 | -13.9 |
| winter night with snow | -41.7 | -34.0 | -21.5 |
| storm on the hills | -23.4 | -17.8 | -6.9 |
| noon, 220 m from the Basilica | -23.5 | -18.5 | -7.0 |
| tram, car, bus, trolleybus, motorcycle at 7 m | -22.6 | -15.2 | -3.1 |
| the whitewasher | -22.3 | -12.7 | -2.8 |
| points, painting, tasks | -23.3 | -14.0 | -4.2 |
| music alone | -25.7 | -21.0 | -7.2 |
| as in the game, everything together | -18.6 | -11.9 | -2.3 |

The constant part is below 0.0006 of full scale everywhere. The report also counts sudden jumps of the signal. It finds none in square, park, hills, snow, storm, noon, traffic and quay, and 6 in the rain with thunder. In the scenes with skating, the whitewasher, points and music it finds 10 to 203; the places that were looked at are stones, joints, landings, blows and plucked strings, but not every one was looked at.
The rain scene was rendered before the water in the gutters was made 6 dB softer.

The first render of the scenes was also looked at as wave form and spectrogram, the second only for five of them (square, park, the game, the whitewasher, footsteps).

Compared with recordings (`docs/sources/sound.md`):

- Rolling: third octaves within a few dB of inline skates on asphalt from 250 Hz to 10 kHz; four wheels meet a joint as in the recording of a board on slabs; the motion of the bands was measured on the same recordings.
- Bells: hum, prime, tierce, nominal and four higher partials against a church clock; trams: the hump at 200 to 500 Hz and the tones near 1.8 and 4.5 to 5 kHz against a recording from Budapest; thunder, rain, leaves: third octaves; birds: shape, length and pitch of the phrases.
- A classifier (YAMNet, 521 kinds of sound) was asked what it hears. It is no substitute for ears: it judges short pieces, and it hears skates in only two of three real recordings of skates. It was useful to find mistakes. An earlier rolling sound with loud single stones was "fireworks" for it, the hum of the city was "explosion" until it kept more treble.

What it hears now (mean over the piece, 0 to 1): strides: vehicle 0.22, train 0.14; setts: vehicle 0.56; path: water 0.55, rain 0.50; wet road: rain 0.35; square: vehicle 0.15, bird 0.09; dawn: bird 0.27; noon: bell and church bell 0.18; rain: rain 0.43; tram in a curve: train 0.26; music: music 0.96.

What it does not hear, by the same measure:

- **Skates.** Three recordings of skates score 0.53, 0.21 and 0.79 as "skateboard", ours 0.00 to 0.05. Our rolling is a plausible vehicle for it, not a skate. Five other settings of the motion, the joints and the stones gave 0.01 to 0.04 and more fireworks, so the present one stayed.
- **Footsteps** in the free walk: 0.04. Seven shoes and four kinds of path were tried alone and the pair was chosen by this classifier. In the scene the shoe on the pavement is better than before (fireworks 0.08 instead of 0.58), the path is not (explosion 0.40 instead of 0.25).
- **The scrape on a wooden bench**: fireworks 0.47 (0.65 before the last change).
- **Rain under a roof**: eruption 0.68, explosion 0.49. Softer gutters did not help (0.56 and 0.62 before). The cause is not found.

## Cost

All times were taken on a machine with four cores and 50 to 70 programs waiting for them.

| What | Value | How measured |
|---|---|---|
| Main thread, a frame, skating beside a tram | mean 0.57 ms, median 0.2, nine of ten below 0.5, 99 of 100 below 11.9, worst 49 | `tests/audio.page.mjs`, 600 frames of the running game, wall time |
| the same, free walk | mean 0.22 ms, median 0.1, nine of ten below 0.2, 99 of 100 below 2.9, worst 20 | the same, 300 frames |
| the same, 24 scenes without the game | means 0.07 to 0.42 ms, 99 of 100 below 0.2 to 3.6 ms | `tools/sound.mjs`, wall time |
| Audio thread | 8 to 10 % of a core in the skating scenes, 11 to 15 % with everything together, 3 to 9 % in the city, 14 % under a roof in the rain | processor time of the thread, `tools/sound.mjs` |
| Sounds that play at the same time | 23 to 33 while skating, 12 in the free walk | the page test, three runs |
| Memory | 35 MB after the start (132 sounds), 65 MB if every sound has been asked for | sum of the buffers |
| Computing the first sounds | 4.1 s of processor time in a worker, after the city has loaded; all 205 take 6.5 s | processor time in Node; on the busy machine the first ones took 17 to 23 s |
| Downloads | 0 bytes of sound; about 260 KB of source files before compression | size of `web/src/audio` |

The aim was 1.5 ms a frame. Mean, median and nine of ten frames keep it; the slowest hundredth does not. Wall time also holds the time given to other programs, which is the likely reason, but this was not shown: it has to be measured again on a quiet machine. The clock of the browser counts in steps of 0.1 ms.

## Not finished

- Nobody has listened. Loudness between the parts was set by numbers, taste was not.
- The sound of the wheels has the spectrum and the motion of recordings, but the character of a skate is only partly there (see above).
- No room for the inside of a tunnel or a courtyard beyond the two echoes (street, hall).
- Trams, traffic and boats sound only when the part that moves them calls `g.audio.source`.

What failed on the way, so that nobody tries it again: rolling built from many single strikes with the statistics of recordings (sounds like fireworks), noise with the right spectrum but no motion (sounds like wind), motion that is as strong in fast as in slow changes at full speed (crackles).
