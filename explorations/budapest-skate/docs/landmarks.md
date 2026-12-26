# Landmarks of Budapest: reference for the modellers

This file is made by `pipeline/landmarks_ref/build.py`. Do not edit it. The same data for programs is in `docs/landmarks.json`. Sources, method and measured quality
are in `docs/sources/landmarks.md`.

## How to use an entry

Find your group in the table below. Then go to the section of your group. Every landmark there has the same parts.

- **Site line.** `Site(e, n, front)` goes into your script as it is. The origin is the middle of the outline. x runs to the right, y into the depth, and the main
  facade looks towards -y. `front` is a compass direction. All x and y in the texts use this frame.
- **Ground.** Give this altitude to `export(ground=...)`. It is the level in front of the main facade. Without it the kit takes the terrain at the origin, under the
  middle of the building, and on a slope your model floats or sinks by several metres. Read the number from `docs/landmarks.json` in your script
  (`landmarks.<key>.ground`), do not copy it: the terrain may still change. `site.ground(x, y)` counts from the terrain at the origin, so add
  `terrain - ground` from the JSON file to get z in your model. Let the walls reach 1.5 m below the lowest level round the outline.
  The terrain still has errors. In front of the hotels on the Pest bank it stands near 97 m, but the lowest laser points beside them are at 104 m. In front of the market
  hall on Batthyany ter it stands near 109 m, but the lowest laser points are at 102 to 104 m. Do not model slopes or steps that only the terrain shows and the
  photographs do not.
- **Bridges.** The front is the downstream side, so x runs along the bridge from Buda to Pest. With the given `ground` value z = 0 is the water. Levels in the texts that
  are "above sea level" become z when you take off 96.5. The surface of the road comes from the ground step, you model everything else. Tell the ground step
  how high the road is with `export(deck=...)`, see "Bridges" in `docs/LANDMARK_KIT.md`. The road levels that we know stand in the section of each bridge.
- **Replaces.** These OpenStreetMap buildings disappear from the generated city when your model is exported. Give the list to `export(replaces=...)`. Take out what
  you do not model. "In the park" names buildings that stay unless you model them.
- **Must have.** Without these details people from Budapest do not recognise the building. Make them first.
- **Looked up.** Values from a source that is named in brackets.
- **Estimated.** Values that we read off a photograph. We compared 13 of them with other sources. Half
  were right within about 5 percent, and the worst was 15 percent too high. Batthyany market is left out of this, because the ground there is not known well enough.
- **Colours.** Taken from daylight photographs. The number in brackets is the photograph. The light is not corrected: shade makes a colour too dark and too blue,
  evening sun makes it too yellow. Compare a few pictures before you decide.
- **Photographs.** They are in `/home/user/budapest-raw/ref/landmarks/<key>/`. Open `sheet.jpg` first, it shows all of them with their numbers. `plan.png` shows the
  outline, the two axes, the streets and, where it is known, where the photographs were taken. The photographs are only for modelling. Do not copy them into the game.

- **Letters in brackets inside the texts** name the source: W Wikipedia or Wikidata, O OpenStreetMap, D bridge album of the Danube Commission, N press,
  L satellite laser, E height data set EUBUCCO, P estimated from a photograph, M from memory and not checked.

When two values do not agree, trust them in this order: a looked-up value with two sources, the outline in OpenStreetMap, the satellite laser, one looked-up value,
an estimate from a photograph, a value from memory.

## Division among 14 modellers

There are 106 landmarks with 500 points of work together. The points only compare the landmarks with each other. They are our estimate. Each group has 34 to 38 points and lies in one part of the city, so that one modeller learns one place and one style.

Inside a group the order is the order of importance. When time runs out, leave out the last ones: the generated city then shows a plain building there.

| Group | Part of the city | Points | Landmarks (points) |
|---|---|---|---|
| 1 | Parliament and Lipotvaros | 36 | parliament 12, szabadsag_ter 7, palace_of_justice 5, academy_of_sciences 4, postal_savings_bank 5, national_unity_memorial 2, shoes_danube 1 |
| 2 | Bridges between the inner districts | 36 | chain_bridge 7, liberty_bridge 7, margaret_bridge 7, elisabeth_bridge 4, rakoczi_bridge 4, petofi_bridge 3, southern_railway_bridge 2, k_bridge 2 |
| 3 | Royal palace and the slope to the Danube | 38 | buda_castle 14, castle_garden_bazaar 8, siklo_tunnel 5, riding_hall 5, sandor_palace 3, carmelite_monastery 3 |
| 4 | North part of Castle Hill | 35 | matthias_church 9, fishermans_bastion 8, finance_ministry 6, szilagyi_church 5, magdalene_tower 3, national_archives 4 |
| 5 | Gellert Hill and its baths | 36 | gellert_bath 8, citadella 5, liberty_statue 5, gellert_monument 5, rudas_bath 4, cave_church 3, szent_imre_church 4, metro4_gellert 2 |
| 6 | Basilica and the Pest promenade | 36 | st_stephens_basilica 8, gresham_palace 6, klotild_palaces 5, vigado 5, budapest_eye 4, promenade_hotels 4, inner_city_church 4 |
| 7 | Little Boulevard | 34 | dohany_synagogue 7, national_museum 5, new_york_palace 7, parisi_udvar 5, madach_houses 3, zeneakademia 4, metro4_fovam 3 |
| 8 | Andrassy ut and the Grand Boulevard | 36 | opera 7, nyugati_station 7, kodaly_korond 6, vigszinhaz 4, house_of_terror 3, lehel_market 5, szent_istvan_park 4 |
| 9 | Heroes' Square and the west side of City Park | 36 | heroes_square 8, museum_fine_arts 6, mucsarnok 5, ethnography_museum 4, house_of_music 4, ice_rink 4, music_fountain 3, memorial_1956 2 |
| 10 | Inside City Park | 35 | vajdahunyad 14, szechenyi_bath 9, zoo 7, geological_institute 5 |
| 11 | South Pest bank | 35 | great_market_hall 6, balna 5, corvinus 5, national_theatre 7, mupa 3, athletics_centre 3, mol_campus 4, sote_tower 2 |
| 12 | Keleti, stadiums and Kobanya | 34 | keleti_station 8, puskas_arena 5, papp_laszlo_arena 3, groupama_arena 4, st_elizabeth_church 5, kobanya_church 6, kobanya_brewery 3 |
| 13 | Applied Arts, Technical University and west Buda | 36 | applied_arts 7, bme_main 6, kelenfold_power_station 5, szell_kalman_ter 4, deli_station 3, ludovika 3, varosmajor_church 3, korszallo 2, gul_baba 2, tv_tower 1 |
| 14 | Water town, Margaret Island, Obuda and the hills | 37 | st_anne_church 4, arpad_bridge 4, elisabeth_lookout 4, island_water_tower 3, batthyany_market 3, obuda_gasworks 4, northern_railway_bridge 2, kiraly_bath 3, bem_statue 2, aquincum 3, chairlift 2, military_amphitheatre 2, faluhaz 1 |

## What nobody may forget

The few details without which a landmark is not recognised, all on one page.

| Group | Landmark | Details |
|---|---|---|
| 1 | parliament | central dome with 16 sides, ribs, small gables round its foot and a tall spire; the two high steep halls left and right of the dome with four corner towers each; symmetric river front with rows of pinnacles and arcade; the white and dark red contrast |
| 1 | szabadsag_ter | Exchange: high temple-like entrance with towers; National Bank with statue rows and copper roof; obelisk |
| 1 | palace_of_justice | portico with triangular gable; bronze chariot on top; two square open towers left and right of the gable, higher than the chariot |
| 1 | academy_of_sciences | raised middle block with statues; round-arched windows in pairs; flat outline with cornice |
| 1 | postal_savings_bank | green patterned roof; wavy brick crest like a folk embroidery; bees and hives |
| 1 | national_unity_memorial | long smooth ramp down between dark walls; flame block at the end |
| 1 | shoes_danube | the row of single and paired shoes on the very edge |
| 2 | chain_bridge | two arched stone towers with a heavy cornice and the arms over the arch; double chains of flat links in the right curve (low point just above the deck in the middle) with vertical hangers; four lions on blocks; lamps along the chains at night |
| 2 | liberty_bridge | the hollow curve of the top girders with crossed lattice under them; four masts in two gates with cross beam, arms and pointed roof; birds with open wings on gold balls; the green colour |
| 2 | margaret_bridge | the bend at the middle pier with the island arm (the Pest arm turns 26 degrees to the south-east of the Buda arm, O); six flat arches with thin posts between arch and deck; winged figures on the pier heads; paired lamps |
| 2 | elisabeth_bridge | white portal pylons, legs slightly leaning in and joined only at the top and under the deck; cables in planes between road and footway with hangers about every 18 m; no other support in the river |
| 2 | rakoczi_bridge | five red masts with their tilted white mirrors; slanting braces to the deck; flat thin deck |
| 2 | petofi_bridge | lattice girder under the deck, deeper at the piers; two river piers with rounded ends; long plain deck |
| 2 | southern_railway_bridge | three parallel trusses with a row of triangles, no verticals on top; four spans on stone piers |
| 2 | k_bridge | level top (no arch); equal narrow panels with K-shaped bars; tall and narrow like a cage; pale paint with rust; wooden footways outside |
| 3 | buda_castle | one large ribbed copper dome on a tall round drum with columns and lantern over the middle of the river front; long front with three storeys, columns in the middle and at the ends; terrace walls below; round bastion and Mace tower at the south end; Turul on its high stone post |
| 3 | castle_garden_bazaar | symmetric middle with a gate pavilion under two small turquoise domes, statues and two curved ramps; long rows of round arches; two small palaces at the south end; Ybl kiosk across the road |
| 3 | siklo_tunnel | two stepped cars on a steep double track; tunnel gate with columns and heavy lintel; roundabout in front |
| 3 | riding_hall | curved dark roof with corner domes over a cream-white hall with a row of big arched windows; rearing horse statue; double stairs in the high wall; Main Guard with columns |
| 3 | sandor_palace | white block with low gable and relief band; four columns at the door with balcony; flag |
| 3 | carmelite_monastery | high red hipped roof; theatre front with tall middle windows and coat of arms; long plain wing |
| 4 | matthias_church | Matthias tower: square to the gallery, then eight-sided, then stone spire with pinnacles; tiled roof with diamond pattern in orange, brown, green and white; small Bela tower with its own tiled spire on the other side of the front; rose window between them |
| 4 | fishermans_bastion | seven towers with stone cone roofs, the biggest at the north end; continuous arcades of round arches; great stairs in the middle in line with the church front; equestrian statue of King Stephen between bastion and church |
| 4 | finance_ministry | two slender stone turrets with pointed tops beside the middle; row of big round arches at the ground floor and an open arcade above; steep dark patterned roof with small pointed corner roofs; Holy Trinity column in front |
| 4 | szilagyi_church | slim tower at the north-east corner with eight-sided tiled spire; star-like plan with gables under a high tiled tent roof; red brick |
| 4 | magdalene_tower | tower that changes from square to eight sides with buttresses; standing stone window; low walls |
| 4 | national_archives | steep patterned roof; round-arched stone front; the gate |
| 5 | gellert_bath | two round corner towers with green copper caps at the ends of the river front; steep red middle roof with a green lantern on top and the word GELLERT below it; beige ribbed dome over the bath entrance on the north side; rows of rounded balconies |
| 5 | citadella | long U-shaped wall with round bastions at both ends; openings and park; relation to the Liberty Statue on the river side |
| 5 | liberty_statue | figure with the palm leaf held flat over the head and dress blown back; tall concave pedestal; two side groups |
| 5 | gellert_monument | half circle of columns with the bishop holding up a cross; waterfall in steps below; symmetric stairs with arches; steep rock |
| 5 | rudas_bath | Turkish dome with little glass eyes; roof pool at the south end; long low front |
| 5 | cave_church | cave opening with terrace; convent with small towers at the river corner |
| 5 | szent_imre_church | two towers with stepped green helmets; gable front between them |
| 5 | metro4_gellert | striped spiral tunnel; pavilion with dome on the square |
| 6 | st_stephens_basilica | dome on a drum with columns and ribs; two square towers with small domes; big entrance arch under a gable; round apse with columns at the back |
| 6 | gresham_palace | high middle with rounded gable and two slim turrets; waves of balconies with iron rails; gold accents |
| 6 | klotild_palaces | two equal towers facing each other, mirrored; crown lanterns on top |
| 6 | vigado | five high round-arched windows over arched doors; corner blocks with small towers; deep cornice with stone figures |
| 6 | budapest_eye | thin double rim with spokes, 42 cabins; A-shaped legs; slow turning |
| 6 | promenade_hotels | zigzag balconies of the Marriott; long horizontal bands of the InterContinental; promenade in front |
| 6 | inner_city_church | pair of towers with helmets and a low gable between them; Gothic choir with pointed windows; position right beside the bridge |
| 7 | dohany_synagogue | two eight-sided towers with clock and onion domes; horizontal stripes; round window |
| 7 | national_museum | eight Corinthian columns with triangular gable with figures; great stairs with side walls; long low wings |
| 7 | new_york_palace | stepped tower in the middle with obelisk-like top; small towers left and right; big arched cafe windows with lamps |
| 7 | parisi_udvar | narrow high front with twin towers to the square; dense vertical ornament; passage |
| 7 | madach_houses | big arch in the middle with a tower-like block over it; red brick; two equal wings with arcades |
| 7 | zeneakademia | sitting Liszt statue above the middle door; heavy pillars with flower ornaments; glass fan canopy |
| 7 | metro4_fovam | crossing concrete beams at odd angles; escalators; light from a glass roof on the square |
| 8 | opera | open porch with arches and balcony with columns over it; statues on the parapet; large stepped roof behind |
| 8 | nyugati_station | big triangular glass gable with fan-like bars; two pavilions with twin towers; long hall behind |
| 8 | kodaly_korond | four curved fronts; corner turrets; statues at the corners of the gardens |
| 8 | vigszinhaz | large dark dome with a lantern over the middle; bowed middle with columns and a gable with the name; iron and glass canopy |
| 8 | house_of_terror | black projecting frame with cut-out letters, five-pointed star and arrow cross; grey house |
| 8 | lehel_market | two rows of golden yellow balconies; red steel trusses, stairs and masts on the roof, together like a ship; strong colours everywhere |
| 8 | szent_istvan_park | rounded balconies in stacks; even roof line round a green square open to the river |
| 9 | heroes_square | column with winged figure holding crown and cross; seven riders at its foot; two curved colonnades with 14 statues and four chariot groups on top; patterned paving |
| 9 | museum_fine_arts | eight-column portico with gable full of figures; stairs; recessed wings with columns |
| 9 | mucsarnok | porch with six columns and gold mosaic gable; red brick with cream frames; low long hall behind |
| 9 | ethnography_museum | concave line of the roof between two raised ends; pixel lattice on the edges; green roof with stairs |
| 9 | house_of_music | round holes in a thin wavy round roof; gold leaf ceiling; trees through the roof |
| 9 | ice_rink | middle pavilion with dome; long low wings with arches; terrace on the ice |
| 9 | music_fountain | round basin with rings of jets; music well as small temple with dome |
| 9 | memorial_1956 | triangle of posts that grow higher and denser to the tip |
| 10 | vajdahunyad | lake front with bay windows, round towers and the high pointed Nebojsa tower; gate with two towers and the bridge; Jak chapel with stepped portal; baroque wing with domed roofs |
| 10 | szechenyi_bath | three domes in the south-east front, the middle one the highest; yellow colour; yard with pools and curved wing with columns |
| 10 | zoo | gate with pointed dome, elephants and polar bears; turquoise domes and minaret; Great Rock |
| 10 | geological_institute | blue tiled steep roofs; globe with four Atlas figures on top; brick bands round windows |
| 11 | great_market_hall | patterned roof; brick front with big window and two corner towers; long hall with side halls |
| 11 | balna | smooth glass body with a triangle net that bulges out at the south end; two brick halls below; open mouth at the end |
| 11 | corvinus | three projecting blocks and two long wings; statues at the middle block; rows of arched windows |
| 11 | national_theatre | ship bow in the pool; semicircular front with rows of columns; spiral tower |
| 11 | mupa | big box with a deep open front and thin columns; coloured light at night; irregular vertical windows |
| 11 | athletics_centre | thin white ring roof with open middle; ring of slanting posts; terrace round it |
| 11 | mol_campus | curve between low wing and tower; white edges; rounded glass crown with garden |
| 11 | sote_tower | slab with horizontal bands; wide low base |
| 12 | keleti_station | huge half-round window in a gate-like front; statue group on top; two side blocks with columns |
| 12 | puskas_arena | 38 upright towers all round; oval with a thin roof ring; open middle |
| 12 | papp_laszlo_arena | flat rounded silver shell that hangs over its glass foot; terrace with stairs |
| 12 | groupama_arena | eagle with spread wings; shell with rounded corners and horizontal bands |
| 12 | st_elizabeth_church | two equal towers with eight-sided spires; patterned roof |
| 12 | kobanya_church | slim high tower over the end of the church with eight-sided tiled spire and four corner turrets; patterned roofs |
| 12 | kobanya_brewery | tower with a pyramid roof; chimney; long stone halls with arched windows |
| 13 | applied_arts | green tiled dome with yellow lantern; steep patterned roofs with little gables and spikes; open porch |
| 13 | bme_main | white middle block with eight columns and two pointed corner towers with red tiles; long brick wings with end towers; symmetry |
| 13 | kelenfold_power_station | twin gables with tall window strips; long yellow hall beside them with four thin chimneys in a row; one high red and white chimney; glass ceiling of the control room if rooms are built |
| 13 | szell_kalman_ter | folded fan-shaped concrete roof; clock; tower of the post palace |
| 13 | deli_station | long low glass hall with a folded white roof edge; broad outside stairs |
| 13 | ludovika | shallow middle part with five tall arched windows between flat pilasters, a broad gable with a relief and three arched doors; long cream wings of three storeys under a red tiled roof |
| 13 | varosmajor_church | stepped blocks; tall window between the front blocks; separate tower with open frame top |
| 13 | korszallo | cylinder with about 17 white rings on a narrow foot over a wide base |
| 13 | gul_baba | eight-sided tomb with dome; white arcade round the yard |
| 13 | tv_tower | thin mast with red and white bands and guy ropes; square concrete tower beside it |
| 14 | st_anne_church | two towers with layered onion helmets; gently curved front; cream and green |
| 14 | arpad_bridge | flat haunched girder on many piers; round ramp to the island; tram in the middle |
| 14 | elisabeth_lookout | three or four round steps that get thinner; arcade ring near the top; round parapets |
| 14 | island_water_tower | eight legs with arches; wide tank with balcony; cone roof with lantern |
| 14 | batthyany_market | tall gabled middle with a huge arched window; two low wings with battlement-like edge; brick stripes |
| 14 | obuda_gasworks | three thick towers close together and one slim higher tower with clock-like windows; caps with little lanterns |
| 14 | northern_railway_bridge | truss of equal panels on stone piers; single track and side path |
| 14 | kiraly_bath | one large and three small domes with glass eyes and half moon; low stone walls; corner house |
| 14 | bem_statue | pointing arm, hat with feather, long coat; tall block with names |
| 14 | aquincum | grid of low walls; temple front of the museum |
| 14 | chairlift | moving chairs on a cable between masts |
| 14 | military_amphitheatre | oval ring wall with two gates |
| 14 | faluhaz | length and height in one piece; colour fields |

## What is not known

4 landmarks have a gap. All others have texts, dimensions, photographs and colours.

| Landmark | Gap |
|---|---|
| national_unity_memorial | some dimensions are from memory and not checked |
| shoes_danube | no height is known |
| metro4_gellert | no height is known |
| metro4_fovam | no height is known |

## Group 1: Parliament and Lipotvaros

### Hungarian Parliament Building (`parliament`)

Országház. Rank A, seen by every player. Work: 12 points. Built: 1885-1904. By: Imre Steindl. Style: Gothic revival with a Renaissance dome.

`Site(431.10, 1019.76, 96.4)`, ground=106.1 (in front of the main facade). Outline: 265.4 m along x, 118.6 m along y.
Metres above sea level: terrain at the origin 106.2. Terrain round the outline: front 106.1, back 103.5, left 104.7, right 106.3, lowest 103.4, highest 108.8.
Replaces: `r3199085`.
OpenStreetMap has 132 building parts here, the highest 96 m. Their boxes and heights are in the JSON file.

**Must have**

1. central dome with 16 sides, ribs, small gables round its foot and a tall spire
2. the two high steep halls left and right of the dome with four corner towers each
3. symmetric river front with rows of pinnacles and arcade
4. the white and dark red contrast

**Looked up**

- 268 m: length along the river (Wikipedia)
- 123 m: greatest depth, 118.6 measured without steps (Wikipedia)
- 96 m: height to the top of the dome (Wikipedia)
- 27 m: height tag of the whole outline. On photograph 01 the eaves of the river wings are at 20 m and their small steep roofs reach 25 m, measured from the terrace (OpenStreetMap)
- 48.5 m: ridges of the two high halls beside the dome (OpenStreetMap)
- 66.2 m: two towers of the river front (OpenStreetMap)
- 56.2 m: the eight middle-sized towers (OpenStreetMap)
- 44 m: corner turrets (OpenStreetMap)
- 75 m: top of the dome shell, without the spire (OpenStreetMap)

**Estimated**

- 67.9 m: tip of the two slim spires beside the dome (photograph 01)
- 29.9 m: tops of the gables of the middle block (photograph 01)
- 20.1 m: eaves of the long river wings (photograph 01)
- 60.3 m: tip of the corner spires of the two high halls (photograph 01)
- 44.9 m: ridge of their roofs (photograph 01)
- 34.1 m: eaves of their roofs (photograph 01)
- 94.7 m: tip of the dome spire (photograph 01)
- 67.6 m: top of the red dome, foot of the spire (photograph 01)
- 51.7 m: foot of the red dome (photograph 01)

**Look**

- From far: the outline of Budapest: a long white comb of pinnacles along the water with a steep dark red ribbed dome with a spire in the exact middle
- From the street: from Kossuth ter a broad stair with two lions leads to the main door; pointed arches, stone kings and dukes between the windows, dozens of small towers, all roof edges closed by rows of pinnacles
- At night: warm yellow light on all sides until late at night; the dome glows; the strongest reflection in the river
- For the skater: huge smooth square of light stone with water basins and flagpoles; stairs with wide stone cheeks at the lions; the river side arcade; dome and roof ridges are the dream line of the game: ridge 268 m long with the dome as a quarter pipe in the middle
- How to build it: the greatest single work of the project. OpenStreetMap has 132 parts with heights: use them as a skeleton. Make one bay, one pinnacle, one middle tower, one gable, and repeat. The far version may have 4000 triangles because it is always in view
- State today: in use; the cleaning of the stone is finished, the walls are nearly white
- Materials: walls: white to light grey limestone, very finely carved; roofs: dark red-brown tiles or metal, dome ribs dark with gold points; windows: dark, pointed, with stone tracery
- Colours: stone `#d3c9b8` (03); roofs, dark red tiles `#896059` (03)
- Photographs: 12 pictures
- Articles: https://hu.wikipedia.org/wiki/Orsz%C3%A1gh%C3%A1z , https://en.wikipedia.org/wiki/Hungarian_Parliament_Building , https://de.wikipedia.org/wiki/Parlamentsgeb%C3%A4ude_(Budapest)

### Stock Exchange Palace and Szabadsag ter monuments (`szabadsag_ter`)

Tőzsdepalota és a Szabadság tér emlékművei. Rank B, full model. Work: 7 points. Built: 1902-1905; memorial 1945. By: Ignac Alpar (both palaces). Style: late eclectic with Assyrian and Greek details.

`Site(676.95, 646.29, 81.7)`, ground=106.3 (in front of the main facade). Outline: 144.2 m along x, 71.6 m along y.
Metres above sea level: terrain at the origin 106.6. Terrain round the outline: front 106.3, back 106.6, left 106.4, right 106.7, lowest 106.3, highest 106.8.
Replaces: `r11832`, `r11844`.
Places (x, y): National Bank (-41.7, -209.5) `r11844`; Soviet war memorial (85, -99.4) `w310824694`; square (-7.3, -101.2) `w544527749`; interactive fountain (-93.6, -101.1) `w223261686`; memorial of the German occupation (-78.5, -99.1) `n2971327855`.

**Must have**

1. Exchange: high temple-like entrance with towers
2. National Bank with statue rows and copper roof
3. obelisk

**Looked up**

- 144.3 m: front of the Stock Exchange (OpenStreetMap)
- 15 m: height of the Soviet war memorial (OpenStreetMap)
- Laser: middle 24.6 m, high parts 28.9 m, top 35.7 m above the ground in front (130.9, 135.2 and 142.0 m above sea level; 90 points)

**Look**

- From far: two huge grey palaces facing each other over a park, the Exchange with two flat towers like temples
- From the street: giant columns, heavy rough stone, white obelisk with a gold star, water walls that open when you walk in
- At night: fronts lit warm
- For the skater: the interactive fountain; round paths of the park; steps of the Exchange with wide cheeks; the underground garage ramp
- How to build it: two large fronts in bays, both 5 storeys
- State today: old Stock Exchange empty and waiting for rebuilding (M); National Bank renovated until 2025 (M)
- Materials: Exchange: grey-brown limestone; National Bank: grey-yellow limestone, green copper roof; memorial: white stone, gold star
- Colours: Stock Exchange: stone of the towers `#898881` (07); Stock Exchange: slate roofs `#545656` (07)
- Photographs: 14 pictures
- Articles: https://hu.wikipedia.org/wiki/Szabads%C3%A1g_t%C3%A9r_(Budapest) , https://hu.wikipedia.org/wiki/T%C5%91zsdepalota_(Budapest) , https://en.wikipedia.org/wiki/Liberty_Square_(Budapest) , https://de.wikipedia.org/wiki/Szabads%C3%A1g_t%C3%A9r

### Palace of Justice (Curia) (`palace_of_justice`)

Igazságügyi palota (Kúria). Rank B, full model. Work: 5 points. Built: 1893-1896. By: Alajos Hauszmann. Style: eclectic with neo-renaissance and neo-baroque parts.

`Site(621.07, 1107.69, 268.4)`, ground=106.5 (in front of the main facade). Outline: 129.4 m along x, 67.4 m along y.
Metres above sea level: terrain at the origin 106.7. Terrain round the outline: front 106.5, back 105.9, left 106.6, right 106.0, lowest 105.8, highest 106.7.
Replaces: `r11766`.

**Must have**

1. portico with triangular gable
2. bronze chariot on top
3. two square open towers left and right of the gable, higher than the chariot

**Looked up**

- 129 m: length of the front to Kossuth ter (OpenStreetMap)
- 67.2 m: depth (OpenStreetMap)
- Laser: middle 31.5 m, high parts 34.2 m, top 37.8 m above the ground in front (138.0, 140.7 and 144.3 m above sea level; 206 points)

**Estimated**

- 38.4 m: top of the pediment (photograph 01)
- 53.6 m: top of the chariot group (photograph 01)
- 61.7 m: tops of the two towers (mean) (photograph 01)
- 31.7 m: cornice of the wings (photograph 01)

**Look**

- From far: broad pale palace opposite Parliament with two square towers and a chariot of three horses on the gable
- From the street: portico of six giant columns over wide stairs, allegoric statues on the roof line
- At night: front lit warm
- For the skater: front stairs, smooth square with long benches
- How to build it: chariot as one low model of about 1500 triangles
- State today: closed, under rebuilding for the Curia (highest court). A delay of more than a year was announced in December 2025 (N), so scaffolds are likely. Model the finished state
- Materials: walls: grey-yellow limestone and plaster; roofs: dark grey and green copper on the towers; chariot: dark bronze
- Colours: stone `#858882` (01); roofs `#888e98` (01)
- Photographs: 12 pictures
- Articles: https://hu.wikipedia.org/wiki/Igazs%C3%A1g%C3%BCgyi_palota_(Budapest,_Kossuth_Lajos_t%C3%A9r) , https://de.wikipedia.org/wiki/Justizpalast_(Budapest)

### Hungarian Academy of Sciences (`academy_of_sciences`)

Magyar Tudományos Akadémia székháza. Rank B, full model. Work: 4 points. Built: 1862-1865. By: Friedrich August Stuler. Style: neo-renaissance.

`Site(470.75, 373.30, 171.2)`, ground=104.5 (in front of the main facade). Outline: 66.2 m along x, 58.8 m along y.
Metres above sea level: terrain at the origin 104.4. Terrain round the outline: front 104.5, back 104.3, left 104.3, right 104.5, lowest 104.3, highest 104.5.
Replaces: `r11772`.

**Must have**

1. raised middle block with statues
2. round-arched windows in pairs
3. flat outline with cornice

**Looked up**

- 66.3 m: front to Szechenyi ter (OpenStreetMap)
- 58.7 m: depth (OpenStreetMap)

**Estimated**

- 32.1 m: top of the stone railing of the middle block (photograph 01)
- 26 m: top of the stone railing of the side wings (photograph 01)

**Look**

- From far: three-storey pale palace at the Pest end of Chain Bridge on the river
- From the street: arched windows in three rows, statues at the corners of the middle block, ground floor with deep joints
- At night: warm light on the front
- For the skater: long low steps, smooth square with trees, tram kerbs on the river side
- How to build it: bay system
- State today: in use
- Materials: walls: grey-yellow limestone; roof: low, dark grey
- Colours: walls of the side wings `#928b83` (01); walls of the middle block `#7b7264` (01)
- Photographs: 10 pictures
- Articles: https://hu.wikipedia.org/wiki/Magyar_Tudom%C3%A1nyos_Akad%C3%A9mia , https://en.wikipedia.org/wiki/Hungarian_Academy_of_Sciences , https://de.wikipedia.org/wiki/Ungarische_Akademie_der_Wissenschaften

### Postal Savings Bank (`postal_savings_bank`)

Postatakarékpénztár. Rank B, full model. Work: 5 points. Built: 1899-1901. By: Odon Lechner, Sandor Baumgarten. Style: Hungarian Art Nouveau.

`Site(898.38, 721.05, 82.2)`, ground=105.3 (in front of the main facade). Outline: 65.4 m along x, 39.4 m along y.
Metres above sea level: terrain at the origin 105.4. Terrain round the outline: front 105.3, back 105.7, left 105.4, right 105.5, lowest 105.2, highest 105.7.
Replaces: `r11846`.

**Must have**

1. green patterned roof
2. wavy brick crest like a folk embroidery
3. bees and hives

**Looked up**

- 65.3 m: front to Hold utca (OpenStreetMap)
- 39.2 m: depth (OpenStreetMap)
- Laser: middle 29.5 m, high parts 32.5 m, top 32.6 m above the ground in front (134.8, 137.8 and 137.9 m above sea level; 28 points)

**Look**

- From far: seen only from above: a green roof of six-sided Zsolnay tiles with yellow snakes, bulls' heads and flowers behind a wavy yellow edge
- From the street: calm white plaster front with bands of yellow and red brick in flower patterns, ceramic bees that climb up the pillars to hives
- At night: dark street, little light
- For the skater: the roof is the show: smooth steep green slopes with a wavy parapet as a rail
- How to build it: spend everything on the roof and the crest
- State today: State Treasury; not open
- Materials: walls: white plaster, brown-red and yellow brick bands; roof: bright green glazed tiles with yellow and brown figures
- Colours: roof tiles, main colour `#3c5459` (06); roof tiles, ridge band `#5a3e3b` (06); yellow ceramic ornaments `#845833` (06); white walls `#8c898e` (01)
- Photographs: 12 pictures
- Articles: https://hu.wikipedia.org/wiki/Postatakar%C3%A9kp%C3%A9nzt%C3%A1r , https://de.wikipedia.org/wiki/Postsparkasse_(Budapest)

### National Unity Memorial (`national_unity_memorial`)

Összetartozás Emlékhelye. Rank C, small or simple model. Work: 2 points. Built: 2020. By: Tamas Wachsler. Style: contemporary memorial.

`Site(652.23, 1038.38, 260.9)`, ground=106.2 (in front of the main facade). Outline: 6.4 m along x, 119 m along y.
Metres above sea level: terrain at the origin 105.5. Terrain round the outline: front 106.2, back 105.4, left 105.8, right 105.7, lowest 105.4, highest 106.2.

**Must have**

1. long smooth ramp down between dark walls
2. flame block at the end

**Looked up**

- 4 m: width of the ramp (Wikipedia)

**Estimated**

- 100 m: length of the ramp, not checked; 119 m measured with the stairs at the end (from memory, not checked)
- 4.7 m: height of the walls at the lower end, so the floor lies that much below the street there; the split block is 4.5 m high (width of the ramp as scale) (photograph)

**Not known**

- some dimensions are from memory and not checked

**Look**

- From far: not visible from afar: a cut in the ground in Alkotmany utca opposite the main door of Parliament
- From the street: dark granite walls with 12,537 names of places, floor that goes slowly down to an eternal flame in a split block
- At night: line lights in the walls, flame
- For the skater: a perfect sloping channel 4 m wide with smooth floor and hard edges; it is a memorial of a national tragedy, so the lead must decide if tricks should give points here
- How to build it: terrain hole plus two walls
- State today: open
- Materials: walls and floor: dark grey granite, smooth
- Colours: granite walls `#343331` (01); paving `#beb6a3` (01)
- Photographs: 11 pictures
- Articles: https://de.wikipedia.org/wiki/Denkmal_der_nationalen_Zusammengeh%C3%B6rigkeit

### Shoes on the Danube Bank (`shoes_danube`)

Cipők a Duna-parton. Rank C, small or simple model. Work: 1 points. Built: 2005. By: Can Togay, Gyula Pauer. Style: memorial.

`Site(345.85, 675.04, 262.0)`, ground=102.0 (in front of the main facade).
Metres above sea level: terrain at the origin 102.0.

**Must have**

1. the row of single and paired shoes on the very edge

**Looked up**

- 40 m: length of the stone bench along the quay behind the 60 pairs of shoes; the bench is 0.7 m high (Wikipedia)

**Not known**

- no height is known

**Look**

- From far: not visible
- From the street: rusted iron shoes on the edge stone of the quay, some with flowers and candles
- At night: candles
- For the skater: none: this is a memorial to people murdered here. Suggestion: a quiet zone where tricks give no points
- How to build it: 8 shoe models of 60 triangles, instanced
- State today: in place
- Materials: shoes: dark brown cast iron; quay: pale limestone edge, grey granite paving
- Colours: iron shoes `#484d54` (02); edge stone of the quay `#ddcfbb` (02); paving `#c0b8ae` (02)
- Photographs: 7 pictures
- Articles: https://hu.wikipedia.org/wiki/Cip%C5%91k_a_Duna-parton , https://en.wikipedia.org/wiki/Shoes_on_the_Danube_Bank , https://de.wikipedia.org/wiki/Schuhe_am_Donauufer

## Group 2: Bridges between the inner districts

### Szechenyi Chain Bridge (`chain_bridge`)

Széchenyi lánchíd. Rank A, seen by every player. Work: 7 points. Built: 1839-1849; rebuilt 1914-1915 and 1947-1949; renovated 2021-2023. By: William Tierney Clark, Adam Clark. Style: classicist stone towers with iron eye-bar chains.

`Site(263.20, 120.87, 164.2)`, ground=96.5 (the water; the river stands at 96 to 97 m). Outline: 456.8 m along x, 32.6 m along y.
Metres above sea level: terrain at the origin 91.5. Terrain round the outline: front 92.6, back 92.6, left 107.6, right 106.2, lowest 91.5, highest 108.2.
Replaces: `w197110387`, `w197110388`.
Places (x, y): Buda pier (-104.5, -0.2) `w197110387`; Pest pier (98.1, 0.5) `w197110388`; Buda lion south (-196.6, -7) `n4191830926`; Buda lion north (-196.4, 7) `n4191830935`.

**Must have**

1. two arched stone towers with a heavy cornice and the arms over the arch
2. double chains of flat links in the right curve (low point just above the deck in the middle) with vertical hangers
3. four lions on blocks
4. lamps along the chains at night

**Looked up**

- 380 m: total length (the English article gives 375) (Wikipedia)
- 202.6 m: middle span, between tower axes (Wikipedia, Danube Commission album)
- 88.71 m: each side span (Danube Commission album)
- 14.8 m: width of the deck (Wikipedia)
- 6.4 m: roadway between the stiffening girders (Wikipedia)
- 2.2 m: each footway, outside the girders (Wikipedia)
- 3.6 m: distance between hangers (Wikipedia)
- 6.5 m: width of the arched passage in each tower (Wikipedia)
- 109.92 m: underside of the deck in the middle, metres above sea level (108.6 to 109.1 at 65 m from the middle) (Danube Commission album)
- 36.35 m: height of the towers above the water (tag of the piers), so about 133 m above sea level and about 23 m above the roadway. Checked on two pictures: 34.5 m above spring water on photograph 01, 38 m above low water on the drawing (OpenStreetMap)
- 31.9 m: length of the pier foot across the bridge; 10.9 along it (OpenStreetMap)

**Look**

- From far: two solid stone towers like triumphal arches standing in the river, with two pairs of heavy chains hanging in a shallow curve between them; pale stone against a green-grey deck
- From the street: lions lying on high blocks at the four ends, the low arched passage through each tower, riveted girders between road and footway, iron lamp posts, chain links as thick as a person passing beside the footway
- At night: the best known night view of the city. A line of small warm lamps follows each chain and the deck edge, the towers are washed from below with warm white light
- For the skater: ride the main chain like a rail: it starts at walking height beside the road at the anchor chambers and climbs to the top of the towers; the footways (2.2 m) are a straight 370 m line with a steel railing and a girder top as ledges; stone blocks of the lions as ledges; gap from tower ledge to deck
- How to build it: tower = 4 blocks and one arch; chain = parabola between tower top and mid-span, straight to the anchor at the bank; repeat a hanger every 3.6 m as an instance; the deck rises to the middle
- State today: open; the renovation finished in 2023 gave a new roadway slab, wider footways and new lamps; private cars are banned
- Materials: towers: large blocks of pale grey-yellow sandstone and granite, smooth, with strong horizontal joints; chains, girders, railings: iron and steel, light grey-green before the renovation (photographs 09 and 10, 2013 and 2016), grey in the newest photograph (08, September 2026, taken in the shade). Take a middle grey with a little green; lions and their blocks: light limestone; footways: pale grey slabs; roadway asphalt
- Colours: stone of the towers `#dbcbbc` (03); iron girders, 2016 in the sun `#a7b7b3` (10); iron girders, 2026 in the shade `#354452` (08)
- Photographs: 13 pictures, and a drawing with levels in `drawing.png`
- Articles: https://hu.wikipedia.org/wiki/Sz%C3%A9chenyi_l%C3%A1nch%C3%ADd , https://en.wikipedia.org/wiki/Sz%C3%A9chenyi_Chain_Bridge , https://de.wikipedia.org/wiki/Sz%C3%A9chenyi-Kettenbr%C3%BCcke

### Liberty Bridge (`liberty_bridge`)

Szabadság híd. Rank A, seen by every player. Work: 7 points. Built: 1894-1896; rebuilt 1946; renovated 2007-2009. By: Janos Feketehazy (structure), Virgil Nagy (architecture). Style: Art Nouveau dress on a steel cantilever truss.

`Site(1109.12, -1352.91, 142.7)`, ground=96.5 (the water; the river stands at 96 to 97 m). Outline: 335.6 m along x, 22.4 m along y.
Metres above sea level: terrain at the origin 91.4. Terrain round the outline: front 92.4, back 92.4, left 105.7, right 108.1, lowest 91.4, highest 108.1.
Replaces: `w197315955`, `w197315956`.
Places (x, y): Pest pier (86.7, 0.1) `w197315955`; Buda pier (-88.8, 0) `w197315956`.

**Must have**

1. the hollow curve of the top girders with crossed lattice under them
2. four masts in two gates with cross beam, arms and pointed roof
3. birds with open wings on gold balls
4. the green colour

**Looked up**

- 333.6 m: length (Wikipedia)
- 175 m: middle span (Wikipedia)
- 79.3 m: each side span (Wikipedia)
- 20.1 m: width (Wikipedia)
- 46.94 m: length of the hung girder in the middle of the main span (Wikipedia)
- 111.06 m: underside of the deck in the middle, metres above sea level (108.40 at 80 m from the middle) (Danube Commission album)
- 111.7 m: roadway near the Pest tower, metres above sea level (laser)
- 46 m: height of the birds on the towers above the zero of the river gauge (94.98 m above sea level), so about 141 m above sea level (Wikipedia)

**Look**

- From far: green steel lace that climbs in a hollow curve to two pairs of slender towers and dips to the deck in the middle; a golden ball with a dark bird of prey on each of the four masts
- From the street: portal gates between the masts with the arms of old Hungary and the date, small stone toll houses at both ends, tram tracks in the middle, wide curved top girders beside the footway that start at knee height
- At night: green steel lit with warm yellow light from below; birds and balls lit; reflected in the river
- For the skater: the top girder is the classic line: it is about as wide as a bench, starts near the footway at the ends and in the middle, and climbs in a smooth curve to the towers, so it can be ridden as a giant rail; railing beside the footway; stone steps and ledges of the toll houses
- How to build it: compute the top chord as two mirrored cubic curves (high at the towers, low in the middle and at the ends), then place verticals and diagonals by panel; use a few thousand triangles for lattice and flat strips for rivets
- State today: open for trams, cars and walkers; people sit on the girders on summer evenings
- Materials: steel: painted mid green, matt; birds and balls: dark bronze-green birds on gilded balls; toll houses and piers: pale limestone, green metal roofs; deck: asphalt road, tram rails, asphalt footway
- Colours: green steel `#344c31` (04)
- Photographs: 14 pictures
- Articles: https://hu.wikipedia.org/wiki/Szabads%C3%A1g_h%C3%ADd , https://en.wikipedia.org/wiki/Liberty_Bridge_(Budapest) , https://de.wikipedia.org/wiki/Freiheitsbr%C3%BCcke_(Budapest)

### Margaret Bridge (`margaret_bridge`)

Margit híd. Rank A, seen by every player. Work: 7 points. Built: 1872-1876; island arm 1900; rebuilt 1948; renovated 2009-2011. By: Ernest Gouin (Ernest Goüin et Cie). Style: French second empire, steel arches on stone piers.

`Site(243.06, 1860.49, 193.2)`, ground=96.5 (the water; the river stands at 96 to 97 m). Outline: 738.8 m along x, 214.3 m along y.
Metres above sea level: terrain at the origin 92.8. Terrain round the outline: front 93.0, back 93.4, left 106.1, right 106.4, lowest 91.6, highest 109.1.

**Must have**

1. the bend at the middle pier with the island arm (the Pest arm turns 26 degrees to the south-east of the Buda arm, O)
2. six flat arches with thin posts between arch and deck
3. winged figures on the pier heads
4. paired lamps

**Looked up**

- 607.6 m: length over the river arms (Wikipedia)
- 73.5 / 82.67 / 87.88 m: clear openings of the three arches on each side of the middle pier (Wikipedia)
- 76.5 / 88.67 / 100.21 m: the same spans between pier axes (Danube Commission album)
- 25 m: width of the deck (Wikipedia)
- 18 m: roadway with the tram tracks (Wikipedia)
- 70 m: length of the arm to Margaret Island (Wikipedia)
- 111.85 m: underside of the arch crown, metres above sea level (107.5 to 108.7 at the edges of the ship channel) (Danube Commission album)
- 108.8 m: roadway at the Buda end, metres above sea level (laser)
- 9 m: rise of the largest arch; the arch rib is about 1.7 m deep (measured on the drawing) (Danube Commission album)
- 6 m: height of the winged figures on the piers (Wikipedia)

**Look**

- From far: a bridge that bends in the middle, six flat arches of yellow-ochre steel, and a third arm that goes down to Margaret Island
- From the street: winged stone women on the ends of the river piers, cast railings with rosettes, ornate lamp posts in pairs, small stone pavilions at the ends, tram stop in the middle
- At night: warm yellow light on piers and arches, lamps along the deck
- For the skater: long railing line with a bend; the island arm is a 70 m downhill ramp into the park; stairs from the deck to both quays; the tram platform kerbs
- How to build it: place the two arms from the plan, not mirrored; arch ribs as swept strips, posts instanced; figures as one low model used eight times
- State today: open; trams 4 and 6 in the middle, cycle lane on the south side
- Materials: steel arches, brackets: painted yellow-ochre; piers, figures: pale limestone; railing and lamps: the railing stone-coloured to yellow, lamps dark green; deck: asphalt; red asphalt on the cycle lane; tram track in concrete
- Colours: cast iron parts and railing `#cbae76` (04); stone piers `#d3c8b1` (04)
- Photographs: 14 pictures, and a drawing with levels in `drawing.png`
- Articles: https://hu.wikipedia.org/wiki/Margit_h%C3%ADd , https://en.wikipedia.org/wiki/Margaret_Bridge , https://de.wikipedia.org/wiki/Margaretenbr%C3%BCcke_(Budapest)

### Elisabeth Bridge (`elisabeth_bridge`)

Erzsébet híd. Rank A, seen by every player. Work: 4 points. Built: 1961-1964 (first bridge 1897-1903, destroyed 1945). By: Pal Savoly. Style: modern suspension bridge.

`Site(728.41, -749.35, 153.6)`, ground=96.5 (the water; the river stands at 96 to 97 m). Outline: 500.6 m along x, 44.2 m along y.
Metres above sea level: terrain at the origin 91.9. Terrain round the outline: front 102.2, back 102.6, left 108.4, right 105.7, lowest 91.5, highest 108.6.

**Must have**

1. white portal pylons, legs slightly leaning in and joined only at the top and under the deck
2. cables in planes between road and footway with hangers about every 18 m
3. no other support in the river

**Looked up**

- 378.6 m: length of the hung bridge (Wikipedia)
- 290 m: middle span (Wikipedia, Danube Commission album)
- 44.3 m: each side span (Danube Commission album)
- 27.1 m: width (27.55 in the Hungarian article) (Wikipedia)
- 18.2 m: roadway (Wikipedia)
- 4.45 m: each footway, outside the cables (Wikipedia)
- 3.1 m: depth of the stiffening girder (Wikipedia)
- 29 m: sag of the main cables (Wikipedia)
- 110.32 m: underside of the deck in the middle, metres above sea level (109.02 at 90 m from the middle) (Danube Commission album)
- 147 m: top of the pylons, metres above sea level (laser; the drawing gives 146) (laser, Danube Commission album)
- 35 m: height of the pylons above the roadway (laser; the drawing and photograph 04 give 34) (laser, Danube Commission album, photograph)
- 111.8 m: roadway at the Pest pylon, metres above sea level; 109.6 on the side span 65 m further on (laser)
- 31.2 m: distance of the pylon legs measured over their pads (OpenStreetMap)

**Look**

- From far: everything is white: two slim portal pylons and two thin cables in a deep curve, the deck a clean line without posts in the water
- From the street: hexagonal cable bundles that come down through the footway at the ends, bronze statue of Queen Elisabeth in the garden on the Buda side, tight loops of the ramps on the Buda side under Gellert Hill
- At night: cool white light from many lamps on the cables and pylons, designed by the Japanese lighting artist Motoko Ishii (2009)
- For the skater: main cable as a grind from the anchor to the pylon top; long smooth footway of 4.45 m; curved ramps on the Buda side make fast banked descents; median barrier
- How to build it: the simplest of the bridges: two pylons, two cables (parabola), 2 x 15 hangers, a flat box deck; check the ramps against the road data, they belong to the road network
- State today: open; six traffic lanes
- Materials: pylons, cables, girder, railing: very light grey paint that looks white from afar (W); piers: concrete and pale stone; deck: asphalt; footway light grey
- Colours: white steel `#fcf7f8` (01)
- Photographs: 13 pictures, and a drawing with levels in `drawing.png`
- Articles: https://hu.wikipedia.org/wiki/Erzs%C3%A9bet_h%C3%ADd_(Budapest,_1964) , https://en.wikipedia.org/wiki/Elisabeth_Bridge_(Budapest) , https://de.wikipedia.org/wiki/Elisabethbr%C3%BCcke_(Budapest)

### Rakoczi Bridge (`rakoczi_bridge`)

Rákóczi híd. Rank B, full model. Work: 4 points. Built: 1992-1995; tram line 2015. By: Tibor Sigrai (M). Style: modern steel box girder.

`Site(2047.96, -3232.38, 181.8)`, ground=96.5 (the water; the river stands at 96 to 97 m). Outline: 495.2 m along x, 31.4 m along y.
Metres above sea level: terrain at the origin 91.3. Terrain round the outline: front 92.3, back 92.3, left 112.0, right 114.4, lowest 91.3, highest 114.5.
Replaces: `w911018465`, `w911018466`, `w911018467`, `w911018468`, `w911018469`.
Places (x, y): mast 1 from Pest (197.2, -3.4) `w911018465`; mast 2 from Pest (99.3, -3.3) `w911018466`; mast 3 from Pest (0.2, -3) `w911018467`; mast 4 from Pest (-98.9, -2.3) `w911018468`; mast 5 from Pest (-196.1, -2.1) `w911018469`.

**Must have**

1. five red masts with their tilted white mirrors
2. slanting braces to the deck
3. flat thin deck

**Looked up**

- 494.8 m: length (Wikipedia)
- 98.52 m: each of the four middle spans; the two end spans 49.4 m (Danube Commission album)
- 30.6 m: width (Wikipedia)
- 35 m: height of the five masts (Wikipedia)
- 98 m: distance of the masts (OpenStreetMap)
- 114.2 m: roadway near the mast on the Buda side, metres above sea level (laser)
- 36 m: height of the masts with their mirrors above the deck (drawing; 36 to 38) (Danube Commission album)
- 12 m: height above the deck where the slanting braces leave the mast; they meet the deck about 23 m to the left and right of it (Danube Commission album)
- 3.2 m: width of a mast seen from the side; the mirror on top is about 6 m wide (Danube Commission album)
- 110.52 m: underside of the deck, metres above sea level (Danube Commission album)

**Look**

- From far: five red masts, each a pair of slanting steel legs with a white dish of mirrors at the top, in a row along a flat deck
- From the street: the red legs beside the footway, slanting red braces, the parallel truss of the railway bridge right beside it
- At night: lamps at the foot of the masts shine up into the mirrors on top, which throw soft white light down on the road (12 lamps for each mast)
- For the skater: braces of the masts as slanted grinds, 495 m straight footway, noise walls and kerbs at the ends, stairs near the National Theatre
- How to build it: one mast model used five times
- State today: open; tram 1 runs on the bridge
- Materials: masts and their braces: painted signal red; mirrors on top: white panels; girder: light grey steel; piers concrete; deck: asphalt
- Colours: masts `#934d46` (01)
- Photographs: 13 pictures, and a drawing with levels in `drawing.png`
- Articles: https://hu.wikipedia.org/wiki/R%C3%A1k%C3%B3czi_h%C3%ADd , https://en.wikipedia.org/wiki/R%C3%A1k%C3%B3czi_Bridge , https://de.wikipedia.org/wiki/R%C3%A1k%C3%B3czi-Br%C3%BCcke

### Petofi Bridge (`petofi_bridge`)

Petőfi híd. Rank B, full model. Work: 3 points. Built: 1933-1937; rebuilt 1950-1952. By: Pal Algyay Hubert. Style: plain steel lattice girder bridge.

`Site(1758.68, -2109.46, 144.6)`, ground=96.5 (the water; the river stands at 96 to 97 m). Outline: 643.5 m along x, 54.4 m along y.
Metres above sea level: terrain at the origin 91.3. Terrain round the outline: front 95.0, back 93.0, left 106.2, right 107.3, lowest 91.3, highest 107.4.

**Must have**

1. lattice girder under the deck, deeper at the piers
2. two river piers with rounded ends
3. long plain deck

**Looked up**

- 514 m: length with approaches (Wikipedia)
- 378 m: length over the river (Wikipedia)
- 155 m: middle span (Danube Commission album)
- 112 m: each side span (Danube Commission album)
- 25.6 m: width (Wikipedia)
- 20.4 m: roadway (Wikipedia)
- 2.6 m: each footway (Wikipedia)
- 110.84 m: underside in the middle, metres above sea level (109.67 at 40 m, 107.37 at 60 m from the middle) (Danube Commission album)
- 116 m: roadway near the middle, metres above sea level; 114.9 at 120 m from the middle on the Buda side, 110.3 at 250 m on the Pest side (laser)
- 8.5 m: depth of girder and deck over the river piers, 5 in the middle of the middle span (measured on the drawing) (Danube Commission album)

**Look**

- From far: a level green-grey deck on a lattice girder that is deeper over the two river piers
- From the street: simple railing, tall lamp posts, wide tram strip, stairs down to the quays
- At night: ordinary street lamps, no floodlight
- For the skater: straight 500 m line; skate park beside the ramp on the Buda side; long stairs and handrails to the quays; the underpass
- How to build it: one truss panel instanced with a height that follows the lower curve
- State today: open; trams 4 and 6 in the middle. The A38 ship lies at the Buda end
- Materials: lattice girder: steel, old light grey-beige paint with rust stains; piers: pale limestone and concrete; deck: asphalt
- Colours: steel, old grey paint `#86817b` (06)
- Photographs: 12 pictures, and a drawing with levels in `drawing.png`
- Articles: https://hu.wikipedia.org/wiki/Pet%C5%91fi_h%C3%ADd , https://en.wikipedia.org/wiki/Pet%C5%91fi_Bridge , https://de.wikipedia.org/wiki/Pet%C5%91fibr%C3%BCcke

### Southern Railway Bridge (`southern_railway_bridge`)

Összekötő vasúti híd. Rank B, full model. Work: 2 points. Built: 1873-1877; rebuilt 1913 and 1948-1953; three new decks 2020-2022. By: MAV; the first bridge probably by Janos Feketehazy. Style: steel truss railway bridge.

`Site(2046.17, -3263.12, 182.1)`, ground=96.5 (the water; the river stands at 96 to 97 m). Outline: 493.6 m along x, 23.8 m along y.
Metres above sea level: terrain at the origin 91.3. Terrain round the outline: front 92.3, back 92.3, left 110.0, right 113.0, lowest 91.3, highest 114.0.

**Must have**

1. three parallel trusses with a row of triangles, no verticals on top
2. four spans on stone piers

**Looked up**

- 477 m: length (Wikipedia)
- 98.52 m: middle spans; end spans 97.80 (Danube Commission album)
- 6.5 m: width of each of the three bridges (Wikipedia)
- 110.52 m: underside of the deck, metres above sea level (Danube Commission album)
- 112.4 m: track, metres above sea level (Buda side) (laser)
- 8.8 m: height of the trusses, one triangle is about 12.4 m wide (measured on the drawing of the bridge before the replacement; the new trusses look alike, P) (Danube Commission album)

**Look**

- From far: three grey trusses side by side with triangles all along the river, next to the red masts of Rakoczi Bridge
- From the street: seen from the footway of the road bridge: a wall of slanting steel bars; no public access
- At night: dark, except the light from the road bridge
- For the skater: top chord as a very long and high secret line; the piers as targets for transfer jumps
- How to build it: one panel instanced; model it in the same file as Rakoczi Bridge
- State today: replaced deck by deck in 2020-2022 by three separate single-track truss bridges on the old piers
- Materials: trusses: steel, light grey paint; piers: old stone piers, grey-yellow
- Colours: new trusses `#ebe6ce` (06); piers `#e0d3b1` (06)
- Photographs: 11 pictures, and a drawing with levels in `drawing.png`
- Articles: https://hu.wikipedia.org/wiki/%C3%96sszek%C3%B6t%C5%91_vas%C3%BAti_h%C3%ADd , https://de.wikipedia.org/wiki/Verbindungsbahnbr%C3%BCcke_(Budapest)

### K-Bridge (Obuda Island) (`k_bridge`)

K-híd. Rank C, small or simple model. Work: 2 points. Built: 1955. By: Laszlo Feimer (military engineer) designed the building system; planned by FOMTERV. Style: steel truss made of army bridge parts, bolted together.

`Site(645.83, 6018.35, 229.3)`, ground=96.5 (the water; the river stands at 96 to 97 m). Outline: 99.6 m along x, 6.2 m along y.
Metres above sea level: terrain at the origin 93.6. Terrain round the outline: front 94.9, back 94.9, left 103.6, right 104.7, lowest 93.5, highest 104.7.

**Must have**

1. level top (no arch)
2. equal narrow panels with K-shaped bars
3. tall and narrow like a cage
4. pale paint with rust
5. wooden footways outside

**Looked up**

- 98 m: single span (Wikipedia)
- 6.1 m: width between the trusses (OpenStreetMap)

**Estimated**

- 11 m: height of the trusses above the roadway, plus or minus 1.5 m (photograph)
- 3.4 m: width of one panel, so 28 or 29 panels (photograph)

**Look**

- From far: a long, tall and narrow cage of pale rusty steel bars, level on top, set slantwise over the side arm of the river between Buda and Obuda Island
- From the street: K-shaped bars on both sides, which gave the bridge its name; steel bars overhead; big bolts; a wooden footway outside each truss with a plain steel railing; a piece of railway track is still there
- At night: a few lamps; coloured light during the festival
- For the skater: a steel tunnel with railings left and right; wooden boards of the footways; the level top girder is a 98 m long high rail
- How to build it: one panel repeated, mirrored for the other side; cross bars overhead in every panel
- State today: one lane for cars with a traffic light, two narrow footways; the main way in to the Sziget festival; a renovation began in December 2026 (W)
- Materials: steel: old pale blue-grey and cream paint with much rust; roadway: worn asphalt with a dark blue-grey shine and a strip of old rails; footways: light wooden boards
- Colours: steel, old light paint `#c6a88c` (01); railing `#cca280` (01)
- Photographs: 12 pictures
- Articles: https://hu.wikipedia.org/wiki/K-h%C3%ADd

## Group 3: Royal palace and the slope to the Danube

### Buda Castle, the Royal Palace (`buda_castle`)

Budavári Palota. Rank A, seen by every player. Work: 14 points. Built: medieval; 1749-1770; 1890-1905; rebuilt 1950-1980. By: Miklos Ybl and Alajos Hauszmann (royal palace); Lajos Janaky and others (rebuilding and the present dome). Style: neo-baroque, simplified after the war.

`Site(-67.07, -230.84, 48.5)`, ground=148.5 (in front of the main facade). Outline: 339.6 m along x, 149.9 m along y.
Metres above sea level: terrain at the origin 153.7. Terrain round the outline: front 148.5, back 130.1, left 138.9, right 154.5, lowest 129.0, highest 159.2.
Replaces: `r6486918`, `w1385658763`, `w306003619`, `w486454446`, `w592850906`.
Places (x, y): great round bastion (-243.8, 12.2) `w306003619`; gate tower of the round bastion (-235.5, -16.9) `w1385658763`; Mace tower (-185.3, 47.1) `w486454446`; Karakas pasha tower (162.7, 83.2) `w592850906`; Matthias fountain (37.8, -10) `n735510887`; Eugene of Savoy statue (10.7, -86.9) `n2315294665`; Habsburg gate (161.6, -75) `n741138785`; Turul statue (162.9, -92.5) `n2091172445`; Lion gate (2.1, 1.3) `n502892182`.

**Must have**

1. one large ribbed copper dome on a tall round drum with columns and lantern over the middle of the river front
2. long front with three storeys, columns in the middle and at the ends
3. terrace walls below
4. round bastion and Mace tower at the south end
5. Turul on its high stone post

**Looked up**

- 304 m: length of the main front to the river (Wikipedia)
- 33 m: inner diameter of the great round bastion at the south end, walls 5 m thick (Wikipedia)

**Estimated**

- 23.1 m: cornice of the two big blocks, above the river terrace (photograph 01)
- 30.3 m: ridge of the big blocks (photograph 01)
- 27.1 m: foot of the drum (photograph 01)
- 55 m: crown of the dome (photograph 01)
- 62.2 m: tip of the lantern (photograph 01)

**Look**

- From far: a very long pale palace on the edge of the hill above the river with one big green copper dome in the middle, standing on walls and gardens that step down to the river
- From the street: courtyards behind arches, the Lion Gate, the wall fountain of King Matthias, the rider statue of Eugene of Savoy on the river terrace, the bronze Turul bird by the wrought iron gate next to the funicular, medieval walls and round tower at the south end
- At night: whole river front and the dome in warm yellow light, seen from all of Pest
- For the skater: river terrace with long stone balustrades and the steps round the Eugene statue; Habsburg stairs beside the Turul; ramps and wall tops of the round bastion; courtyard arches as gaps; long descents through the gardens to the Castle Garden Bazaar
- How to build it: the river front is one bay repeated; the courts need only simple fronts; dome, Lion Gate, Matthias fountain, Turul and Eugene are five separate small models; the medieval part is a third of the work
- State today: National Gallery and Szechenyi Library. The north wing is being rebuilt: steel frames of roof and small domes stood in September 2026, work was then stopped (N). Model the finished state without scaffolds
- Materials: walls: plaster, pale cream to light grey, stone around the windows; dome and lanterns: green copper; roofs: low, green copper and grey; fortress walls: rough grey-yellow stone, brick on top of the round bastion; red tile roofs on the old towers; terraces: light stone slabs, gravel, lawn
- Colours: dome, copper `#5b7a71` (04); stone `#8a8579` (04)
- Photographs: 12 pictures
- Articles: https://hu.wikipedia.org/wiki/Budav%C3%A1ri_Palota , https://hu.wikipedia.org/wiki/Budav%C3%A1ri_nagy_rondella , https://hu.wikipedia.org/wiki/Buzog%C3%A1nytorony_(Budai_v%C3%A1r) , https://hu.wikipedia.org/wiki/Savoyai_Jen%C5%91-szobor , https://en.wikipedia.org/wiki/Buda_Castle , https://en.wikipedia.org/wiki/Matthias_Fountain , https://de.wikipedia.org/wiki/Burgpalast , https://de.wikipedia.org/wiki/Reiterdenkmal_Eugen_von_Savoyen

### Castle Garden Bazaar (`castle_garden_bazaar`)

Várkert Bazár. Rank B, full model. Work: 8 points. Built: 1875-1883; restored 2013-2014. By: Miklos Ybl. Style: neo-renaissance.

`Site(215.61, -384.41, 64.2)`, ground=104.8 (in front of the main facade). Outline: 212.8 m along x, 87.4 m along y.
Metres above sea level: terrain at the origin 105.2. Terrain round the outline: front 104.8, back 121.0, left 106.1, right 116.6, lowest 104.4, highest 114.9.
Replaces: `w250256587`, `w250256590`, `w250256594`, `w375466378`, `w375466379`.
Places (x, y): south palaces (-71.5, 45.4) `w250256590`; south arcade (-35, 20.1) `w375466378`; niche pavilion (0.7, 15) `w250256594`; gloriette and ramps (62.3, 10.5) `w375466379`; Ybl kiosk (-82.3, -7.4) `w250256587`.

**Must have**

1. symmetric middle with a gate pavilion under two small turquoise domes, statues and two curved ramps
2. long rows of round arches
3. two small palaces at the south end
4. Ybl kiosk across the road

**Looked up**

- 215 m: length along the road, all parts together (OpenStreetMap)

**Estimated**

- 11.4 m: gate pavilion: railing of the terrace (photograph 02)
- 17.3 m: roof edge (photograph 02)
- 20.4 m: tops of the two small domes (photograph 02)

**Look**

- From far: long stone arcade along the river road under the palace with ramps and stairs rising left and right to the gardens
- From the street: arched shop fronts, open pavilion with statues, double ramps with balustrades, lions, mosaics and painted ceilings; opposite, by the river, the Ybl kiosk with its tower-like chimney
- At night: warm light in the arches, whole front lit
- For the skater: long flowing ramps with stone balustrades, wide stairs, terrace edges, the new garden above with smooth paths, escalator rails
- How to build it: one arch bay instanced; ramps and stairs exact, they are the reason to come here
- State today: restored; gardens, events, escalators to the palace
- Materials: walls: pale yellow limestone, with red-brown and cream plaster fields; roofs: flat roofs with terraces; the two small domes of the gate pavilion are turquoise copper scales; terraces: light stone slabs
- Colours: plaster and stone `#c4c6c9` (02); copper domes `#8bbbbb` (02); light brick walls `#c0b7ad` (02)
- Photographs: 12 pictures
- Articles: https://hu.wikipedia.org/wiki/V%C3%A1rkert_Baz%C3%A1r , https://hu.wikipedia.org/wiki/V%C3%A1rkert-kioszk , https://de.wikipedia.org/wiki/Burggarten-Basar

### Castle Hill Funicular and Tunnel portal (`siklo_tunnel`)

Budavári Sikló és a Váralagút kapuja. Rank B, full model. Work: 5 points. Built: funicular 1870, rebuilt 1986; tunnel 1853-1857. By: Odon Szechenyi, Henrik Wohlfahrt (funicular); Adam Clark (tunnel). Style: iron and classicist stone gate.

`Site(-78.45, -14.06, 74.0)`, ground=106.8 (in front of the main facade). Outline: 14.2 m along x, 106.4 m along y.
Metres above sea level: terrain at the origin 133.6. Terrain round the outline: front 106.8, back 157.8, left 135.2, right 128.8, lowest 106.8, highest 157.9.
Replaces: `w293068538`, `w33300733`, `w347623537`.
Places (x, y): tunnel gate on Clark Adam ter (35.4, -36.6) `w293068538`; tunnel (35.8, 133.1) `w156974362`; zero kilometre stone (-11.2, -81.2) `n736070388`.

**Must have**

1. two stepped cars on a steep double track
2. tunnel gate with columns and heavy lintel
3. roundabout in front

**Looked up**

- 95 m: length of the funicular track (Wikipedia)
- 50.5 m: rise between the stations (Wikipedia)
- 1.44 m: gauge of each of the two tracks (Wikipedia)
- 350 m: length of the tunnel (Wikipedia)
- 9.5 m: width of the tunnel (Wikipedia)
- 7.83 m: height of the tunnel, 10.6 at the gates (Wikipedia)

**Look**

- From far: straight cut up the green hill from the bridge to the palace, two tracks with stepped wooden cars, crossed by two footbridges
- From the street: round square with flower bed (Clark Adam ter), stone gate of the tunnel with four heavy Doric columns, glass roofed lower station, stone ring of kilometre zero
- At night: line of small lamps along the track; gate lit warm
- For the skater: the tunnel is a 350 m covered downhill (6 m of fall to the river); the kerbs of the two tracks are 95 m long rails at 30 degrees; two footbridges as gaps
- How to build it: track as extruded profile; one car model used twice; terrain agent must cut the slope and the tunnel mouth
- State today: both in use; a full renovation of the tunnel is planned (M)
- Materials: tunnel gate: big blocks of brown-grey weathered stone, nearly black in the joints; cars: brown varnished wood and glass, three cabins one above the other like stairs, light grey roofs; stations: white iron and glass, light stone; track cut: red-brown brick and rough stone walls whose top goes down in steps like battlements; dark green iron footbridges
- Colours: tunnel gate, stone `#7f776d` (04); brick walls beside the track `#8d584f` (04)
- Photographs: 13 pictures
- Articles: https://hu.wikipedia.org/wiki/Budai_V%C3%A1ralag%C3%BAt , https://hu.wikipedia.org/wiki/Budav%C3%A1ri_sikl%C3%B3 , https://en.wikipedia.org/wiki/Budapest_Castle_Hill_Funicular , https://de.wikipedia.org/wiki/Budaer_Burgtunnel , https://de.wikipedia.org/wiki/Budav%C3%A1ri_Sikl%C3%B3

### Royal Riding Hall, Main Guard and Stoeckl stairs (`riding_hall`)

Lovarda, Főőrség és a Stöckl-lépcső. Rank B, full model. Work: 5 points. Built: 1901, destroyed in the war; rebuilt 2019-2021 (Stoeckl stairs, riding hall, Main Guard). By: Alajos Hauszmann; rebuilt after his drawings. Style: neo-baroque and neo-renaissance.

`Site(-169.25, -213.38, 129.6)`, ground=134.8 (in front of the main facade). Outline: 20.4 m along x, 61.8 m along y.
Metres above sea level: terrain at the origin 134.1. Terrain round the outline: front 134.8, back 132.2, left 131.9, right 135.2, lowest 129.1, highest 135.3.
Replaces: `w753428261`, `w753428262`.
Places (x, y): guard house (35.4, -38.4) `w753428262`.

**Must have**

1. curved dark roof with corner domes over a cream-white hall with a row of big arched windows
2. rearing horse statue
3. double stairs in the high wall
4. Main Guard with columns

**Looked up**

- 61.8 m: length of the riding hall (OpenStreetMap)
- 20.4 m: width of the riding hall (OpenStreetMap)

**Estimated**

- 13.3 m: main cornice (photograph 02)
- 18.3 m: top of the round gable (photograph 02)
- 23.2 m: ridge (photograph 02)
- 11.6 m: Main Guard: main cornice (photograph 09)
- 13.9 m: stone railing on the roof (photograph 09)
- 15.6 m: tops of the figures (photograph 09)

**Look**

- From far: cream-white stone hall with a high dark grey curved roof on the west side of the palace
- From the street: end front with a round gable, balcony and curved iron canopy; rearing bronze horse with herdsman (Csikos) in front of it; symmetric double stair in a high stone wall (Stoeckl stairs) below the palace; low Main Guard with a row of columns between two gabled ends
- At night: warm wall lamps
- For the skater: the Stoeckl stairs are a perfect set: symmetric flights, wide stone rails and a landing; smooth new paving in the yard
- How to build it: stairs first, exact enough to grind
- State today: open, used for events; the yard is public
- Materials: hall: cream-white limestone, large arched windows with dark green frames; Main Guard: the same cream-white stone; flat roof; roofs: dark grey metal in fish-scale pattern with small dormers and an iron crest on the ridge
- Colours: stone `#edeade` (01); roof, metal scales `#51656c` (01)
- Photographs: 13 pictures
- Articles: https://hu.wikipedia.org/wiki/Nemzeti_Lovarda_(%C3%A9p%C3%BClet,_1858%E2%80%931948) , https://en.wikipedia.org/wiki/Nemzeti_Lovarda

### Sandor Palace (`sandor_palace`)

Sándor-palota. Rank B, full model. Work: 3 points. Built: 1803-1806; rebuilt 1989-2003. By: Johann Aman, Mihaly Pollack. Style: neoclassical.

`Site(-160.58, 7.64, 154.6)`, ground=159.3 (in front of the main facade). Outline: 47.8 m along x, 62.6 m along y.
Metres above sea level: terrain at the origin 162.5. Terrain round the outline: front 159.3, back 164.5, left 163.4, right 157.4, lowest 155.5, highest 164.5.
Replaces: `r165910`.

**Must have**

1. white block with low gable and relief band
2. four columns at the door with balcony
3. flag

**Looked up**

- 47.8 m: length of the front to Szent Gyorgy ter (OpenStreetMap)
- 62.6 m: depth (OpenStreetMap)

**Estimated**

- 12.2 m: main cornice (photograph 01)
- 15.9 m: top of the pediment (photograph 01)
- 19.5 m: ridge of the hipped roof (photograph 01)

**Look**

- From far: calm white block next to the funicular on the edge of the hill
- From the street: flat front with a shallow middle part under a triangular gable, reliefs with Greek scenes over the windows, two guard boxes, balcony on four columns
- At night: evenly lit in neutral white
- For the skater: smooth square of small paving stones in front, kerbs, low chains; terrace wall by the funicular
- How to build it: simple box with good window rhythm
- State today: residence of the president of the republic; guards at the door
- Materials: walls: white to very light grey plaster on a stone ground floor; roof: low hipped roof of red-brown tiles
- Colours: plaster `#cac5c2` (01); roof tiles `#6b483f` (01)
- Photographs: 11 pictures
- Articles: https://hu.wikipedia.org/wiki/S%C3%A1ndor-palota_(Budapest) , https://en.wikipedia.org/wiki/S%C3%A1ndor_Palace , https://de.wikipedia.org/wiki/Palais_S%C3%A1ndor_(Budapest)

### Carmelite Monastery (`carmelite_monastery`)

Karmelita kolostor. Rank B, full model. Work: 3 points. Built: 1725-1736; theatre 1787; rebuilt 2014-2018. By: Farkas Kempelen; rebuilding Gabor Zoboki. Style: baroque and late baroque (copf).

`Site(-191.10, 88.99, 249.8)`, ground=163.7 (in front of the main facade). Outline: 104.6 m along x, 51.1 m along y.
Metres above sea level: terrain at the origin 163.0. Terrain round the outline: front 163.7, back 159.5, left 160.1, right 164.5, lowest 155.7, highest 164.5.
Replaces: `r165909`.

**Must have**

1. high red hipped roof
2. theatre front with tall middle windows and coat of arms
3. long plain wing

**Looked up**

- 104.6 m: length (OpenStreetMap)
- 51.1 m: depth (OpenStreetMap)

**Estimated**

- 16.3 m: main cornice (photograph 02)
- 21.9 m: tip of the hipped roof (photograph 02)
- 4.5 m: floor of the balcony (photograph 02)

**Look**

- From far: long cream building with a high red roof on the edge of the hill between Sandor Palace and Disz ter
- From the street: on the street side the theatre front at the right hand (south) end, x 32 to 52: 20 m wide, three storeys, tall pilasters, balcony over the arched door, coat of arms and the word KARMELITA above the cornice, hipped roof with small roof windows; the long plain wing to the left of it; on the river side a terrace with arcade
- At night: soft warm light on the fronts
- For the skater: low walls of the ruin field and long smooth paving; terrace balustrade
- How to build it: box and roof, two window types
- State today: office of the prime minister until spring 2026. In May 2026 the barriers around it were taken away and it was opened to visitors at weekends (N). Its later use is not known to us
- Materials: walls: cream plaster, light stone frames; roof: bright red tiles
- Colours: plaster `#a3a7b0` (02); roof tiles `#c27769` (02)
- Photographs: 12 pictures
- Articles: https://hu.wikipedia.org/wiki/Karmelita_kolostor , https://en.wikipedia.org/wiki/Carmelite_Monastery_of_Buda , https://de.wikipedia.org/wiki/Karmeliterkloster_(Budapest)

## Group 4: North part of Castle Hill

### Matthias Church (`matthias_church`)

Mátyás-templom. Rank A, seen by every player. Work: 9 points. Built: 13th to 15th century; rebuilt 1874-1896. By: Frigyes Schulek. Style: Gothic and Gothic revival.

`Site(-445.26, 456.27, 248.5)`, ground=167.4 (in front of the main facade). Outline: 40.4 m along x, 61.2 m along y.
Metres above sea level: terrain at the origin 167.9. Terrain round the outline: front 167.4, back 166.8, left 167.5, right 166.9, lowest 166.7, highest 167.7.
Replaces: `w37135081`.
OpenStreetMap has 36 building parts here, the highest 76.57 m. Their boxes and heights are in the JSON file.

**Must have**

1. Matthias tower: square to the gallery, then eight-sided, then stone spire with pinnacles
2. tiled roof with diamond pattern in orange, brown, green and white
3. small Bela tower with its own tiled spire on the other side of the front
4. rose window between them

**Looked up**

- 78.16 m: height of the tower above the church floor (OpenStreetMap has 76.6) (Wikipedia)
- 46.73 m: height of the gallery round the tower (Wikipedia)
- 61.1 m: length (OpenStreetMap)
- 40.5 m: width with chapels (OpenStreetMap)
- 26 m: ridge of the nave (part tag 24 to 28) (OpenStreetMap)

**Look**

- From far: a slim white stone spire like lace beside a steep roof with a bright pattern of tiles
- From the street: two uneven west towers (the big square one that turns to eight sides, the small Bela tower with its coloured pointed roof), rose window, deep portals, many small gables with pinnacles, animals as water spouts
- At night: white stone in warm white light, roof darker
- For the skater: steps of the main door and of the Holy Trinity column; ridge of the tiled roof as a top line reached from the bastion; buttresses as wall-ride banks
- How to build it: the roof pattern must be a texture or coloured tile polygons, plain red does not work; repeat one gabled bay on the south side
- State today: church and museum, renovated 2006-2013
- Materials: walls: pale limestone, nearly white after cleaning; roofs: glazed tiles in diamonds: orange, dark brown, green, yellow and white
- Colours: stone `#ece0d3` (01); roof tiles, main colour `#d9ad69` (01)
- Photographs: 14 pictures
- Articles: https://hu.wikipedia.org/wiki/M%C3%A1ty%C3%A1s-templom , https://en.wikipedia.org/wiki/Matthias_Church , https://de.wikipedia.org/wiki/Matthiaskirche_(Budapest)

### Fisherman's Bastion (`fishermans_bastion`)

Halászbástya. Rank A, seen by every player. Work: 8 points. Built: 1895-1902. By: Frigyes Schulek. Style: neo-Romanesque.

`Site(-403.22, 491.09, 69.0)`, ground=150.5 (in front of the main facade). Outline: 151.4 m along x, 43 m along y.
Metres above sea level: terrain at the origin 157.6. Terrain round the outline: front 150.5, back 166.8, left 150.4, right 154.7, lowest 149.7, highest 167.0.
Replaces: `r17948384`.

**Must have**

1. seven towers with stone cone roofs, the biggest at the north end
2. continuous arcades of round arches
3. great stairs in the middle in line with the church front
4. equestrian statue of King Stephen between bastion and church

**Looked up**

- 140 m: length of the front (south wing 40, north wing 65 to 67, parapet between them 35) (Wikipedia)
- 8 m: width of the great stairs (Wikipedia)

**Estimated**

- 6.5 m: walkway on the arcades (photograph 04)
- 19.7 m: tip of the small tower at the north-west end (photograph 04)
- 22.1 m: tip of the turret beside the big tower (photograph 04)
- 25.5 m: tip of the big north tower (photograph 04)

**Look**

- From far: a row of white stone towers with pointed cone roofs like tents on the edge of the hill, in front of Matthias Church
- From the street: arcades of small round arches with twin columns, wide double stairs down to the lower town, walls with rough stone below, bronze rider King Stephen on a stepped round base with lions
- At night: warm light from below, arches glowing from inside
- For the skater: the best trick place of the hill: 80 steps in long flights with wide stone balustrades, wall tops, arcades to ride through, gaps from terrace to terrace, cone roofs as launch points
- How to build it: one arcade bay and one tower used many times in different sizes; put time into stairs and balustrades because people will skate them
- State today: open day and night; the upper terrace costs a ticket in the season
- Materials: everything: off-white limestone, the cone roofs of the same stone; statue: dark green-brown bronze
- Colours: stone `#696865` (04)
- Photographs: 14 pictures
- Articles: https://hu.wikipedia.org/wiki/Hal%C3%A1szb%C3%A1stya , https://en.wikipedia.org/wiki/Fisherman's_Bastion , https://de.wikipedia.org/wiki/Fischerbastei

### former Ministry of Finance on Holy Trinity Square (`finance_ministry`)

a volt Pénzügyminisztérium a Szentháromság téren. Rank B, full model. Work: 6 points. Built: 1901-1904; simplified after 1945; rebuilt to the first form 2019-2025. By: Sandor Fellner. Style: neo-Gothic.

`Site(-573.73, 501.73, 135.0)`, ground=167.3 (in front of the main facade). Outline: 78.8 m along x, 159.5 m along y.
Metres above sea level: terrain at the origin 168.2. Terrain round the outline: front 167.3, back 167.7, left 168.2, right 167.5, lowest 167.1, highest 168.5.
Replaces: `r5639456`.
Places (x, y): Holy Trinity column (-7, -106.2) `w1462554195`.

**Must have**

1. two slender stone turrets with pointed tops beside the middle
2. row of big round arches at the ground floor and an open arcade above
3. steep dark patterned roof with small pointed corner roofs
4. Holy Trinity column in front

**Looked up**

- 158.5 m: depth of the block (OpenStreetMap)
- 78.2 m: front to Szentharomsag ter (OpenStreetMap)
- 14.4 m: height of the Holy Trinity column in front (Wikipedia)
- Laser: middle 21.4 m, high parts 24.6 m, top 28.7 m above the ground in front (188.4, 191.6 and 195.7 m above sea level; 124 points)

**Estimated**

- 22.8 m: eaves of the wings (photograph 02)
- 29.4 m: tips of the corner roofs (photograph 02)
- 30.2 m: top of the middle block (photograph 02)
- 40.8 m: tips of the two slender turrets (photograph 02)

**Look**

- From far: big pale block beside Matthias Church with stepped Gothic gables, thin spikes and pointed turrets
- From the street: Gothic windows, bay windows, balconies with stone lace, the white plague column with crowds of saints on the square
- At night: warm light on the front, column lit
- For the skater: steps and balustrade of the Holy Trinity column; smooth square
- How to build it: take the present look from the newest pictures only; older ones show the plain post-war building
- State today: rebuilt in its first form with towers and rich gables; Ministry of the Interior since March 2025 (N)
- Materials: walls: light limestone and pale plaster; roofs: steep, dark brown-grey tiles with white zigzag patterns; stone lattice along the edge, thin iron spikes; column: white-grey limestone
- Colours: stone `#c5c3bc` (03); roof tiles `#5d5a62` (03)
- Photographs: 12 pictures
- Articles: https://hu.wikipedia.org/wiki/A_P%C3%A9nz%C3%BCgyminiszt%C3%A9rium_budav%C3%A1ri_%C3%A9p%C3%BClete , https://hu.wikipedia.org/wiki/Szenth%C3%A1roms%C3%A1g-szobor_(Budai_V%C3%A1rnegyed) , https://de.wikipedia.org/wiki/Dreifaltigkeitss%C3%A4ule_(Budapest) , https://de.wikipedia.org/wiki/Geb%C3%A4ude_des_k.u._Finanzministeriums

### Szilagyi Dezso ter Reformed Church (`szilagyi_church`)

Szilágyi Dezső téri református templom. Rank B, full model. Work: 5 points. Built: 1893-1896. By: Samu Pecz. Style: neo-Gothic brick.

`Site(-93.79, 657.05, 88.3)`, ground=102.8 (in front of the main facade). Outline: 27.4 m along x, 35.6 m along y.
Metres above sea level: terrain at the origin 102.3. Terrain round the outline: front 102.8, back 103.6, left 102.7, right 103.1, lowest 102.2, highest 103.7.
Replaces: `w249932064`.

**Must have**

1. slim tower at the north-east corner with eight-sided tiled spire
2. star-like plan with gables under a high tiled tent roof
3. red brick

**Looked up**

- 62 m: height of the tower (Wikipedia)
- 35.5 m: depth of the plan (OpenStreetMap)
- 27.4 m: width of the plan (OpenStreetMap)

**Estimated**

- 29.5 m: tip of the gable of the nave (photograph 03)
- 47.8 m: foot of the spire (photograph 03)

**Look**

- From far: red brick church with a slender pointed tower and a steep roof of patterned tiles at the river, exactly opposite Parliament
- From the street: many-sided plan with gables, buttresses, coloured brick bands
- At night: tower and front lit warm
- For the skater: steps to the doors, low wall to the quay road
- How to build it: roof pattern as texture
- State today: Reformed church
- Materials: walls: red brick with yellow-white stone bands; roofs: glazed tiles, orange-red, with borders and zigzag patterns in yellow and green
- Colours: roof tiles, main colour `#8c5b4e` (05); brick `#855e53` (01)
- Photographs: 13 pictures
- Articles: https://hu.wikipedia.org/wiki/Szil%C3%A1gyi_Dezs%C5%91_t%C3%A9ri_reform%C3%A1tus_templom , https://en.wikipedia.org/wiki/Szil%C3%A1gyi_Dezs%C5%91_Square_Reformed_Church , https://de.wikipedia.org/wiki/Reformierte_Kirche_(Buda)

### Mary Magdalene Tower (`magdalene_tower`)

Mária Magdolna-torony. Rank C, small or simple model. Work: 3 points. Built: 13th to 15th century; church destroyed in 1945, tower restored 1950-1952. By: unknown. Style: Gothic tower with a baroque top.

`Site(-839.69, 668.42, 223.2)`, ground=162.8 (in front of the main facade). Outline: 27.1 m along x, 63.1 m along y.
Metres above sea level: terrain at the origin 162.9. Terrain round the outline: front 162.8, back 162.5, left 162.2, right 163.4, lowest 162.1, highest 163.5.
Replaces: `w250071203`.
OpenStreetMap has 2 building parts here, the highest 50 m. Their boxes and heights are in the JSON file.

**Must have**

1. tower that changes from square to eight sides with buttresses
2. standing stone window
3. low walls

**Looked up**

- 50 m: height of the tower (OpenStreetMap)
- 63.5 m: length of the church plan with the tower (OpenStreetMap)

**Look**

- From far: lonely slim tower of mixed stone and brick with a small green helmet at the north end of Castle Hill
- From the street: ruin garden with knee-high walls, one tall Gothic window frame without a church
- At night: tower lit from below
- For the skater: ruin walls as ledges at knee height, round the standing window
- How to build it: small model; irregular stone colour is important
- State today: tower open for visitors; the plan of the church is shown by low walls and one stone window that stands alone
- Materials: tower: patchwork of grey-yellow rough stone and red brick; top: green copper helmet
- Colours: stone `#bcb29c` (02); copper cap `#34676c` (02)
- Photographs: 12 pictures
- Articles: https://hu.wikipedia.org/wiki/M%C3%A1ria_Magdolna-templom_(Buda) , https://de.wikipedia.org/wiki/Maria-Magdalena-Kirche_(Budapest)

### National Archives and Vienna Gate (`national_archives`)

Országos Levéltár és a Bécsi kapu. Rank B, full model. Work: 4 points. Built: 1913-1923. By: Samu Pecz. Style: neo-Romanesque.

`Site(-768.52, 786.04, 168.0)`, ground=162.8 (in front of the main facade). Outline: 67.5 m along x, 43.3 m along y.
Metres above sea level: terrain at the origin 162.7. Terrain round the outline: front 162.8, back 161.0, left 163.5, right 161.3, lowest 160.9, highest 163.9.
Replaces: `w25540067`, `w306002212`.
Places (x, y): Vienna gate (45.8, -2.6) `w306002212`.

**Must have**

1. steep patterned roof
2. round-arched stone front
3. the gate

**Looked up**

- 67.5 m: length (OpenStreetMap)
- 43.1 m: depth (OpenStreetMap)
- Laser: middle 26.6 m, high parts 30.4 m, top 35.0 m above the ground in front (189.5, 193.3 and 197.9 m above sea level; 31 points)

**Estimated**

- 24.6 m: eaves (photograph 01)
- 34.3 m: ridge of the main roof (photograph 01)
- 40 m: tops of the two big gables (photograph 01)
- 41.7 m: tip of the roof of the end block (photograph 01)

**Look**

- From far: heavy dark block with a steep roof of green, yellow and brown tiles at the north end of the castle district; it had a tower that was not rebuilt
- From the street: rough stone walls, big round arches, beside it the Vienna gate (1936), a plain thick arch
- At night: weak light
- For the skater: the arch of the Vienna gate with steep street under it, wall tops on both sides
- How to build it: roof pattern as texture; gate is a separate small model
- State today: in use
- Materials: walls: grey-brown rough stone; roof: glazed tiles, dark red-brown, with diamonds and borders in yellow, green and white; Vienna gate: pale rough limestone
- Colours: stone `#bdb4ae` (02); roof tiles, main colour `#9a6b60` (02)
- Photographs: 12 pictures
- Articles: https://hu.wikipedia.org/wiki/A_Magyar_Nemzeti_Lev%C3%A9lt%C3%A1r_f%C5%91%C3%A9p%C3%BClete , https://hu.wikipedia.org/wiki/B%C3%A9csi_kapu , https://hu.wikipedia.org/wiki/Magyar_Nemzeti_Lev%C3%A9lt%C3%A1r , https://en.wikipedia.org/wiki/National_Archives_of_Hungary , https://en.wikipedia.org/wiki/Vienna_Gate , https://de.wikipedia.org/wiki/Ungarisches_Staatsarchiv

## Group 5: Gellert Hill and its baths

### Gellert Bath and Hotel (`gellert_bath`)

Gellért fürdő és szálló. Rank A, seen by every player. Work: 8 points. Built: 1912-1918; wave pool 1927. By: Armin Hegedus, Artur Sebestyen, Izidor Sterk. Style: Art Nouveau.

`Site(902.73, -1563.47, 82.4)`, ground=107.3 (in front of the main facade). Outline: 116.6 m along x, 94.7 m along y.
Metres above sea level: terrain at the origin 116.6. Terrain round the outline: front 107.3, back 118.6, left 112.8, right 111.4, lowest 107.1, highest 119.6.
Replaces: `w46769968`.
Places (x, y): bath wing (5.2, 85.3) `w46769969`.

**Must have**

1. two round corner towers with green copper caps at the ends of the river front
2. steep red middle roof with a green lantern on top and the word GELLERT below it
3. beige ribbed dome over the bath entrance on the north side
4. rows of rounded balconies

**Looked up**

- 116.4 m: length of the front to the river (OpenStreetMap)
- 74 m: length of the bath hall with the glass roof, 11 m wide (Wikipedia)
- 500 m: area of the wave pool in square metres (Wikipedia)

**Estimated**

- 26.5 m: eaves of the wings (photograph 01)
- 33.7 m: ridge of the wings (photograph 01)
- 35.7 m: tip of the green corner domes (photograph 01)
- 41.7 m: foot of the lantern on the middle roof (photograph 01)
- 49.8 m: top of the lantern (photograph 01)

**Look**

- From far: big white-grey palace at the foot of the hill at the end of Liberty Bridge with round corner towers under flattened domes with small lanterns
- From the street: curved balconies with iron bars, entrance of the bath on the hill side under a big arch with sculpture and a dome with coloured mosaic
- At night: warm lit front, dome lanterns
- For the skater: wide steps at the bath entrance, terrace of the hotel with balustrade, slope of Kelenhegyi ut beside it, empty wave pool as a bowl while it is closed
- How to build it: front in bays; roofs and domes give the outline
- State today: closed for rebuilding: the hotel should open again in 2027, the bath in 2028 (N). Model the finished state
- Materials: walls: light grey-white plaster and stone; roofs: red tiles on the steep middle roof and along the edges, the long roofs dark brown; corner caps and middle lantern of green copper; dome of the bath beige with thick ribs
- Colours: stone `#5f5e5c` (01); roof tiles of the middle `#8d736d` (01); long dark roofs `#635b5f` (01); copper caps `#457d7a` (01); dome of the bath `#9c9285` (01)
- Photographs: 13 pictures
- Articles: https://hu.wikipedia.org/wiki/Gell%C3%A9rt_Sz%C3%A1ll%C3%B3 , https://hu.wikipedia.org/wiki/Gell%C3%A9rt_gy%C3%B3gyf%C3%BCrd%C5%91 , https://en.wikipedia.org/wiki/Gell%C3%A9rt_Baths , https://en.wikipedia.org/wiki/Hotel_Gell%C3%A9rt , https://de.wikipedia.org/wiki/Hotel_Gell%C3%A9rt

### Citadella (`citadella`)

Citadella. Rank A, seen by every player. Work: 5 points. Built: 1851-1854; renewed 2021-2026. By: Emmanuel Zitta, Ferenc Kasselik. Style: fortress.

`Site(469.76, -1209.21, 4.5)`, ground=219.8 (in front of the main facade). Outline: 226.4 m along x, 72.9 m along y.
Metres above sea level: terrain at the origin 228.9. Terrain round the outline: front 219.8, back 222.3, left 219.9, right 220.2, lowest 219.1, highest 228.8.
Replaces: `mseb9219a4-49d6-4de5-82f1-b084bf229c4f`, `r20421437`, `w345057628`, `w828709363`.
Places (x, y): west round bastion (83.5, 5.9) `r20421437`; flagpole (-35.2, 2.9) `n11331034119`; fountain (-36.8, -39.4) `n5281332521`.

**Must have**

1. long U-shaped wall with round bastions at both ends
2. openings and park
3. relation to the Liberty Statue on the river side

**Looked up**

- 220 m: length (Wikipedia)
- 60 m: width (Wikipedia)
- 14 m: height of the walls (12 to 16), 4 m thick (Wikipedia)
- 235 m: height of the hill top above sea level (Wikipedia)
- Laser: middle 16.6 m, high parts 17.5 m, top 21.8 m above the ground in front (236.3, 237.2 and 241.5 m above sea level; 115 points)

**Look**

- From far: long low stone wall on top of the bare rock hill above the river
- From the street: rough stone walls with small gun windows, new openings, lawn and wide stairs inside, view over the whole city
- At night: walls and the statue lit, seen from the whole city
- For the skater: start of the longest downhill of the city (130 m of drop to the river); wall tops; new ramps, stairs and benches in the park; water basin edge
- How to build it: extrude the footprint; put effort into the wall top and into the way down
- State today: reopened in spring 2026 after five years of work: the walls were cut open with new gates, a park with a water surface lies inside, a visitor centre is in the west bastion (N)
- Materials: walls: rough yellow-grey limestone blocks, smooth new light concrete and stone at the openings; ground: light gravel, stone slabs, lawn
- Colours: paving `#c9bbab` (04); fortress wall `#d0c6ae` (06)
- Photographs: 12 pictures
- Articles: https://hu.wikipedia.org/wiki/Citadella_(Budapest) , https://en.wikipedia.org/wiki/Citadella , https://de.wikipedia.org/wiki/Zitadelle_(Budapest)

### Liberty Statue (`liberty_statue`)

Szabadság-szobor. Rank A, seen by every player. Work: 5 points. Built: 1947. By: Zsigmond Kisfaludi Strobl. Style: monumental realism.

`Site(589.96, -1240.23, 112.0)`, ground=221.1 (in front of the main facade).
Metres above sea level: terrain at the origin 221.1.
Places (x, y): torch bearer (-9.4, -9.2) `n4548957054`; dragon fighter (9.1, -9) `n4548957055`.

**Must have**

1. figure with the palm leaf held flat over the head and dress blown back
2. tall concave pedestal
3. two side groups

**Looked up**

- 14 m: height of the bronze figure (Wikipedia)
- 26 m: height of the pedestal (Wikipedia)

**Look**

- From far: slim figure of a woman who lifts a long palm leaf above her head with both hands, on a tall narrow white pedestal, on the highest point of the hill
- From the street: stepped round terrace, two smaller bronze groups at the foot: a runner with a torch and a man fighting a dragon
- At night: lit bright white, visible from most of the river
- For the skater: round terrace steps and curved benches; start point of runs down the hill; the palm leaf is the highest grind on the hill for a silly trick
- How to build it: figure of 3000 to 5000 triangles, it is looked at from everywhere as an outline, so the outline has to be right
- State today: restored; clean after 2023 when the cross was put on (N, not checked in detail)
- Materials: figures: green-brown bronze; pedestal: pale limestone, curved plan
- Colours: bronze `#223839` (02); pedestal `#6f6e66` (02)
- Photographs: 12 pictures
- Articles: https://hu.wikipedia.org/wiki/Szabads%C3%A1g-szobor_(Budapest) , https://en.wikipedia.org/wiki/Liberty_Statue_(Budapest) , https://de.wikipedia.org/wiki/Freiheitsstatue_(Budapest)

### Gellert monument, colonnade and waterfall (`gellert_monument`)

Szent Gellért-szobor és vízesés. Rank A, seen by every player. Work: 5 points. Built: 1904. By: Gyula Jankovits (figure), Imre Francsek (architecture). Style: classicist half circle of columns.

`Site(390.79, -928.73, 64.7)`, ground=132.3 (in front of the main facade). Outline: 27.7 m along x, 14.3 m along y.
Metres above sea level: terrain at the origin 134.2. Terrain round the outline: front 132.3, back 138.0, left 140.6, right 132.4, lowest 131.9, highest 141.1.
Replaces: `w722158598`.
Places (x, y): statue (0.7, -9.8) `n1488905310`; terrace (0.5, -3.3) `w35075044`; waterfall 1 (0, -23.2) `w633720441`; waterfall 2 (-0.1, -21.9) `w633720438`; waterfall 3 (1.1, -31.4) `w633720437`; waterfall 4 (1.6, -35.1) `w633720440`.
OpenStreetMap has 1 building parts here, the highest 6 m. Their boxes and heights are in the JSON file.

**Must have**

1. half circle of columns with the bishop holding up a cross
2. waterfall in steps below
3. symmetric stairs with arches
4. steep rock

**Looked up**

- 7 m: height of the bronze figure (Wikipedia)
- 27.7 m: width of the colonnade (OpenStreetMap)
- 6 m: height of the colonnade (OpenStreetMap)
- 40 m: height of the monument above the river road (Wikipedia)

**Look**

- From far: bishop with a raised cross in front of a half circle of white columns in the middle of the cliff, a waterfall under him, exactly on the axis of Elisabeth Bridge
- From the street: double stairs climb left and right of the waterfall through arches of rough stone to the terrace
- At night: statue, columns and waterfall lit warm white
- For the skater: zigzag stairs with stone balustrades from the terrace to the bridge: long handrail lines, landings, a drop over the waterfall as a special trick
- How to build it: terrain is steep: agree with the terrain agent on the terrace height and the cliff
- State today: restored; the waterfall runs from spring to autumn
- Materials: figure: dark bronze, a kneeling pagan at his feet; columns, stairs, balustrades: pale limestone; cliff: grey-white dolomite with bushes
- Colours: stone `#a6959c` (02); bronze `#4d5a59` (02)
- Photographs: 12 pictures
- Articles: https://hu.wikipedia.org/wiki/Gell%C3%A9rt-hegy , https://hu.wikipedia.org/wiki/Szent_Gell%C3%A9rt-szobor , https://en.wikipedia.org/wiki/Gell%C3%A9rt_Hill , https://de.wikipedia.org/wiki/Gell%C3%A9rtberg

### Rudas Bath (`rudas_bath`)

Rudas fürdő. Rank B, full model. Work: 4 points. Built: 1571-1572 (Turkish bath); 1831, 1896; south part 2005-2014. By: Turkish builders under Sokollu Mustafa Pasha; later Jozsef Danko and Miklos Ybl. Style: Ottoman dome behind a 19th century front.

`Site(576.89, -991.11, 53.0)`, ground=103.5 (in front of the main facade). Outline: 160.8 m along x, 38 m along y.
Metres above sea level: terrain at the origin 104.9. Terrain round the outline: front 103.5, back 105.4, left 104.5, right 103.7, lowest 103.0, highest 105.4.
Replaces: `r9096453`, `w345055301`, `w345055302`, `w345055303`, `w345055304`, `w345055305`, `w345055306`, `w345055307`, `w345055308`.

**Must have**

1. Turkish dome with little glass eyes
2. roof pool at the south end
3. long low front

**Looked up**

- 160.8 m: length along the river road (OpenStreetMap)
- 37.9 m: depth (OpenStreetMap)

**Estimated**

- 10 m: diameter of the main Turkish dome (photograph)
- 10.1 m: eaves of the middle block (scale from the coach in front) (photograph 01)
- 15.2 m: top of the middle block (photograph 01)
- 7.9 m: eaves of the side wings (photograph 01)

**Look**

- From far: long low yellowish building under the cliff at the Buda end of Elisabeth Bridge, a low dome and a round roof pool
- From the street: plain front with arched windows, small stone domes behind, drinking hall under the bridge
- At night: front softly lit, roof pool glows blue
- For the skater: roof run over domes: small half spheres as bumps; roof pool edge; long wall to the road
- How to build it: low box, one big and a few small domes
- State today: open; pool on the roof at the south end
- Materials: walls: pale yellow plaster with stone-coloured columns; the houses at the ends are white with red-brown tiles; domes: green-grey copper sheet with many small round glass eyes, on a low eight-sided drum of rough brown stone
- Colours: plaster `#787679` (05); brick `#6f5254` (05)
- Photographs: 13 pictures
- Articles: https://hu.wikipedia.org/wiki/Rudas_gy%C3%B3gyf%C3%BCrd%C5%91 , https://en.wikipedia.org/wiki/Rudas_Baths

### Cave Church (`cave_church`)

Sziklatemplom. Rank C, small or simple model. Work: 3 points. Built: 1926-1931. By: Kalman Lux, Karoly Weichinger. Style: natural cave with a neo-Romanesque convent.

`Site(901.95, -1442.51, 170.0)`, ground=116.1 (in front of the main facade).
Metres above sea level: terrain at the origin 116.1.

**Must have**

1. cave opening with terrace
2. convent with small towers at the river corner

**Looked up**

- 14 m: height tag of the rock front (OpenStreetMap)

**Look**

- From far: small castle-like convent with little towers on the rock beside Liberty Bridge, opposite the Gellert hotel
- From the street: cave mouth behind a fence, terrace with the statue of King Stephen and his horse, white cross on the rock above
- At night: warm lamps in the cave mouth
- For the skater: terrace with low wall over the square, steps down to Szent Gellert ter
- How to build it: mostly rock work; low cost if the terrain gives the cliff
- State today: church and visitor place
- Materials: rock: grey-white dolomite; convent: yellow-grey rough stone, red-brown tiles
- Colours: rock `#5d584b` (01)
- Photographs: 11 pictures
- Articles: https://hu.wikipedia.org/wiki/Magyarok_Nagyasszonya-sziklatemplom , https://en.wikipedia.org/wiki/Gell%C3%A9rt_Hill_Cave

### Cistercian St Emeric Church (`szent_imre_church`)

Budai ciszterci Szent Imre-templom. Rank C, small or simple model. Work: 4 points. Built: 1938. By: Gyula Walder. Style: neo-baroque.

`Site(156.33, -2116.69, 198.7)`, ground=110.3 (in front of the main facade). Outline: 29.2 m along x, 52.6 m along y.
Metres above sea level: terrain at the origin 112.4. Terrain round the outline: front 110.3, back 113.8, left 112.1, right 112.2, lowest 110.0, highest 114.0.
Replaces: `w53040448`.
OpenStreetMap has 11 building parts here, the highest 54 m. Their boxes and heights are in the JSON file.

**Must have**

1. two towers with stepped green helmets
2. gable front between them

**Looked up**

- 54 m: height of the two towers (OpenStreetMap)
- 52.5 m: length (OpenStreetMap)
- 29.3 m: width (OpenStreetMap)

**Look**

- From far: yellow church with two towers with dark green helmets above the small lake Feneketlen-to
- From the street: portal with columns and balcony, white statues
- At night: lit front mirrored in the lake
- For the skater: front steps with cheeks, path round the lake
- How to build it: like Saint Anne, helmets differ
- State today: church with school wings beside it
- Materials: walls: pale yellow plaster, white-grey stone front; helmets: green copper; roof: red-brown tiles
- Colours: plaster `#cbbca4` (02); copper caps `#394146` (02)
- Photographs: 9 pictures
- Articles: https://hu.wikipedia.org/wiki/Budai_ciszterci_Szent_Imre-templom

### Metro 4 station Szent Gellert ter (`metro4_gellert`)

M4 Szent Gellért tér metróállomás. Rank C, small or simple model. Work: 2 points. Built: 2003-2014. By: Sporaarchitects; mosaics by Tamas Komoroczky (M). Style: contemporary.

`Site(979.49, -1561.84, 81.8)`, ground=106.9 (in front of the main facade). Outline: 6.8 m along x, 6.8 m along y.
Metres above sea level: terrain at the origin 107.0. Terrain round the outline: front 106.9, back 107.1, left 107.2, right 106.9, lowest 106.8, highest 107.3.
Replaces: `w114812517`.

**Must have**

1. striped spiral tunnel
2. pavilion with dome on the square

**Looked up**

- 30 m: depth of the platform, more than 30 (Wikipedia)
- 7.1 m: width of the spring pavilion on the square (OpenStreetMap)
- The generated city has eaves at 4.6 m and the ridge at 5.6 m here (guess). Use it only when nothing better is known.

**Not known**

- no height is known

**Look**

- From far: small open dome on eight columns in front of the Gellert hotel
- From the street: under the ground: spiral of black, white and grey mosaic stripes on the tunnel walls, concrete beams
- At night: bright
- For the skater: round basin rim of the pavilion; the striped tunnel as a dizzy indoor line
- How to build it: indoor part optional; pavilion is small
- State today: open; on the square stands an open pavilion with a glass dome over the hot spring (since 2003)
- Materials: pavilion: pale stone and white columns, glass; tunnel mosaic: stripes in black, white, pink and grey, see the pictures
- Colours: concrete `#97989b` (01)
- Photographs: 11 pictures
- Articles: https://hu.wikipedia.org/wiki/Szent_Gell%C3%A9rt_t%C3%A9r_%E2%80%93_M%C5%B1egyetem_(metr%C3%B3%C3%A1llom%C3%A1s)

## Group 6: Basilica and the Pest promenade

### St Stephen's Basilica (`st_stephens_basilica`)

Szent István-bazilika. Rank A, seen by every player. Work: 8 points. Built: 1851-1905. By: Jozsef Hild, Miklos Ybl, Jozsef Kauser. Style: neo-renaissance.

`Site(1041.50, 323.87, 261.5)`, ground=105.9 (in front of the main facade). Outline: 59 m along x, 89 m along y.
Metres above sea level: terrain at the origin 105.7. Terrain round the outline: front 105.9, back 105.0, left 105.5, right 105.7, lowest 105.0, highest 106.0.
Replaces: `w313947864`.
OpenStreetMap has 16 building parts here, the highest 96 m. Their boxes and heights are in the JSON file.

**Must have**

1. dome on a drum with columns and ribs
2. two square towers with small domes
3. big entrance arch under a gable
4. round apse with columns at the back

**Looked up**

- 87.4 m: length (Wikipedia)
- 55 m: width (Wikipedia)
- 96 m: height of the dome with the cross (Wikipedia)
- 79 m: height of the two front towers (OpenStreetMap)

**Estimated**

- 80.3 m: foot of the lantern on the dome (photograph 03)
- 64 m: foot of the dome shell (photograph 03)
- 58.1 m: stone railing round the drum (photograph 03)
- 66 m: foot of the tower helmets (photograph 03)
- 52.2 m: cornice under the open bell storey of the towers (photograph 03)
- 40.7 m: tip of the front gable (photograph 03)
- 36.4 m: main cornice of the front (photograph 03)

**Look**

- From far: one big dome on a round drum with columns between two bell towers, as high as Parliament, dark grey-green roof over pale stone
- From the street: wide stairs, high arched door in a portico with a triangular gable, big smooth square with patterned paving in front, straight view through Zrinyi utca to the river
- At night: front, towers and dome strongly lit in warm white
- For the skater: front stairs over the whole width with low walls left and right; the big smooth square, the best flat ground of the inner city; benches; Zrinyi utca as straight fast approach
- How to build it: dome and drum turned, towers instanced twice
- State today: church
- Materials: walls: light grey-yellow limestone, darker rough base; roofs and dome: dark grey-green metal, gold cross and small gold points; square: light and dark granite in circles and bands
- Colours: stone `#dbcfb4` (01); dome, dark copper `#424b4e` (03)
- Photographs: 12 pictures
- Articles: https://hu.wikipedia.org/wiki/Szent_Istv%C3%A1n-bazilika_(Budapest) , https://en.wikipedia.org/wiki/St._Stephen's_Basilica , https://de.wikipedia.org/wiki/St.-Stephans-Basilika_(Budapest)

### Gresham Palace (`gresham_palace`)

Gresham-palota. Rank B, full model. Work: 6 points. Built: 1904-1907. By: Zsigmond Quittner, Jozsef and Laszlo Vago. Style: Art Nouveau.

`Site(590.68, 210.81, 251.0)`, ground=104.7 (in front of the main facade). Outline: 83.6 m along x, 45.8 m along y.
Metres above sea level: terrain at the origin 105.4. Terrain round the outline: front 104.7, back 106.3, left 105.4, right 105.0, lowest 104.5, highest 106.8.
Replaces: `r11847`.

**Must have**

1. high middle with rounded gable and two slim turrets
2. waves of balconies with iron rails
3. gold accents

**Looked up**

- 79 m: front to Szechenyi ter (OpenStreetMap)
- 46.4 m: depth (OpenStreetMap)

**Estimated**

- 29.4 m: eaves of the long roofs (photograph 01)
- 34.8 m: ridge of the long roofs (photograph 01)
- 36.5 m: top of the middle gable (photograph 01)
- 40.8 m: top of the steep middle roof (photograph 01)
- 41.6 m: tip of the corner towers (photograph 01)

**Look**

- From far: white wavy front with round gables and two turrets exactly in the axis of Chain Bridge
- From the street: peacock gate of wrought iron, glass arcade across the house, gold mosaics, curved balconies
- At night: strong warm light, gold parts shine
- For the skater: arcade as an indoor pass-through; roundabout and square in front
- How to build it: front in five vertical strips, mirror symmetric
- State today: Four Seasons hotel
- Materials: walls: white to pale grey stone and glazed tiles; roof: grey-blue and brown tiles; ornaments: gold mosaic
- Colours: stone `#96999e` (01); roofs, slate `#9a9ba4` (01)
- Photographs: 12 pictures
- Articles: https://hu.wikipedia.org/wiki/Gresham-palota , https://en.wikipedia.org/wiki/Gresham_Palace , https://de.wikipedia.org/wiki/Gresham-palota

### Klotild Palaces (`klotild_palaces`)

Klotild paloták. Rank B, full model. Work: 5 points. Built: 1899-1902. By: Floris Korb, Kalman Giergl. Style: Spanish-looking neo-baroque.

`Site(1038.67, -588.45, 62.2)`, ground=104.6 (in front of the main facade). Outline: 106.2 m along x, 77.2 m along y.
Metres above sea level: terrain at the origin 104.6. Terrain round the outline: front 104.6, back 104.8, left 104.6, right 104.5, lowest 104.5, highest 104.8.
Replaces: `r14580`, `w24324019`.
Places (x, y): north palace (Matild) (30.3, 4.7) `w24324019`; south palace (Klotild) (-28.3, 5.6) `r14580`.

**Must have**

1. two equal towers facing each other, mirrored
2. crown lanterns on top

**Looked up**

- 48 m: height of the towers with the crown on top (Wikipedia)

**Estimated**

- 28.5 m: main cornice of the houses (photograph 02)
- 33.3 m: stone railing at the foot of the open crown (photograph 02)

**Look**

- From far: twin houses with one tall tower each that make a gate over the road to Elisabeth Bridge
- From the street: the towers stand at the narrow east ends, at the corners next to the road: south-east corner of the north house, north-east corner of the south house; a crown on top of each (the crown of the archduchess), balconies, rounded gables
- At night: warm light, towers bright
- For the skater: gap between the two roofs over the road: 25 m, the bridge ramp gives the run-up
- How to build it: model one and mirror it
- State today: hotels (the north one is Matild Palace)
- Materials: walls: cream-grey plaster and stone; tower tops: dark copper with gold parts
- Colours: stone `#c2bbab` (04)
- Photographs: 12 pictures
- Articles: https://hu.wikipedia.org/wiki/Klotild_palot%C3%A1k , https://de.wikipedia.org/wiki/Klothilden-Pal%C3%A4ste

### Pest Vigado (`vigado`)

Pesti Vigadó. Rank B, full model. Work: 5 points. Built: 1859-1865; rebuilt until 1980; restored 2014. By: Frigyes Feszl. Style: Hungarian romantic.

`Site(706.52, -210.90, 241.4)`, ground=104.0 (in front of the main facade). Outline: 64.9 m along x, 57.4 m along y.
Metres above sea level: terrain at the origin 104.4. Terrain round the outline: front 104.0, back 104.8, left 104.5, right 103.9, lowest 103.8, highest 104.9.
Replaces: `w24038230`.

**Must have**

1. five high round-arched windows over arched doors
2. corner blocks with small towers
3. deep cornice with stone figures

**Looked up**

- 44 m: height tag, looks too high for the front (see measurement) (OpenStreetMap)
- 64.2 m: front to the river promenade (OpenStreetMap)
- 57.9 m: depth (OpenStreetMap)

**Estimated**

- 20.8 m: crown of the big arched windows (photograph 01)
- 24.7 m: top of the frieze (photograph 01)
- 29.1 m: top of the front between the end blocks (photograph 01)
- 32.5 m: tip of the end gables (photograph 01)

**Look**

- From far: pale palace on the promenade with a row of very high arched windows between two square blocks
- From the street: heads of kings and coats of arms under the cornice, dancers in stone between arches, Little Princess statue on the railing in front
- At night: warm light, windows glow
- For the skater: promenade with a long railing by the tram; steps in front; fountain in Vigado ter
- How to build it: bay system with a rich cornice texture
- State today: concert hall
- Materials: walls: pale yellow-grey limestone; roof: dark grey
- Colours: stone `#8a8371` (01)
- Photographs: 12 pictures
- Articles: https://hu.wikipedia.org/wiki/Pesti_Vigad%C3%B3 , https://en.wikipedia.org/wiki/Vigad%C3%B3_of_Pest , https://de.wikipedia.org/wiki/Pesti_Vigad%C3%B3

### Budapest Eye (`budapest_eye`)

Budapest Óriáskerék. Rank B, full model. Work: 4 points. Built: 2013, present wheel 2017 (M). By: maker not looked up. Style: observation wheel.

`Site(889.02, 31.86, 42.9)`, ground=106.9 (in front of the main facade). Outline: 46.4 m along x, 20.2 m along y.
Metres above sea level: terrain at the origin 106.6. Terrain round the outline: front 106.9, back 106.3, left 106.8, right 106.3, lowest 106.2, highest 107.0.

**Must have**

1. thin double rim with spokes, 42 cabins
2. A-shaped legs
3. slow turning

**Looked up**

- 65 m: height (Wikipedia)
- 42 m: number of cabins (Wikipedia)

**Look**

- From far: white wheel behind the roofs, best seen from the Basilica and from Deak ter
- From the street: four slanting legs, ring platform with ticket boxes, the Danubius fountain in the same park, a painted concrete skate bowl a few steps away (picture 8)
- At night: white and coloured lines of light run round the spokes
- For the skater: the rim could turn as a moving rail; platform steps; the skate bowl of Erzsebet ter is a real skate place
- How to build it: animated part: wheel as own mesh with its axis; cabins instanced and kept upright
- State today: runs all year
- Materials: steel: white; cabins: dark glass, white roof
- Colours: steel `#c1baa7` (01)
- Photographs: 11 pictures
- Articles: https://hu.wikipedia.org/wiki/Budapest_%C3%93ri%C3%A1skereke

### Danube promenade hotels (Marriott, InterContinental) (`promenade_hotels`)

Budapest Marriott és InterContinental szálló. Rank B, full model. Work: 4 points. Built: Marriott 1969, InterContinental 1981. By: Jozsef Finta (Marriott with Laszlo Kovacsy). Style: late modern.

`Site(636.50, -205.49, 246.6)`, ground=103.5 (in front of the main facade). Outline: 422.5 m along x, 54.1 m along y.
Metres above sea level: terrain at the origin 104.0. Terrain round the outline: front 103.5, back 103.9, left 103.6, right 103.6, lowest 103.4, highest 104.5.
Replaces: `w191243451`, `w24050409`.
Places (x, y): Marriott (150.2, 1) `w191243451`; InterContinental (-150.6, 0.5) `w24050409`.

**Must have**

1. zigzag balconies of the Marriott
2. long horizontal bands of the InterContinental
3. promenade in front

**Looked up**

- 127 m: length of the Marriott (OpenStreetMap)
- 114 m: length of the InterContinental (OpenStreetMap)
- Laser: middle 4.3 m, high parts 8.3 m, top 8.9 m above the ground in front (107.7, 111.7 and 112.3 m above sea level; 14 points)

**Estimated**

- 36 m: InterContinental: main roof edge (photograph 01)
- 43.3 m: top block (photograph 01)
- 8.8 m: Marriott: roof of the low part (photograph 04)
- 40.6 m: main roof edge (photograph 04)
- 51.2 m: top block with the name (photograph 04)

**Look**

- From far: two long grey-brown slabs on the river between Chain Bridge and Elisabeth Bridge that hide the old town
- From the street: Marriott: every room has a slanted balcony, the front looks like a zigzag; terrace on the promenade, tram 2 below; InterContinental: folded brown-grey front next to Chain Bridge
- At night: many small room lights, neon signs
- For the skater: promenade line of 900 m with railings, benches, kerbs, planters, tram railing; terraces of the hotels with stairs; the ramps of the garages
- How to build it: one room module instanced in rows
- State today: both in use
- Materials: Marriott: grey-white concrete and brown glass; InterContinental: brown-grey aluminium and bronze glass
- Colours: InterContinental: bronze glass `#544a47` (01); Marriott: rows of balconies `#828673` (04)
- Photographs: 12 pictures
- Articles: https://hu.wikipedia.org/wiki/Budapest_Marriott_Hotel , https://hu.wikipedia.org/wiki/InterContinental_Budapest_Hotel , https://en.wikipedia.org/wiki/InterContinental_Budapest

### Inner City Parish Church (`inner_city_church`)

Belvárosi Nagyboldogasszony-templom. Rank B, full model. Work: 4 points. Built: 12th to 18th century. By: many; west front Janos Gyorgy Paur. Style: baroque front, Gothic choir.

`Site(913.66, -628.91, 245.5)`, ground=103.0 (in front of the main facade). Outline: 31.9 m along x, 54.2 m along y.
Metres above sea level: terrain at the origin 103.3. Terrain round the outline: front 103.0, back 105.3, left 103.9, right 102.5, lowest 102.0, highest 105.5.
Replaces: `w24321885`.
OpenStreetMap has 4 building parts here, the highest 30 m. Their boxes and heights are in the JSON file.

**Must have**

1. pair of towers with helmets and a low gable between them
2. Gothic choir with pointed windows
3. position right beside the bridge

**Looked up**

- 58 m: length (Wikipedia)
- 25 m: width (Wikipedia)
- 52 m: height of the towers (56 in another article) (Wikipedia)

**Estimated**

- 54.7 m: cross of the towers (photograph 01)
- 38.6 m: foot of the copper helmets (photograph 01)
- 30.7 m: tip of the gable between them (photograph 01)
- 27 m: cornice under the gable (photograph 01)

**Look**

- From far: two white baroque towers very close to the Pest end of Elisabeth Bridge
- From the street: high Gothic choir with buttresses on the other side, sunken Roman ruins with glass floor on Marcius 15 ter
- At night: warm light
- For the skater: Marcius 15 ter: low glass box, steps down to the ruins, long benches; under the bridge ramp smooth paving
- How to build it: easy
- State today: church; Roman walls under glass beside it
- Materials: walls: pale yellow plaster with white-grey stone parts; grey stone choir; helmets: bright green copper; roof: red-brown tiles
- Colours: plaster `#d8d5b1` (01); copper caps `#98baab` (01)
- Photographs: 12 pictures
- Articles: https://hu.wikipedia.org/wiki/Belv%C3%A1rosi_pl%C3%A9b%C3%A1niatemplom_(Budapest) , https://en.wikipedia.org/wiki/Inner_City_Parish_Church_in_Pest , https://de.wikipedia.org/wiki/Innerst%C3%A4dtische_Pfarrkirche_(Budapest)

## Group 7: Little Boulevard

### Dohany Street Synagogue (`dohany_synagogue`)

Dohány utcai zsinagóga. Rank A, seen by every player. Work: 7 points. Built: 1854-1859. By: Ludwig Forster. Style: Moorish revival.

`Site(1546.75, -208.88, 217.0)`, ground=104.2 (in front of the main facade). Outline: 39.2 m along x, 77.7 m along y.
Metres above sea level: terrain at the origin 104.3. Terrain round the outline: front 104.2, back 104.4, left 104.3, right 104.3, lowest 104.2, highest 104.4.
Replaces: `w223530620`, `w223530623`, `w223530625`, `w223530626`, `w385832061`.
Places (x, y): Jewish museum (-33.8, -30.2) `w385832061`; Heroes' temple (-26.1, 39.9) `w223530623`; arcade 1 (-12.4, 12) `w223530626`; arcade 2 (-40.6, 11.9) `w223530625`.
OpenStreetMap has 2 building parts here, the highest 43 m. Their boxes and heights are in the JSON file.

**Must have**

1. two eight-sided towers with clock and onion domes
2. horizontal stripes
3. round window

**Looked up**

- 53.1 m: length (75 in the English article with the front part) (Wikipedia)
- 26.5 m: width (27) (Wikipedia)
- 43.6 m: height of the towers (Wikipedia)
- Laser: middle 27.7 m, high parts 29.2 m, top 29.5 m above the ground in front (131.9, 133.4 and 133.7 m above sea level; 42 points)

**Look**

- From far: two tall slender towers with black and gold onion domes over striped brick walls near Astoria
- From the street: yellow and red brick stripes with ceramic bands, star-shaped rose window, arcades round the small garden, weeping willow of steel leaves behind
- At night: warm light
- For the skater: it is a place of worship with graves in the garden: keep skating to the streets and the outer wall
- How to build it: stripes by texture; tower model used twice
- State today: open
- Materials: walls: cream-yellow and red brick in stripes, stone lattice; onion domes: dark green-black with fine ribs and a broad band of gold pattern round the middle
- Colours: light brick `#a08268` (01); onion domes, gold bands `#7e6c39` (01); onion domes, dark part `#6f6f64` (01)
- Photographs: 13 pictures
- Articles: https://hu.wikipedia.org/wiki/Doh%C3%A1ny_utcai_zsinag%C3%B3ga , https://en.wikipedia.org/wiki/Doh%C3%A1ny_Street_Synagogue , https://de.wikipedia.org/wiki/Gro%C3%9Fe_Synagoge_(Budapest)

### Hungarian National Museum (`national_museum`)

Magyar Nemzeti Múzeum. Rank A, seen by every player. Work: 5 points. Built: 1837-1847. By: Mihaly Pollack. Style: neoclassical.

`Site(1709.49, -747.22, 260.0)`, ground=104.6 (in front of the main facade). Outline: 110 m along x, 87.2 m along y.
Metres above sea level: terrain at the origin 104.6. Terrain round the outline: front 104.6, back 104.5, left 104.6, right 104.5, lowest 104.4, highest 104.7.
Replaces: `r12963`.

**Must have**

1. eight Corinthian columns with triangular gable with figures
2. great stairs with side walls
3. long low wings

**Looked up**

- 109.9 m: width of the front (OpenStreetMap)
- 87.2 m: depth (OpenStreetMap)

**Estimated**

- 4.1 m: floor of the portico (photograph 03)
- 21.5 m: top of the columns (photograph 03)
- 29.2 m: top of the pediment (photograph 03)

**Look**

- From far: Greek temple front with eight tall columns over a wide stair in a garden on the Small Boulevard
- From the street: stairs with broad stone walls where the revolution of 1848 is remembered, seated statue of Janos Arany in front
- At night: portico lit warm
- For the skater: the great stairs are among the best in the city: two broad flights, smooth stone cheeks left and right; garden paths with low walls
- How to build it: stairs exact, columns instanced
- State today: open; garden walled
- Materials: walls: grey-yellow plaster and stone; roof: low, grey-green metal
- Colours: stone wall `#bdbbb6` (01)
- Photographs: 11 pictures
- Articles: https://hu.wikipedia.org/wiki/Magyar_Nemzeti_M%C3%BAzeum , https://en.wikipedia.org/wiki/Hungarian_National_Museum , https://de.wikipedia.org/wiki/Ungarisches_Nationalmuseum

### New York Palace (`new_york_palace`)

New York-palota. Rank B, full model. Work: 7 points. Built: 1891-1895. By: Alajos Hauszmann, Floris Korb, Kalman Giergl. Style: eclectic with Italian renaissance and baroque forms.

`Site(2295.81, 75.92, 258.3)`, ground=103.7 (in front of the main facade). Outline: 77.6 m along x, 66.2 m along y.
Metres above sea level: terrain at the origin 103.7. Terrain round the outline: front 103.7, back 103.9, left 103.8, right 103.8, lowest 103.7, highest 103.9.
Replaces: `w259011268`.

**Must have**

1. stepped tower in the middle with obelisk-like top
2. small towers left and right
3. big arched cafe windows with lamps

**Looked up**

- 60 m: height of the middle tower (about) (Wikipedia)
- 77.6 m: front on Erzsebet korut (OpenStreetMap)

**Estimated**

- 26 m: main cornice with the stone railing; ridge 32, small side turrets 41 (photograph 01, if the middle tower is 60 m high) (photograph)

**Look**

- From far: tall slim stone tower with a spire over the Grand Boulevard, near Blaha Lujza ter
- From the street: rounded corner, sixteen bronze devils holding lamps by the big cafe windows
- At night: whole front in warm yellow light
- For the skater: wide pavement, tram platforms, lamps as targets
- How to build it: tower and corners, the rest in bays
- State today: hotel with a famous cafe
- Materials: walls: yellow-grey limestone, cleaned; roofs: dark grey with pale stone dormers; devils and lamps: dark bronze
- Colours: stone in the sun `#f6dfb6` (02)
- Photographs: 12 pictures
- Articles: https://hu.wikipedia.org/wiki/Anantara_New_York_Palace_Budapest_Hotel , https://hu.wikipedia.org/wiki/New_York-palota , https://en.wikipedia.org/wiki/Anantara_New_York_Palace_Budapest_Hotel

### Parisi udvar (`parisi_udvar`)

Párisi udvar. Rank B, full model. Work: 5 points. Built: 1909-1913; restored 2016-2019. By: Henrik Schmahl. Style: Moorish, Gothic and Art Nouveau mixed.

`Site(1100.13, -513.40, 108.7)`, ground=105.0 (in front of the main facade). Outline: 62.6 m along x, 67.5 m along y.
Metres above sea level: terrain at the origin 104.8. Terrain round the outline: front 105.0, back 104.5, left 104.7, right 104.8, lowest 104.5, highest 105.0.
Replaces: `w24324025`.

**Must have**

1. narrow high front with twin towers to the square
2. dense vertical ornament
3. passage

**Looked up**

- 29 m: height of the main cornice (Wikipedia)
- 40 m: height of the corner tower (Wikipedia)

**Estimated**

- 31 m: main cornice of the narrow front (photograph 01)
- 40.4 m: top of the round gable (photograph 01)
- 44.8 m: tips of the two towers (photograph 01)

**Look**

- From far: rich brown-gold corner house on Ferenciek tere with lace-like gables
- From the street: covered passage with coloured glass domes, mosaic floor, pointed arches
- At night: gold light on the ornaments, passage lit
- For the skater: ride through the passage: smooth floor in an L shape between two streets
- How to build it: ornament as texture on flat pilasters
- State today: hotel; passage open
- Materials: walls: white plaster fields between vertical strips of pink-brown brick and glazed ceramic; ground floor of red-brown stone; dark green window frames; roof: dark, small green-gold parts
- Colours: brown brick and stone `#67555b` (01); light plaster `#e2e5d6` (01); ground floor `#623e34` (01)
- Photographs: 12 pictures
- Articles: https://hu.wikipedia.org/wiki/P%C3%A1rizsi_udvar , https://de.wikipedia.org/wiki/Pariser_Hof_(Budapest)

### Madach Houses (`madach_houses`)

Madách-házak. Rank C, small or simple model. Work: 3 points. Built: 1937-1938. By: Gyula Walder. Style: brick modern with a monumental arch.

`Site(1267.04, -59.61, 215.0)`, ground=104.5 (in front of the main facade). Outline: 97.6 m along x, 87.2 m along y.
Metres above sea level: terrain at the origin 104.5. Terrain round the outline: front 104.5, back 104.6, left 104.5, right 104.5, lowest 104.4, highest 104.7.
Replaces: `w259518694`, `w259518702`, `w259518704`, `w259518705`.

**Must have**

1. big arch in the middle with a tower-like block over it
2. red brick
3. two equal wings with arcades

**Looked up**

- 99.7 m: width of the whole group (OpenStreetMap)
- 92.3 m: depth of the whole group (OpenStreetMap)
- Laser: middle 26.7 m, high parts 40.0 m, top 55.5 m above the ground in front (131.2, 144.5 and 160.0 m above sea level; 86 points)

**Estimated**

- 34.4 m: roof edge of the corner blocks (photograph 06)
- 8.3 m: top of the stone arcade (photograph 06)

**Look**

- From far: symmetric red brick group with a huge arch on Karoly korut at Deak ter, planned as the start of an avenue that was never built
- From the street: three-part arch 5 storeys high with a clock, narrow bar street behind it
- At night: arch lit, bars behind
- For the skater: smooth ride through the big arch, steps and benches behind it
- How to build it: box, arch, window grid
- State today: flats and offices
- Materials: walls: red-brown brick, pale stone frames
- Colours: brick `#876a66` (06)
- Photographs: 12 pictures
- Articles: https://hu.wikipedia.org/wiki/Mad%C3%A1ch_Imre_t%C3%A9r

### Liszt Academy of Music (`zeneakademia`)

Zeneakadémia. Rank C, small or simple model. Work: 4 points. Built: 1904-1907; restored 2013. By: Floris Korb, Kalman Giergl. Style: Art Nouveau.

`Site(1837.88, 599.23, 229.7)`, ground=104.0 (in front of the main facade). Outline: 68 m along x, 44.8 m along y.
Metres above sea level: terrain at the origin 104.0. Terrain round the outline: front 104.0, back 104.0, left 104.1, right 103.9, lowest 103.8, highest 104.1.
Replaces: `r156392`.

**Must have**

1. sitting Liszt statue above the middle door
2. heavy pillars with flower ornaments
3. glass fan canopy

**Looked up**

- 68 m: front (OpenStreetMap)
- 44.7 m: depth (OpenStreetMap)

**Estimated**

- 24 m: main cornice (photograph 01)
- 27.8 m: top of the attic with the name (photograph 01)
- 7.1 m: edge of the glass canopy over the door (photograph 01)

**Look**

- From far: pale massive block with a bronze Liszt sitting over the door
- From the street: square in front turned into a walkers' street with steps and trees
- At night: warm light on the front
- For the skater: Liszt Ferenc ter in front: smooth stones, benches, planters
- How to build it: easy front
- State today: concert hall and school
- Materials: walls: pale grey-yellow stone, large joints; roof: dark, low
- Colours: stone `#bcb29e` (01)
- Photographs: 10 pictures
- Articles: https://hu.wikipedia.org/wiki/Liszt_Ferenc_Zenem%C5%B1v%C3%A9szeti_Egyetem , https://en.wikipedia.org/wiki/Franz_Liszt_Academy_of_Music , https://de.wikipedia.org/wiki/Franz-Liszt-Musikakademie

### Metro 4 station Fovam ter (`metro4_fovam`)

M4 Fővám tér metróállomás. Rank C, small or simple model. Work: 3 points. Built: 2006-2014. By: Sporaarchitects. Style: bare concrete.

`Site(1305.69, -1309.93, 0.0)`, ground=106.8 (in front of the main facade).
Metres above sea level: terrain at the origin 106.8.

**Must have**

1. crossing concrete beams at odd angles
2. escalators
3. light from a glass roof on the square

**Looked up**

- 31 m: depth of the platform (30 to 32) (Wikipedia)

**Not known**

- no height is known

**Look**

- From far: not visible; only glass lifts and stairs on the square
- From the street: wide stairs under the road from Fovam ter to the river, then a deep hall crossed by a net of concrete beams with escalators
- At night: always lit, bright
- For the skater: the deepest indoor drop of the city: escalator rails 30 m down through the beams, smooth floors
- How to build it: indoor hall is optional: only if the engine can show rooms below ground; else just the stairs, lifts and glass on the square
- State today: in use
- Materials: beams and walls: light grey bare concrete; walls of the platform: rust-coloured mosaic
- Colours: red mosaic `#704d34` (06)
- Photographs: 10 pictures
- Articles: https://hu.wikipedia.org/wiki/F%C5%91v%C3%A1m_t%C3%A9r_metr%C3%B3%C3%A1llom%C3%A1s , https://en.wikipedia.org/wiki/F%C5%91v%C3%A1m_t%C3%A9r_metro_station , https://de.wikipedia.org/wiki/F%C5%91v%C3%A1m_t%C3%A9r_(Metr%C3%B3_Budapest)

## Group 8: Andrassy ut and the Grand Boulevard

### Hungarian State Opera House (`opera`)

Magyar Állami Operaház. Rank A, seen by every player. Work: 7 points. Built: 1875-1884; restored 2017-2022. By: Miklos Ybl. Style: neo-renaissance.

`Site(1356.83, 548.79, 139.3)`, ground=105.3 (in front of the main facade). Outline: 53.2 m along x, 108.4 m along y.
Metres above sea level: terrain at the origin 105.1. Terrain round the outline: front 105.3, back 104.8, left 105.0, right 105.2, lowest 104.7, highest 105.4.
Replaces: `w24000390`.
OpenStreetMap has 4 building parts here, the highest 50.7 m. Their boxes and heights are in the JSON file.

**Must have**

1. open porch with arches and balcony with columns over it
2. statues on the parapet
3. large stepped roof behind

**Looked up**

- 113.22 m: length (Wikipedia)
- 59.06 m: width (Wikipedia)
- 50.69 m: highest point above the street (Wikipedia)
- Laser: middle 39.4 m, high parts 42.1 m, top 42.8 m above the ground in front (144.7, 147.4 and 148.1 m above sea level; 47 points)

**Estimated**

- 22 m: cornice of the front block (photograph 01)
- 26.6 m: tops of the statues on the front (photograph 01)

**Look**

- From far: seen from Andrassy ut: symmetric front with a roof terrace full of composers' statues, higher stage house with a mansard roof behind
- From the street: covered carriage ramp in the middle, two sphinxes, statues of Liszt and Erkel in niches
- At night: warm light, balcony arcade glows
- For the skater: the curved carriage ramp under the porch: smooth, with stone walls; sphinx blocks; wide pavement
- How to build it: front and porch detailed, sides plain
- State today: open
- Materials: walls: grey-brown to grey-yellow limestone; roof: dark grey slate and green copper
- Colours: stone `#514c46` (01)
- Photographs: 13 pictures
- Articles: https://hu.wikipedia.org/wiki/Magyar_%C3%81llami_Operah%C3%A1z , https://en.wikipedia.org/wiki/Hungarian_State_Opera_House , https://de.wikipedia.org/wiki/Ungarische_Staatsoper

### Nyugati Railway Station (`nyugati_station`)

Nyugati pályaudvar. Rank A, seen by every player. Work: 7 points. Built: 1874-1877. By: Auguste de Serres; Eiffel company (hall roof by Theophile Seyrig). Style: iron hall between brick and stone pavilions.

`Site(1310.67, 1408.33, 229.2)`, ground=104.7 (in front of the main facade). Outline: 122.9 m along x, 153.2 m along y.
Metres above sea level: terrain at the origin 105.4. Terrain round the outline: front 104.7, back 105.8, left 105.5, right 104.5, lowest 104.5, highest 106.2.
Replaces: `w24000268`.

**Must have**

1. big triangular glass gable with fan-like bars
2. two pavilions with twin towers
3. long hall behind

**Looked up**

- 146 m: length of the hall (Wikipedia)
- 42 m: width of the hall (Wikipedia)
- 25 m: height of the hall (Wikipedia)
- Laser: middle 19.5 m, high parts 23.6 m, top 26.5 m above the ground in front (124.2, 128.3 and 131.2 m above sea level; 86 points)

**Estimated**

- 19.2 m: cornice of the brick corner blocks (photograph 01)
- 28.8 m: tip of the glass gable of the hall (photograph 01)
- 30.6 m: tops of the four tower domes (photograph 01)
- 36.6 m: tips of their needles (photograph 01)

**Look**

- From far: glass gable of the iron hall straight on the Grand Boulevard between two houses with small domes
- From the street: trains visible through the glass, high towers with round tops, blue-painted iron, a famous old restaurant in the side wing
- At night: glass gable glows, stone parts lit warm
- For the skater: platforms: long straight smooth floors with edges to jump down; ramps of the road bridge next to it; underpass with many stairs and ramps
- How to build it: gable with real bars, hall as an open shell that can be entered
- State today: in use; restored roof
- Materials: iron: grey-blue to grey-green paint; walls: yellow-red brick with pale stone; roof: grey metal with long glass strips
- Colours: brick `#b39486` (02); iron and glass gable `#757e7e` (02); domes `#93a8ab` (02)
- Photographs: 10 pictures
- Articles: https://hu.wikipedia.org/wiki/Nyugati_p%C3%A1lyaudvar , https://en.wikipedia.org/wiki/Budapest_Nyugati_station , https://de.wikipedia.org/wiki/Bahnhof_Budapest-Nyugati

### Kodaly korond (`kodaly_korond`)

Kodály körönd. Rank B, full model. Work: 6 points. Built: 1880s. By: Gusztav Petschacher (east and south houses, M). Style: neo-renaissance blocks of flats.

`Site(2246.08, 1309.79, 45.1)`, ground=104.4 (in front of the main facade). Outline: 128.3 m along x, 128.3 m along y.
Metres above sea level: terrain at the origin 104.4. Terrain round the outline: front 104.4, back 104.4, left 104.3, right 104.4, lowest 104.3, highest 104.5.
Replaces: `r2832063`, `r2834398`, `r3461792`, `r3463897`.
Places (x, y): south house (Andrassy 83-85) (-53.6, 70.2) `r3463897`; east house (-56, -50.3) `r3461792`; west house (45, 69.9) `r2832063`; north house (43.8, -69.9) `r2834398`.

**Must have**

1. four curved fronts
2. corner turrets
3. statues at the corners of the gardens

**Looked up**

- 123 m: diameter of the round square (Wikipedia)
- 26.4 m: height of the south house r3463897 (EUBUCCO)
- 28 m: height of the east house r3461792 (EUBUCCO)
- 21.8 m: height of the west house r2832063; the corner towers of all houses are higher (EUBUCCO)
- 19.9 m: height of the north house r2834398 (EUBUCCO)

**Look**

- From far: four curved palaces round a circle of lawns and big plane trees
- From the street: painted plaster pictures (sgraffito) and round corner towers with pointed roofs, four statues of warriors in the gardens
- At night: street lamps
- For the skater: ring kerb as an endless curved grind; four garden walls; wide smooth road
- How to build it: two house types used twice, details as texture
- State today: the round square of Andrassy ut; houses partly restored
- Materials: walls: brick, yellow plaster, grey-brown sgraffito; roofs: red-brown and dark tiles, pointed tower roofs
- Colours: brick and white house: brick `#6a4233` (06); brick and white house: slate roof `#5e6776` (06); light house `#74624a` (02)
- Photographs: 13 pictures
- Articles: https://hu.wikipedia.org/wiki/Kod%C3%A1ly_k%C3%B6r%C3%B6nd , https://en.wikipedia.org/wiki/Kod%C3%A1ly_k%C3%B6r%C3%B6nd , https://de.wikipedia.org/wiki/Kod%C3%A1ly_k%C3%B6r%C3%B6nd

### Comedy Theatre (`vigszinhaz`)

Vígszínház. Rank C, small or simple model. Work: 4 points. Built: 1895-1896; rebuilt 1951 and 1994. By: Ferdinand Fellner, Hermann Helmer. Style: neo-baroque.

`Site(845.29, 1633.60, 206.5)`, ground=105.5 (in front of the main facade). Outline: 38.6 m along x, 65.4 m along y.
Metres above sea level: terrain at the origin 105.3. Terrain round the outline: front 105.5, back 105.2, left 105.4, right 105.3, lowest 105.2, highest 105.5.
Replaces: `w24054231`.

**Must have**

1. large dark dome with a lantern over the middle
2. bowed middle with columns and a gable with the name
3. iron and glass canopy

**Looked up**

- 38.6 m: width (OpenStreetMap)
- 65.4 m: depth (OpenStreetMap)
- 18 m: height tag (OpenStreetMap)

**Estimated**

- 15.1 m: eaves of the wings (photograph 01)
- 21.3 m: tip of the gable (photograph 01)
- 25.1 m: top of the dome (photograph 01)
- 28.3 m: tip of its ornament (photograph 01)

**Look**

- From far: pale theatre with a big dark ribbed dome where the Grand Boulevard widens
- From the street: bowed middle part with columns and a fan-shaped glass canopy, two rounded side blocks
- At night: front in warm light, name in neon
- For the skater: steps and kerbs, tram stop platforms
- How to build it: small
- State today: theatre
- Materials: walls: pale yellow-white plaster; dome and roof: dark green-grey metal
- Colours: plaster `#d6d2bb` (02); dome `#4a595a` (02)
- Photographs: 11 pictures
- Articles: https://hu.wikipedia.org/wiki/V%C3%ADgsz%C3%ADnh%C3%A1z , https://en.wikipedia.org/wiki/Comedy_Theatre_of_Budapest , https://de.wikipedia.org/wiki/V%C3%ADgsz%C3%ADnh%C3%A1z

### House of Terror Museum (`house_of_terror`)

Terror Háza Múzeum. Rank B, full model. Work: 3 points. Built: 1880; rebuilt as a museum in 2002. By: Adolf Feszty; rebuilding Janos Sandor and Attila Ferenczfy-Kovacs. Style: neo-renaissance house painted grey, with a black frame.

`Site(1876.30, 1000.86, 138.3)`, ground=103.9 (in front of the main facade). Outline: 23.2 m along x, 31.6 m along y.
Metres above sea level: terrain at the origin 104.0. Terrain round the outline: front 103.9, back 104.1, left 104.0, right 103.9, lowest 103.8, highest 104.2.
Replaces: `r2203495`.

**Must have**

1. black projecting frame with cut-out letters, five-pointed star and arrow cross
2. grey house

**Looked up**

- 23.3 m: front to Andrassy ut (OpenStreetMap)
- 31.6 m: depth (OpenStreetMap)
- 19.8 m: height of the building; four storeys on a low cellar (EUBUCCO)

**Estimated**

- 2.5 m: how far the black metal frame stands out over the roof edge and down both ends, rough (photograph)

**Look**

- From far: corner house with a wide black metal canopy that sticks out at the roof edge with the word TERROR cut out upside down
- From the street: grey walls, black end walls at both edges, small oval portraits in the plinth, iron chain curtain memorial on the pavement
- At night: cold light, the sun makes the word fall as shadow on the wall by day
- For the skater: frame edge 20 m up as a very exposed grind; Andrassy ut kerbs and benches below
- How to build it: tiny job with a strong effect; the lead should decide about the two symbols, the words alone also work
- State today: museum
- Materials: walls: even blue-grey paint; frame: matt black metal
- Colours: grey walls `#817d85` (01); black frame `#110e16` (01)
- Photographs: 10 pictures
- Articles: https://hu.wikipedia.org/wiki/Terror_H%C3%A1za_M%C3%BAzeum , https://en.wikipedia.org/wiki/House_of_Terror , https://de.wikipedia.org/wiki/Haus_des_Terrors_(Budapest)

### Lehel Market Hall (`lehel_market`)

Lehel Csarnok. Rank B, full model. Work: 5 points. Built: 2002. By: Laszlo Rajk. Style: post-modern, loud.

`Site(1602.65, 2278.62, 286.4)`, ground=105.7 (in front of the main facade). Outline: 209 m along x, 80.8 m along y.
Metres above sea level: terrain at the origin 105.6. Terrain round the outline: front 105.7, back 105.3, left 105.4, right 105.6, lowest 105.2, highest 105.9.
Replaces: `w130102072`.

**Must have**

1. two rows of golden yellow balconies
2. red steel trusses, stairs and masts on the roof, together like a ship
3. strong colours everywhere

**Looked up**

- 208.9 m: length (OpenStreetMap)
- 80.8 m: depth (OpenStreetMap)
- Laser: middle 12.8 m, high parts 19.8 m, top 31.3 m above the ground in front (118.5, 125.5 and 137.0 m above sea level; 576 points)

**Look**

- From far: ship-like building in red, blue, yellow and green at Lehel ter
- From the street: open steel columns, coloured balconies, masts and flags, round windows
- At night: shop lights
- For the skater: ramps to the upper car park, steps, steel columns: colourful playground
- How to build it: take the colours from the pictures
- State today: open
- Materials: walls: broad golden yellow balcony bands like the decks of a ship, plants on them; red steel girders, railings and stairs; grey-white round columns; dark blue trusses; roof: grey metal, half barrel
- Colours: yellow balconies `#c9b175` (02); red steel `#d84b49` (02)
- Photographs: 12 pictures
- Articles: https://hu.wikipedia.org/wiki/Lehel_Csarnok

### Szent Istvan park, Dunapark house and Pozsonyi ut (`szent_istvan_park`)

Szent István park, Dunapark-ház és a Pozsonyi út. Rank B, full model. Work: 4 points. Built: park 1934-1935; houses 1927-1940. By: Bela Rerrich (park); Bela Hofstatter and Ferenc Domany (Dunapark house 1935-1936, M); Emil Vidor (Palatinus houses 1911, M). Style: modern flats of the 1930s.

`Site(863.53, 2371.52, 290.7)`, ground=103.9 (in front of the main facade). Outline: 51.2 m along x, 28.7 m along y.
Metres above sea level: terrain at the origin 103.9. Terrain round the outline: front 103.9, back 103.8, left 103.6, right 104.1, lowest 103.6, highest 104.1.
Replaces: `r1974696`.
Places (x, y): park (99.9, -20.3) `r3217143`.

**Must have**

1. rounded balconies in stacks
2. even roof line round a green square open to the river

**Estimated**

- 24 m: height of the houses, 7 to 8 storeys (photograph)

**Look**

- From far: row of smooth pale houses with rounded balconies on the river north of Margaret Bridge
- From the street: cafe Dunapark with its high windows, park with pergolas, evergreen beds, bronze figures
- At night: windows, cafe sign
- For the skater: park with flat paths, steps to the river, pergola; balcony edges as a stack of rails
- How to build it: use the city buildings with a special balcony kit for the eight houses round the park
- State today: flats, park open
- Materials: houses: pale cream, yellow and brown plaster; steel balcony rails
- Colours: stone plates `#d2cabe` (03)
- Photographs: 12 pictures
- Articles: https://hu.wikipedia.org/wiki/Szent_Istv%C3%A1n_park_(Budapest)

## Group 9: Heroes' Square and the west side of City Park

### Heroes' Square and Millennium Memorial (`heroes_square`)

Hősök tere és a Millenniumi emlékmű. Rank A, seen by every player. Work: 8 points. Built: 1896-1929. By: Albert Schickedanz (architecture), Gyorgy Zala (figures). Style: neo-baroque and neoclassical memorial.

`Site(2873.37, 1929.79, 227.0)`, ground=105.5 (in front of the main facade). Outline: 87.6 m along x, 48.4 m along y.
Metres above sea level: terrain at the origin 105.5. Terrain round the outline: front 105.5, back 105.4, left 105.4, right 105.4, lowest 105.4, highest 105.5.
Places (x, y): square (-3.9, -53.1) `r6411893`.

**Must have**

1. column with winged figure holding crown and cross
2. seven riders at its foot
3. two curved colonnades with 14 statues and four chariot groups on top
4. patterned paving

**Looked up**

- 36 m: height of the column (Wikipedia)
- 4.8 m: height of the figure of the archangel Gabriel on top (Wikipedia)
- 85 m: width of the two colonnades together (Wikipedia)
- 25 m: depth of the colonnades (Wikipedia)
- 13 m: height of the colonnades (Wikipedia)
- 20 m: gap between the two colonnades (Wikipedia)

**Estimated**

- 9.5 m: top of the colonnades without the statues (photograph 02)
- 14.2 m: top of the chariot groups on their ends (photograph 02)
- 9.9 m: top of the pedestal of the column (photograph 02)

**Look**

- From far: one slim column with a winged figure, between two quarter circles of columns, at the end of Andrassy ut
- From the street: seven horsemen of the conquest round the foot of the column, kings between the columns, chariots on the ends of the colonnades, vast square of light and dark paving in a pattern of large diamonds and strips
- At night: column and colonnades lit warm white; figures as dark outline
- For the skater: the real meeting place of the skaters of Budapest: the largest smooth square of the city; steps in front of the colonnades; stone kerb round the stone of the heroes; the chain fence round it
- How to build it: colonnade bay repeated; one rider model with small changes used seven times; one king model with a few heads; the paving pattern belongs to this model
- State today: open; the paving was renewed
- Materials: column and colonnades: pale grey-yellow limestone and granite; figures: green bronze; square: white-grey and grey-brown stone slabs
- Colours: limestone `#dbc19d` (01); bronze `#9fb0a5` (01)
- Photographs: 13 pictures
- Articles: https://hu.wikipedia.org/wiki/H%C5%91s%C3%B6k_tere , https://hu.wikipedia.org/wiki/Millenniumi_eml%C3%A9km%C5%B1 , https://en.wikipedia.org/wiki/Heroes'_Square_(Budapest) , https://de.wikipedia.org/wiki/Heldenplatz_(Budapest) , https://de.wikipedia.org/wiki/Millenniumsdenkmal

### Museum of Fine Arts (`museum_fine_arts`)

Szépművészeti Múzeum. Rank A, seen by every player. Work: 6 points. Built: 1900-1906. By: Albert Schickedanz, Fulop Herzog. Style: neoclassical with renaissance wings.

`Site(2734.20, 2032.05, 142.5)`, ground=104.7 (in front of the main facade). Outline: 129.2 m along x, 112.4 m along y.
Metres above sea level: terrain at the origin 104.1. Terrain round the outline: front 104.7, back 104.6, left 104.6, right 105.4, lowest 103.6, highest 105.4.
Replaces: `w25216718`.

**Must have**

1. eight-column portico with gable full of figures
2. stairs
3. recessed wings with columns

**Looked up**

- 129.3 m: width (OpenStreetMap)
- 112.4 m: depth (OpenStreetMap)

**Estimated**

- 3.8 m: floor of the portico (photograph 01)
- 18.8 m: top of the columns (photograph 01)
- 26.5 m: tip of the pediment (photograph 01)
- 18.4 m: stone railing on the roofs beside the portico (photograph 01)

**Look**

- From far: Greek temple front on the left side of Heroes' Square, with lower temple-like side wings
- From the street: eight Corinthian columns, wide stairs, marble-white figures in the gable, long colonnaded links to the side pavilions
- At night: portico in gold or coloured light
- For the skater: front stairs with side walls, long low plinths of the wings, new ramp
- How to build it: portico deep and exact, the rest bays
- State today: open
- Materials: walls: pale grey-yellow limestone; roof: grey metal and glass, not seen from the street
- Colours: stone `#8c8886` (01)
- Photographs: 12 pictures
- Articles: https://hu.wikipedia.org/wiki/Sz%C3%A9pm%C5%B1v%C3%A9szeti_M%C3%BAzeum_(Budapest) , https://en.wikipedia.org/wiki/Museum_of_Fine_Arts_(Budapest) , https://de.wikipedia.org/wiki/Sz%C3%A9pm%C5%B1v%C3%A9szeti_M%C3%BAzeum

### Mucsarnok, the Hall of Art (`mucsarnok`)

Műcsarnok. Rank B, full model. Work: 5 points. Built: 1895-1896. By: Albert Schickedanz, Fulop Herzog. Style: neo-renaissance brick with a Greek porch.

`Site(2914.20, 1780.24, 315.1)`, ground=105.4 (in front of the main facade). Outline: 51.8 m along x, 110.1 m along y.
Metres above sea level: terrain at the origin 105.1. Terrain round the outline: front 105.4, back 105.3, left 105.3, right 105.3, lowest 105.2, highest 105.4.
Replaces: `w25216715`.

**Must have**

1. porch with six columns and gold mosaic gable
2. red brick with cream frames
3. low long hall behind

**Looked up**

- 51.8 m: width of the front (OpenStreetMap)
- 110.1 m: depth (OpenStreetMap)

**Estimated**

- 1.3 m: floor of the portico (photograph 03)
- 12.2 m: top of the columns (photograph 03)
- 19.7 m: tip of the pediment (photograph 03)

**Look**

- From far: red-brown brick hall with a coloured mosaic gable on the right side of Heroes' Square
- From the street: six columns, gold ground mosaic of King Saint Stephen in the gable, painted ceramic bands
- At night: porch lit, mosaic shines
- For the skater: stairs in front over the full width of the porch, flat walls beside them
- How to build it: easy
- State today: open
- Materials: walls: red-brown brick, terracotta ornaments in cream and yellow; gable: gold and coloured mosaic; roof: glass and grey metal
- Colours: brick `#c59971` (03); columns and gold-coloured trim `#f7ecce` (03)
- Photographs: 13 pictures
- Articles: https://hu.wikipedia.org/wiki/M%C5%B1csarnok , https://en.wikipedia.org/wiki/Hall_of_Art,_Budapest , https://de.wikipedia.org/wiki/Kunsthalle_(Budapest)

### Museum of Ethnography (`ethnography_museum`)

Néprajzi Múzeum. Rank A, seen by every player. Work: 4 points. Built: 2017-2022. By: Marcel Ferencz (Napur Architect). Style: contemporary.

`Site(3102.36, 1515.98, 232.3)`, ground=106.3 (in front of the main facade). Outline: 280.3 m along x, 54 m along y.
Metres above sea level: terrain at the origin 106.5. Terrain round the outline: front 106.3, back 107.0, left 105.9, right 107.6, lowest 105.9, highest 108.1.
Replaces: `r13957874`.

**Must have**

1. concave line of the roof between two raised ends
2. pixel lattice on the edges
3. green roof with stairs

**Looked up**

- 280.3 m: length (OpenStreetMap)
- 54 m: width (OpenStreetMap)
- 22 m: height of the two raised ends, as announced in 2018 (press)
- Laser: middle 3.5 m, high parts 5.0 m, top 5.9 m above the ground in front (109.8, 111.3 and 112.2 m above sea level; 30 points)

**Look**

- From far: building like a huge shallow bowl or two hill sides that rise out of the lawn at both ends along Dozsa Gyorgy ut
- From the street: metal lattice with small squares in the pattern of folk embroidery all along the edges, grass roof with stairs and paths, glass walls below
- At night: lattice lit from behind
- For the skater: a natural half pipe 280 m long (the two wings rise along a circle of 1 km diameter, W): both ends rise high above the ground with walkable roofs, stairs in the middle, long low edges: this could be the best line of the park
- How to build it: roof surface exact and rideable, lattice as a texture
- State today: open; the roof garden is open to walkers
- Materials: lattice: white-grey to bronze-grey aluminium; roof: lawn, light concrete steps and paths; walls: clear glass
- Colours: sheet metal wall `#75716e` (07)
- Photographs: 11 pictures
- Articles: https://hu.wikipedia.org/wiki/N%C3%A9prajzi_M%C3%BAzeum_(Budapest) , https://en.wikipedia.org/wiki/Museum_of_Ethnography_(Budapest) , https://de.wikipedia.org/wiki/Ethnografisches_Museum_Budapest

### House of Music Hungary (`house_of_music`)

Magyar Zene Háza. Rank A, seen by every player. Work: 4 points. Built: 2018-2022. By: Sou Fujimoto. Style: contemporary.

`Site(3279.05, 1692.17, 180.0)`, ground=108.1 (in front of the main facade). Outline: 74 m along x, 76.9 m along y.
Metres above sea level: terrain at the origin 107.4. Terrain round the outline: front 108.1, back 107.1, left 107.1, right 107.5, lowest 106.9, highest 108.1.
Replaces: `w759007872`.

**Must have**

1. round holes in a thin wavy round roof
2. gold leaf ceiling
3. trees through the roof

**Looked up**

- 74 m: width of the round roof (OpenStreetMap)
- 100 m: number of holes in the roof, "nearly 100" in most reports, 145 in one (press)
- 7.3 m: greatest depth of the roof, which gets thin towards its edge (press)

**Estimated**

- 13 m: highest point of the roof, plus or minus 2 m (photograph)
- 8 m: height of the glass walls, plus or minus 1 m (photograph)

**Look**

- From far: thin flat mushroom-like roof with holes between the trees by the lake
- From the street: zigzag glass walls, trees growing through the holes, ceiling of thousands of gold-brown metal leaves, dark thin columns
- At night: gold ceiling glows
- For the skater: roof with holes as a wavy bowl, roof edge drop; smooth forecourt with round planters
- How to build it: surface with cut holes, texture below
- State today: open
- Materials: roof edge: light grey, wavy; underside: black and gold metal leaves; walls: clear glass
- Colours: light wells `#e0ac42` (04)
- Photographs: 12 pictures
- Articles: https://hu.wikipedia.org/wiki/Magyar_Zene_H%C3%A1za , https://de.wikipedia.org/wiki/Haus_der_Musik_Budapest

### City Park Ice Rink and lake (`ice_rink`)

Városligeti Műjégpálya. Rank B, full model. Work: 4 points. Built: 1895 (hall); 1926; renewed 2011. By: Imre Francsek. Style: neo-baroque.

`Site(2987.89, 1863.01, 43.9)`, ground=101.5 (in front of the main facade). Outline: 152.3 m along x, 22.7 m along y.
Metres above sea level: terrain at the origin 103.4. Terrain round the outline: front 101.5, back 105.1, left 105.0, right 105.3, lowest 101.5, highest 105.3.
Replaces: `w25228492`.
Places (x, y): ice (1.7, -54.3) `w299440196`.

**Must have**

1. middle pavilion with dome
2. long low wings with arches
3. terrace on the ice

**Looked up**

- 152.4 m: length of the hall building (OpenStreetMap)
- 180 m: length of the main ice, 67 m wide; the smaller field is 60 by 30 (Wikipedia)

**Estimated**

- 9 m: eaves of the side blocks (photograph 01)
- 11.1 m: cornice of the middle block (photograph 01)
- 24.4 m: top of the large dome (photograph 01)
- 15.2 m: tops of the two small domes (photograph 01)

**Look**

- From far: long white pavilion with dark domes at the lake edge, across the lake from Vajdahunyad Castle
- From the street: terrace with arches over the ice, middle room with high windows and a large dome, two smaller domes beside it
- At night: lit warm, ice under floodlights
- For the skater: it is December in the story of the game: the ice is the one place where skates belong; the terrace steps and balustrade; hard smooth flat floor of 12,000 m2
- How to build it: easy
- State today: ice in winter, boats on the lake in summer
- Materials: walls: white to pale grey plaster and stone; domes and roof: dark grey, small gold points
- Colours: walls `#b8b4a6` (01); metal domes `#969798` (01)
- Photographs: 13 pictures
- Articles: https://hu.wikipedia.org/wiki/Korcsolyacsarnok , https://hu.wikipedia.org/wiki/V%C3%A1rosligeti_M%C5%B1j%C3%A9gp%C3%A1lya , https://en.wikipedia.org/wiki/City_Park_Ice_Rink , https://de.wikipedia.org/wiki/Eisbahn_im_Stadtw%C3%A4ldchen

### Music Fountain and Bodor Well, Margaret Island (`music_fountain`)

Zenélő szökőkút és Bodor-kút. Rank C, small or simple model. Work: 3 points. Built: 1936; renewed 2013. By: not looked up. Style: fountain.

`Site(347.62, 2322.30, 185.1)`, ground=103.2 (in front of the main facade). Outline: 35.8 m along x, 35 m along y.
Metres above sea level: terrain at the origin 103.2. Terrain round the outline: front 103.2, back 103.2, left 103.3, right 103.2, lowest 103.2, highest 103.3.
Places (x, y): music well (Bodor) (384.7, 1873.8) `w204319255`.

**Must have**

1. round basin with rings of jets
2. music well as small temple with dome

**Looked up**

- 36 m: width of the basin (Wikipedia)
- 25 m: height of the middle jet, more than 25 (Wikipedia)

**Look**

- From far: high jet of water at the south end of Margaret Island
- From the street: round stone basin with low rim, benches, coloured light in the evening; the music well at the north end is a small round temple with a green dome
- At night: coloured water and light
- For the skater: round rim as an endless grind, wide smooth ring road
- How to build it: particles for water; rim exact
- State today: runs with music from spring to autumn
- Materials: rim: pale stone
- Colours: music well: copper dome `#7e917e` (07); music well: marble columns `#b17e64` (07); music well: base `#777f7f` (07)
- Photographs: 11 pictures
- Articles: https://hu.wikipedia.org/wiki/Zen%C3%A9l%C5%91_k%C3%BAt_(Margit-sziget) , https://hu.wikipedia.org/wiki/Zen%C3%A9l%C5%91_sz%C3%B6k%C5%91k%C3%BAt_(Margit-sziget)

### Memorial of the 1956 Revolution (`memorial_1956`)

1956-os emlékmű. Rank C, small or simple model. Work: 2 points. Built: 2006. By: i-ypszilon group. Style: contemporary memorial.

`Site(3134.35, 1520.91, 232.3)`, ground=106.4 (in front of the main facade). Outline: 36.3 m along x, 37 m along y.
Metres above sea level: terrain at the origin 106.6. Terrain round the outline: front 106.4, back 107.1, left 106.8, right 106.4, lowest 106.4, highest 107.1.

**Must have**

1. triangle of posts that grow higher and denser to the tip

**Looked up**

- 36 m: side of the group measured over the base (OpenStreetMap)
- 56 m: angle of the wedge in degrees; 2006 iron columns (press)

**Estimated**

- 10.4 m: top of the steel wedge (photograph 03)

**Look**

- From far: wedge of rusty steel columns
- From the street: more than 2000 steel posts that stand far apart at the back and close up to a polished steel wedge at the front; the floor of paving stones breaks up between them
- At night: light from the ground
- For the skater: slalom between the posts on a sloping floor; memorial: the lead must decide about points
- How to build it: instanced posts
- State today: moved a little when the park was rebuilt, stands in front of the Ethnography Museum
- Materials: posts: rust brown at the back, bright steel at the tip
- Colours: rusty steel `#4e2b25` (01); polished steel `#9498a3` (01); paving `#999aa4` (01)
- Photographs: 9 pictures

## Group 10: Inside City Park

### Vajdahunyad Castle (`vajdahunyad`)

Vajdahunyad vára. Rank A, seen by every player. Work: 14 points. Built: 1896 in wood; 1904-1908 in stone. By: Ignac Alpar. Style: Romanesque, Gothic, renaissance and baroque side by side.

`Site(3198.25, 1926.87, 240.0)`, ground=103.8 (in front of the main facade). Outline: 163.1 m along x, 105.7 m along y.
Metres above sea level: terrain at the origin 106.6. Terrain round the outline: front 103.8, back 106.9, left 100.7, right 107.8, lowest 101.5, highest 110.0.
Replaces: `r18446911`, `r19016`, `w1070741271`, `w1070741272`, `w1070741274`, `w131749460`, `w1344462344`, `w1344462345`, `w1344462346`, `w1344462348`, `w25221552`, `w496365726`.
Places (x, y): Gothic palace (-38, -34.4) `w1344462345`; Renaissance house (-3.6, -19.7) `w131749460`; knights' house (-69.1, 16.9) `w496365726`; cloister (-53.6, 25.6) `r19016`; Jak chapel (-39.1, 29.3) `w25221552`; Baroque wing (41.3, 6.6) `r18446911`; Apostles' tower (-20.9, -12.3) `w1070741272`; Nyebojsza tower (-51, -44.7) `w1070741271`; gate tower (-77.6, -1.8) `w1070741274`; blunt tower (-69.7, -22) `w1344462346`; German tower (62.9, -10.2) `w1344462348`; yard building (10.7, -43.2) `w1344462344`.

**Must have**

1. lake front with bay windows, round towers and the high pointed Nebojsa tower
2. gate with two towers and the bridge
3. Jak chapel with stepped portal
4. baroque wing with domed roofs

**Looked up**

- 10.5 m: width of the gate building (Wikipedia)
- 37 m: height of the gate towers (Wikipedia)
- 50 m: height of the German tower (Wikipedia)

**Estimated**

- 45.7 m: Nyebojsza tower (left), tip of the roof (photograph 01)
- 31.8 m: its battlements, foot of the roof (photograph 01)
- 32.2 m: ridge of the Gothic palace (photograph 01)
- 20.4 m: its eaves (photograph 01)
- 26.3 m: Apostles' tower, foot of its steep roof (photograph 01)
- 44.3 m: tip of its needle (photograph 01)

**Look**

- From far: fairy tale castle on an island in the lake: a crowd of different towers with pointed roofs
- From the street: stone bridge and gate with two towers, court with a tiny copy of the Jak church with a rich portal, copy of the castle of Hunyad with bay windows over the water, yellow baroque palace; hooded bronze writer Anonymus
- At night: towers lit warm and mirrored in the lake
- For the skater: cobbled court with kerbs, bridge walls, round steps; the frozen lake beside it in winter; roofs from tower to tower as a secret line
- How to build it: second heaviest job of the project; OpenStreetMap gives each part its own outline, use them; give it to one modeller alone
- State today: Museum of Agriculture; court open
- Materials: Gothic and Romanesque parts: grey-yellow rough stone and plaster; baroque wing: yellow plaster, white stone; roofs: red-brown tiles, some patterned; green copper on the baroque part
- Colours: stone of the Gothic wing `#534d45` (01); roof tiles `#685a56` (01); baroque part, plaster `#9b8b5d` (01); Jak chapel, stone `#636459` (06)
- Photographs: 14 pictures
- Articles: https://hu.wikipedia.org/wiki/Vajdahunyad_v%C3%A1ra , https://en.wikipedia.org/wiki/Vajdahunyad_Castle , https://de.wikipedia.org/wiki/Burg_Vajdahunyad

### Szechenyi Bath (`szechenyi_bath`)

Széchenyi gyógyfürdő. Rank A, seen by every player. Work: 9 points. Built: 1909-1913; pool side 1927. By: Gyozo Czigler, Ede Dvorzsak; Imre Francsek (1927). Style: neo-baroque and neo-renaissance.

`Site(3160.80, 2289.84, 146.8)`, ground=107.3 (in front of the main facade). Outline: 182.7 m along x, 136.6 m along y.
Metres above sea level: terrain at the origin 107.1. Terrain round the outline: front 107.3, back 107.5, left 108.3, right 107.4, lowest 105.9, highest 108.6.
Replaces: `r19023`.

**Must have**

1. three domes in the south-east front, the middle one the highest
2. yellow colour
3. yard with pools and curved wing with columns

**Looked up**

- 182.7 m: width (OpenStreetMap)
- 136.7 m: depth (OpenStreetMap)
- Laser: middle 9.4 m, high parts 11.1 m, top 16.6 m above the ground in front (116.7, 118.4 and 123.9 m above sea level; 46 points)

**Estimated**

- 11.2 m: cornice of the side pavilions (photograph 04)
- 18.5 m: tops of the side domes (photograph 04)
- 26.4 m: tips of the side domes (photograph 04)
- 15.1 m: cornice under the middle dome (photograph 04)
- 26.2 m: top of the middle dome (photograph 04)
- 36.4 m: tip of its lantern (photograph 04)

**Look**

- From far: long yellow palace with green domes in the middle of the City Park
- From the street: main entrance under a high dome with statues, garden front with flower beds; on the other side a curved front with columns to the Zoo; inside a yard with three blue outdoor pools with steam
- At night: warm yellow light, steam over blue water
- For the skater: the emptied pools are natural bowls; pool rims, stairs and balustrades in the yard; curved front with stairs on the Zoo side
- How to build it: yard is visible from above and has to exist; domes turned
- State today: open; parts under repair (M)
- Materials: walls: strong yellow plaster with cream-white stone parts; domes: grey-green copper with gold points; pools: light blue water, white-grey stone rim
- Colours: plaster `#bbb29d` (03); domes `#797b7c` (03)
- Photographs: 13 pictures
- Articles: https://hu.wikipedia.org/wiki/Sz%C3%A9chenyi_gy%C3%B3gyf%C3%BCrd%C5%91 , https://en.wikipedia.org/wiki/Sz%C3%A9chenyi_thermal_bath , https://de.wikipedia.org/wiki/Sz%C3%A9chenyi-Heilbad

### Budapest Zoo: gate, Elephant House, Great Rock, Palm House (`zoo`)

Fővárosi Állatkert: kapu, Elefántház, Nagyszikla, Pálmaház. Rank B, full model. Work: 7 points. Built: 1909-1912. By: Kornel Neuschloss-Knusli (gate, elephant house); Karoly Kos, Dezso Zrumeczky (animal houses). Style: Art Nouveau with eastern forms.

`Site(2813.94, 2235.62, 118.1)`, ground=106.2 (in front of the main facade). Outline: 57 m along x, 13.4 m along y.
Metres above sea level: terrain at the origin 106.3. Terrain round the outline: front 106.2, back 106.3, left 106.2, right 106.4, lowest 106.0, highest 106.4.
Replaces: `r6221648`, `w25225151`, `w25225154`, `w419586780`.
Places (x, y): elephant house (201.3, -117.1) `w25225154`; great rock (203.2, -11) `w419586780`; palm house (-169.2, 114.6) `w25225151`.

**Must have**

1. gate with pointed dome, elephants and polar bears
2. turquoise domes and minaret
3. Great Rock

**Looked up**

- 56.9 m: width of the gate with its curved walls (OpenStreetMap)
- 31 m: height of the minaret of the elephant house (Wikipedia)

**Look**

- From far: high grey rock (Great Rock) and a slim tower with a blue-green top over the trees
- From the street: gate like a pointed tent with polar bears on the arch and two stone elephants at the sides; elephant house with blue-green tiled domes; glass palm house
- At night: gate lit
- For the skater: curved walls beside the gate, round forecourt, the paths up the Great Rock as a downhill line
- How to build it: rock as a rough low-poly hill; its upper part is hollow in reality
- State today: open
- Materials: gate: grey-white stone and concrete, blue-green tile bands; elephant house: white walls, turquoise tiled domes, hippo and rhino heads in green ceramic; rock: grey concrete
- Colours: main gate, stone `#99a1a9` (01); main gate, glazed tiles of the roof `#476c84` (01); side walls `#89868d` (01); elephant house, glazed domes `#70bebf` (07)
- Photographs: 12 pictures
- Articles: https://hu.wikipedia.org/wiki/A_F%C5%91v%C3%A1rosi_%C3%81llat-_%C3%A9s_N%C3%B6v%C3%A9nykert_Elef%C3%A1nth%C3%A1za , https://hu.wikipedia.org/wiki/A_F%C5%91v%C3%A1rosi_%C3%81llat-_%C3%A9s_N%C3%B6v%C3%A9nykert_Kapu%C3%A9p%C3%BClete , https://hu.wikipedia.org/wiki/A_F%C5%91v%C3%A1rosi_%C3%81llat-_%C3%A9s_N%C3%B6v%C3%A9nykert_Nagyszikl%C3%A1ja , https://hu.wikipedia.org/wiki/A_F%C5%91v%C3%A1rosi_%C3%81llat-_%C3%A9s_N%C3%B6v%C3%A9nykert_P%C3%A1lmah%C3%A1za , https://hu.wikipedia.org/wiki/F%C5%91v%C3%A1rosi_%C3%81llat-_%C3%A9s_N%C3%B6v%C3%A9nykert , https://en.wikipedia.org/wiki/Budapest_Zoo_and_Botanical_Garden , https://de.wikipedia.org/wiki/Zoo_Budapest

### Geological Institute (`geological_institute`)

Magyar Állami Földtani Intézet. Rank B, full model. Work: 5 points. Built: 1896-1899. By: Odon Lechner. Style: Hungarian Art Nouveau.

`Site(4296.21, 844.75, 49.3)`, ground=115.8 (in front of the main facade). Outline: 53.2 m along x, 64.9 m along y.
Metres above sea level: terrain at the origin 114.9. Terrain round the outline: front 115.8, back 114.0, left 114.6, right 115.1, lowest 113.9, highest 115.8.
Replaces: `r3444325`.

**Must have**

1. blue tiled steep roofs
2. globe with four Atlas figures on top
3. brick bands round windows

**Looked up**

- 52.8 m: front (OpenStreetMap)
- 65 m: depth (OpenStreetMap)

**Estimated**

- 17 m: eaves (photograph 01)
- 23 m: ridge of the blue roof (photograph 01)
- 24.6 m: tips of the gables (photograph 01)

**Look**

- From far: blue roofs with a globe carried by four figures on the top
- From the street: yellow walls with brown-red brick bands and blue ceramic fossils
- At night: little light
- For the skater: front garden, low walls
- How to build it: roof pattern as texture
- State today: institute, visits by appointment
- Materials: walls: pale yellow plaster, red-brown brick bands; roof: light and dark blue Zsolnay tiles
- Colours: plaster `#ddc89b` (01); roof tiles `#62879d` (01)
- Photographs: 12 pictures
- Articles: https://hu.wikipedia.org/wiki/Magyar_%C3%81llami_F%C3%B6ldtani_Int%C3%A9zet , https://en.wikipedia.org/wiki/Geological_Museum_of_Budapest , https://de.wikipedia.org/wiki/K%C3%B6niglich_ungarische_Geologische_Anstalt

## Group 11: South Pest bank

### Great Market Hall (`great_market_hall`)

Központi Vásárcsarnok. Rank A, seen by every player. Work: 6 points. Built: 1894-1897. By: Samu Pecz. Style: neo-Gothic brick with iron hall.

`Site(1417.39, -1260.22, 321.5)`, ground=106.8 (in front of the main facade). Outline: 58.1 m along x, 183.9 m along y.
Metres above sea level: terrain at the origin 106.1. Terrain round the outline: front 106.8, back 104.7, left 105.7, right 106.2, lowest 104.7, highest 107.2.
Replaces: `w24323859`.

**Must have**

1. patterned roof
2. brick front with big window and two corner towers
3. long hall with side halls

**Looked up**

- 60 m: width of the front (Wikipedia)
- 150 m: length of the main hall (184 with the back part, O) (Wikipedia)
- 28 m: height of the middle hall (Wikipedia)

**Estimated**

- 13.6 m: eaves of the side wings (photograph 01)
- 18.5 m: ridge of the side wings (photograph 01)
- 27.7 m: top of the main gable without the ornament (photograph 01)
- 32.1 m: top of the ornament (photograph 01)

**Look**

- From far: roofs with bright zigzag tiles in yellow, green and brown at the Pest end of Liberty Bridge
- From the street: brick front with huge pointed glass arch, two towers with small helmets, stone gate
- At night: warm light on the front
- For the skater: wide smooth square with tram, benches and flat stairs to the metro; hall inside with 150 m straight aisle and galleries, a dream indoor line
- How to build it: roof texture first, then front
- State today: open
- Materials: walls: yellow and red brick in patterns, pale stone; roofs: glazed tiles: green, yellow, orange-brown, dark brown
- Colours: yellow brick `#fdf3d8` (02); roof tiles, all together `#5d5743` (02)
- Photographs: 14 pictures
- Articles: https://hu.wikipedia.org/wiki/K%C3%B6zponti_V%C3%A1s%C3%A1rcsarnok , https://en.wikipedia.org/wiki/Great_Market_Hall , https://de.wikipedia.org/wiki/Gro%C3%9Fe_Markthalle

### Balna (Whale) (`balna`)

Bálna Budapest. Rank A, seen by every player. Work: 5 points. Built: 1881 (warehouses); 2013. By: Kas Oosterhuis (ONL). Style: brick warehouses joined by a free-form glass body.

`Site(1548.58, -1578.12, 225.4)`, ground=103.9 (in front of the main facade). Outline: 149.6 m along x, 48 m along y.
Metres above sea level: terrain at the origin 109.5. Terrain round the outline: front 103.9, back 105.0, left 104.3, right 107.5, lowest 103.4, highest 109.1.
Replaces: `w1214545019`.

**Must have**

1. smooth glass body with a triangle net that bulges out at the south end
2. two brick halls below
3. open mouth at the end

**Looked up**

- 149.6 m: length (OpenStreetMap)
- 48 m: width (OpenStreetMap)

**Estimated**

- 7.3 m: eaves of the brick halls (photograph 04)
- 12.6 m: ridge of the brick halls (photograph 04)
- 20 m: top of the glass body (photograph 04)

**Look**

- From far: glass whale on the river that rises from between two red-brown brick halls and ends in a round glass head at the south end
- From the street: triangular glass and white metal panels, brick gables at the north end, terrace with cafes at the south end
- At night: skin lit from inside, coloured lines
- For the skater: the back of the whale is a huge smooth half pipe turned over: ride up from the south end, along the back; long river terrace with steps
- How to build it: loft surface between 8 cross sections, triangles as texture or real edges
- State today: used by the army as its centre: "Balna Honvedelmi Kozpont" (O); not checked how open it is
- Materials: skin: white-grey metal and clear glass triangles; halls: yellow and red brick, dark tiles
- Colours: brick halls `#e1984a` (05); light sheets of the glass body `#82878a` (04)
- Photographs: 13 pictures
- Articles: https://hu.wikipedia.org/wiki/B%C3%A1lna_(%C3%A9p%C3%ADtm%C3%A9ny)

### Main Customs House, Corvinus University (`corvinus`)

Fővámház (Corvinus Egyetem). Rank B, full model. Work: 5 points. Built: 1870-1874. By: Miklos Ybl. Style: neo-renaissance.

`Site(1361.95, -1306.99, 231.2)`, ground=104.7 (in front of the main facade). Outline: 169 m along x, 56.6 m along y.
Metres above sea level: terrain at the origin 104.7. Terrain round the outline: front 104.7, back 106.1, left 107.9, right 104.3, lowest 104.1, highest 110.2.
Replaces: `w25043411`.
Places (x, y): salt house (Sohaz) (143, -14.7) `w87620440`.

**Must have**

1. three projecting blocks and two long wings
2. statues at the middle block
3. rows of arched windows

**Looked up**

- 170 m: length of the river front (Wikipedia)
- 56 m: depth (Wikipedia)

**Estimated**

- 18.5 m: stone railing on the roofs of the long wings (photograph 01)
- 21.9 m: eaves of the corner pavilions (photograph 01)
- 28.1 m: tops of the corner roofs (photograph 01)
- 25.4 m: stone railing of the middle block (photograph 01)

**Look**

- From far: long grey-yellow palace on the river between Liberty Bridge and Balna with a higher middle part with ten statues
- From the street: arcades to the river, wide stairs, promenade
- At night: river front in warm light
- For the skater: promenade with steps, low walls and benches between the building and the river; ramps to the lower quay
- How to build it: bay system
- State today: university
- Materials: walls: grey-yellow limestone, brick fields on the upper floors; roof: low, dark grey
- Colours: stone `#a28768` (02); roof `#6e5d56` (02)
- Photographs: 12 pictures
- Articles: https://hu.wikipedia.org/wiki/Budapesti_Corvinus_Egyetem , https://hu.wikipedia.org/wiki/F%C5%91v%C3%A1mh%C3%A1z , https://en.wikipedia.org/wiki/Corvinus_University_of_Budapest , https://de.wikipedia.org/wiki/Corvinus-Universit%C3%A4t_Budapest

### National Theatre, ship garden and ziggurat (`national_theatre`)

Nemzeti Színház és a Zikkurat. Rank A, seen by every player. Work: 7 points. Built: 2000-2002. By: Maria Siklos. Style: post-modern eclectic.

`Site(2307.30, -3003.10, 329.9)`, ground=105.4 (in front of the main facade). Outline: 49.4 m along x, 88.4 m along y.
Metres above sea level: terrain at the origin 105.1. Terrain round the outline: front 105.4, back 104.9, left 104.7, right 105.7, lowest 104.7, highest 105.7.
Replaces: `w127065014`, `w543285043`.
Places (x, y): spiral tower (ziggurat) (69.7, 58.5) `w543285043`; pool with sunken facade (49.4, 35) `w197161967`; ship garden (-11.7, -87.4) `w469353070`.

**Must have**

1. ship bow in the pool
2. semicircular front with rows of columns
3. spiral tower

**Looked up**

- 88.4 m: length (OpenStreetMap)
- 49.5 m: width (OpenStreetMap)
- 11.6 m: height of the spiral tower (OpenStreetMap)
- Laser: middle 25.2 m, high parts 25.8 m, top 25.8 m above the ground in front (130.6, 131.2 and 131.2 m above sea level; 10 points)

**Look**

- From far: round front with columns and small domes near the south bridges, beside a stone spiral tower
- From the street: bow of a ship made of stone in a pool where the front of the old theatre lies under water with a flame, garden with statues of actors, gate that stands alone
- At night: warm light, pool lit
- For the skater: ship deck with a point over the water, spiral ramp of the ziggurat (up and down in one line), garden walls: excellent
- How to build it: spiral ramp exact, for riding
- State today: open
- Materials: walls: white and pale grey stone, blue-grey glass; roof: grey metal; ziggurat: yellow-brown rough stone
- Colours: stone `#fcf3f3` (01)
- Photographs: 14 pictures
- Articles: https://hu.wikipedia.org/wiki/Nemzeti_Sz%C3%ADnh%C3%A1z , https://en.wikipedia.org/wiki/National_Theatre_(Budapest) , https://de.wikipedia.org/wiki/Nationaltheater_(Budapest)

### Mupa, Palace of Arts (`mupa`)

Müpa Budapest. Rank B, full model. Work: 3 points. Built: 2002-2005. By: Gabor Zoboki (Zoboki, Demeter and partners). Style: contemporary.

`Site(2368.50, -3152.04, 177.3)`, ground=106.5 (in front of the main facade). Outline: 166.9 m along x, 83.1 m along y.
Metres above sea level: terrain at the origin 106.3. Terrain round the outline: front 106.5, back 105.3, left 106.9, right 105.2, lowest 104.9, highest 107.1.
Replaces: `w35779030`.

**Must have**

1. big box with a deep open front and thin columns
2. coloured light at night
3. irregular vertical windows

**Looked up**

- 83.9 m: width (OpenStreetMap)
- 165.2 m: length (OpenStreetMap)
- Laser: middle 28.3 m, high parts 34.9 m, top 46.5 m above the ground in front (134.8, 141.4 and 153.0 m above sea level; 202 points)

**Look**

- From far: stone box with a wavy open front beside Rakoczi Bridge
- From the street: high open hall with slim columns in the middle of the long south front (Komor Marcell utca), stone strips with narrow windows, light walls behind glass
- At night: long walls in changing colours, seen from Buda
- For the skater: forecourt with low walls, long steps, smooth granite; loading ramp behind
- How to build it: easy
- State today: open
- Materials: walls: pale yellow-brown stone strips; front: glass with slim light columns
- Colours: stone `#cccfd5` (03)
- Photographs: 10 pictures
- Articles: https://hu.wikipedia.org/wiki/M%C3%BCpa , https://en.wikipedia.org/wiki/M%C3%BCpa_Budapest , https://de.wikipedia.org/wiki/M%C3%BCpa_Budapest

### National Athletics Centre (`athletics_centre`)

Nemzeti Atlétikai Központ. Rank B, full model. Work: 3 points. Built: 2020-2023. By: Marcel Ferencz (Napur Architect). Style: contemporary.

`Site(2229.84, -3871.47, 90.0)`, ground=106.4 (in front of the main facade). Outline: 269.6 m along x, 213.9 m along y.
Metres above sea level: terrain at the origin 103.6. Terrain round the outline: front 106.4, back 101.5, left 101.9, right 103.9, lowest 101.3, highest 106.6.
Replaces: `r17534030`.

**Must have**

1. thin white ring roof with open middle
2. ring of slanting posts
3. terrace round it

**Looked up**

- 269.6 m: length (OpenStreetMap)
- 213.9 m: width (OpenStreetMap)
- 25000 m: area of the roof in square metres (Wikipedia)

**Look**

- From far: huge flat white ring like a flying saucer on the river, with thin slanting columns
- From the street: raised public running ring 15 m above ground, stairs and ramps to it
- At night: ring of white light
- For the skater: public ring track above the ground: endless oval with a smooth floor; wide ramps to the river
- How to build it: turned profile, very cheap for the size
- State today: open; upper stands taken down after 2023 so that people can walk round on the ring
- Materials: roof: white membrane and steel; base: light concrete, brown lattice
- Colours: steel `#787f87` (04)
- Photographs: 12 pictures
- Articles: https://hu.wikipedia.org/wiki/Nemzeti_Atl%C3%A9tikai_K%C3%B6zpont , https://en.wikipedia.org/wiki/National_Athletics_Centre_(Budapest) , https://de.wikipedia.org/wiki/Nemzeti_Atl%C3%A9tikai_K%C3%B6zpont

### MOL Campus tower (`mol_campus`)

MOL Campus. Rank A, seen by every player. Work: 4 points. Built: 2018-2022. By: Foster + Partners, Finta Studio. Style: contemporary high-rise.

`Site(1501.39, -3357.21, 180.0)`, ground=105.3 (in front of the main facade). Outline: 137 m along x, 52.3 m along y.
Metres above sea level: terrain at the origin 105.8. Terrain round the outline: front 105.3, back 106.5, left 106.2, right 106.6, lowest 105.1, highest 107.0.
Replaces: `w743811204`.
OpenStreetMap has 2 building parts here, the highest 105 m. Their boxes and heights are in the JSON file.

**Must have**

1. curve between low wing and tower
2. white edges
3. rounded glass crown with garden

**Looked up**

- 143 m: height with the top (Wikipedia)
- 120 m: height of the public terrace (Wikipedia)
- 18 m: height of the low part (OpenStreetMap)
- 137 m: length with the low part (OpenStreetMap)

**Look**

- From far: the only real skyscraper of the city: slim white-edged glass tower whose foot flows in a curve into a long low wing, near the south bridges
- From the street: continuous white bands on the narrow sides, trees behind glass at the top, open lower hall
- At night: rows of white light, red lamps on top
- For the skater: the curve from the low wing up into the tower is a perfect giant quarter pipe: low roof as run-up of 100 m, then vertical glass; the highest ride of the city
- How to build it: loft; must be rideable on the curve; keep a far version, visible from everywhere
- State today: headquarters of MOL, sky garden with public terrace
- Materials: glass: grey-blue; edges: white metal bands
- Colours: glass `#62768e` (01)
- Photographs: 13 pictures
- Articles: https://hu.wikipedia.org/wiki/Mol_Campus , https://en.wikipedia.org/wiki/MOL_Campus

### Semmelweis University tower (`sote_tower`)

Nagyvárad téri Elméleti Tömb. Rank C, small or simple model. Work: 2 points. Built: 1967-1978. By: Laszlo Wagner. Style: modern high-rise.

`Site(3869.35, -2057.16, 29.0)`, ground=113.6 (in front of the main facade). Outline: 71 m along x, 167.8 m along y.
Metres above sea level: terrain at the origin 113.0. Terrain round the outline: front 113.6, back 113.9, left 113.8, right 113.4, lowest 112.7, highest 114.1.
Replaces: `w681986337`.
OpenStreetMap has 4 building parts here, the highest 88 m. Their boxes and heights are in the JSON file.

**Must have**

1. slab with horizontal bands
2. wide low base

**Looked up**

- 88 m: height (Wikipedia)

**Look**

- From far: single white-grey slab tower in south Pest, for long the highest house of the city
- From the street: low halls with outside stairs and concrete walls
- At night: name on the roof
- For the skater: terraces with concrete stairs and walls, a modernist skate park
- How to build it: box
- State today: university
- Materials: walls: white-grey concrete bands and glass
- Colours: light bands `#a4bfcd` (01); long side `#636a6e` (01)
- Photographs: 9 pictures
- Articles: https://hu.wikipedia.org/wiki/Nagyv%C3%A1rad_t%C3%A9ri_Elm%C3%A9leti_T%C3%B6mb

## Group 12: Keleti, stadiums and Kobanya

### Keleti Railway Station (`keleti_station`)

Keleti pályaudvar. Rank A, seen by every player. Work: 8 points. Built: 1881-1884. By: Gyula Rochlitz, Janos Feketehazy (iron hall). Style: eclectic, triumphal arch with iron and glass.

`Site(3295.55, 286.23, 270.2)`, ground=108.6 (in front of the main facade). Outline: 103.4 m along x, 185.4 m along y.
Metres above sea level: terrain at the origin 110.7. Terrain round the outline: front 108.6, back 110.5, left 109.8, right 109.5, lowest 108.2, highest 110.6.
Replaces: `r9906133`.
OpenStreetMap has 12 building parts here, the highest 31.4 m. Their boxes and heights are in the JSON file.

**Must have**

1. huge half-round window in a gate-like front
2. statue group on top
3. two side blocks with columns

**Looked up**

- 43 m: height of the front (Wikipedia)
- 42 m: width of the hall (Wikipedia)
- 185.4 m: length with the hall (OpenStreetMap)

**Estimated**

- 41.5 m: top of the corner blocks of the front (mean of left and right) (photograph 01)
- 31.5 m: crown of the big arched window (photograph 01)

**Look**

- From far: giant arch window like a triumphal gate at the end of Rakoczi ut, with a group of statues on top
- From the street: statues of James Watt and George Stephenson in niches, columns, arrival side with glass roofs; sunken square with bars and metro entrance in front
- At night: arch and columns lit warm, window glows
- For the skater: sunken plaza with wide stairs, ramps, handrails and low walls: the best spot in the east; smooth platforms inside
- How to build it: front detailed; hall as an open shell like Nyugati
- State today: open; square with sunken plaza since 2014
- Materials: walls: middle part of pale grey stone; the wings beside it of yellow plaster with pale stone frames; hall: grey-green iron and glass
- Colours: stone of the middle `#bbbabe` (01); yellow plaster of the wings `#cbc19f` (01)
- Photographs: 12 pictures
- Articles: https://hu.wikipedia.org/wiki/Keleti_p%C3%A1lyaudvar , https://en.wikipedia.org/wiki/Budapest_Keleti_station , https://de.wikipedia.org/wiki/Bahnhof_Budapest-Keleti

### Puskas Arena (`puskas_arena`)

Puskás Aréna. Rank A, seen by every player. Work: 5 points. Built: 2017-2019. By: Gyorgy Skardelli. Style: contemporary, with the shape of the old People's Stadium of 1953.

`Site(4347.83, 575.19, 103.0)`, ground=112.3 (in front of the main facade). Outline: 315.9 m along x, 259.3 m along y.
Metres above sea level: terrain at the origin 112.2. Terrain round the outline: front 112.3, back 112.6, left 112.0, right 113.7, lowest 111.6, highest 113.8.
Replaces: `r10981440`, `r8766354`.
Places (x, y): site (-0.2, -7.9) `w745959507`; inner building (1.3, 3) `r10981440`; pitch (-2.2, -2) `w724410714`.

**Must have**

1. 38 upright towers all round
2. oval with a thin roof ring
3. open middle

**Looked up**

- 316.5 m: length (Wikipedia)
- 261.3 m: width (Wikipedia)
- 50.7 m: height (Wikipedia)
- 38 m: number of stair towers (pylons); each is 40 m high (Wikipedia)

**Look**

- From far: light grey oval with a ring of slender upright towers
- From the street: tall stair towers with grids of small holes, expanded metal skin between them, long promenade with old statues
- At night: skin in green, white and red light
- For the skater: the ring terrace round the stadium, very long flat stairs, the ramps of the seats as a giant bowl; the promenade of statues
- How to build it: one tower sector instanced 38 times
- State today: open; 67,215 seats
- Materials: towers: light grey concrete; skin: silver-grey metal net; roof: light grey, open in the middle; red seats inside
- Colours: outer skin `#848276` (02)
- Photographs: 12 pictures
- Articles: https://hu.wikipedia.org/wiki/Pusk%C3%A1s_Ar%C3%A9na , https://en.wikipedia.org/wiki/Pusk%C3%A1s_Ar%C3%A9na , https://de.wikipedia.org/wiki/Pusk%C3%A1s_Ar%C3%A9na

### Papp Laszlo Budapest Sports Arena (`papp_laszlo_arena`)

Papp László Budapest Sportaréna. Rank B, full model. Work: 3 points. Built: 2001-2003. By: KOZTI. Style: contemporary.

`Site(4911.02, 457.28, 192.3)`, ground=113.1 (in front of the main facade). Outline: 171 m along x, 123.6 m along y.
Metres above sea level: terrain at the origin 112.6. Terrain round the outline: front 113.1, back 113.2, left 113.0, right 113.0, lowest 112.5, highest 115.0.
Replaces: `w25266203`.

**Must have**

1. flat rounded silver shell that hangs over its glass foot
2. terrace with stairs

**Looked up**

- 170.9 m: length (OpenStreetMap)
- 123.6 m: width (OpenStreetMap)

**Estimated**

- 34 m: top of the shell (photograph 02)

**Look**

- From far: smooth silver pebble beside the Puskas Arena
- From the street: riveted steel skin, glass wedge entrance, terrace one floor above the street with stairs and ramps
- At night: line of light under the skin
- For the skater: raised terrace with long stairs, ramps and railings on all sides; the shell as an over-vert wall; big empty square
- How to build it: squashed torus shape, easy
- State today: open; 12,500 seats
- Materials: skin: silver steel sheets; terrace: light concrete slabs
- Colours: steel skin `#e3ded5` (02)
- Photographs: 12 pictures
- Articles: https://hu.wikipedia.org/wiki/Papp_L%C3%A1szl%C3%B3_Budapest_Sportar%C3%A9na , https://en.wikipedia.org/wiki/L%C3%A1szl%C3%B3_Papp_Budapest_Sports_Arena , https://de.wikipedia.org/wiki/Papp_L%C3%A1szl%C3%B3_Budapest_Sportar%C3%A9na

### Groupama Arena (`groupama_arena`)

Groupama Aréna. Rank B, full model. Work: 4 points. Built: 2013-2014. By: Agnes Streit, Szabolcs Kormos. Style: contemporary.

`Site(4146.94, -2499.38, 28.6)`, ground=115.3 (in front of the main facade). Outline: 160.6 m along x, 191.4 m along y.
Metres above sea level: terrain at the origin 115.8. Terrain round the outline: front 115.3, back 115.6, left 115.6, right 115.8, lowest 115.3, highest 116.0.
Replaces: `r3346783`.

**Must have**

1. eagle with spread wings
2. shell with rounded corners and horizontal bands

**Looked up**

- 160.6 m: width (OpenStreetMap)
- 191.5 m: length (OpenStreetMap)
- 16 m: wing span of the eagle in front; it is 8 m tall (Wikipedia)
- Laser: middle 29.4 m, high parts 30.5 m, top 31.1 m above the ground in front (144.7, 145.8 and 146.4 m above sea level; 785 points)

**Look**

- From far: silver-grey shell with rounded corners and horizontal bands; a big shining steel eagle in front of the main entrance
- From the street: eagle with open wings on a dark ball, metal skin with small holes, glass band at the entrance, statue of Florian Albert (3.5 m)
- At night: skin glows green
- For the skater: forecourt with stairs, wings of the eagle as rails
- How to build it: eagle first
- State today: open; 22,000 seats
- Materials: skin: silver-grey metal in horizontal bands; eagle: bright stainless steel in feather-like sheets on a dark ball
- Colours: metal mesh `#747277` (02)
- Photographs: 11 pictures
- Articles: https://hu.wikipedia.org/wiki/Groupama_Ar%C3%A9na , https://en.wikipedia.org/wiki/Ferencv%C3%A1ros_Stadion , https://de.wikipedia.org/wiki/Groupama_Ar%C3%A9na

### St Elizabeth Church, Rozsak tere (`st_elizabeth_church`)

Árpád-házi Szent Erzsébet-templom, Rózsák tere. Rank C, small or simple model. Work: 5 points. Built: 1895-1901. By: Imre Steindl. Style: neo-Gothic brick.

`Site(2719.21, 357.66, 328.0)`, ground=105.2 (in front of the main facade). Outline: 40 m along x, 66.8 m along y.
Metres above sea level: terrain at the origin 105.2. Terrain round the outline: front 105.2, back 105.4, left 105.3, right 105.3, lowest 105.2, highest 105.4.
Replaces: `w25277227`.

**Must have**

1. two equal towers with eight-sided spires
2. patterned roof

**Looked up**

- 66.4 m: length (OpenStreetMap)
- 39.9 m: width (OpenStreetMap)
- 76 m: height of the towers according to a city magazine. Photographs 01 to 03 give only about 60 to 65 m with the front width of the map (28 m). Compare the proportions with photograph 04 before you decide (press)
- Laser: middle 21.2 m, high parts 29.2 m, top 40.8 m above the ground in front (126.4, 134.4 and 146.0 m above sea level; 35 points)

**Look**

- From far: two slim pointed brick towers near Keleti station
- From the street: red and yellow brick with stone tracery, coloured roof tiles
- At night: towers lit
- For the skater: rose garden paths, church steps
- How to build it: tower model used twice
- State today: church; the rose garden around it is renewed
- Materials: walls: yellow-brown and red brick, pale stone; roof: glazed tiles in patterns
- Colours: brick `#826956` (02)
- Photographs: 10 pictures
- Articles: https://hu.wikipedia.org/wiki/R%C3%B3zs%C3%A1k_tere , https://hu.wikipedia.org/wiki/R%C3%B3zs%C3%A1k_tere_(Budapest)

### St Ladislaus Church, Kobanya (`kobanya_church`)

Kőbányai Szent László-templom. Rank C, small or simple model. Work: 6 points. Built: 1894-1899. By: Odon Lechner. Style: Hungarian Art Nouveau and neo-Gothic.

`Site(6915.85, -1194.02, 151.5)`, ground=121.8 (in front of the main facade). Outline: 30.6 m along x, 64.6 m along y.
Metres above sea level: terrain at the origin 121.1. Terrain round the outline: front 121.8, back 120.7, left 120.9, right 121.3, lowest 120.7, highest 121.9.
Replaces: `w1009647917`.
OpenStreetMap has 3 building parts here, the highest 83 m. Their boxes and heights are in the JSON file.

**Must have**

1. slim high tower over the end of the church with eight-sided tiled spire and four corner turrets
2. patterned roofs

**Looked up**

- 50 m: length (Wikipedia)
- 23 m: width (Wikipedia)
- 83 m: height of the tower (Wikipedia)

**Look**

- From far: the highest point of Kobanya: one slim tower with a coloured pointed helmet
- From the street: glazed tiles in green, yellow and blue-white, stone lace, many small gables
- At night: tower lit
- For the skater: church square with steps
- How to build it: tower first
- State today: church, being restored in steps
- Materials: walls: orange-red to yellow-brown brick with broad edges and frames of pale stone; roofs: Zsolnay tiles, mainly green, yellow, brown
- Colours: brick `#ac8a6e` (03); roof tiles, all together `#876d39` (03)
- Photographs: 11 pictures
- Articles: https://hu.wikipedia.org/wiki/Szent_L%C3%A1szl%C3%B3-templom_(K%C5%91b%C3%A1nya)

### Kobanya (Dreher) Brewery (`kobanya_brewery`)

Kőbányai (Dreher) sörgyár. Rank C, small or simple model. Work: 3 points. Built: from 1854; main buildings 1860-1910. By: several; stables by Frigyes Feszl. Style: industrial brick.

`Site(7726.79, -714.13, 17.0)`, ground=129.0 (in front of the main facade). Outline: 159.4 m along x, 94.4 m along y.
Metres above sea level: terrain at the origin 129.5. Terrain round the outline: front 129.0, back 129.8, left 129.7, right 124.7, lowest 123.7, highest 130.1.
Places (x, y): Dreher site (-349.6, 203.7) `r5424345`.

**Must have**

1. tower with a pyramid roof
2. chimney
3. long stone halls with arched windows

**Looked up**

- 168.1 m: length of the old brewery block (OpenStreetMap)
- Laser: middle 6.3 m, high parts 7.4 m, top 14.2 m above the ground in front (135.4, 136.5 and 143.3 m above sea level; 202 points)

**Look**

- From far: malt houses with towers and tall chimneys among trees and tracks
- From the street: grey-yellow rough stone and red brick walls, broken windows, old cellar entrances, 30 km of cellars below (M)
- At night: dark
- For the skater: empty yards, loading ramps, long roofs: a free terrain in the east; cellars as a secret long tunnel
- How to build it: keep the city buildings and add tower, chimney and ramps
- State today: part works (Dreher), part ruin
- Materials: walls: grey-yellow limestone, red-brown brick; roofs: rusty metal and tiles
- Colours: plaster `#908c75` (04)
- Photographs: 10 pictures
- Articles: https://hu.wikipedia.org/wiki/Dreher_Antal_Serf%C5%91zd%C3%A9i_Rt. , https://hu.wikipedia.org/wiki/Dreher_S%C3%B6rgy%C3%A1rak_Zrt. , https://en.wikipedia.org/wiki/Dreher_Breweries , https://de.wikipedia.org/wiki/Dreher_(Bier)

## Group 13: Applied Arts, Technical University and west Buda

### Museum of Applied Arts (`applied_arts`)

Iparművészeti Múzeum. Rank A, seen by every player. Work: 7 points. Built: 1893-1896. By: Odon Lechner, Gyula Partos. Style: Hungarian Art Nouveau with Indian and Persian forms.

`Site(2101.05, -1324.84, 36.1)`, ground=103.5 (in front of the main facade). Outline: 113.4 m along x, 88.8 m along y.
Metres above sea level: terrain at the origin 103.6. Terrain round the outline: front 103.5, back 103.6, left 103.7, right 103.5, lowest 103.4, highest 103.7.
Replaces: `w240902171`.

**Must have**

1. green tiled dome with yellow lantern
2. steep patterned roofs with little gables and spikes
3. open porch

**Looked up**

- 95.5 m: front to Ulloi ut (OpenStreetMap)
- 98.7 m: depth (OpenStreetMap)
- Laser: middle 26.9 m, high parts 28.1 m, top 28.2 m above the ground in front (130.4, 131.6 and 131.7 m above sea level; 13 points)

**Look**

- From far: green and yellow tiled roofs with a green dome with lantern over the middle, and smaller pointed domes at the corners
- From the street: open hall at the door with yellow ceramic flowers and a painted ceiling, grey stone and brown brick walls
- At night: green dome lit
- For the skater: entrance stairs in the open hall with ceramic balustrades; Ulloi ut kerb
- How to build it: roofs carry the picture
- State today: closed since 2017; roof partly taken down; restoration announced for October 2026 (N). Model the finished state with all tiles
- Materials: walls: light brick and yellow-brown stone, darkened by soot; roofs: Zsolnay tiles: green with yellow, orange and white lines; entrance: bright yellow and white glazed ceramic
- Colours: roof tiles, main colour `#4a7265` (05); cream wall tiles `#7d7b70` (05); dark stone frames `#28292b` (05)
- Photographs: 14 pictures
- Articles: https://hu.wikipedia.org/wiki/Iparm%C5%B1v%C3%A9szeti_M%C3%BAzeum , https://en.wikipedia.org/wiki/Museum_of_Applied_Arts_(Budapest) , https://de.wikipedia.org/wiki/Ungarisches_Museum_f%C3%BCr_Kunstgewerbe

### Budapest University of Technology, main building (`bme_main`)

a Műegyetem K épülete. Rank B, full model. Work: 6 points. Built: 1905-1909. By: Alajos Hauszmann; library Samu Pecz. Style: neo-baroque and eclectic.

`Site(1144.87, -1836.51, 52.2)`, ground=104.9 (in front of the main facade). Outline: 200.4 m along x, 113.6 m along y.
Metres above sea level: terrain at the origin 104.4. Terrain round the outline: front 104.9, back 104.6, left 104.1, right 106.8, lowest 103.9, highest 107.9.
Replaces: `w24727135`.

**Must have**

1. white middle block with eight columns and two pointed corner towers with red tiles
2. long brick wings with end towers
3. symmetry

**Looked up**

- 200.4 m: length of the river front (OpenStreetMap)
- 113.6 m: depth (OpenStreetMap)
- Laser: middle 25.1 m, high parts 30.0 m, top 35.2 m above the ground in front (129.9, 134.8 and 140.0 m above sea level; 282 points)

**Estimated**

- 24.6 m: eaves of the long wings (photograph 04)
- 26.6 m: cornice of the middle block (photograph 04)
- 34.4 m: ridge of the middle roof (photograph 04)
- 38.9 m: tips of the two pointed towers (photograph 04)
- 31.5 m: tops of the corner roofs (photograph 04)

**Look**

- From far: very long brown brick palace on the Buda bank between Liberty and Petofi Bridge with a white middle part with two pointed red towers
- From the street: giant columns over three arched doors, seated stone figures at the entrance, park with old trees at the back; the library looks like a brick church
- At night: middle part in golden light, mirrored in the river
- For the skater: front stairs, kerbs of the quay road, park paths; long river stairs across the road
- How to build it: bay system; library as a second small model if time allows
- State today: university
- Materials: middle part: white-grey limestone; wings: brown brick with stone frames; roofs: red tiles, the towers with green points
- Colours: stone `#8d9093` (02); roof tiles `#583e4c` (02); brick of the wings `#3d3637` (02)
- Photographs: 14 pictures
- Articles: https://hu.wikipedia.org/wiki/Budapesti_M%C5%B1szaki_%C3%A9s_Gazdas%C3%A1gtudom%C3%A1nyi_Egyetem , https://en.wikipedia.org/wiki/Budapest_University_of_Technology_and_Economics , https://de.wikipedia.org/wiki/Technische_und_Wirtschaftswissenschaftliche_Universit%C3%A4t_Budapest

### Kelenfold Power Station (`kelenfold_power_station`)

Kelenföldi Erőmű. Rank B, full model. Work: 5 points. Built: 1912-1934. By: Kalman Reichl, Virgil Borbiro. Style: industrial modern, brick.

`Site(1230.92, -3976.02, 103.3)`, ground=103.4 (in front of the main facade). Outline: 174.6 m along x, 155.9 m along y.
Metres above sea level: terrain at the origin 104.3. Terrain round the outline: front 103.4, back 104.5, left 104.2, right 104.1, lowest 101.7, highest 104.6.
Replaces: `n4555913928`, `n4555913929`, `n4555913930`, `n4555913931`, `w459864181`, `w459864182`, `w510463639`.
Places (x, y): turbine hall, boiler house and switch house (-14, -6.6) `w459864182`; north hall (28.8, 38.2) `w459864181`; head office (-119.3, 63.8) `w459864172`; water intake (-5.2, -119.5) `w203252193`; chimney 1 (4.3, 19.6) `n4555913928`; chimney 2 (4.2, 32.4) `n4555913929`; chimney 3 (4, 43.8) `n4555913930`; chimney 4 (4, 52.7) `n4555913931`; chimney 45 m (137.5, 39.2) `w510463639`.

**Must have**

1. twin gables with tall window strips
2. long yellow hall beside them with four thin chimneys in a row
3. one high red and white chimney
4. glass ceiling of the control room if rooms are built

**Looked up**

- 174.6 m: length of the old halls (OpenStreetMap)
- 156 m: depth of the old halls (OpenStreetMap)
- 45 m: height of the short chimney (OpenStreetMap)

**Estimated**

- 23 m: ridge of the twin gabled hall above the ground, scale from a door, plus or minus 3 m (photograph)
- 18 m: its eaves (photograph)

**Look**

- From far: brown brick halls and a row of four thin chimneys, red and white mast, close to the MOL tower
- From the street: twin gabled halls with high window strips, yellow brick hall, pipe bridges, famous oval glass ceiling of the control room (inside, art deco)
- At night: work lights
- For the skater: empty halls with long flat floors, pipe bridges as rails, loading ramps; control room as a secret place
- How to build it: medium; control room only when time is left
- State today: gas power station works; the old halls are protected and empty; the 146 m chimney is being taken down (N, July 2026)
- Materials: old halls: dark red-brown brick, grey concrete frames; newer hall: yellow brick; chimneys: grey metal
- Colours: brick `#735341` (02); plaster frames `#92887a` (02)
- Photographs: 14 pictures
- Articles: https://hu.wikipedia.org/wiki/Kelenf%C3%B6ldi_Er%C5%91m%C5%B1

### Szell Kalman ter and Szellkapu park (`szell_kalman_ter`)

Széll Kálmán tér és Széllkapu park. Rank C, small or simple model. Work: 4 points. Built: square rebuilt 2015-2016. By: not looked up. Style: contemporary square.

`Site(-1148.06, 1015.02, 234.9)`, ground=123.8 (in front of the main facade). Outline: 31.1 m along x, 35.7 m along y.
Metres above sea level: terrain at the origin 123.4. Terrain round the outline: front 123.8, back 122.9, left 123.4, right 123.3, lowest 122.3, highest 124.3.
Replaces: `w487173839`, `w532777789`, `w532777790`, `w595413636`, `w595413637`, `w595413638`, `w595413639`.
Places (x, y): square (-49.7, -44) `r15999610`; clock house (-0.2, -1.2) `w1578375707`; former post palace (11.1, -123.9) `r2891166`; tower of the post palace (35.9, -94.8) `w532777781`; Millenaris park (-405.2, 266.6) `w315314215`.

**Must have**

1. folded fan-shaped concrete roof
2. clock
3. tower of the post palace

**Looked up**

- 40 m: width of the fan-shaped metro hall (OpenStreetMap)
- 6.5 m: height of the water sculpture (mermaid) (Wikipedia)

**Look**

- From far: concrete fan roof of the metro hall between tram tracks; clock on a post; high red brick tower of the former post palace beside it
- From the street: many tram tracks, light paving, long benches, steps and ramps up to the castle side
- At night: many lamps, screens
- For the skater: smooth new paving, benches, low walls, tram platforms, stairs with ramps on both sides; Millenaris park with ponds and ramps is five minutes away
- How to build it: fan roof from about 11 ribs; stairs and ramps to the walls of the hill
- State today: main traffic knot of Buda
- Materials: metro hall: bare grey concrete ribs, glass; post palace: red-brown brick and stone; ground: light grey slabs
- Colours: post palace: brick `#4b433a` (05); post palace: plaster `#aa9f93` (05); station: folded concrete roof `#6e6859` (08)
- Photographs: 15 pictures
- Articles: https://hu.wikipedia.org/wiki/Millen%C3%A1ris_Park , https://hu.wikipedia.org/wiki/Sz%C3%A9ll_K%C3%A1lm%C3%A1n_t%C3%A9r , https://en.wikipedia.org/wiki/Millen%C3%A1ris_(park) , https://en.wikipedia.org/wiki/Sz%C3%A9ll_K%C3%A1lm%C3%A1n_t%C3%A9r , https://de.wikipedia.org/wiki/Sz%C3%A9ll_K%C3%A1lm%C3%A1n_t%C3%A9r

### Deli Railway Station (`deli_station`)

Déli pályaudvar. Rank B, full model. Work: 3 points. Built: 1861; present hall 1970-1977. By: Gyorgy Kovari. Style: late modern.

`Site(-1155.88, 215.34, 2.0)`, ground=124.2 (in front of the main facade). Outline: 91.7 m along x, 140.6 m along y.
Metres above sea level: terrain at the origin 126.5. Terrain round the outline: front 124.2, back 127.2, left 125.1, right 126.2, lowest 124.0, highest 127.3.
Replaces: `w706621044`.

**Must have**

1. long low glass hall with a folded white roof edge
2. broad outside stairs

**Looked up**

- 91.6 m: width with the wings (OpenStreetMap)
- 140.5 m: length with platforms (OpenStreetMap)

**Estimated**

- 10.5 m: height of the hall front: open ground floor 3, white band, dark glass band 5, roof edge, rough (photograph)

**Look**

- From far: low dark glass hall with a white roof edge beside the green field of Vermezo
- From the street: glass front, wide stairs with walls, concrete platform roofs, metro underpass with a large mosaic by Victor Vasarely
- At night: neon light from inside
- For the skater: long ramps and stairs between hall, metro and Vermezo; platforms with 250 m straight edges
- How to build it: easy
- State today: in use, worn; may be closed later when the rail tunnel is built (M)
- Materials: hall: dark glass, white metal roof edge; platforms: grey concrete, asphalt
- Colours: dark glass `#131717` (01); white bands `#74848c` (01); yellow masts `#c2b761` (01)
- Photographs: 7 pictures
- Articles: https://hu.wikipedia.org/wiki/D%C3%A9li_p%C3%A1lyaudvar_(Budapest) , https://en.wikipedia.org/wiki/Budapest_D%C3%A9li_station , https://de.wikipedia.org/wiki/Bahnhof_Budapest-D%C3%A9li

### Ludovika Academy (`ludovika`)

Ludovika. Rank C, small or simple model. Work: 3 points. Built: 1830-1836. By: Mihaly Pollack. Style: neoclassical.

`Site(3433.59, -1781.58, 261.9)`, ground=109.0 (in front of the main facade). Outline: 104.2 m along x, 79.4 m along y.
Metres above sea level: terrain at the origin 108.7. Terrain round the outline: front 109.0, back 108.7, left 108.6, right 109.4, lowest 108.5, highest 109.5.
Replaces: `r2897635`.
Places (x, y): wing (108.6, 6) `r8051404`; natural history museum (-78.7, -2.6) `w355536267`.

**Must have**

1. shallow middle part with five tall arched windows between flat pilasters, a broad gable with a relief and three arched doors
2. long cream wings of three storeys under a red tiled roof

**Looked up**

- 104.1 m: front (OpenStreetMap)
- 79.3 m: depth (OpenStreetMap)
- 21.4 m: height of the main wing (EUBUCCO)

**Estimated**

- 19 m: eaves of the wings; ridge 23, tip of the gable 22, rough (photograph)
- 20 m: width of the middle part with the gable, five windows, rough (photograph)

**Look**

- From far: long cream-white palace with a red tiled roof and a gable in the middle, at the end of a park road in Orczy park
- From the street: three arched doors, above them five tall arched windows between flat pilasters, round windows, a gable with relief; garden with pond
- At night: front lit
- For the skater: Orczy park: smooth paths, a small lake, sports fields; forecourt with stairs
- How to build it: easy
- State today: university of public service; the park has new sports places
- Materials: walls: cream-white plaster, red-brown wooden windows; roof: red tiles
- Colours: plaster `#898885` (03)
- Photographs: 9 pictures
- Articles: https://hu.wikipedia.org/wiki/Magyar_Kir%C3%A1lyi_Honv%C3%A9d_Ludovika_Akad%C3%A9mia , https://en.wikipedia.org/wiki/Ludovica_Academy , https://de.wikipedia.org/wiki/Ludovika-Akademie

### Varosmajor Church (`varosmajor_church`)

Városmajori Jézus Szíve-templom. Rank C, small or simple model. Work: 3 points. Built: 1932-1933; bell tower 1936; small church 1923-1925. By: Aladar Arkay, Bertalan Arkay. Style: modern, first modern church of the city.

`Site(-1437.33, 908.40, 142.4)`, ground=124.6 (in front of the main facade). Outline: 23.2 m along x, 44.6 m along y.
Metres above sea level: terrain at the origin 125.6. Terrain round the outline: front 124.6, back 127.3, left 126.6, right 124.9, lowest 124.3, highest 127.9.
Replaces: `w250716920`, `w250716921`, `w375364524`, `w464999554`, `w471044188`, `w692356205`, `w730313069`.
Places (x, y): bell tower (-28.6, -17.2) `w375364524`; arcade to the tower (-18.4, -15) `w464999554`; arcade to the small church (20.6, -15.4) `w471044188`; small church (1925) (35.7, -23.7) `w250716921`.

**Must have**

1. stepped blocks
2. tall window between the front blocks
3. separate tower with open frame top

**Looked up**

- 18 m: height of the church (OpenStreetMap)
- 55 m: height of the bell tower (OpenStreetMap)
- Laser: middle 14.4 m, high parts 14.6 m, top 18.2 m above the ground in front (138.9, 139.1 and 142.7 m above sea level; 74 points)

**Look**

- From far: slim grey tower with an open top made of three steps of frames and a cross
- From the street: stepped cubes, one big round door arch, arcade that links tower, church and the small older church with red tiled roofs
- At night: tower top lit
- For the skater: steps, low arcade walls, park paths of Varosmajor
- How to build it: boxes; quick
- State today: church
- Materials: walls: light grey-beige stone slabs and concrete; small church: grey stone, red-orange tiles
- Colours: stone `#dbd2cd` (01); lower walls `#d7cac4` (01)
- Photographs: 12 pictures
- Articles: https://hu.wikipedia.org/wiki/V%C3%A1rosmajori_J%C3%A9zus_Sz%C3%ADve-pl%C3%A9b%C3%A1niatemplom

### Round Hotel (Hotel Budapest) (`korszallo`)

Körszálló (Hotel Budapest). Rank C, small or simple model. Work: 2 points. Built: 1967. By: Gyorgy Szrogh. Style: modern.

`Site(-2021.53, 1357.67, 108.4)`, ground=141.1 (in front of the main facade). Outline: 65.6 m along x, 74.5 m along y.
Metres above sea level: terrain at the origin 140.1. Terrain round the outline: front 141.1, back 138.1, left 134.8, right 144.7, lowest 134.7, highest 144.6.
Replaces: `w166221494`, `w415556517`.

**Must have**

1. cylinder with about 17 white rings on a narrow foot over a wide base

**Looked up**

- 64 m: height (Wikipedia)
- 30 m: diameter (Wikipedia)

**Look**

- From far: white round tower like a corn cob at the lower end of the Buda hills
- From the street: rings of balconies, wide low base with hotel hall, rack railway stop next to it
- At night: windows
- For the skater: ramps and terraces of the base
- How to build it: turned profile, 20 minutes of work
- State today: taken down floor by floor in spring 2026; a new round house of similar form is planned (N). Suggestion: build the known round tower
- Materials: walls: white concrete rings, dark windows
- Colours: concrete bands `#949c9e` (01); wooden bands of the base `#877a68` (01)
- Photographs: 8 pictures
- Articles: https://hu.wikipedia.org/wiki/K%C3%B6rsz%C3%A1ll%C3%B3

### Tomb of Gul Baba (`gul_baba`)

Gül Baba türbéje. Rank C, small or simple model. Work: 2 points. Built: 1543-1548; surroundings renewed 2018. By: Turkish builders. Style: Ottoman tomb.

`Site(-397.27, 2010.02, 90.0)`, ground=125.7 (in front of the main facade). Outline: 7.6 m along x, 7.8 m along y.
Metres above sea level: terrain at the origin 127.6. Terrain round the outline: front 125.7, back 129.2, left 126.9, right 128.2, lowest 125.6, highest 129.4.
Replaces: `w37126204`.

**Must have**

1. eight-sided tomb with dome
2. white arcade round the yard

**Looked up**

- 7.7 m: width of the eight-sided tomb (OpenStreetMap)

**Estimated**

- 8 m: height with the dome (photograph)

**Look**

- From far: small dome between arcades on Rose Hill above Margaret Bridge
- From the street: steep cobbled street, white arcades with columns, fountains, roses, stairs
- At night: soft warm lamps
- For the skater: steep cobbled Gul Baba utca is a rough descent; terraces with stairs and low walls
- How to build it: small; the steep street matters more than the tomb
- State today: open, rose garden and terraces
- Materials: tomb: grey-yellow stone, lead dome with gold half moon; arcades: pale stone
- Colours: limestone `#c2c0b0` (01); roof `#454d52` (01)
- Photographs: 12 pictures
- Articles: https://hu.wikipedia.org/wiki/G%C3%BCl_Baba_t%C3%BCrb%C3%A9je , https://en.wikipedia.org/wiki/Tomb_of_G%C3%BCl_Baba , https://de.wikipedia.org/wiki/G%C3%BCl-Baba-T%C3%BCrbe

### Szechenyi Hill TV Tower (`tv_tower`)

Széchenyi-hegyi adótorony. Rank C, small or simple model. Work: 1 points. Built: 1958 (first), present masts later. By: not looked up. Style: technical.

`Site(-4616.86, -672.49, 90.0)`, ground=453.0 (in front of the main facade).
Metres above sea level: terrain at the origin 453.0.
Replaces: `w135931007`.
Places (x, y): concrete tower (1.9, -28) `w135931007`.

**Must have**

1. thin mast with red and white bands and guy ropes
2. square concrete tower beside it

**Looked up**

- 192 m: height of the high mast (175 and the aerial) (Wikipedia)

**Look**

- From far: red and white steel mast and a grey concrete tower with dishes on the ridge of Szechenyi-hegy
- From the street: fence, forest, station of the children's railway nearby
- At night: red warning lamps
- For the skater: far view object only
- How to build it: 300 triangles
- State today: in use
- Materials: mast: red and white bands; tower: grey concrete
- Colours: concrete tower `#b5bcb9` (01)
- Photographs: 7 pictures
- Articles: https://hu.wikipedia.org/wiki/Sz%C3%A9chenyi-hegyi_ad%C3%B3torony

## Group 14: Water town, Margaret Island, Obuda and the hills

### St Anne Church, Batthyany ter (`st_anne_church`)

Felsővízivárosi Szent Anna-templom. Rank B, full model. Work: 4 points. Built: 1740-1761. By: Kristof Hamon, Matyas Nepauer, Mihaly Hamon. Style: Italian baroque.

`Site(-136.58, 853.09, 352.3)`, ground=103.1 (in front of the main facade). Outline: 25.2 m along x, 46.2 m along y.
Metres above sea level: terrain at the origin 103.6. Terrain round the outline: front 103.1, back 104.0, left 103.2, right 103.8, lowest 102.9, highest 104.0.
Replaces: `w243689215`.

**Must have**

1. two towers with layered onion helmets
2. gently curved front
3. cream and green

**Looked up**

- 21.5 m: width of the front (Wikipedia)
- 55 m: height of the two towers (Wikipedia)
- 46.1 m: length (OpenStreetMap)

**Estimated**

- 18 m: lower main cornice (photograph 01)
- 28.5 m: upper cornice, foot of the towers (photograph 01)
- 39 m: top of the tower walls under the green helmets (photograph 01)

**Look**

- From far: two equal baroque towers with green double-bulb helmets right at the river opposite Parliament
- From the street: curved front with niches, Saint Anne with Mary over the door, God's eye in the gable
- At night: warm light, towers bright
- For the skater: sunken square beside the church with steps and railings, metro entrance walls
- How to build it: helmets as turned profiles
- State today: church
- Materials: walls: pale yellow-cream plaster with stone parts; helmets: green copper; roof: red-brown tiles
- Colours: plaster `#a29b91` (01); copper caps `#748d7d` (01)
- Photographs: 12 pictures
- Articles: https://hu.wikipedia.org/wiki/Budapest-Fels%C5%91v%C3%ADziv%C3%A1rosi_Szent_Anna-pl%C3%A9b%C3%A1niatemplom , https://en.wikipedia.org/wiki/Church_of_Saint_Anne,_Budapest

### Arpad Bridge (`arpad_bridge`)

Árpád híd. Rank B, full model. Work: 4 points. Built: 1939-1950; widened 1980-1984. By: Janos Kossalka (first bridge). Style: plain modern girder bridge.

`Site(927.94, 4431.34, 199.6)`, ground=96.5 (the water; the river stands at 96 to 97 m). Outline: 956.1 m along x, 113.7 m along y.
Metres above sea level: terrain at the origin 92.6. Terrain round the outline: front 96.0, back 94.1, left 105.9, right 105.8, lowest 91.9, highest 111.2.

**Must have**

1. flat haunched girder on many piers
2. round ramp to the island
3. tram in the middle

**Looked up**

- 928 m: length (about 2 km with approaches) (Wikipedia)
- 35.4 m: width: tram 7.2, two roads of 11, two footways of 2.4 (Wikipedia)
- 110.35 m: underside of the deck, metres above sea level (Danube Commission album)
- 115.5 m: roadway in the middle, metres above sea level; 115.3 at 200 m and 113.7 at 455 m from the middle on the Pest side (laser)

**Look**

- From far: a very long, low, flat grey line across the river and two islands
- From the street: long straight footway beside six lanes, sound of the tram, round ramp down to Margaret Island, stairs at the tram stops
- At night: street lamps only
- For the skater: fastest line of the city: almost a kilometre straight; the round ramp to Margaret Island is a banked spiral; concrete walls and stairs at the ends
- How to build it: cheap model; piers from the plan; most of the value is in the ramp
- State today: open; six lanes and tram 1 in the middle
- Materials: girder: steel, light grey paint; white-grey railings; piers: concrete and stone; deck: asphalt
- Colours: railings `#a2a7ab` (06); footway `#67686a` (06)
- Photographs: 12 pictures, and a drawing with levels in `drawing.png`
- Articles: https://hu.wikipedia.org/wiki/%C3%81rp%C3%A1d_h%C3%ADd_(Budapest) , https://en.wikipedia.org/wiki/%C3%81rp%C3%A1d_Bridge , https://de.wikipedia.org/wiki/%C3%81rp%C3%A1dbr%C3%BCcke

### Elisabeth Lookout (`elisabeth_lookout`)

Erzsébet-kilátó. Rank B, full model. Work: 4 points. Built: 1908-1910. By: Frigyes Schulek. Style: neo-Romanesque.

`Site(-6093.12, 2262.32, 85.4)`, ground=524.2 (in front of the main facade). Outline: 17.2 m along x, 17.2 m along y.
Metres above sea level: terrain at the origin 525.8. Terrain round the outline: front 524.2, back 524.9, left 525.2, right 524.8, lowest 524.1, highest 525.3.
Replaces: `w270298735`.
OpenStreetMap has 4 building parts here, the highest 23.5 m. Their boxes and heights are in the JSON file.

**Must have**

1. three or four round steps that get thinner
2. arcade ring near the top
3. round parapets

**Looked up**

- 23.5 m: height (Wikipedia)
- 17 m: width of the lowest part (OpenStreetMap)
- 527 m: height of the hill top above sea level (Wikipedia)

**Look**

- From far: round white stone tower in steps like a wedding cake on the highest hill of Buda
- From the street: four terraces, two winding stairs, arcades and small turrets like on Fisherman's Bastion
- At night: golden light, seen from the whole city
- For the skater: start of the longest descent of the game: about 420 m of drop from here to the river; the outer stairs and round terraces with low walls
- How to build it: turned profile plus arches; also needed as a far view object
- State today: open day and night
- Materials: walls: grey-white to yellow rough limestone below, smooth above
- Colours: stone `#686662` (01); rough base `#4e4e4a` (01)
- Photographs: 11 pictures
- Articles: https://hu.wikipedia.org/wiki/Erzs%C3%A9bet-kil%C3%A1t%C3%B3 , https://en.wikipedia.org/wiki/Elizabeth_Lookout

### Margaret Island Water Tower (`island_water_tower`)

Margitszigeti víztorony. Rank B, full model. Work: 3 points. Built: 1909-1911. By: Rezso Vilmos Ray, Szilard Zielinski. Style: Art Nouveau, one of the first reinforced concrete towers.

`Site(745.92, 3594.85, 180.0)`, ground=101.8 (in front of the main facade). Outline: 16 m along x, 16 m along y.
Metres above sea level: terrain at the origin 101.9. Terrain round the outline: front 101.8, back 102.0, left 101.8, right 101.9, lowest 101.7, highest 102.0.
Replaces: `w135302046`.

**Must have**

1. eight legs with arches
2. wide tank with balcony
3. cone roof with lantern

**Looked up**

- 57 m: height (Wikipedia)
- 13 m: width of the water tank (Wikipedia)
- 13.2 m: width of the cone roof, 8.5 m high (Wikipedia)

**Look**

- From far: slim pale tower with a cap and lantern above the trees of the island
- From the street: eight slim legs round a stair core, balcony with small windows, green-grey roof
- At night: lit warm
- For the skater: theatre rows as a bowl beside it; smooth red running path round the island
- How to build it: turned profile and eight legs
- State today: look-out and exhibitions; the open-air theatre lies at its foot
- Materials: concrete: pale yellow-white; roof: green-grey metal
- Colours: concrete `#515b5c` (01); copper roof `#404446` (01)
- Photographs: 11 pictures
- Articles: https://hu.wikipedia.org/wiki/Margit-szigeti_v%C3%ADztorony

### Batthyany ter Market Hall (`batthyany_market`)

Batthyány téri vásárcsarnok. Rank C, small or simple model. Work: 3 points. Built: 1900-1902. By: Pal Klunzinger. Style: brick market hall of the 1890s.

`Site(-195.02, 911.98, 94.7)`, ground=103.2 (in front of the main facade). Outline: 49.6 m along x, 63.3 m along y.
Metres above sea level: terrain at the origin 103.6. Terrain round the outline: front 103.2, back 103.3, left 103.4, right 102.8, lowest 102.6, highest 103.6.
Replaces: `w50880840`.

**Must have**

1. tall gabled middle with a huge arched window
2. two low wings with battlement-like edge
3. brick stripes

**Looked up**

- 49.4 m: width of the front (OpenStreetMap)
- 63.3 m: depth (OpenStreetMap)
- Laser: middle 14.6 m, high parts 20.1 m, top 26.4 m above the ground in front (117.9, 123.4 and 129.7 m above sea level; 43 points)

**Estimated**

- 13.1 m: cornice of the wings (photograph 01)
- 22.1 m: tip of the gable (photograph 01)
- 18.7 m: shoulders of the gable (photograph 01)

**Look**

- From far: brick front with one big arch between two low wings, across the square from Parliament's view
- From the street: big arched window with iron bars, stone coat of arms, yellow and red brick stripes
- At night: warm light under the cornice
- For the skater: loading ramps and side steps
- How to build it: small and easy
- State today: supermarket and shops
- Materials: walls: red and yellow brick in bands, pale stone trim; roof: grey metal over an iron hall
- Colours: yellow brick `#947c51` (01); red brick `#8c5a51` (01)
- Photographs: 11 pictures
- Articles: https://hu.wikipedia.org/wiki/Batthy%C3%A1ny_t%C3%A9ri_v%C3%A1s%C3%A1rcsarnok , https://en.wikipedia.org/wiki/Batthy%C3%A1ny_Square_Market_Hall,_Budapest

### Obuda Gasworks (`obuda_gasworks`)

Óbudai Gázgyár. Rank B, full model. Work: 4 points. Built: 1910-1914. By: Albert Weiss, Izidor Bernauer, Gyozo Schon (works); Lorand Almasi Balogh and Kalman Reichl (housing beside it). Style: Art Nouveau industrial.

`Site(1250.52, 7258.79, 99.5)`, ground=104.3 (in front of the main facade). Outline: 13.5 m along x, 13.6 m along y.
Metres above sea level: terrain at the origin 104.3. Terrain round the outline: front 104.3, back 104.4, left 104.3, right 104.4, lowest 104.3, highest 104.4.
Replaces: `w253040244`, `w253040245`, `w253040247`, `w253040248`.
Places (x, y): water tower (0, 0) `w253040248`; tar tower 1 (9.7, 21.1) `w253040247`; tar tower 2 (24.2, 4) `w253040244`; tar tower 3 (31.2, 25.6) `w253040245`.

**Must have**

1. three thick towers close together and one slim higher tower with clock-like windows
2. caps with little lanterns

**Looked up**

- 13.6 m: width of the slim water tower (OpenStreetMap)
- 20 m: width of each of the three thick tar towers (OpenStreetMap)

**Estimated**

- 28.7 m: lower edge of the head of the slim tower (photograph 01)
- 45.9 m: tip of the slim tower (photograph 01)
- 24.8 m: cornice of the thick towers (photograph 01)
- 38.1 m: tip of the front thick tower (photograph 01)

**Look**

- From far: group of four round towers with grey pointed onion-like caps at the north end of the city: three thick low ones and a slim tall one
- From the street: brick and light plaster, round windows, old halls, new office glass
- At night: lit softly
- For the skater: wide empty concrete yards, new office park with benches, steps and ponds beside it
- How to build it: turned profiles; one for the three thick towers
- State today: monuments between offices of Graphisoft Park; not in use
- Materials: walls: red-orange brick below, cream plaster bands; caps: grey metal scales
- Colours: metal caps `#a3a7a7` (02); brick `#6b4431` (02); cream plaster `#63645d` (02)
- Photographs: 12 pictures
- Articles: https://hu.wikipedia.org/wiki/%C3%93budai_G%C3%A1zgy%C3%A1r

### Northern (Ujpest) Railway Bridge (`northern_railway_bridge`)

Újpesti vasúti híd. Rank B, full model. Work: 2 points. Built: 1896; rebuilt 1955; new 2008-2009. By: MAV. Style: steel truss railway bridge.

`Site(2276.18, 7155.30, 202.5)`, ground=96.5 (the water; the river stands at 96 to 97 m). Outline: 1196.6 m along x, 15.4 m along y.
Metres above sea level: terrain at the origin 93.9. Terrain round the outline: front 93.7, back 93.8, left 106.1, right 111.3, lowest 92.2, highest 113.1.

**Must have**

1. truss of equal panels on stone piers
2. single track and side path

**Looked up**

- 674.4 m: length (Wikipedia)
- 92.54 m: end spans; middle spans about 93 to 95 (Danube Commission album)
- 11.9 m: width with the footway (Wikipedia)
- 12.6 m: height of the truss (measured on the drawing) (Danube Commission album)
- 110.1 m: underside of the deck, metres above sea level (Danube Commission album)

**Look**

- From far: a long level line of green steel boxes across the river at the north end of the city, over the tip of Nep-sziget
- From the street: grid floor footway beside the track, railing, steel bars
- At night: dark
- For the skater: 670 m straight narrow path beside trains; stairs at both ends
- How to build it: cheap; one panel instanced; far from everything, model it last
- State today: in use for trains to Esztergom; footway and cycle path on the downstream side
- Materials: truss: steel painted green, without any decoration (W); piers: old stone piers
- Colours: green steel `#434e50` (03)
- Photographs: 11 pictures, and a drawing with levels in `drawing.png`
- Articles: https://hu.wikipedia.org/wiki/%C3%9Ajpesti_vas%C3%BAti_h%C3%ADd , https://de.wikipedia.org/wiki/Eisenbahnbr%C3%BCcke_%C3%9Ajpest

### Kiraly Bath (`kiraly_bath`)

Király fürdő. Rank C, small or simple model. Work: 3 points. Built: 1565-1570; front part 1796-1827. By: Turkish builders (Arslan Pasha); Mathias Schmidt. Style: Ottoman bath and neoclassical house.

`Site(-176.06, 1419.15, 89.3)`, ground=103.5 (in front of the main facade). Outline: 54.2 m along x, 59.3 m along y.
Metres above sea level: terrain at the origin 103.7. Terrain round the outline: front 103.5, back 103.7, left 103.6, right 103.6, lowest 103.5, highest 103.9.
Replaces: `r7094384`, `w249666309`, `w481583655`, `w481583656`.

**Must have**

1. one large and three small domes with glass eyes and half moon
2. low stone walls
3. corner house

**Looked up**

- 54.2 m: front length (OpenStreetMap)
- 59.3 m: depth (OpenStreetMap)

**Estimated**

- 10 m: diameter of the main dome (photograph)
- 10 m: top of the main dome above the street, rough (photograph)
- 6 m: stone walls of the Turkish part, rough (photograph)
- 14 m: ridge of the house at the corner, eaves 8, rough (photograph)

**Look**

- From far: group of low green-grey domes between the houses of Fo utca
- From the street: rough stone Turkish walls with a dome behind a low wall, yellow neoclassical house at the corner
- At night: hardly lit
- For the skater: domes as round bumps, one big and three small; garden wall
- How to build it: easy
- State today: closed for renovation since 2020; new plans were shown in 2024, no opening date found (N)
- Materials: Turkish part: grey-yellow rough stone; domes: green copper or lead, with small six-sided glass eyes and a half moon on top; house: plaster, light green to the street (photograph 01), yellow in the yard
- Colours: stone `#737575` (02)
- Photographs: 9 pictures
- Articles: https://hu.wikipedia.org/wiki/Kir%C3%A1ly_gy%C3%B3gyf%C3%BCrd%C5%91 , https://en.wikipedia.org/wiki/Kir%C3%A1ly_Baths

### Bem statue (`bem_statue`)

Bem József szobra. Rank C, small or simple model. Work: 2 points. Built: 1934. By: Janos Istok, base by Tibor Muller. Style: bronze figure.

`Site(-123.00, 1580.57, 90.0)`, ground=104.4 (in front of the main facade).
Metres above sea level: terrain at the origin 104.4.
Places (x, y): square (7.4, -1.9) `w548542393`.

**Must have**

1. pointing arm, hat with feather, long coat
2. tall block with names

**Looked up**

- 4.5 m: height of the figure (Wikipedia)

**Look**

- From far: man in a long coat who points forward with a stretched arm, high on a stone block, facing the river
- From the street: small park in front of the ministry
- At night: lit from below
- For the skater: base steps, low hedge walls, wide kerbs of the square
- How to build it: one low figure; can share a body with other figures
- State today: in place
- Materials: figure: green bronze; base: white-grey limestone
- Colours: bronze `#768081` (01); pedestal `#d2cecf` (01)
- Photographs: 6 pictures
- Articles: https://hu.wikipedia.org/wiki/Bem_J%C3%B3zsef_t%C3%A9r , https://hu.wikipedia.org/wiki/Bem_J%C3%B3zsef-szobor_(Budapest)

### Aquincum museum, ruins and civil amphitheatre (`aquincum`)

Aquincumi Múzeum és romkert. Rank B, full model. Work: 3 points. Built: 1st to 4th century; museum 1894. By: Roman builders. Style: ruins.

`Site(710.74, 7321.99, 109.4)`, ground=103.7 (in front of the main facade). Outline: 462.9 m along x, 184.7 m along y.
Metres above sea level: terrain at the origin 102.6. Terrain round the outline: front 103.7, back 102.7, left 103.1, right 104.9, lowest 102.5, highest 104.2.
In the park: `ms187f1db2-5d01-4679-a57b-3ae63f428a18`, `ms94fcb6f9-8fff-42a1-8d85-35ad11c16c6d`, `msc46f0078-3fe7-42af-8546-1d6035426e68`, `msdd4d1bb0-a7f7-4f89-905e-0d762531718e`, `w253046062`, `w253046063`, `w253077458`, `w253077459`, `w253077460`, `w253077462`, `w253077463`, `w370002285`, `w370006185`, `w381697495`, `w400587301`, `w400587302`, `w784886675`, `w784886681`, `w784886682`, `w784886683`.
Places (x, y): civil amphitheatre (355, 258.9) `r4212716`; museum (91.2, -19.4) `w253046062`.

**Must have**

1. grid of low walls
2. temple front of the museum

**Looked up**

- 86.5 m: length of the civil amphitheatre, 75.5 wide (Wikipedia)
- Laser: middle 11.3 m, high parts 20.3 m, top 25.8 m above the ground in front (115.0, 124.0 and 129.5 m above sea level; 29 points)

**Estimated**

- 9 m: tip of the gable of the museum, columns 5, rough (photograph)
- 1.5 m: most of the ruined walls are 0.5 to 2 m high (photograph)

**Look**

- From far: low walls in a lawn beside the suburban railway, white museum like a small temple
- From the street: knee-high stone walls that show houses, bath and market; rows of columns
- At night: dark
- For the skater: maze of low walls = hundreds of ledges, but protected ruins: the lead should decide; amphitheatre bank across the road as a grass bowl
- How to build it: low walls from the plan, instanced columns
- State today: museum and garden
- Materials: walls: pale grey limestone, red Roman brick; museum: white plaster with columns
- Colours: stone of the ruins `#aba79f` (02); museum building `#93918e` (02)
- Photographs: 10 pictures
- Articles: https://hu.wikipedia.org/wiki/Aquincum_(t%C3%B6rt%C3%A9nelmi_telep%C3%BCl%C3%A9s) , https://hu.wikipedia.org/wiki/Aquincumi_M%C3%BAzeum , https://hu.wikipedia.org/wiki/Aquincumi_polg%C3%A1rv%C3%A1rosi_amfite%C3%A1trum , https://en.wikipedia.org/wiki/Aquincum , https://en.wikipedia.org/wiki/Aquincum_Civil_Amphitheatre , https://en.wikipedia.org/wiki/Aquincum_Museum , https://de.wikipedia.org/wiki/Amphitheater_der_Zivilstadt_von_Aquincum , https://de.wikipedia.org/wiki/Aquincum , https://de.wikipedia.org/wiki/Aquincum_Museum

### Zugliget Chairlift (`chairlift`)

Zugligeti Libegő. Rank C, small or simple model. Work: 2 points. Built: 1970. By: not looked up. Style: technical.

`Site(-5473.73, 2039.43, 0.0)`, ground=332.2 (in front of the main facade).
Metres above sea level: terrain at the origin 332.2.
Replaces: `w179310817`, `w741762142`.
Places (x, y): upper station (530.6, 44.6) `w179310817`; lower station (-534.8, -46) `w741762142`.

**Must have**

1. moving chairs on a cable between masts

**Looked up**

- 1040 m: length (Wikipedia)
- 262 m: difference in height (Wikipedia)

**Look**

- From far: thin line of masts and chairs through the forest from Zugliget to Janos-hegy
- From the street: two-seat chairs, masts, small station houses
- At night: does not run
- For the skater: hold on to a chair as a ski lift for skaters: a way back up to the top; the cable as an endless grind
- How to build it: instanced masts and chairs; terrain needed
- State today: runs all year
- Materials: masts: grey-green steel; chairs: light metal and wood, see pictures
- Colours: white walls `#f8f8f2` (01); roof `#ac9497` (01); masts `#7f9c81` (01)
- Photographs: 12 pictures
- Articles: https://hu.wikipedia.org/wiki/Budapesti_libeg%C5%91 , https://de.wikipedia.org/wiki/Seilbahn_Budapest

### Roman military amphitheatre (`military_amphitheatre`)

Aquincumi katonai amfiteátrum. Rank C, small or simple model. Work: 2 points. Built: about 145. By: Roman builders. Style: ruin.

`Site(-93.41, 3889.79, 180.0)`, ground=103.9 (in front of the main facade). Outline: 116.6 m along x, 133.4 m along y.
Metres above sea level: terrain at the origin 104.0. Terrain round the outline: front 103.9, back 104.0, left 104.3, right 103.8, lowest 103.8, highest 104.3.
Replaces: `w198702410`, `w198702411`, `w198702412`, `w198702413`, `w198702414`, `w198702415`, `w198702416`, `w198702417`, `w198702418`, `w198702419`, `w198702420`, `w198702422`, `w198702423`, `w198702424`, `w198702425`, `w198706405`, `w198706406`, `w198706407`, `w198706408`, `w198706414`, `w198706416`, `w198706419`, `w198706420`, `w198706422`, `w198706423`, `w198733675`, `w198733676`, `w198733677`, `w198733678`, `w198733679`, `w198733680`.

**Must have**

1. oval ring wall with two gates

**Looked up**

- 131.8 m: length (Wikipedia)
- 108.4 m: width (Wikipedia)
- 89.6 m: length of the arena, 66.1 wide (Wikipedia)
- 6 m: height of the highest wall remains (tag of 31 pieces of wall); many are only 1 to 3 m high (OpenStreetMap)

**Look**

- From far: green oval hollow between blocks of flats in Obuda
- From the street: stone walls 2 to 3 m high round a grass floor, two gates
- At night: dark
- For the skater: oval bank and wall tops as a natural bowl
- How to build it: terrain ring and wall
- State today: open lawn, always accessible
- Materials: walls: grey limestone; floor: grass
- Colours: stone `#6e6c67` (07)
- Photographs: 12 pictures
- Articles: https://hu.wikipedia.org/wiki/Aquincumi_katonai_amfite%C3%A1trum , https://en.wikipedia.org/wiki/Aquincum_Military_Amphitheatre , https://de.wikipedia.org/wiki/Milit%C3%A4ramphitheater_von_Aquincum

### Faluhaz apartment block (`faluhaz`)

Óbudai Faluház. Rank C, small or simple model. Work: 1 points. Built: 1968-1970; new skin 2009. By: Lajos Mezo, Gyorgy Hollai. Style: prefabricated concrete block of flats.

`Site(-219.49, 4843.98, 82.3)`, ground=104.3 (in front of the main facade). Outline: 340.8 m along x, 22.4 m along y.
Metres above sea level: terrain at the origin 103.9. Terrain round the outline: front 104.3, back 104.1, left 104.4, right 105.2, lowest 103.9, highest 105.2.
Replaces: `w40664437`.

**Must have**

1. length and height in one piece
2. colour fields

**Looked up**

- 315 m: length (338 in the infobox) (Wikipedia)
- 18 m: depth (Wikipedia)

**Estimated**

- 33 m: height, ground floor and 10 floors (photograph)

**Look**

- From far: one straight wall of flats, the longest house of the city, with green and pale violet-blue fields of colour
- From the street: endless rows of windows, passages through the ground floor
- At night: lines of windows
- For the skater: 300 m pavement line with ramps to 15 stairs doors; roof run of 300 m
- How to build it: box with a texture
- State today: 884 flats
- Materials: walls: light grey with rectangles of light and dark green and of pale violet-blue; the short ends grey
- Colours: light grey panels `#b5c4d5` (03); green panels `#5a7f6d` (03); blue-violet panels `#92abc8` (03)
- Photographs: 4 pictures
- Articles: https://hu.wikipedia.org/wiki/Faluh%C3%A1z_(%C3%93buda) , https://de.wikipedia.org/wiki/Faluh%C3%A1z

