export const meta = {
  name: 'budapest-city-data',
  description: 'Build the city data for the Budapest skating game and research its look',
  phases: [
    { title: 'Data', detail: 'terrain, buildings, roofs, ground, objects, transit' },
    { title: 'Research', detail: 'reference game, landmarks, facades, materials' },
  ],
}

const CTX = `You are one of several specialists building "Pamacs", a browser game: an inline-skating trick game set in the whole of Budapest, realistic and fast. The model is Dan Luu's "Off the Page: skate through Vancouver" (https://danluu.com/game/vancouver/), but everything in ours is original.

START by reading these three files, they are the shared agreement:
- /home/user/claude-sandbox/explorations/budapest-skate/docs/PLAN.md
- /home/user/claude-sandbox/explorations/budapest-skate/docs/CONTRACT.md (paths, coordinates, area, intermediate file formats, rules for shared work)
- /home/user/claude-sandbox/explorations/budapest-skate/pipeline/common.py (projection and area helpers, use them)

Working rules:
- REPO=/home/user/claude-sandbox/explorations/budapest-skate, RAW=/home/user/budapest-raw, BUILD=/home/user/budapest-build. Python is /home/user/budapest-raw/venv/bin/python (numpy, scipy, shapely 2, pyproj, osmium, rasterio, duckdb, trimesh, manifold3d, skimage, cv2 installed; osmium-tool, gdal, CGAL 5.6 and gcc/clang are installed system-wide).
- The machine has 4 cores and 15 GB RAM shared by about 8 agents working at once and no GPU. Keep each process under 2.5 GB and 2 threads. Split jobs longer than about 2 minutes, cache intermediate results on disk so that a rerun is quick, and never leave a process running when you finish.
- geofabrik.de, overpass-api.de and opentopography.org are NOT reachable from here. BBBike, Overture (S3, see below), Wikimedia Commons, Wikidata, Zenodo, AWS open data, opengeohub.org, ambientCG and Poly Haven are reachable. If a host resets the connection, do not hammer it, find another source.
- Wikimedia asks clients to go slowly: at most 1-2 requests in parallel, thumbnails of at most 1280 px instead of originals, User-Agent "budapest-game-data/1.0". Never send personal data anywhere.
- Write ONLY the files you own (named in your task). Do not run git. Do not edit CONTRACT.md; if the contract must change, say so in your answer.
- Code: clear, modular, commented where the reason is not evident, no silent fallbacks, constants named. Your scripts must rebuild your result from RAW with one command.
- Verify your result twice: numerically against something independent, and visually, by rendering PNG previews into BUILD/preview/ and LOOKING at them with the Read tool. Fix what looks wrong. Report what is still wrong.
- Record sources (address, licence, date, what was used) in REPO/docs/sources/<your topic>.md, and explain there how your step works and its measured quality, in plain English, short sentences, no jargon, no italics.
- Your final answer is data for the lead, not prose for a reader: fill in the schema exactly and honestly. Do not claim checks that you did not do.

YOUR TASK
`

const RESULT = {
  type: 'object',
  properties: {
    summary: { type: 'string', description: 'What was done and how, at most 250 words' },
    files: { type: 'array', items: { type: 'string' }, description: 'Absolute paths of the files written, each with a short note on content and size' },
    numbers: { type: 'array', items: { type: 'string' }, description: 'The key measured numbers (counts, errors, sizes, timings)' },
    format_notes: { type: 'array', items: { type: 'string' }, description: 'Anything a reader of your files must know beyond the contract, including every departure from it' },
    problems: { type: 'array', items: { type: 'string' }, description: 'What is still wrong, missing or unverified' },
    advice: { type: 'array', items: { type: 'string' }, description: 'What the lead should know or do next' },
  },
  required: ['summary', 'files', 'numbers', 'format_notes', 'problems', 'advice'],
}

const run = (label, phase, task) => agent(CTX + task, { label, phase, schema: RESULT })

const buildings = async () => {
  const b = await run('buildings', 'Data', `Owner of BUILD/buildings.pkl and of REPO/pipeline/buildings*.py, REPO/docs/sources/buildings.md.

Make the building model of the whole city exactly as in the contract: core (about 98,000 buildings) and outer ring (everything within 3 km of the core).

1. Footprints from RAW/bp.osm.pbf: building=* ways and multipolygons and building:part=*. Where a building has parts that cover most of it, draw the parts and drop the outline; otherwise draw the outline. Clean the geometry (valid, no slivers, no near-collinear points, no duplicates or overlaps between buildings beyond 0.3 m; snap walls of touching neighbours together, because the next step finds party walls by contact). Compare with Overture Maps (duckdb, release 2026-12-16.0, theme=buildings; this works: LOAD httpfs; SET http_proxy from the HTTPS_PROXY environment variable without "http://"; CREATE SECRET s (TYPE s3, PROVIDER config, KEY_ID '', SECRET '', REGION 'us-west-2'); read_parquet('s3://overturemaps-us-west-2/release/2026-12-16.0/theme=buildings/type=building/*') with a bbox filter) and add buildings that OSM lacks, if they are real.
2. HEIGHTS are the hard part and matter most for realism. OSM has building:levels for only about 27,000 of 144,000 buildings and height for about 2,200. Find the best other source and judge it against the OSM levels: EUBUCCO (https://eubucco.com, https://docs.eubucco.com, its newer versions have heights and construction years for Hungary), 3D-GloBFP (Zenodo 15459025, 15487006, 15487037 and siblings), GlobalBuildingAtlas LoD1, Copernicus Urban Atlas building height 2012, Copernicus GLO-30 surface model minus the GEDTM30 terrain, anything else. Report the median and 90th percentile error of each against buildings with known levels. Then combine: known height first, then known levels (storey height depends on style: about 4.2 m for an eclectic apartment house with a 5 m ground floor, 2.8 m for a panel block), then the best dataset, then a model that learns from neighbours in the same block, district, footprint size, type and year. Hold out a sample and report the error of the final result. Party-wall neighbours in a block of apartment houses must come out at similar, not random, heights.
3. Year, style and use: from OSM tags (start_date, building, amenity, shop, architect, building:architecture, name), EUBUCCO years or types, Wikidata where cheap, and otherwise from the urban fabric (district, footprint shape, courtyard, plot coverage, height, regular spacing of long slabs for panel estates). Check at least 40 known places by hand: Andrassy ut and the Grand Boulevard are eclectic, Ujlipotvaros around Pozsonyi ut is modern30, Obuda centre (Florian ter), Kelenfold and Fure utca are panel, the Castle district is baroque, Vaci ut is new_office, Buda hills are villa and house, Zuglo is mixed.
4. Roofs: shape, height and material by style and by OSM tags (roof:shape, roof:material, roof:colour, roof:levels, 12,700 shapes are tagged). Apartment houses before 1914: hipped or gabled with red-brown tile, 35-42 degrees. Panel, slab60, offices: flat. Domes and towers only from tags.
5. Mark the buildings of well-known landmarks with "landmark" keys (lower case ascii with underscores), at least: parliament, buda_castle (all palace wings), matthias_church, fishermans_bastion, st_stephens_basilica, opera, hungarian_academy, gresham_palace, keleti_station, nyugati_station, deli_station, great_market_hall, national_museum, dohany_synagogue, museum_fine_arts, mucsarnok, vajdahunyad, szechenyi_bath, gellert_bath, rudas_bath, citadella, national_theatre, mupa, ludwig (part of mupa), balna, mol_campus, puskas_arena, papp_laszlo_arena, groupama_arena, bme_main, elte_law, corvinus, new_york_palace, parisi_udvar, ethnography_museum, house_of_music, elisabeth_lookout, vigado, sandor_palace, castle_garden_bazaar, st_anne_church, lehel_market, westend, arkad, allee, mammut, uvaterv or other towers over 60 m, bridges' towers if mapped as buildings, water towers (Margaret Island), Aquincum museum. List them with their ids.

Render previews: height map of the whole city, style map of the whole city, and close-ups (1 km) of the inner city, Ujlipotvaros, Obuda and a villa district.`)
  if (!b) return { buildings: null, roofs: null }
  const r = await run('roofs and walls', 'Data', `Owner of BUILD/roofs.pkl, BUILD/walls.pkl and of REPO/pipeline/roofs*.py, REPO/pipeline/roofs*.cpp, REPO/docs/sources/roofs.md. BUILD/buildings.pkl is finished; its author reports: ${JSON.stringify(b)}

The roofscape is what one sees of Budapest from Gellert Hill, from the Basilica and in flight: long red tile roofs that follow the streets around the courtyards, broken by fire walls ("tuzfal") where one house is taller than its neighbour. Make it right for all ~98,000 core buildings and, simply, for the outer ring.

Recommended way: CGAL 5.6 is installed (header only, link gmp and mpfr) and has the weighted straight skeleton extrusion (CGAL/extrude_skeleton.h). In a closed block, houses touch. A house's roof slopes only to its street and courtyard edges, never to a party wall. So either take the union of the touching houses of similar age, compute the skeleton of the union and cut it by the footprints, or give the party-wall edges a vertical (90 degree) slope. Cap the ridge height (deep houses get a flat top or a mansard). Keep eaves at each house's own height. Write a small C++ tool that reads polygons with edge kinds and writes meshes, driven by Python, with a simple and explicit fallback (counted and reported) where CGAL fails. Also make gabled, half-hipped, mansard, pyramidal, skillion, dome, onion, sawtooth and flat roofs with parapet, from the "roof" field. Detached houses and villas get gables or hips along the longer side.

Walls: classify every wall of every footprint: street side, courtyard side (inner ring or a side that faces the inside of the block), party wall. Remove what a neighbour hides, keep the exposed part of a party wall above a lower neighbour's roof as kind 2. Merge collinear pieces so that a facade is one wall (windows are laid out per wall), and split only where the kind changes. Walls and roofs must close without gaps at the eaves and gables.

Check: the area of each roof seen from above equals its footprint (report the distribution of the error), no triangle hangs below the eave, no NaN, normals point up, counts of walls by kind, triangles per building (mean, 95th percentile; aim for a mean under 25 roof triangles). Render previews from above with shaded slopes for the inner city, Castle, Ujlipotvaros and a villa district, plus two oblique 3D views (a small software renderer with numpy or trimesh ray casting is enough) and look at them critically.`)
  return { buildings: b, roofs: r }
}

const jobs = [
  () => buildings(),
  () => run('terrain', 'Data', `Owner of BUILD/terrain.npz, BUILD/terrain_far.npz and of REPO/pipeline/terrain*.py, REPO/docs/sources/terrain.md.

Make the bare-earth terrain in the format of the contract, with REPO/pipeline/terrain.py offering height(e, n) and water_level(e, n), vectorised and bilinear.

Candidates: GEDTM30 v1.2 (https://s3.opengeohub.org/global/dtm/v1.2/gedtm_rf_m_30m_s_20060101_20151231_go_epsg.4326.3855_v1.2.tif, cloud-optimised, read a window through /vsicurl/, check scale and offset), Copernicus GLO-30 surface model (https://copernicus-dem-30m.s3.amazonaws.com/Copernicus_DSM_COG_10_N47_00_E019_00_DEM/..., also N47 E018), the terrarium tiles on AWS. Compare them with known spot heights that you look up in OSM (ele=* on peaks, survey points, stations, churches) and in reference works: Janos-hegy 527 m, Gellert Hill 235 m, Castle plateau about 150-170 m, Harmashatar-hegy 495 m, Pest streets about 100-110 m, normal Danube about 96-97 m. Report the errors.

30 m data is too coarse for the places that matter, so improve it with OSM and knowledge:
- Pest must be smooth: remove noise from buildings and trees, but keep real gentle slopes (the ground rises from the river to Kobanya and Rakos).
- Castle Hill is a plateau with steep sides and walls (Halaszbastya, the bastions, Savoyai terrace, Toth Arpad setany); Gellert Hill has a rock face over the Danube; Sas-hegy, Rozsadomb, Martonhegy, Szechenyi-hegy, the quarries. Use OSM natural=cliff, barrier=retaining_wall, man_made=embankment, steps with step_count, roads with incline, contour-like paths, and the footprints of the bastions. Flatten along roads across the slope so that streets have no sideways tilt, and keep street gradients plausible.
- The Danube: cut the bed (3-5 m under the water), a flat water surface near 96.5 m with the small real fall from north to south, vertical quay walls where OSM maps them (Pest and Buda lower quays lie about 3 m above normal water, the upper quays about 8 m), natural banks elsewhere. Margaret Island, Obuda Island, Nepsziget, Csepel's tip, the Lagymanyos bay, lakes (Feneketlen-to, Varosliget lake, Naplas-to, Orczy). Small lakes need their own level.
- Railway embankments and cuttings where mapped.
The result must be good enough to skate on: no steps or spikes in streets. Report the distribution of slopes along all streets and list the worst places after fixing them.

Previews: hillshade of the core, close-ups of Castle Hill and Gellert Hill at full detail, a west-east profile through the Castle and one through Gellert Hill, compared with what is known.`),
  () => run('ground', 'Data', `Owner of BUILD/ground.pkl and of REPO/pipeline/ground*.py, REPO/docs/sources/ground.md.

Make the ground partition of the core and the lines, exactly as in the contract. Everything a skater rolls over comes from you, so it must be believable at eye level.

- Carriageways: OSM highways have centre lines. Get widths from width and lanes tags, area:highway polygons, parking lane tags, and otherwise from the class of the road and the free width between the building fronts on both sides (measure it: cast rays from the centre line to the nearest building or fence). Typical inner Pest street: 6-8 m carriageway with parking, 2-3 m pavements. Round the corners at junctions (kerb radius 4-8 m). Bridges and tunnels: give decks their own class and layer value, and leave the ground under them.
- Pavements (sidewalk) fill the space from the kerb to the building fronts in dense streets, and are 1.5-3 m strips elsewhere. Pedestrian areas and squares (plaza): Vorosmarty ter, Vaci utca, Szabadsag ter, Hosok tere, Kossuth ter, Deak ter, Szell Kalman ter, the Castle's setts, the quays.
- Surface from OSM surface tags (asphalt, sett, cobblestone, paving_stones, concrete, gravel...) and sensible defaults (Castle and parts of the inner city have setts).
- Parks, forests, grass, cemeteries, pitches, playgrounds, water, railway land, private yards (yard for plots with houses and gardens, court for inner courtyards and paved plots), parking areas, steps, rocks.
- Tram tracks: a corridor 6-7 m wide for double track, class by surface (paved in the street, grass, ballast), and "rail" lines for each rail (gauge 1435 mm) for trams, HEV and railways.
- Lines: kerbs (between road and sidewalk or tram bed, with dropped kerbs at crossings), markings (centre lines, lane lines from lanes tags, stop lines, zebra crossings from highway=crossing, bicycle lanes and bus lanes, parking bays), fences and walls (barrier=*), steps as polygons with direction and step count, railings.
- The class of the ground must not have gaps or overlaps. Prove it: the areas sum to the area of the core minus buildings within 0.1 percent, and no polygon is invalid. Drop slivers under 0.3 m by joining them to a neighbour.
- Keep it light: simplify curves to 5 cm near the centre and 10 cm elsewhere. Store the partition per 1024 m region in a dict keyed by (rx, rn) so that readers can load it piecewise, and say so in format_notes. Each region's polygons are cut at the region's edges.

Building footprints: read them straight from RAW/bp.osm.pbf (BUILD/buildings.pkl is made at the same time by somebody else; when it exists at the end of your work, check that its footprints agree with yours and rerun if needed).

Previews: map-like renderings at 0.25 m per pixel of Oktogon, Deak ter, the Castle, Szell Kalman ter, Moricz Zsigmond korter, a villa district and a panel estate, compared with what you know of these places.`),
  () => run('objects and trees', 'Data', `Owner of BUILD/objects.pkl and of REPO/pipeline/objects*.py, REPO/docs/sources/objects.md.

Place everything that stands in the streets and parks of the core.

- Trees: 31,800 are mapped in OSM one by one (natural=tree with species, genus, height, crown data where tagged). Check whether an open tree register of Budapest (Fokert, BKM, "Budapest fakataszter", OpenStreetMap imports) is reachable. Add the missing ones by rule: tree_row lines, avenues (Andrassy ut, the Grand Boulevard, Bartok Bela ut, Margaret Island, Varosliget, Nepliget, Tabor), parks, gardens of villa districts (large contribution to the look of Buda), cemeteries, panel estates. Species from tags, genus names and district habits: common hackberry (ostorfa), lime (hars), plane (platan), horse chestnut (vadgesztenye), Norway maple, ash, Sophora, robinia, poplar, willow at the water, black pine and spruce in gardens, oak and beech in the Buda forests. Do not list the trees of large forests one by one: write forest polygons with a density, a species mix and a height range into the same file (key "forest"), the game fills them in. No tree inside a building, on a carriageway or on a track. Street trees stand 0.8-1.2 m behind the kerb.
- Street furniture: 24,200 street lamps are mapped; fill the gaps along streets with a spacing by class (25-35 m) and choose a kind by place (historic cast-iron candelabra in the Castle, Andrassy ut, the quays and the bridges; hanging lamps on wires across inner Pest streets; modern masts on large roads). Benches, waste baskets, traffic signals (with direction), crossings, bus and tram stops with shelters, advertising columns, bollards, bicycle stands, post boxes, drinking fountains, fountains, kiosks, playground equipment, flag poles, cash points, statues and memorials (name, type; the well-known ones matter), catenary masts, parked cars (derive from parking lane tags, parking areas and street class: rows of parked cars along nearly every inner street are typical), containers.
- Shops and places: every shop, restaurant, cafe, bar, pharmacy, bank, theatre, museum, hotel, school with name and kind, and the wall it belongs to: nearest street-side building edge (building id, position along the wall, width guess), because the game draws signs and shop windows there. Read footprints from RAW/bp.osm.pbf; when BUILD/buildings.pkl appears, use its ids.
- Addresses: street name and house number points, and named streets, squares, hills, bridges, islands, quarters with positions and importance for the map and the place names on screen.
- Fences and hedges of gardens belong to the ground agent's lines, not to you.

Verify that nothing stands inside a building or in a carriageway (count), and look at previews of Oktogon, Varosliget, Margaret Island, the Castle and a villa street.`),
  () => run('transit', 'Data', `Owner of BUILD/transit.pkl, BUILD/rails.pkl and of REPO/pipeline/transit*.py, REPO/docs/sources/transit.md.

Trams are the pulse of Budapest: lines 2 along the Danube, 4 and 6 on the Grand Boulevard, 47, 49, 19, 41, 56, 59, 61, 1, 3 and the others, the HEV railways, the cogwheel railway (60), the funicular (Siklo), the Children's Railway, trolleybuses (72-83), buses, the four metro lines (stations and entrances only, no tunnels), suburban trains at the stations.

- From RAW/bkk_gtfs.zip and the OSM rails in RAW/bp.osm.pbf make for each tram, HEV and cogwheel line and direction a smooth track polyline that lies exactly on the mapped rails (map matching, error under 1 m except in tunnels), with stops as distances along it, and the departures of one normal weekday with the running times between stops, so that the game can compute from the clock where each vehicle is. Compact arrays, since this goes to the browser: aim for under 1.5 MB before compression for the trams, HEV, cogwheel, trolleybus lines and the 40 most important bus lines. Buses and trolleybuses follow their streets on the right-hand lane (match to the OSM ways, offset from the centre line).
- rails.pkl: all rails of trams, HEV and railways in the core and outer ring as centre lines with gauge, kind, bridge or tunnel, level, electrification, and the catenary (masts or wall-mounted span wires with positions, contact wire height 5.5 m for trams).
- Vehicle types by line with real dimensions, number of modules, colours and which lines use them today: Siemens Combino Supra NF12B (4, 6; 53.99 m), CAF Urbos 3 (short 34 m and long 56 m), Ganz CSMG (2, 47, 49 and others), Tatra T5C5 and T5C5K, TW 6000, Hev MX and MXA, Citaro, Volvo, Van Hool, Modulo, Ikarus 412T and Solaris trolleybuses, taxis (yellow by law), and give the paint colours as sRGB. Look the facts up, note the source of each, and collect 3-6 reference photographs of each main type from Wikimedia Commons into RAW/ref/vehicles/<type>/ with a JSON of author and licence (they are for modelling only and are not redistributed).
- Check: total length of the matched network against published figures, position of 20 known stops, a map preview of all lines, and an animation check: list how many trams are out at 08:00, 14:00 and 23:30 and compare with what is published or plausible.`),
  () => run('reference teardown', 'Research', `Owner of REPO/docs/reference.md. No other files in REPO.

Study the reference game so that ours matches its scope and feel, while ours remains original: describe ideas, rules and numbers in your own words and do NOT copy code, text, art or names into our repository beyond short factual descriptions.

Material: /tmp/claude-0/s/116568036333/scratchpad/ref/ holds index.html, f/ (all JavaScript modules, wasm and data, minified but with readable strings and some comments), v.mp4 (the 141 s video from the author's post; extract frames with ffmpeg, contact sheets are in fr/), share.jpg. The author's posts: "I had [an AI model] make Vancouver in the most ridiculous and excessive way possible... Instead of doing the standard blender + three.js, it built a custom ray tracer and 6000+ buildings, with thousands of real rooms from public photos/floorplans, and then put an inline skating trick game on top with enemies that turn the world from realistic ray-traced land to pencil drawing land... it uses too much memory for iPhone and runs poorly unless you have a pretty decent GPU (works ok for me on an M3 Max, but feels horrible on an M1 Pro) and I'm sure it's buggy." Comments under it praise the indoor areas and wall riding; one asks "what is the game? ... What is the fun? ... no real weight, react to every surface as if it's flat".

Answer, with evidence (file and string, or frame time):
1. The game "Off the Page": goal, rules, how painting spreads and how much, what enemies do and how they are beaten, levels or missions, scoring, combos, health, collectibles, boss fights, progression, tutorial text, ending, how long it lasts.
2. Movement: every trick and control (keyboard, mouse, gamepad, touch), speeds, jump heights, grinding, wall riding, wall running, gliding, breaking through windows, tuning constants you can find, camera behaviour.
3. Explore mode: walking, flying, places, time, weather, seasons, what is inside buildings, traffic, people, animals, boats.
4. Interface: start screen, settings, HUD, map, accessibility, phone behaviour, messages when something fails.
5. How the picture is made at the level of ideas: what is ray traced, denoising, resolution scaling, pencil look, character look, tiers for slow machines, memory, loading order, sizes.
6. Sound.
7. What is weak, by the author's words, the comments, and your own judgement from the video, so that ours can be better: above all speed, a clear goal, and weight in the movement.
8. A table: feature, how the reference does it, what ours should do in 24 hours, priority (must, should, could).
You may run it in headless Chromium (Playwright is preinstalled; args --enable-unsafe-webgpu --use-webgpu-adapter=swiftshader --enable-features=Vulkan), but it is very slow in software: the start screen works, the picture takes seconds per frame. If you get into the game, measure seconds per frame at 960x540 at the start position and take screenshots; put them in /tmp/claude-0/s/116568036333/scratchpad/ref/shots/. Do not spend more than about 25 minutes on running it.`),
  () => run('landmark research', 'Research', `Owner of REPO/docs/landmarks.json, REPO/docs/landmarks.md and RAW/ref/landmarks/.

About 60 landmarks and structures of Budapest will be modelled by hand (in code) by other agents, from what you gather. For each give: key (lower case ascii), Hungarian and English name, OSM ids (footprint, parts), position in our coordinates (use pipeline/common.py), orientation in degrees, overall dimensions (length, width, height of eaves, ridge, towers, domes, spires; bridges: spans, towers, deck width and height above water), year, style, the features that make it recognisable from afar and from the street, materials and colours (sRGB), lighting at night, and what a skater could do there (rails, ramps, stairs, curved roofs). Say which facts are looked up (with source) and which are estimated from photographs.

Download 6-12 photographs of each from Wikimedia Commons (1024-1280 px thumbnails: general views from several sides, one from above, details, one at night where useful) into RAW/ref/landmarks/<key>/, with a JSON file giving title, author, licence and address of each. They are for modelling only and are not redistributed. LOOK at them (contact sheets are quicker) and throw out useless ones.

Must include, in order of importance: Parliament; Buda Castle palace; Chain Bridge; Matthias Church; Fisherman's Bastion; St Stephen's Basilica; Gellert Hill with Citadella and Liberty Statue and the Gellert monument with waterfall; Liberty Bridge; Elisabeth Bridge; Margaret Bridge; Petofi, Rakoczi, Arpad and the K-hid and the railway bridges; Opera; Heroes' Square with the Millennium Memorial; Museum of Fine Arts; Mucsarnok; Vajdahunyad Castle; Szechenyi Bath; Keleti, Nyugati and Deli stations; Great Market Hall; Dohany Street Synagogue; National Museum; Academy of Sciences; Gresham Palace; Vigado; Danube promenade hotels (Marriott, InterContinental); New York Palace; Parisi udvar and Klotild palaces; Gellert Bath and hotel; Rudas and Kiraly baths; BME main building; Corvinus; Balna; MUPA; National Theatre with its ship-shaped garden; MOL Campus tower; Puskas Arena; Papp Laszlo arena; Groupama Arena; Ethnography Museum; House of Music; Elisabeth Lookout on Janos-hegy; Castle Garden Bazaar; Siklo funicular and tunnel portal; Sandor Palace; the Carmelite monastery; St Anne church on Batthyany ter and the market hall; Inner City Parish Church; Lehel market; Szent Istvan park and Pozsonyi ut buildings; Margaret Island water tower and music fountain; Budapest Eye wheel (Erzsebet ter); House of Terror; Kodaly korond; the metro 4 stations Fovam ter and Szent Gellert ter; Budapest Zoo gate and elephant house; Obuda gas works towers and Aquincum; the Kelenfold power station; the Kobanya brewery; Bem statue... add what is missing.
Finish with a proposal of how to divide them among about 14 modellers with equal work, naming for each the few details without which the building is not recognisable.`),
  () => run('facade research', 'Research', `Owner of REPO/docs/facades.md, REPO/docs/facades.json and RAW/ref/facades/.

The game draws the facades of 98,000 buildings by rule from a style, so the rules must be right. Study the real facades of Budapest and write the rules down in a form that a programmer can turn into a shader and a mesh generator.

For each style code of the contract (eclectic, secession, baroque, modern30, socreal, slab60, panel, new_res, new_office, villa, house, industrial_brick, industrial_shed, shed, church, palace, box, glasshouse): collect 15-40 photographs from Wikimedia Commons (search by street and house number: Commons has thousands of photographs of ordinary Budapest houses, for example categories "Buildings in Budapest by district", "Andrassy ut", "Nagykorut", "Pozsonyi ut", "Residential buildings in Budapest", "Panel buildings in Budapest"), at most 1024 px wide, with a JSON of title, author, licence, address. LOOK at them in contact sheets. Then give, measured from the pictures and not from memory:
- storeys, storey heights (ground floor, mezzanine, main floor, upper floors, attic), bay width, window width and height, pier width, share of glass, depth of the window recess, rhythm of the bays (A-B-A, corner emphasis, central projection), frequency of balconies, bay windows, gates, shops on the ground floor, basement windows;
- window types (double casement with fixed transom light: "kapcsolt gerebtokos ablak", modern wide windows, panel windows, loggias), frame colours, shutters and blinds;
- ornament: rustication, window surrounds, pediments, string courses, brackets, main cornice and how far it projects, pilasters, attic, balusters; ironwork of balconies; Art Nouveau ceramics;
- plaster colours as sRGB swatches with frequencies for each style and period, taken from pixels in soft light (correct for exposure and white balance as well as you can and say how), including soot and patches of missing plaster, repainted houses, painted panel blocks;
- roofs: material, colour swatches, slope, dormers, chimneys (many, tall, brick), aerials, fire walls with patches or murals, inner courtyards with access galleries (gangos haz: galleries of 1-1.2 m with iron railings on each floor), which is the most typical inner view of Budapest;
- ground floor: shop fronts, signs, awnings, gates (width, height, arch), graffiti up to 2 m, meter boxes, downpipes, street name plates (their real layout), house numbers;
- streets: paving patterns of pavements (basalt slabs, asphalt patches, "terko"), kerb stones, sett patterns, tram stops, lamps, bins, advertising columns, kiosks, typical parked cars and their colours.
Machine-readable part in facades.json: for each style the parameters with mean and spread, colour lists with weights, and a list of about 60-80 facade modules (window, door, gate, shopfront, balcony door, blind bay, cornice, string course, parapet, loggia, garage door, curtain wall panel, vent, gallery door...) with size in metres, a precise verbal and numeric description of their relief (depths in cm), and for which style and storey they are used. A 2D artist agent will draw these modules as height and material maps, so be exact.
Also list 150 buildings on the most visited streets (Andrassy ut, Nagykorut, Danube banks, Vaci utca, Castle, Bartok Bela ut, Rakoczi ut, Pozsonyi ut) with their real colour, storeys and special features, matched to OSM ids where you can.`),
  () => run('materials', 'Research', `Owner of DATA/tex/ (= REPO/web/data/tex/), REPO/pipeline/materials*.py, REPO/docs/sources/materials.md.

Choose, download and prepare the surface textures of the game from CC0 libraries (ambientCG: https://ambientcg.com/api/v2/full_json, Poly Haven: https://api.polyhaven.com). Only CC0.

The renderer is a WebGL2 deferred renderer. Two texture arrays of 512 x 512 layers with mipmaps:
- array A: RGB = albedo in sRGB, alpha = height (0.5 = mean);
- array B: R, G = tangent-space normal x, y (0.5 = zero, OpenGL convention, y up), B = roughness, alpha = ambient occlusion (cavity).
Deliver each layer as two lossy WebP files (quality tuned by eye, about 40-110 KB each; note that WebP loses alpha precision only if you ask it to, keep alpha lossless or near) or, if better, PNG for B, and a manifest DATA/tex/materials.json: ordered list with name, layer index, size in metres covered by one repeat, mean albedo (linear), mean roughness, source, licence. All must tile without visible seams, be free of baked shadows and strong large-scale contrast that would show the repeat, and be normalised: divide out low frequencies, keep the mean albedo plausible (plaster 0.35-0.6, asphalt 0.06-0.12, grass 0.05-0.1, brick 0.15-0.25, stone 0.3-0.5 in linear light) and set the mean of plasters to neutral so that the game can tint them with the colour of the house.

Layers (about 48): asphalt smooth, asphalt worn, asphalt patched, concrete smooth, concrete panels, concrete rough, sett small cube (basalt "kockako" 10 cm in fan or straight rows), sett large, paving slabs, brick paving, cobble, gravel, railway ballast, dirt, sand, grass short, grass long, forest floor with leaves, autumn leaves, rock (dolomite), plaster smooth, plaster rough, plaster weathered with missing patches, plaster dirty with streaks, limestone ashlar smooth, limestone rough blocks, sandstone, granite polished, marble, brick red clean, brick old, brick yellow, roof tile red beaver-tail ("hodfarku"), roof tile interlocking red, roof tile old brown with lichen, slate, standing-seam copper green, standing-seam zinc, bitumen felt with gravel, corrugated metal, painted metal, rusted metal, wood planks, wood parquet, painted wood, fabric or carpet, bark, moss, snow, glazed ceramic (Zsolnay) roof tile pattern base, terrazzo, white tiles.
If the libraries have no good match (small basalt setts in fans, beaver-tail tiles, Zsolnay tiles, keramit), generate it by code with proper heights and normals.

Also prepare: a tiling 512 blue-noise or white-noise texture, a tiling Perlin-Worley 3D noise for clouds (128 x 128 x 64, one byte, as a raw .bin.gz), a water normal map that tiles (two scales), a paper-grain texture and a set of pencil-hatching textures (6 tone levels that nest, in one RGBA pair, tiling, drawn by code with natural stroke variation in pressure, length and angle: this carries the look of half the game, make it beautiful and inspect it closely), grime and leak masks (streaks under sills, splash zone at the ground), and a leaf atlas (single leaves and small twigs of lime, plane, horse chestnut, maple, oak, robinia, pine with alpha, 1024 x 1024, from CC0 scans if you can find them, otherwise drawn by code) with matching normals.
Total size of all files under 9 MB. Render every texture tiled 3 x 3 under a raking light and look at it. Reject what looks computer-generated or repeats visibly.`),
]

log('Starting ' + jobs.length + ' jobs, at most 8 at a time')
const out = await parallel(jobs)
return out