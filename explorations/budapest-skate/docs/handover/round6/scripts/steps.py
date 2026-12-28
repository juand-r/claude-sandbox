"""Writes the list of steps of pack_all.sh in the agreed order with fresh numbers (used while the branches of round 6 are merged, each of which adds steps).   steps.py <pack_all.sh>"""
import re, sys
STEPS = '''one terrain_level.py "$MANY"|pits and humps out of the streets
one terrain_paved.py "$MANY"|pavements, quays and squares even; everything after it asks for heights
one decks.py|heights of the bridges
one pillars.py|
one buildings.py from assemble|
one facade_table.py|
one roof_posts.py|
shared pack_ground.py|
one landing_stages.py|pontoons, gangways and ships on the Danube
shared pack_buildings.py|
shared pack_sky.py|how much sky every place sees
shared pack_attic.py|
one pack_transit.py times|
one pack_library.py|
one pack_traffic.py|the lanes; pack_props.py keeps parked cars off them, pack_marks.py the lines of parking places
shared pack_marks.py|
shared pack_wires.py|
shared pack_props.py|
shared pack_lines.py|
shared pack_shops.py|which window axes belong to which shop, and where the doors are
one pack_names.py words|
shared pack_names.py|
one pack_trees.py|
shared pack_walks.py|
one pack.py all|
one pack_far.py|
one pack_lamps.py|
shared pack_albedo.py|
one pack_albedo.py base|
one pack_landmarks.py|
one pack_transit.py library|
one pack_streets.py|
one pack_map.py|
one pack_game.py|
one pack_rooms.py|things behind shop windows; needs only the figures of web/data/people'''.split('\n')
p = sys.argv[1]; t = open(p, encoding='utf8').read(); a = t.index('one terrain_level.py'); head = t[:a]; rest = t[a:]
known = {s.split('|')[0] for s in STEPS}; m = list(re.finditer(r'^(one|shared) .*$|^(<<<<<<<|=======|>>>>>>>).*$', rest, re.M)); tail = rest[m[-1].end():]
new = {re.sub(r'\s*#.*', '', x.group()).strip() for x in m if x.group()[0] not in '<=>'} - known; assert not new, ('steps that this list does not know', new)
have = {re.sub(r'\s*#.*', '', x.group()).strip() for x in m if x.group()[0] not in '<=>'}
use = [s for s in STEPS if s.split('|')[0] in have]
body = '\n'.join(f"{s.split('|')[0]:<31} # {k:2d}  {s.split('|')[1]}".rstrip() for k, s in enumerate(use, 1))
open(p, 'w', encoding='utf8').write(head + body + tail); print(len(use), 'steps; not yet there:', [s.split('|')[0] for s in STEPS if s not in use])
