// Search for streets and places.  Accents are optional: "andrassy" finds Andrássy út, "őrs" and "ors" find Örs vezér tere.

export const fold = (s) => s.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase().replace(/[^a-z0-9]+/g, ' ').trim();

// entries: [{name, also: [other names], weight, ...}]; a larger weight comes first among equal matches
export function searchIndex(entries) { return entries.map((e) => ({ e, keys: [e.name, ...(e.also ?? [])].map((n) => ' ' + fold(n)) })); }

// How well one name fits: the whole name, its beginning, the beginning of a word, somewhere; 0 = not at all.
function fit(key, q) {
  if (key === ' ' + q) return 5;
  if (key.startsWith(' ' + q)) return 4 - Math.min(0.9, (key.length - q.length) / 40);
  const at = key.indexOf(' ' + q); if (at >= 0) return 3 - Math.min(0.9, at / 40);
  return q.length > 2 && key.includes(q) ? 1 : 0;
}

export function search(index, query, limit = 8) {
  const q = fold(query), words = q.split(' '), found = []; if (!q) return [];
  for (const { e, keys } of index) {
    let best = 0;
    for (const k of keys) { let s = fit(k, q); if (!s && words.length > 1 && words.every((w) => k.includes(' ' + w))) s = 2; if (s > best) best = s; }
    if (best) found.push([best + (e.weight ?? 0), e]);
  }
  return found.sort((a, b) => b[0] - a[0] || (a[1].name < b[1].name ? -1 : 1)).slice(0, limit).map((f) => f[1]);
}
