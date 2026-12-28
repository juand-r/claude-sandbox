export const meta = {
  name: 'roofs-and-yards-from-the-air',
  description: 'Two owners read roofs (colour, covering, form) and courtyards, gardens and squares from the state aerial photograph and build them into the game; then a doubter checks and repairs each',
  phases: [
    { title: 'Own', detail: 'roofs and yards, each in an own branch' },
    { title: 'Doubt', detail: 'one checker for each, looks at chance places and repairs' },
  ],
}

const REPORT = {
  type: 'object',
  properties: {
    branch: { type: 'string' }, commit: { type: 'string', description: 'last commit; everything must be committed' },
    faults: { type: 'array', items: { type: 'object', properties: {
      title: { type: 'string' }, severity: { type: 'string', enum: ['must', 'should', 'nice'] }, place: { type: 'string', description: 'exact --at/--look/--hour or steps' },
      state: { type: 'string', enum: ['repaired', 'open', 'belongs to another part'] }, proof: { type: 'string', description: 'paths of pictures before and after, or numbers and how they were counted' },
      cause: { type: 'string' }, fix: { type: 'string', description: 'what was changed, or, if open, exactly what should be changed and where' } },
      required: ['title', 'severity', 'place', 'state', 'proof', 'cause', 'fix'] } },
    verdict: { type: 'string', description: 'plain words: how good is this area now, seen with the eyes of someone who knows Budapest and flies over it on a large tablet; what still gives it away; what was not checked' },
    accuracy: { type: 'string', description: 'shares right on the kept half that was read by eye, by class, with numbers; before and after' },
    lead_must: { type: 'array', items: { type: 'string' }, description: 'commands the lead must run after merging (packing steps with arguments), in order, with the expected output and time' },
    look_at: { type: 'array', items: { type: 'string' }, description: 'six to ten places (--at --look --hour --tier) at which the lead can see the result after packing, with what should be seen there' },
    numbers: { type: 'string', description: 'cost before and after: bytes in the packed game, memory, triangles; and how measured' },
    advice: { type: 'string', description: 'likely merge conflicts, files of other areas that were changed, findings for other owners, what to do next' },
  },
  required: ['branch', 'commit', 'faults', 'verdict', 'accuracy', 'lead_must', 'look_at', 'numbers', 'advice'],
}
const HOME = '/home/user/claude-sandbox/explorations/budapest-skate/docs/handover/round6'
const S = '/tmp/claude-0/s/116568036333/scratchpad'
const DOUBT = {
  roofs: 'Take 80 roofs by chance over all quarters (fixed seed, none of those that the owner read), look at each in the aerial photograph BEFORE you look at what the table says, write down covering, colour and whether it is flat or pitched, then compare and count. Look at the lean at ten places where two photographs were joined and at ten tall buildings. Then the game from straight above and from a low flight beside the photograph at six places that the owner did not use, by day and in the evening, tier low and high: are the colours of whole streets right, or only on average? Is a neighbour\'s colour on a house? Do pitched roofs stand on houses that are flat, and the other way round? Have landmarks, tagged houses and houses built after 2016 been treated as the brief says?',
  yards: 'Take 60 courtyards of town houses and 60 plots, estates or factory yards by chance over all quarters (fixed seed, none of those that the owner read), look at each in the aerial photograph BEFORE you look at what the table says, write down what covers them, then compare and count. Then every square with a paving of its own: the game from straight above beside the aerial photograph and beside the newest photograph from the ground, and from the height of the eyes at tier low and high; are pattern, size, direction and colour right, does it shimmer in motion or in the distance, does it end at the right kerb? Is anything green in the game that is asphalt in the city, or the other way round?',
}

const reports = await pipeline(['roofs', 'yards'],
  key => agent(`You own the area "${key}" in the sixth round of work on the game Pamacs. Read ${HOME}/common.md first (what everybody has to know: the wish of the person who ordered the game, repository, data, tools, machine, rules) and then your brief, ${HOME}/${key}.md. The other briefs in that folder tell you what the other owners do at the same time. The person sleeps and has asked us to go on alone, so decide for yourself and write down why. Do the work described there completely, in your own git worktree on the branch round6-${key} made from claude/gallant-galileo-egxsnh, and return the report. Commit after every finished step.`,
    { label: `own:${key}`, phase: 'Own', schema: REPORT, isolation: 'worktree' }),
  (report, key) => agent(`You doubt the work on the area "${key}" of the game Pamacs (sixth round). Read ${HOME}/common.md (rules, tools, machine) and the brief ${HOME}/${key}.md. The owner has finished on the branch round6-${key}; this is the report: ${JSON.stringify(report)}. ` +
    `Make the branch round6-${key}-checked from round6-${key} in your own worktree. Your task is to find what is wrong with it, not to praise it. ${DOUBT[key]} Put right what you can within the brief (find the cause, repair the rule and not the single case, repeat the count on the kept half and on your own sample), commit, and return one final report in the same form that takes the place of the owner's: all faults with their state now, your own numbers beside the owner's, and the exact commands for the lead. Keep working files in ${S}/r6/${key}/check. Everything heavy goes through ${S}/bin/turn.`,
    { label: `doubt:${key}`, phase: 'Doubt', schema: REPORT, isolation: 'worktree' })
    .then(checked => ({ owner: report, checked })))
return { roofs: reports[0], yards: reports[1] }