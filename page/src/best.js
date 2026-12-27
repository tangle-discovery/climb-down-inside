// The pieces with the best stories, one at a time: a small ring on the piece itself, with its name beside it, while nobody is asking anything. The place is found by looking: a ring only ever stands on something you can see.
import { corners } from './motion.js';
export function makeBest(ui, V, m, move, S, ask, data) {
  const el = ui.querySelector('#best'), rows = (data.notes || []).filter(r => r.best), told = new Set(), B = { hit: null }; let all = null, now = null, rest = null, t = 0, beat = 0, turn = 0, quiet = 0;
  const find = () => { const L = []; for (const id of m.ids?.() || []) { const r = ask.row(id); if (!rows.includes(r)) continue; for (let u = 0; u <= 16; u++) { const b = u ? m.boxOf(id, u) : null; if (b) L.push({ id, r, u, b: corners(b) }); } if (!L.some(q => q.id === id)) { const b = m.boxOf(id); if (b) L.push({ id, r, u: null, b: corners(b) }); } } return L; };
  const free = (x, y) => { const W = innerWidth, H = innerHeight, tall = W < H; return x > 34 && x < W - (tall ? 60 : 170) && y > (tall ? 130 : 70) && y < H - (tall ? 210 : 150); };
  const drop = () => { now = B.hit = null; el.classList.remove('on'); };
  B.near = (x, y) => { if (!now) return null; const p = m.project(move.at(now.move, now.unit, S.th, rest)); return Math.hypot(p.x - x, p.y - y) < 34 ? now : null; };
  B.done = id => { const r = ask.row(id); if (r?.best) told.add(r); if (now) drop(); quiet = -2; };
  el.addEventListener('click', () => { const h = now; if (!h) return; B.done(h.id); ask.touch(h); });
  B.update = (dt, busy) => { if (busy || !rows.length) { quiet = 0; if (now) drop(); return; } if ((quiet += dt) < 1.6) return;
    if (now) { t += dt; const p = m.project(move.at(now.move, now.unit, S.th, rest)), left = p.x > innerWidth * .56; el.style.transform = `translate(${p.x.toFixed(1)}px,${p.y.toFixed(1)}px)`; el.classList.toggle('left', left); if ((beat += dt) > .5) { beat = 0; if (t > 9 || !p.visible || !free(p.x, p.y) || m.pick(p.x, p.y)?.id !== now.id) { drop(); quiet = .4; } } return; }
    if ((beat += dt) < .12) return; beat = 0; all ||= find(); if (!all.length) return;
    // a chance point inside where the next one ought to be: seen there or not
    const fresh = all.filter(q => !told.has(q.r) && q.r !== B.last), L = fresh.length ? fresh : all.filter(q => q.r !== B.last); if (!L.length) return; for (let k = 0; k < 24; k++) { const q = L[turn++ % L.length]; let x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9, ok = true; for (let i = 0; i < 8; i++) { const p = m.project([0, 1, 2].map(a => q.b[i >> a & 1][a])); if (!(p.depth > 100)) ok = false; x0 = Math.min(x0, p.x); x1 = Math.max(x1, p.x); y0 = Math.min(y0, p.y); y1 = Math.max(y1, p.y); }
      if (!ok || x1 - x0 < 8 || x1 < 0 || y1 < 0 || x0 > innerWidth || y0 > innerHeight) continue; const x = x0 + (x1 - x0) * (.2 + .6 * Math.random()), y = y0 + (y1 - y0) * (.2 + .6 * Math.random()); if (!free(x, y)) continue; const h = m.pick(x, y); if (!h || ask.row(h.id) !== q.r) return;
      now = B.hit = h; B.last = q.r; rest = move.at(h.move, h.unit, S.th, h.point, true); t = 0; el.querySelector('b').textContent = q.r.name; const p = m.project(h.point); el.style.transform = `translate(${p.x}px,${p.y}px)`; el.classList.toggle('left', p.x > innerWidth * .56); el.classList.add('on'); return; } };
  return B;
}
