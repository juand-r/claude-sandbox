export const meta = {
  name: 'budapest-round-six',
  description: 'Repair round for version 6: map crash, memory on tablets, false walls, true places of shops, rooms behind windows, ground, houses, street life, checks',
  phases: [
    { title: 'Look and repair', detail: 'one owner per area, six at a time, each in an own branch' },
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
    verdict: { type: 'string', description: 'plain words: how good is this area now, seen with the eyes of someone who knows Budapest and plays on a large tablet; what still gives it away; what was not checked' },
    lead_must: { type: 'array', items: { type: 'string' }, description: 'commands the lead must run after merging (packing steps with arguments), in order, with the expected output' },
    look_at: { type: 'array', items: { type: 'string' }, description: 'five to ten places (--at --look --hour --tier) at which the lead can see the result after packing, with what should be seen there' },
    numbers: { type: 'string', description: 'cost before and after: draws, triangles, MB, bytes in the packed game; and how measured' },
    advice: { type: 'string', description: 'likely merge conflicts, files of other areas that were changed, what to do next' },
  },
  required: ['branch', 'commit', 'faults', 'verdict', 'lead_must', 'look_at', 'numbers', 'advice'],
}
const HOME = '/home/user/claude-sandbox/explorations/budapest-skate/docs/handover/round6'
const AREAS = ['map', 'memory', 'river', 'places', 'rooms', 'ground', 'houses', 'checks', 'street']
const AT_A_TIME = 6

phase('Look and repair')
log(`${AREAS.length} areas, ${AT_A_TIME} at a time: ${AREAS.join(', ')}`)
const out = {}, queue = [...AREAS]
await parallel(Array.from({ length: AT_A_TIME }, () => async () => {
  while (queue.length) {
    const key = queue.shift()
    const report = await agent(`You own the area "${key}" in the sixth round of work on the game Pamacs. Read ${HOME}/common.md first (what everybody has to know: the wish of the person who ordered the game, repository, data, tools, machine, rules) and then your brief, ${HOME}/${key}.md. The other briefs in that folder tell you what the other owners do at the same time. Do the work described there completely, in your own git worktree on the branch round6-${key} made from claude/gallant-galileo-egxsnh, and return the report.`,
      { label: `own:${key}`, phase: 'Look and repair', schema: REPORT, isolation: 'worktree' })
    out[key] = report; log(`${key}: ${report ? report.faults.filter((f) => f.state === 'repaired').length + ' of ' + report.faults.length + ' faults repaired' : 'no report'}`)
  }
}))
return out
