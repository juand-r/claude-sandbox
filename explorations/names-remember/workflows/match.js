export const meta = {
  name: 'match-words-to-land',
  description: 'Readers match coded place-name words to meanings using only numbers about the land',
  phases: [{ title: 'Match', detail: 'one reader per sheet' }],
}
// args: [{ sheet: 's1', path: '/abs/path/sheet.md', n: 57 }, ...]
const SCHEMA = {
  type: 'object', required: ['assignment', 'reasoning'],
  properties: {
    assignment: { type: 'array', items: { type: 'object', required: ['code', 'meaning'],
      properties: { code: { type: 'string' }, meaning: { type: 'string', description: 'copied exactly from the list' } } } },
    reasoning: { type: 'string', description: 'the main clues used, at most 200 words' },
  },
}
phase('Match')
return await parallel(args.map(a => async () => {
  const ask = extra => agent(
    `Read the file ${a.path} with the Read tool. It holds a table of ${a.n} coded words and a list of ${a.n} meanings. ` +
    `Work out which word most likely has which meaning, from the numbers alone: think about where hills, marshes, fords, woods, churches or forts would sit in a landscape, ` +
    `what would stand near them, and which columns should be high or low. The language is not named, and nothing can be learned from the codes or from the order of rows. ` +
    `Assign every code exactly one meaning, and use every meaning exactly as often as it is listed. Start with the strongest signals, then fill in the rest by the best remaining fit. ` +
    `Do not open any other file, do not search the disk or the web, and do not run any program.${extra}`,
    { label: `match:${a.sheet}`, phase: 'Match', schema: SCHEMA })
  let r = await ask('')
  const ok = r && new Set(r.assignment.map(x => x.code)).size === a.n
  if (!ok) { log(`${a.sheet}: incomplete assignment, asking again`); r = await ask(' An earlier attempt did not cover every code; check that all are there.') }
  return { sheet: a.sheet, ...r }
}))
