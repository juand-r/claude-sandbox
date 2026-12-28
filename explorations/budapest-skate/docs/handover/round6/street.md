# Area `street`: the jam at Oktogon, how many people, trees that lean, shadows in the distance

> **HOLD (28 December, 05:26 UTC):** the person who ordered the game wants to talk about the years of photographs before new ones are used ("It is not great if we combine photos from very different years"). Until this box is replaced by a rule about years,
> count no people and no cars on KartaView or Commons photographs. Begin with the other points, and look at this file again before you come to the number of people.

From the list of the person: "Smaller things: the Oktogon jam, perhaps too many people in ordinary streets, trees that all stand perfectly upright, and shadows that end after about 1.3 km."

1. **Jam at Oktogon**: `--at 1777,+1.7,-801 --look 235,0` at 17 h. In five minutes 0 to 36 of 140 cars get stuck for more than two minutes west of the crossing, depending on the seed (tests/traffic.test.mjs allows 16 and tries one seed only). Probably cars enter the crossing although the way out is full. Find the cause in web/src/world/traffic*.js
   (a car may enter a crossing only if there is room behind it; turning cars that wait for each other; lanes that end), repair it as a rule for all crossings, and test the twelve busiest crossings with four seeds each (Astoria, Blaha Lujza tér, Keleti, Kálvin tér, Deák tér, Nyugati, Jászai Mari tér, Clark Ádám tér,
   Széll Kálmán tér, Móricz Zsigmond körtér, Hősök tere, Boráros tér). Nothing may drive through anything else because of it.
2. **How many people**: at 37 places with a photograph the game shows two to three times as many people; but photographs of houses are taken when nobody passes. Get better numbers: KartaView has street photographs with date and hour from driving cars (terms, address and **limits in houses.md: 100 requests an hour for all of us
   together; you may use 10**, not before 05:35 UTC today). About 400 photographs of ordinary streets in daytime, people counted by a small detector on this machine (ONNX model from huggingface.co with onnxruntime; about a second for a picture) and thirty of them by eye to know its error. Then count the game at the same places, hours and
   directions of view (people_crowd*.js; without drawing), by class of street, and set the density by class and hour. Busy places (Váci utca, Deák tér, ring, stations) may stay full. The same photographs show how many parked and moving cars there are.
3. **Trees** all stand exactly upright. Real street trees lean by a few degrees, mostly towards the light over the road, old ones more, young ones hardly; park trees by chance. In the mesh, in the pictures for the distance, in the shadow maps, in the collision of the trunk, in the pencil drawing, and without a jump where the mesh changes
   into the picture. Also at tier low: trees that change from mesh to picture show a pattern of dots at their edges ($S/v6/views/low/33*.png, 07*.png, 01*.png); see whether that stays when time goes on (more frames), and repair it if it does.
4. **Shadows** end about 1300 m from the eye; one sees it from Gellért Hill in the evening. web/src/render/shadows.js has four maps up to 1300 m and one of the whole city (6 km around, 33 MB at high): find out who uses that one and why the ground beyond 1300 m gets no shadow of houses and hills. Long shadows of the hills over the river and of the
   houses across the streets of Pest in the evening light, from above, without more memory at tier low.
5. From docs/handover/issues.md, if time is left: buses near an oncoming lane (0.57 km), line 100E beside line 9 at x 1170, z 90.

Tests: traffic.test.mjs, people_crowd.test.mjs, trees.test.mjs, trees.page.mjs, test_trees.py; docs/STREET.md, docs/PEOPLE.md, docs/TREES.md.
Reports before you: round4_trees.txt, round5_things.txt, round3_views.txt, round1_street.txt.
