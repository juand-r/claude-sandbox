export const meta = {
  name: 'blind-ring-raters',
  description: 'Independent raters mark circular earthworks on coded relief pictures',
  phases: [{ title: 'Rate', detail: 'one agent per folder of pictures' }],
}
const SCHEMA = {
  type: 'object', required: ['ratings'],
  properties: { ratings: { type: 'array', items: {
    type: 'object', required: ['image', 'marks'],
    properties: {
      image: { type: 'string', description: 'file name exactly as in the folder' },
      marks: { type: 'array', items: {
        type: 'object', required: ['x', 'y', 'diameter', 'confidence', 'shape'],
        properties: { x: { type: 'number' }, y: { type: 'number' }, diameter: { type: 'number' },
          confidence: { type: 'number' }, shape: { type: 'string', description: 'a few words: what is visible' } } } },
    } } } },
}
// args: either full batches, or {base, folders, n} when every folder holds the same number of pictures
const batches = Array.isArray(args) ? args : args.folders.map(f => ({ folder: `${args.base}/${f}`, n: args.n }))
phase('Rate')
const run = (b, note) => agent(
  `First read ${b.folder}/instructions.md with the Read tool and follow it exactly. The pictures are the ${b.n} PNG files in the folder ${b.folder}/ (list it once to get the names). ` +
  `Look at every one of them with the Read tool. Return one entry for each of the ${b.n} files, using the exact file name, with an empty list of marks where there is nothing.${note}`,
  { label: `rate:${b.folder.split('/').pop()}`, phase: 'Rate', schema: SCHEMA })
return await parallel(batches.map(b => async () => {
  let r = await run(b, '')
  const count = r ? new Set(r.ratings.map(x => x.image)).size : 0
  if (count < b.n) {
    log(`${b.folder.split('/').pop()}: ${count} of ${b.n} rated, asking again`)
    r = await run(b, ' An earlier attempt left some files out; make sure that every file has an entry.')
  }
  // the ratings themselves are in the run's journal.jsonl; return only what is needed to check the run
  return { folder: b.folder.split('/').pop(), pictures: b.n, rated: r ? new Set(r.ratings.map(x => x.image)).size : 0 }
}))
