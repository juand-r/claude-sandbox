"""Writes the workflow script of the additional round before version 4: trees and famous squares (the two things that the fresh eyes of round 3 put first)."""
import json, re
W = '/tmp/claude-0/s/116568036333/scratchpad/wf/'
src = open(W + 'round3.js').read()
common = json.loads(re.search(r'^const COMMON = (".*")$', src, re.M).group(1))


def sub(a, b):
    global common
    assert common.count(a) == 1, (common.count(a), a[:60])
    common = common.replace(a, b)


sub("This is the third and last round before version 4: what is not repaired now stays as it is.",
    "Three rounds are nearly finished; a person with fresh eyes compared famous views with photographs (docs/handover/reports/round3_views.txt) and put trees and the paving of famous squares first among what still gives the game away. This is a short additional round for these two; version 4 is packed right after it: what is not repaired now stays as it is.")
sub("(round1_*.txt and round2_*.txt, named in your brief)", "(round*.txt, named in your brief)")
AREAS = [
    dict(key='trees', title='The shape of the trees', text="""Reports before you: round3_views.txt, round1_street.txt. Files: pipeline/trees/ (species.py, grow.py, build.py, mesh.py, twigs.py, leaves.py), pipeline/pack_trees.py, web/src/world/tree*.js, OLIVE and FRESH (web/src/core/season.js, tree_models.js), LEAF_FAR and LEAF_SKY (web/src/render/passes.js), docs/ENGINE.md.
What is wrong: from the street and across a square nearly every tree is a closed, round ball of one shape on a stick, with an even surface. On photographs of Budapest (pairs in /tmp/claude-0/s/116568036333/scratchpad/r3views/final.jpg and v10p.json; more in /home/user/budapest-raw/ref) crowns are irregular and tall, with gaps through which one sees sky and boughs, big masses of leaves with dark hollows between them, a ragged outline, a visible fork of the trunk, and no two alike; young street trees are thin and open. In April and May the crowns are still brighter than on photographs (71,88,45 there), and the big tree by the lake of Vajdahunyad is pale and flat (--at 2990,106,-1950 --look 92,7 --fov 38 --day 167 --weather fair).
1. Find out where the ball comes from: the grown skeleton, the twig cards, the coarser meshes, the pictures for the distance (impostors), or the shading. Take one tree alone at 8, 25, 60 and 150 m beside a photograph of the same species and compare outline, gaps (share of sky inside the hull of the crown), and the ratio of dark to light inside the crown.
2. Repair the cause for the species that make up most of the trees (counts are in the packed data): outlines that are not a sphere, big lumps with hollows, gaps, lower boughs, a different turn, size and lean for each tree, perhaps a second shape for the three or four commonest species if the bytes allow it. Near mesh, coarse meshes and the pictures for the distance must agree, without a visible jump.
3. Spring: calmer, darker leaves in April and May, blossom left as it is.
4. Cost: the triangles and draws of a street with trees must not grow by more than 5 percent, no more texture memory, the packed trees no more than 1 MB more in all, nothing more in the first load; the building of the trees in the browser no longer than now. Check them also in the pencil drawing of the play mode (tests/paper.page.mjs, tests/pencil.test.mjs), in winter without leaves, in autumn, and at night under lamps.
The tree step can run on its own (pack_all.sh step 20 pack_trees, and what builds the models before it): name exactly what the lead must run."""),
    dict(key='squares', title='Famous squares: paving, stone, lamps', text="""Report before you: round3_views.txt (faults 'castle courtyard', 'Paving of famous squares is plain', 'Monuments at night and dusk'), round2_night.txt. Files: pipeline/ground_look.py, ground_partition.py, pack_ground.py; pipeline/landmarks/ (heroes_square.py shows a square with its own pattern: S.paved), shared_ground.py, docs/LANDMARK_KIT.md, web/src/world/ground.js; pipeline/fine_level.py and mend_landmark.py (a landmark can be made again in parts).
1. Paving. On photographs the great squares have a pattern of their own; in the game they are plain cobbles, plain asphalt or plain slabs. Give each of these its real paving as far as photographs show it: Szentharomsag ter and the square before the Fisherman's Bastion (light and dark slabs, round steps); Szent Istvan ter before the Basilica (ornamental paving) and Zrinyi utca; Nyugati ter (large light stone before the station); the courtyards of Buda Castle (small dark cobbles); Vorosmarty ter and Vaci utca; Kossuth ter before the Parliament; Deak Ferenc ter and Erzsebet ter as far as they are visible. Look at photographs first and write down in the source what you saw on which picture. Choose one method that serves them all (for example polygons of a second look laid into the ground partition, or a pattern in the shader that a small table of areas switches on), cheap in triangles and bytes, right also in the pencil drawing. If a square cannot be known from photographs, leave it as it is and say so. No texture or picture of anybody may be copied.
Another agent (branch round3-ground) is just finishing changes in pack_ground.py and terrain_*.py that level the pavements. Its commits are on that branch: start your branch from the main line, and merge round3-ground into it before you touch pack_ground.py.
2. The stone of Buda Castle is too dark and brown (stone 104,97,80 in the game, photograph 189,179,162, exposed brightly): lighten its wall colours by about a third in linear light. The Parliament is restored and lighter than the game shows on grey days. Other landmarks that are known as pale stone and look brown on grey days: check them in one list, change only what the photographs prove.
3. Night. The Liberty Bridge glows evenly green; on photographs it is a dark bridge with points of light along its chains and lit towers. The square before the Basilica is nearly dark at dusk, on the photograph it is flooded with warm light. Find the cause (baked light of the model, lamps of the map) and repair both.
4. Budgets as above; the landmark files together no more than 1 MB more.
Landmark files that you make again go into a folder of your own, never into web/data; their collision mesh must be made again too with mend_landmark.py. Name in lead_must, in order: the files to copy, the packing steps with arguments."""),
]
report = re.search(r'^const REPORT = \{.*?^\}\n', src, re.M | re.S).group(0)
js = """export const meta = {
  name: 'budapest-trees-and-squares',
  description: 'Additional short round before version 4: the shape of the trees, and paving, stone and lamps of the famous squares',
  phases: [
    { title: 'Look and repair', detail: 'one owner per area, each in an own branch' },
  ],
}

""" + report + "const COMMON = " + json.dumps(common) + "\nconst AREAS = " + json.dumps(AREAS) + src[src.index("\n\nphase('Look and repair')"):].replace('round3-', 'round4-')
open(W + 'round4.js', 'w').write(js)
