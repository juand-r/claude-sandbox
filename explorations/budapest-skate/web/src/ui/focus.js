// Arrow keys and the gamepad move the focus between buttons, by where these are on the page.

const SEEK = 'button:not([disabled]), input:not([disabled]), select, a[href], [tabindex="0"]';
export const reachable = (root) => [...root.querySelectorAll(SEEK)].filter((e) => e.tabIndex >= 0 && e.getClientRects().length && !e.closest('[inert], [hidden]'));

// Index of the box to go to from `from` in the direction [x, y], or -1.  Boxes: {left, right, top, bottom}.
// What lies straight ahead wins; what lies aside counts three times its distance.
export function nextBox(boxes, from, [dx, dy]) {
  const a = boxes[from], mid = (b) => [(b.left + b.right) / 2, (b.top + b.bottom) / 2], [ax, ay] = mid(a); let best = -1, least = Infinity;
  boxes.forEach((b, i) => {
    if (i === from) return;
    const [bx, by] = mid(b), ahead = dx ? (bx - ax) * dx : (by - ay) * dy, gap = dx ? Math.max(0, dx > 0 ? b.left - a.right : a.left - b.right) : Math.max(0, dy > 0 ? b.top - a.bottom : a.top - b.bottom);
    if (ahead < 2 || (dx ? dx > 0 ? b.right <= a.right : b.left >= a.left : dy > 0 ? b.bottom <= a.bottom : b.top >= a.top)) return;
    const aside = dx ? Math.max(0, b.top - a.bottom, a.top - b.bottom) + Math.abs(by - ay) * 0.25 : Math.max(0, b.left - a.right, a.left - b.right) + Math.abs(bx - ax) * 0.25;
    const cost = gap + aside * 3; if (cost < least) { least = cost; best = i; }
  });
  return best;
}

export function moveFocus(root, dir) {
  const list = reachable(root), at = list.indexOf(document.activeElement); if (!list.length) return;
  if (at < 0) { list[0].focus(); return; }
  const n = nextBox(list.map((e) => e.getBoundingClientRect()), at, dir); if (n >= 0) { list[n].focus(); list[n].scrollIntoView({ block: 'nearest' }); }
}

// A slider under the focus takes left and right for itself.
export function nudge(e, sign) {
  if (!e?.matches?.('input[type=range]')) return false;
  const step = (e.max - e.min) / 24; e.value = +e.value + sign * Math.max(step, +e.step || 0); e.dispatchEvent(new Event('input', { bubbles: true })); return true;
}
