# Skating

Work plan (becomes the short description when it is done).

- [ ] Edges to slide on: kerbs, quays, eaves, ridges from the tiles near the player; chains over joints (`world/edges.js`)
- [ ] Physics at 120 steps a second: ride, air, wall, grind, manual, bail, soft return (`game/skate.js` and `game/skate_*.js`)
- [ ] Tricks as data (`game/tricks.js`), simple and advanced mode
- [ ] Camera (`game/chase.js`)
- [ ] The seven checks of docs/reference.md 8.3 as tests, and more
- [ ] Robot player on real collision data: random and sensible input, scripted tricks, cost of a step
- [ ] Drawings of his path: gap, quarter turn, wall ride, curved kerb, street in Buda, roof to roof
- [ ] Building a collision tile takes 45 ms on the main thread: spread it over frames
- [ ] Rounds of "what is dull, unclear, wrong or cheap here?"
