export const meta = {
  name: 'known-buildings',
  description: 'Four modellers give the Operetta Theatre and about 45 other well-known buildings models of their own; four others compare with photographs and repair',
  phases: [
    { title: 'Build', detail: 'one modeller for each of four quarters' },
    { title: 'Doubt and repair', detail: 'somebody else compares each building with photographs and repairs it' },
  ],
}
const DIR = '/home/user/claude-sandbox/explorations/budapest-skate/docs/handover/round6'
const S = '/tmp/claude-0/s/116568036333/scratchpad'
const REPORT = {
  type: 'object',
  properties: {
    branch: { type: 'string' }, commit: { type: 'string', description: 'last commit; all scripts and notes committed' },
    worktree: { type: 'string', description: 'absolute path of the game folder in your worktree' },
    models: { type: 'string', description: 'absolute path of the folder with the finished .bin and .json of the landmark models' },
    buildings: { type: 'array', items: { type: 'object', properties: {
      key: { type: 'string' }, name: { type: 'string' }, state: { type: 'string', enum: ['finished', 'usable', 'left out'] },
      replaces: { type: 'array', items: { type: 'string' } }, triangles: { type: 'array', items: { type: 'integer' } }, kilobytes: { type: 'number' },
      photographs: { type: 'string', description: 'title, year, licence of the ones used' },
      right: { type: 'string', description: 'what was compared with a photograph and fits' }, guessed: { type: 'string', description: 'what no source shows' }, weak: { type: 'string' } },
      required: ['key', 'name', 'state', 'replaces', 'triangles', 'kilobytes', 'photographs', 'right', 'guessed', 'weak'] } },
    pictures: { type: 'array', items: { type: 'string' }, description: 'absolute paths: photograph beside game for each building' },
    lead_must: { type: 'array', items: { type: 'string' }, description: 'commands or copies the lead must run after merging, in order' },
    advice: { type: 'string' },
  },
  required: ['branch', 'commit', 'worktree', 'models', 'buildings', 'pictures', 'lead_must', 'advice'],
}
const GROUPS = [
  { key: 'quarter', list: `Operetta Theatre, Nagymező utca 17 (w188329204; the state aerial photograph of 2016, ${S}/r6/lead/operett_ortho.png, shows a large round grey roof over the auditorium with a ring around it and a square stage house to the east, set back in the block behind the front on Nagymező utca; the neighbours stay); Orthodox synagogue, Kazinczy utca 29-31 (w259153134, built by the rules for churches in the game; the house r16405233 beside it stays); Rumbach Sebestyén utca synagogue (w259555819, Otto Wagner, Moorish front in coloured brick with two slender towers, restored 2021); Párizsi Nagyáruház, Andrássy út 39 (r20573252); Drechsler palace opposite the Opera, Andrássy út 25 (r18974, hotel since the restoration); Uránia, Rákóczi út 21 (w261802921); church of Saint Teréz (w25215160/0); Mai Manó house, Nagymező utca 20 (w25291053); Madách theatre, Erzsébet körút 29-33 (r20144871); Hotel Memories Budapest, Wesselényi utca 4 (r3479355), only if a free photograph from 2016 on shows its front: the person knows it and named it.` },
  { key: 'city', list: `Gerbeaud house, Vörösmarty tér 7-8 (r11897: a plain grey wall in the game); Török bank house with the mosaic gable, Szervita tér 3 (w227214781); Rózsavölgyi house, Szervita tér 5 (r3019294); church of Saint Anne on Szervita tér (w25042160; the tower was changed in our days, look for the newest photograph); Thonet house, Váci utca 11/a (very probably w227214768, which runs through to Szervita tér 2; blue tiles, iron front); Hotel Astoria, corner of Kossuth Lajos utca and Magyar utca; Orthodox cathedral on Petőfi tér (w248922965, seen from the river; one of the two towers has stood without its helmet since the war, look whether it has been rebuilt); University church (w24711190); Franciscan church, Ferenciek tere (w24324325); Reformed church, Kálvin tér (w129917687); Lutheran church, Deák tér (w24322299); Wenckheim palace, Szabó Ervin library (w254044422).` },
  { key: 'lipot', list: `Ministry of Agriculture with its arcades, Kossuth Lajos tér 11 (r7700814: opposite the Parliament, everybody sees it); Bedő house, Honvéd utca 3 (r12981); Adria palace, Szabadság tér 16 (r3516896); the White House, Széchenyi rakpart 19 (r11764); Danube Palace, Zrínyi utca 5 (w24052098); church of Saint Francis of Assisi, Bakáts tér (w54246264); church of Saint Joseph, Horváth Mihály tér (w164704143); Corvin cinema (w26734077); Erkel theatre (w26829510); Gundel restaurant beside the zoo (w25227262); Rosary church, Thököly út 56 (w257207951); Reformed church, Pozsonyi út (w135109579).` },
  { key: 'buda', list: `Hilton with the tower and the cloister ruins of the Dominicans, Hess András tér (all parts of r5647453); old Town Hall, Szentháromság utca 2 (r4511791); Holy Trinity column on the square (see first whether the game has it); Capuchin church, Fő utca 30-32 (r3360093); church of Saint Francis' Wounds, Fő utca 43 (w327597301); church of Saint Catherine in the Tabán (w26469311); Krisztina church (w215135898); palace of Archduke Joseph beside Szent György tér (w1251095752, being rebuilt in our days: see the newest photographs and the aerial picture of 2025 for what stands in 2026); Red Cross headquarters, Dísz tér 1 (r17222009, rebuilt); Franciscan church, Margit körút 23 (w249858428/w1512632221 and its other parts); Red Hedgehog house, Hess András tér 3 (w379070848); Museum of Military History (w315142849).` },
]

phase('Build')
return pipeline(GROUPS,
  (g) => agent(`You are a modeller for the game Pamacs, a skating game in a faithful Budapest. Your group is "${g.key}". Read ${DIR}/common.md first (what everybody has to know; S = ${S}), then your brief, ${DIR}/known.md, and what it tells you to read.
Your buildings, the most important first: ${g.list}
Ids are those of the map; check them (an address on the map can be wrong). What is said here about a building is from memory of the lead and has to be checked with photographs. Take about two and a half hours. Commit after each building. Leave no process running at the end, keep your worktree with the finished models. Return the report: only what you verified.`,
    { label: `known:${g.key}`, phase: 'Build', schema: REPORT, isolation: 'worktree' }),
  (r, g) => r && agent(`You check and repair models for the game Pamacs, a skating game in a faithful Budapest. You did not build them. You have lived in Budapest for decades, you are a demanding art director, an exact measurer, and you can use the kit yourself. Read ${DIR}/common.md first (S = ${S}), then ${DIR}/known.md and docs/LANDMARK_KIT.md.
Group "${g.key}". Report of the modeller: ${JSON.stringify(r)}
Work in your own worktree: git checkout -b round6-known-${g.key}-checked ${r.branch}; run $S/bin/own_models there and copy the finished models of the modeller into it; private build: own_build known_${g.key}2.
For each building: open photographs yourself (also one that the modeller did not use), take pictures of the model from the same places with the same angle of view (preview() of the kit, and at tier low in the game), put photograph and model side by side, and ask: would somebody from Budapest know it at once? What is wrong: outline, height against the neighbours, number of axes and storeys, proportions, portal, gable, towers, roof, colours? Does it stand on the ground, does it meet its neighbours without gap or overlap, is anything replaced that should stay? Are levels 1 and 2 right from their own distance? Is a name of today in the model? Then repair, the most visible first, and look again. A building that stays unconvincing is worse than the house from the rules: say so and leave it out.
About an hour and a half. Return the final report in full (it takes the place of the first one).`,
    { label: `doubt:${g.key}`, phase: 'Doubt and repair', schema: REPORT, isolation: 'worktree' }).then((c) => c ? { group: g.key, final: c } : { group: g.key, final: r, unchecked: true }))
