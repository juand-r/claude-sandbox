// Runs in the page (page.evaluate): everything that carries text, with the paper it stands on, and what is wrong with it: cut off, one on top of the other,
// letters below 12 pixels, and with `fingers` things to press that are smaller than 44 pixels.  Used by ui_pages.mjs (the pages alone) and play_page.mjs (the real game).
export function survey(fingers = false) {
  const seen = (e) => { for (let x = e; x && x !== document.documentElement; x = x.parentElement) { const s = getComputedStyle(x); if (s.visibility === 'hidden' || s.display === 'none' || +s.opacity < 0.06) return false; } return true; };
  const W = innerWidth, H = innerHeight, box = (r) => [r.left, r.top, r.right, r.bottom], out = { texts: [], cut: [], blocks: [], size: [W, H] }, root = document.getElementById('ui');
  const covered = document.getElementById('trouble') ?? document.querySelector('.page:not([hidden]):not(#map):not(#photo)');        // an open page: what lies behind it does not count
  const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
  for (let n; (n = walker.nextNode());) {
    const s = n.textContent.trim(), e = n.parentElement; if (!s || e.closest('svg, noscript') || !seen(e) || covered && !covered.contains(e) && !e.closest('#notes')) continue;
    const range = document.createRange(); range.selectNodeContents(n); const c = getComputedStyle(e), holder = e.closest('.leaf, .index, .found, #places ul, .sheet, #bar.small'), rects = [...range.getClientRects()].filter((r) => r.width > 1);
    const clip = holder?.getBoundingClientRect(), hidden = (r) => clip && (r.bottom > clip.bottom + 1 || r.top < clip.top - 1);
    const paper = e.closest('.strip, .plate, .count, .hints, .combo, .thirteen li, .slip, .menu, .tool, .pad, .ticket, .book, .sheet, .print, #bar, .mark span, kbd')?.getBoundingClientRect();
    for (const r of rects) {
      if (hidden(r)) { if (r.right > clip.right + 1) out.cut.push([s, 'wider than its page']); continue; }
      if (r.left < -0.5 || r.top < -0.5 || r.right > W + 0.5 || r.bottom > H + 0.5) out.cut.push([s, 'outside of the window', box(r).map(Math.round)]);
      else if (paper && (r.left < paper.left - 1 || r.right > paper.right + 1 || r.top < paper.top - 3 || r.bottom > paper.bottom + 3)) out.cut.push([s, 'outside of its paper', box(r).map(Math.round), box(paper).map(Math.round)]);
      out.texts.push({ s: s.slice(0, 40), color: c.webkitTextFillColor || c.color, box: box(r), size: parseFloat(c.fontSize) });
    }
  }
  for (const i of root.querySelectorAll('input[type=search]')) if (seen(i)) out.texts.push({ s: i.value || i.placeholder, color: i.value ? getComputedStyle(i).color : getComputedStyle(i, '::placeholder').color, box: box(i.getBoundingClientRect()), size: 16, input: true });
  const solid = '#title .word, #title .line, .ticket, #load, #foot, .dial, .task, .score .strip, .pot, .menu, .rate, .plate.in, .said, .hints, .combo, .mark b, #bar, #tag, .pad, .cartouche, .tools, .shut, .tip, .source, .panel, .print, .slip, .ruler .hour, .ruler .sun span, .stick';
  const list = [...root.querySelectorAll(solid)].filter((e) => seen(e) && e.getClientRects().length && (!covered || covered.contains(e) || e.closest('#notes')));
  for (let a = 0; a < list.length; a++) for (let b = a + 1; b < list.length; b++) {
    if (list[a].contains(list[b]) || list[b].contains(list[a])) continue; const p = list[a].getBoundingClientRect(), q = list[b].getBoundingClientRect(); if (list[a].matches('.pad') && list[b].matches('.pad') && Math.hypot(p.x + p.width / 2 - q.x - q.width / 2, p.y + p.height / 2 - q.y - q.height / 2) > (p.width + q.width) / 2) continue; const x = Math.min(p.right, q.right) - Math.max(p.left, q.left), y = Math.min(p.bottom, q.bottom) - Math.max(p.top, q.top);
    const name = (e) => (e.id ? '#' + e.id : '.' + [...e.classList].join('.')) + ' "' + e.textContent.trim().slice(0, 18) + '"'; if (x > 1.5 && y > 1.5) out.blocks.push(`${name(list[a])} and ${name(list[b])} overlap by ${Math.round(x)} x ${Math.round(y)}`);
  }
  // What a finger must hit, with the area that really takes it: a label belongs to its input, a mask or a padding counts, a neighbour on top does not.
  const least = 44, small = 12, hit = []; for (const e of fingers ? root.querySelectorAll('button, a[href], .radio label, input[type=range], input[type=search]') : []) {
    if (!seen(e) || covered && !covered.contains(e) && !e.closest('#notes')) continue; const r = e.getBoundingClientRect(); if (!r.width || r.top < 0 || r.bottom > H || e.closest('.leaf, .index, .found, #places ul, .sheet, #bar.small')?.getBoundingClientRect().bottom < r.bottom) continue;
    const x = (r.left + r.right) / 2, y = (r.top + r.bottom) / 2, mine = (px, py) => { const t = document.elementFromPoint(px, py); return !!t && (t === e || e.contains(t) || t.contains(e) && t.matches('label')); }; if (!mine(x, y)) { hit.push([e, 'lies under something else']); continue; }
    let up = 0, down = 0, left = 0, right = 0; while (up < 30 && mine(x, y - up - 1)) up++; while (down < 30 && mine(x, y + down + 1)) down++; while (left < 30 && mine(x - left - 1, y)) left++; while (right < 30 && mine(x + right + 1, y)) right++;
    if (left + right < least - 2 || up + down < least - 2) hit.push([e, `takes a finger on ${left + right >= 60 ? 'more than 60' : left + right + 1} x ${up + down >= 60 ? 'more than 60' : up + down + 1} pixels`]);
  }
  const label = (e) => (e.getAttribute('aria-label') ?? e.textContent.trim() ?? '').slice(0, 24) || e.className || e.id;
  out.complaints = [...out.cut.map((c) => 'cut | ' + c.map((v) => (typeof v === 'string' ? v : JSON.stringify(v))).join(' | ')), ...out.blocks.map((b) => 'overlap | ' + b), ...new Set(out.texts.filter((t) => t.size < small).map((t) => `small | ${t.size.toFixed(1)} px | ${t.s}`)), ...hit.map(([e, why]) => `finger | ${label(e)} | ${why}`)];
  return out;
}

