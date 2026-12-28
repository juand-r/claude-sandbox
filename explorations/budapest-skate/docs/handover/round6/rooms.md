# Area `rooms`: what one sees through a shop window

The person: "Kadar Etkezde is a restaurant but through the windows it looks like a clothing store." Every kind of shop has to look like itself through its window, by day and at night, from across the street and with the nose at the glass.
The owner `places` decides where each shop is and which trade it has; you furnish the trades.

## What is known

- web/src/world/facade/rooms.js: `display(Pane, House)` picks by chance what stands in the window (dummies in clothes, goods on steps, posters, a film or curtain, or nothing) and `inside()` draws the room as a box with shelves of boxes and bottles.
  The shader does not know what the shop is.
- web/src/world/facade/trades.js (main line, new) lists 36 trades and which kinds of places belong to each. Add `int trade` to `struct House` in surfaces.js, set in `tenantOf()`; until `places` delivers the true number, use a stand-in by chance
  with the true shares (1,607 bars and pubs among 21,851 places, and so on: count them in objects.pkl). tools/facade.mjs shows single houses on an invented street; give it a way to choose the trade.
- An earlier owner wrote: "a small picture sheet of real displays would do more than further shapes".

## To do

1. **Think about how such windows really look** and look at photographs (Commons: restaurants, cafés, étkezde, söröző, pékség, cukrászda, virágbolt, könyvesbolt, dohánybolt, gyógyszertár, fodrászat, ABC ... in Budapest). By day the glass mirrors the
   street and the room behind it is dark, with lamps, tables near the glass, a bar at the back; at night the room is bright and one sees everything. On the glass: menu, opening hours, stickers. By law one cannot see into the state's tobacco shops:
   their windows are covered.
2. **Rooms in layers.** The suggestion: for every trade (two or three variants for the frequent ones: restaurant, café, bar, clothes, grocery, hairdresser, office) a few flat layers at true distances behind the glass, front display about 0.4 m, furniture
   and people-high things about 1.5 m, back wall about 4 m, with their own transparency, drawn by yourself from simple models rendered offline (pipeline step with its own small models of tables, chairs, counters, shelves, cakes, bottles,
   mirrors, dummies ...). They move against each other when one walks by. Repeat sideways without a visible rhythm; colours of walls, cloths and lamps vary with the seed. Restaurants: tables with cloths, chairs, glasses, lamps above, a bar at the back.
   Kádár Étkezde: find photographs; make a variant for the traditional étkezde (chequered cloths, soda siphons, pictures on the walls) and let places called Étkezde, Vendéglő, Kisvendéglő, Söröző use the old-fashioned variants.
   If another way gives more for less, take it and say why.
3. Cost: at most 4 MB of textures at tier high, 1.5 MB at low, 2 MB in the packed game, nothing in the first load (until the sheet is there the room stays as simple as today); few texture reads, and only for shop glass near enough to see something.
   Texture formats go through core/compress.js.
4. Night: which shops are open when (`openNow()`: restaurants and bars late, bakeries early, offices by day), light by trade (warm lamps over tables, cold tubes in a grocery), shutters.
5. Look at ten trades from 20 m, 5 m and 1 m, by day, in the evening and at night, at tier low and high; then walk along Ráday utca, Király utca, Váci utca and Pozsonyi út with your own packed regions. Does any window look like the wrong kind of shop?
6. No real brands or logos beyond what the signs already say.

All this belongs to the layer of today: keep it in its own files (docs/ERAS.md) so that another time can bring its own sheet.
Reports before you: round2_shops.txt, round5_houses.txt, round2_night.txt; docs/ENGINE.md (Facades).
