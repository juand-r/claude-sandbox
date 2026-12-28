# Area `memory`: less memory and a sharper picture on tablets and phones

The game lost its graphics context on a large iPad when the map was opened. The owner `map` rebuilds the map and the way back. You make sure that the game itself is far from the limit, and then use what is won for a
sharper picture: the person's iPad draws 948x711 pixels today and shows them on 2732x2048.

## What is known (measured on version 5)

- Tier low at 1366x1024: 238 MB of textures and 124 MB of buffers. Largest: materials 30, pieces of house fronts 21, pictures for the distance 28 and 11, tree pictures, names 10, city meshes about 52, landmarks 27,
  props 9, near mesh 9, marks 16, shadows 8, paint 7, render targets about 45. Every entry with its maker: $S/v6/mem_low.txt, made by $S/v6/mem.mjs (formats marked "?" are counted with 4 bytes by mistake:
  0x8dbd is BC5, 1 byte; 0x8d62 is RGB565, 2 bytes).
- web/src/core/compress.js packs textures on the chip while loading, but only as BC7 and BC5. iPads do not offer these formats, or only the newest do, so there everything stays unpacked. They offer ETC2/EAC and ASTC
  (`gl.js` already asks for both extensions).
- In WebKitGTK here (offers BC, ETC and ASTC; draws in software) the web process holds 993 MB at the title, 1,371 at the start of the walk and 1,951 when all parts are there. A part of that is the software renderer. What the rest
  is, nobody knows: file packs kept after use, arrays kept after the upload, heaps of the workers, decoded sound (4 bytes for every sample) ...
- tests/play_ride.mjs noted that the memory of the headless browser grows by about 7 MB a second during a ride. Whether the game does it is open.
- `guessTier()` in web/src/core/settings.js gives `low` to every touch device.
- Apple publishes no limit. Reports in its forum speak of the graphics process being stopped on a 4 GB iPad.

## To do

1. Bring the WebKit driver into the repository as tools/webkit.mjs ($S/wk/wk.mjs; it must take a place in the queue of tools/shot.mjs like every browser) with a few lines about the packages it needs.
2. A full table of the memory of tier low at 1366x1024: textures, buffers, render targets, canvases, JavaScript heap, arrays, workers, sound. Then the growth: ten minutes of riding and flying at tier low; is there a leak in the game?
3. Pack the textures on chips without BC: write encoders for ETC2/EAC and, where they are better, ASTC 4x4, in the way of compress.js. Hints: ASTC with one partition, 16 weights of 3 bits and two RGB end colours of
   8 bits fits into 128 bits without the awkward three-valued digits; with alpha use weights of 2 bits, or the mode "RGB with scale, two alphas". ETC2 for opaque pictures takes half as much as BC7. Two-channel pictures
   (slopes) as EAC RG11. Compare the error with BC7 for each kind of texture. Before the first real use the program packs a small known picture, reads it back through a shader and compares; if that is wrong it leaves everything
   unpacked and says so in the console and in the settings page. ANGLE on Apple's chips is strict: check every call for errors in WebKit here.
4. Less of everything that nobody sees at tier low: size of far pictures and tree pictures on a small output, number of detailed regions, 32-bit where 16 would do, buffers kept twice, sound kept decoded. During a journey
   (map, place, travel) the old regions have to go before the new ones come: measure the peak, not only the end.
5. A choice of the tier for touch devices that uses what is there: a new tier or a changed one with a picture of about 1366x1024 or more where chip and memory allow. Start small and grow, as the resolution control already does for
   speed; the target is **below 230 MB for textures and buffers together with a clearly sharper picture than today**, and never above today's 362 MB. `settings.thrift` (0 normal, 1 less, 2 least) is the agreed name for
   steps down: the owner `map` raises it after an accident; you give each step its meaning (say about 180 and 130 MB).
6. Then look at tier low and the new one at 1366x1024 in twelve places (two at night, two in the air) and list what gives the picture away: blurred ground near the feet, edges of shadows like saw teeth ($S/v6/views/low/37*.png),
   far fronts that crawl, letters that cannot be read. Repair what costs little; say what the rest would cost. (Dotted edges of trees belong to the owner `street`.)
7. In the settings page one closed line "About this device": tier, size of the picture, format of the textures, megabytes, frames per second, name of the chip, accidents so far. The person can send a picture of it; without it we
   work blind.

Desktop tiers must not get worse: high stays below 350 MB and looks the same.

Reports before you: round1_speed.txt, round2_start.txt, round5_light.txt; docs/ENGINE.md ("What the textures hold", "Budgets").
