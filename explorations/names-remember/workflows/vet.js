export const meta = {
  name: 'vet-detections',
  description: 'Independent raters judge coded places on contact sheets',
  phases: [{ title: 'Vet', detail: 'one agent per folder of sheets' }],
}
const KINDS = ['ring', 'platform', 'arc', 'knoll_or_hollow', 'modern', 'field_edge', 'nothing']
const SCHEMA = {
  type: 'object', required: ['places'],
  properties: { places: { type: 'array', items: {
    type: 'object', required: ['code', 'score', 'kind', 'diameter'],
    properties: { code: { type: 'string' }, score: { type: 'number', minimum: 0, maximum: 100 }, kind: { type: 'string', enum: KINDS }, diameter: { type: 'number' } } } } },
}
// args: {base, folders: [[name, sheets, places], ...]}
const batches = args.folders.map(([f, sheets, n]) => ({ folder: `${args.base}/${f}`, sheets, n }))
phase('Vet')
const run = (b, note) => agent(
  `First read ${b.folder}/instructions.md with the Read tool and follow it exactly. The sheets are the ${b.sheets} PNG files in the folder ${b.folder}/ (list it once to get the names). ` +
  `Look at every one of them with the Read tool. Return one entry for each of the ${b.n} places on them.${note}`,
  { label: `vet:${b.folder.split('/').pop()}`, phase: 'Vet', schema: SCHEMA })
return await parallel(batches.map(b => async () => {
  let r = await run(b, '')
  const count = r ? new Set(r.places.map(x => x.code)).size : 0
  if (count < b.n) {
    log(`${b.folder.split('/').pop()}: ${count} of ${b.n} judged, asking again`)
    r = await run(b, ' An earlier attempt left some places out; make sure that every code has an entry.')
  }
  return { folder: b.folder.split('/').pop(), places: b.n, judged: r ? new Set(r.places.map(x => x.code)).size : 0 }
}))
