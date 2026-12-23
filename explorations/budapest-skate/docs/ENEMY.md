# The Meszelő, the enemy

Work plan (becomes the short description when it is done).

A whitewasher's brush, two to three storeys tall, alive. A fussy old housepainter who cannot bear colour.
No face: he speaks with posture, tilt and pace. Skirt of raffia, bound waist, wooden head, a pole that sways like a mast,
a folded newspaper hat on its tip (housepainters wear one in Hungary) and a lime bucket on a hook.

- [ ] Streets: `pipeline/pack_streets.py` packs the street network with the clear width to the house fronts (`data/enemy/streets.bin`); `enemy_streets.js` finds paths
- [ ] Body: `enemy_rig.js`: pose springs, gait with planted feet, bristle guides, pole, bucket; tested in Node
- [ ] Moves: `enemy_moves.js`: key poses as formulas of time
- [ ] Behaviour: `enemy_brain.js`: walk, wipe, notice, anger in three steps, sweep, slap, flood, hit, stagger, full, dance, leave
- [ ] Drawing: `enemy_mesh.js`, `enemy_shaders.js`: ink and wash like the hero, colour that stays on him
- [ ] Whitewash: `enemy_lime.js`: wave, puddle, drops, thrown blobs, ink marks above his hat
- [ ] Glue: `enemy.js`, interface of docs/ENGINE.md, demo driver `enemy_demo.js`
- [ ] Tests: beaten by simple play within 90 s, never leaves the streets, gives up when ignored, survives teleports, pauses, big steps
- [ ] Contact sheets: day, night, white paper, game camera, from afar; look at them as an animator would, repeat
