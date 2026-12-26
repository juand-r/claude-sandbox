# The air, the light and the river

Sky, clouds, sun, moon, stars, haze, fog, rain, snow, wet and snowy surfaces, exposure, light of the street lamps, the Danube. How it works and what other parts may use.

| File in `web/src/render/` | What it does |
|---|---|
| `air.js` | table `WEATHER`; how one weather turns into another (`step`), how the ground gets wet and dries, how snow lies and melts |
| `atmosphere.js`, `atmosphere_worker.js` | scattering of light in clean air, haze and ozone; colour of the sky for a height of the sun, colour of the sunlight, position of the sun |
| `cloud_noise.js` | the four noise textures of the clouds, made once at the start in a worker (3.6 MB with mip levels) |
| `clouds.js` | traces the clouds into a map of the sky, their shadows into a map of the city |
| `sky.js` | light for the hour, white balance, exposure; draws sky, sun, moon, stars; haze and fog as GLSL |
| `exposure.js` | how far the picture itself moves the exposure |
| `water.js`, `piers.js` | waves and colour of the river, what of them the eye sees; white water at the piers of the bridges |
| `weather.js` | falling rain and snow, splashes; wet ground, puddles, lying snow in the light pass; halos of the lamps in fog |

## What others read and write

`g.weather` (write): name of the chosen weather, one of `clear fair broken overcast rain fog snow`. The air goes there by itself within some seconds.
`g.sky.settle()` makes it so at once.

`g.air` (read only): the state of the air now. The fields are listed at the top of `air.js`. For most parts these are enough:

| Field | Meaning |
|---|---|
| `rain`, `flakes` | rain and snow falling now, 0..1 |
| `wet`, `snow` | wetness of the ground and lying snow, 0..1; the ground dries in about three minutes, faster when the clock runs; in winter snow stays eight times longer |
| `cover` | share of the sky under clouds |
| `fog`, `fogTop`, `mist` | fog per metre at the ground, height above the sea up to which it is thick, morning mist over the river 0..1 |
| `wind`, `windDir` | 0 calm .. 1 storm; where it blows to, like `cam.yaw` |

`g.sky.lamps` (write, or leave it `null`): brightness of a street under lamps around the camera, in units of the sun above the air. The exposure at night follows it.
`g.sky.indoor` (write): 0..1, lets the exposure open much further for rooms.
`g.sky.exposure`, `g.renderer.light` (read): exposure; direction and colour of sun or moon, light of the sky (`zenith`), `share` = share of the sun that comes through the clouds on average.

In shaders the same values stand in the uniform block `Frame`: `uWeather` (wet, snow, cover, wind), `uFall` (rain, flakes, direction of the wind), `uFog`, `uFog2`.

## Functions for shaders

| GLSL | Import | For |
|---|---|---|
| `vec3 skyAt(vec3 d, float rough)` | `SKY_PICTURE` from `sky.js`; bind `g.sky.picture` as `tSkyPic` | everything that mirrors the sky: finished sky with clouds and fog, without the disc of the sun, one read, blurred for rough surfaces |
| `vec4 airBetween(vec3 dir, float dist)` | `SKY_LOOKUP + HAZE_LOOKUP` from `sky.js`, call `g.sky.uniforms(u, r)` and bind `g.sky.tex` as `tSky` | haze and fog in front of things drawn in `drawAfter`: `c = c * a.w + a.rgb` |
| `float airPass(vec3 dir, float dist)` | `FOG_LAYERS` | only the share of the light that passes, for lamps and other points of light |
| `vec3 toneMap(vec3 c, float saturation, float deep)` | `TONE` from `core/glsl.js`; `deep` is `r.deep` | things drawn over the finished picture in `drawOver(g, r)` |

**`Surface.bare` is the share of snow and standing water that is kept away**: 1 on tram rails, grates and cleared pavements, about 0.6 in wheel tracks, 0 elsewhere (the default).
Rain and snow need nothing else from the surfaces; they use the normal, the sky visibility and the roughness. While snow lies, `trodden()` in `world/ground.js` sets `bare` by the class of the ground:
streets are slush, pavements are trodden in patches, parks and yards stay white. Snow with a high `bare` lies in patches and is grey.

`drawOver(g, r)` is called for every feature after the tone curve, with the finished picture as target (output size, no depth buffer; compare with `r.t.depth` as `weather.js` does).

## How the clouds work

A cloud is a smooth outline from a repeating map of 36.9 km (where, how high, how thick) with billows of two sizes cut into it. The outline works like a distance, so the
rays take long steps through the empty air. A ray is followed for every direction of the upper half of the sky and stored in a square map (octahedral, 1024 x 1024 at 1080p,
half floats). The map does not hold colours but shares: of the sunlight, of the light of the sky, of the light from the ground, and what passes through. The colours are put in when
the map is read, so they follow the sun in every frame.

Such a map is a key frame. A new one is drawn in 128 tiles over 1.7 seconds while two older ones are blended, each shifted for the wind and for the way of the camera since it
was drawn. Nothing steps and nothing waits. The shadow map (512 x 512 for 18.4 km, repeating) is drawn a few rows at a time along the sun. At a jump of the clock or the weather
(`r.reset`) everything is drawn at once.

The light of the clouds on the city comes from 8 x 4 means of the map, read back some frames later.

## Light and exposure

Units: the sun above the air is 1 (133 000 lux). The moon and the glow of the city are about a hundred times stronger than in reality, so that nights keep some shape.

The exposure follows the light that falls on open ground (`Sky.expose`). It does not make up for all of the loss of light: rain is about a stop darker than sun, dusk two, night two and a half.
A meter then looks at the picture and corrects half of what is left (`trimFor` in `exposure.js`), because a narrow street in the rain gets far less light than the open ground: up to 2 stops brighter by day,
one at night, 0.4 darker. Under closed clouds while the sun is up it corrects 85 per cent (`FOLLOW_GREY`), up to 2.8 stops, towards a picture that is 0.4 stops brighter (`MEAN_GREY`): a photographer lets a grey sky go white and shows the street. This takes some seconds; after a jump the first measurement counts at once. The history of the temporal filter is multiplied by the change of the exposure (`uKeep`).

The tone curve (`TONE` in `core/glsl.js`) is AgX with more contrast in the middle and light tones and less of it in the dark ones, and with the lightest tones lifted by 8 per cent, because AgX alone never gets near white. Fitted to the percentiles of 314 photographs by day and 23 at night. With full contrast everywhere, 11 to 38 per cent of a street picture
were black (below 12 of 255); in photographs it is one per cent by day and three at night.

By day this left pictures milky: the darkest twentieth of a picture was 54 of 255, in photographs it is 33. `deepen()` in `core/glsl.js` is therefore a last step on the finished brightness, an S through black, 0.6 and white.
`deepTone(night, rain)` says how strong it is: 1.2 by day, 0.48 in rain, 0 at night, where nothing needs it. The exposure meter looks before the curve and does not notice it; the drawing (`pencil.js`) turns it round with `undeepen()`,
so that its paper keeps its colour, and drawn figures (`MODEL_TOON`) get light that makes up for it (`TOON_KEEP` in `passes.js`). `tests/tone.test.mjs` holds the curve to the percentiles of the photographs.

One white balance is used for all light, so that sky and streets belong together:
noon is white, evenings stay warm, the blue hour blue, grey days grey.

Two corrections follow photographs and not physics (39 pictures of Budapest under a blue sky were measured: median of the sky 115, 161, 218; shade nearly grey). While the sun stands high, the open sky
is drawn 20 per cent brighter and its colour 30 per cent stronger (`DAY_SKY`), and the light of the sky on walls and streets loses 45 per cent of its blue (`GREY_SHADE`; in 151 more pictures dark grey things have as much blue as red, one in five 1.14 times as much). Both fade out between 30 and 8 degrees.

## Night

Lamps are four times as bright as in reality (`LUX` in `world/lamps.js`), so that lit streets and lit windows fit into one exposure. Measured on photographs taken after dark: asphalt near by 75 to 80 of
255, asphalt further on in a wide street 110 to 150, the sky 12 to 25 and nearly grey, median of a whole picture 62.

A road seen at a flat angle is two to three times as bright as a matt surface of its colour (`lampOn`), most of all where the light comes from ahead; this is what the road tables of the CIE say and the reason
why streets look bright at night. Wet and polished ground gets one broad highlight from the direction most of the light comes from. Level ground under a film of water is seen as many small
facets like the river (`facet`), so that lamps, windows and the sky stand in long streaks on wet streets. Places between two lamps get light from the mean of the streets around (`Lit.mean`).

## The river

The Danube is brown with silt (`BODY` in `water.js`); what is blue or white in it is the sky. Under a blue sky and seen at a flat angle the real river is blue as well: in nine photographs from the banks blue over red is 0.6 to 2.5, median 1.5 (linear light), in the game 1.2 from the quay and 1.6 from the Margaret Bridge. Long waves are sines, waves below 4 m are noise that runs along at the speed of such waves. Waves smaller than a pixel
become roughness: the light pass sees the pixel as many small facets (`facet`), only those that lean so that the eye can see them. Seen at a flat angle these are the ones that lean towards the eye: so the far river
mirrors the sky high above the horizon and only a third to a half of its light. `inWaves` takes the mean over four facets, always the same four of a pixel: one read of the sky for each, and one of the probe for the part
that looks close above the horizon, where the lit banks are at night. This is smooth at once. What the picture itself shows of the banks is looked up along one facet, picked at random for each pixel and frame, up to
about 1 km away. Its two random numbers must not come from one pattern (`pick`): interleaved noise drew fine diagonal lines on the river. A mirror of the mean surface would be as bright as the horizon itself.
The path of the moon on water has 6 % of what its light would give (`MOON_PATH` in `passes.js`), because the moon of the game is about a hundred times too strong.

The nearest eight piers of the bridges make a white bow wave and two lines of foam (`piers.js`). Their places were measured on the bridge models; when a bridge is moved or built anew, the table must be changed.

## Fog

Haze belongs to the sky model: things far away take the colour of the horizon behind them. Fog and mist are layers that are even up to some height and thin out above; their sum along a ray has a
closed form, so there are no steps to be seen. Direct light that the fog takes away comes back as light from all sides. The mist over the Danube lies between 98 and about 105 m above the sea on calm
mornings, longest in autumn; it is torn into patches that drift.

At night the fog is lit by the lamps of the city. The nearest 72 lamps get a halo each: light that is scattered once on its way to the eye falls off with 1 / distance from the lamp. It is drawn only
in fog or mist.

## Cost

Counted, not timed on a graphics card (there was none). At 1080p, tier `high`, per frame:

| Part | Texture reads, millions |
|---|---|
| tiles of the next key frame and rows of the shadow map | 0.15 clear, 0.5 fair, 0.6 broken, 1.2 overcast, 1.3 rain, 1.5 snow |
| small picture of the finished sky | about 0.5 |
| sky pass | 8 for each pixel of sky |
| haze pass | 3 for each pixel |
| river, in the light pass | as other mirrors; the short waves cost four hashes each (six waves) and the foam at most eight boxes, no textures |

Memory: about 30 MB of textures at 1080p, 25 of them the three key frames. On the main thread the light for the hour takes about 0.1 ms, an answer of the sky worker
(they come only while the sun or the haze changes) another 0.1 ms; everything else is below what the clock of the browser can measure. Rain is one draw of 24 000 triangles, snow one of 33 000, splashes one of 2 000.
