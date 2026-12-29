export const meta = {
  name: 'budapest-solid-landmarks',
  description: 'Close the holes in the collision meshes of the landmarks: measure all of them, repair, prove it with a test',
  phases: [{ title: 'Measure and repair' }],
}
const REPORT = { type: 'object', properties: {
  branch: { type: 'string' }, commit: { type: 'string' },
  before_after: { type: 'string', description: 'table: landmark, square metres one could pass before and after, triangles of the collision mesh before and after, KB before and after' },
  method: { type: 'string' }, open: { type: 'array', items: { type: 'string' } }, lead_must: { type: 'array', items: { type: 'string' } }, checks: { type: 'string' },
}, required: ['branch', 'commit', 'before_after', 'method', 'open', 'lead_must', 'checks'] }
phase('Measure and repair')
return await agent(`You work on "Pamacs: skate through Budapest", a WebGL2 browser game in /home/user/claude-sandbox/explorations/budapest-skate (read docs/LANDMARK_KIT.md, docs/ENGINE.md where it speaks of collision, docs/handover/issues.md at the end). You are in a git worktree of your own: create the branch round1-solids from claude/gallant-galileo-egxsnh and commit there; end commit messages with the two lines
(the two lines at the end of a commit message that the session itself prescribes)

Do not push. Do not touch other branches.

THE FAULT. The collision mesh of a landmark model is its level 1 (solid_level=1 is the default of kit.export in pipeline/kit/kit.py). Level 1 leaves out parts thinner than MIN_SIZE (0.25 to 0.6 m), so pillars, posts, parapets and railings are missing there and the skater goes through them; on a bridge the skater falls into the Danube. A colleague compared the collision mesh with level 0 near the ground. Square metres one can pass: corvinus 525, castle_garden_bazaar 327, petofi_bridge 250, papp_laszlo_arena 236 (and 125 of invisible wall), elisabeth_bridge 235, klotild_palaces 234, mol_campus 201, siklo_tunnel 120, groupama_arena 117. Repaired already, look how: faluhaz, aquincum, arpad_bridge, margaret_bridge (git log -p on their files). The landmarks after tv_tower in the alphabet were not measured.

WHAT TO DO
1. Write a check (tests/landmark_solids.py or similar, one minute at most for all landmarks, using the finished files in web/data/landmarks and numpy only) that measures for each landmark: vertical surface of level 0 between 0.25 m and 1.6 m above the places where one can skate (floor of the model or ground), which is at least about 0.8 m high there and which is absent from the collision mesh within 0.35 m; and the opposite, invisible walls. Leave out what one cannot reach and what is marked as not solid on purpose (k.nocollide).
2. Repair in one place if possible, not in ninety files. The likely repair: a collision mesh built from a run of its own with the size limit of level 1 replaced by a smaller one near the ground (for example everything thicker than 0.08 m whose lowest point is less than 2 m above a floor), without small ornament higher up, simplified so that the triangle count stays near that of level 1. Railings: one plain upright sheet or box is enough. Ornament must not become a trap: no steps lower than 0.3 m that were not there before, no spikes on floors. Passages that were free must stay free: gates of keleti_station, great_market_hall, castle_tunnel, siklo_tunnel, dohany_synagogue arcades, castle_garden_bazaar, buda_castle, and both roadways and footways of all bridges; prove it with rays or a moving capsule of 0.35 m radius and 1.7 m height.
3. The browser builds its collision world from this mesh (web/src/physics or web/src/world, search solidTriangles). Measure the time to build it before and after for the heaviest landmarks with node; it must not grow by more than a third, and never above 25 ms in one frame.
4. Export the landmarks that changed (only the collision part may change: levels 0 to 2 must stay byte for byte the same; say so if the format makes that impossible) and pack them with pack_landmarks.py. The folder web/data/landmarks is not in git; your worktree needs a link to the data of the main folder: look at how tools/serve.mjs and the README describe it, and write exports into a folder of your own first. When everything is proved, copy your results over the main folder (/home/user/claude-sandbox/explorations/budapest-skate/web/data/landmarks and /home/user/budapest-build/web2/sights) in one go, after comparing that nobody has written a newer file there meanwhile. Keep a copy of the files you replace in /tmp/claude-0/s/116568036333/scratchpad/solids/before.
5. Run the tests that concern landmarks and physics (node --test on the files in tests that mention landmarks, solid or physics), and add your check to them.

RULES. Python: /home/user/budapest-raw/venv/bin/python, run from pipeline/. The machine has 4 cores and other people work on it: at most 2 processes at once. Make checks finish in about a minute. Stop only processes you started, by their id. Errors loud, no silent fallbacks. Plain English in code and notes, no em dashes, no hype. No personal data to any outside service. Everything you report must be measured; say what you did not check.

Your final answer is the structured report.`, { label: 'solids', phase: 'Measure and repair', schema: REPORT, isolation: 'worktree' })
