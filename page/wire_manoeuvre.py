#!/usr/bin/env python3
"""wire_manoeuvre.py PAGE_DIR : wires page/src/manoeuvre.js (STOP, ASTERN, starting air) into a COPY of the page. Half done, not used by the build.
Each line of a shared file is found by its exact text, so a neighbour's change is noticed and not overwritten.
Before the build, engine.json of the copy needs: param.py set manoeuvre.doors_shut_min 20 min published "OPS11 0460-1, printed p. 81" none"""
import sys; from pathlib import Path
src = Path(sys.argv[1]) / 'src'
def edit(name, *pairs):
    f = src / name; s = f.read_text()
    for a, b in pairs:
        if s.count(a) != 1: sys.exit(f'{name}: found {s.count(a)} times: {a[:90]}')
        s = s.replace(a, b)
    f.write_text(s)
edit('state.js',
 ("cut: new Set(), hours: 0,", "cut: new Set(), lit: new Uint8Array(n).fill(1), dir: 1, hours: 0,"),
 ("    const c = S.cut.size ? 1 : 0, one = r =>", "    const c = S.cut.size || cutCyl ? 1 : 0, one = r =>"),
 ("  S.travel = d =>", "  // no fire in it: cut by hand, or not lit again since the last STOP. And the angle its cycle has reached, counted the way the shaft turns\n  S.dead = i => S.cut.has(i) || !S.lit[i]; S.turn = i => S.dir < 0 ? (360 - S.deg[i]) % 360 : S.deg[i];\n  S.travel = d =>"))
edit('faults.js', ("let want = cut ? c : m;", "let want = cut || S.dead(i) ? c : m;"))
edit('view.js',
 ("V.want = want; if (V.forceSlow)", "want = S.man ? S.man.slow(want) : want; V.want = want; if (V.forceSlow)"),
 ("V.film = settle && ", "V.film = settle && !S.man?.on && "))
edit('main.js',
 ("import { makeMate } from './mate.js';", "import { makeMate } from './mate.js';\nimport { makeOrders } from './manoeuvre.js';"),
 ("  const mate = makeMate(S, R);", "  try { S.man = makeOrders(S, R, V, ui, data); } catch (e) { console.error('orders', e); }\n  const mate = makeMate(S, R);"),
 ("cut: [...S.cut].map(c => c + 1), faults: S.faults.sound", "cut: S.X.map((_, i) => i + 1).filter(c => S.dead(c - 1)), air: S.man?.on ? S.X.map((_, i) => i + 1).filter(c => S.man.air[c - 1] > .5) : null, faults: S.faults.sound"),
 ("const d = S.deg[i], off = S.cut.has(i), k = i * 4,", "const d = S.turn(i), off = S.dead(i), k = i * 4,"),
 ("bay[k + 2] = d * Math.PI / 180;", "bay[k + 2] = S.deg[i] * Math.PI / 180;"),
 ("gc[k + 3] = Math.min(1, live * 1.1);", "gc[k + 3] = Math.min(1, live * 1.1); const air = S.man?.air[i] || 0; if (air > .01) { gc[k] = .16 * air; gc[k + 1] = .22 * air; gc[k + 2] = .28 * air; gc[k + 3] = .5 * air; }"),
 ("&& !V.hold && !V.latch) { first = true;", "&& !V.hold && !V.latch && !S.man?.on) { first = true;"))
edit('signs.js',
 ("const R = w / 2, n = orders.length, a0 = -2.25, a1 = 2.25, st = (a1 - a0) / n; g.translate(R, R);", "const R = w / 2; g.translate(R, R);"),
 ("const a = a0 + st * i - Math.PI / 2; g.beginPath(); g.moveTo(0, 0); g.arc(0, 0, R * .97, a, a + st);", "const a = o.a - o.w - Math.PI / 2, st = 2 * o.w, back = o.load < 0, dark = o.past || back; g.beginPath(); g.moveTo(0, 0); g.arc(0, 0, R * .97, a, a + st);"),
 ("g.fillStyle = o.past ? '#7d1a10' : i % 2 ? '#e4dfcf' : '#d3cdb9';", "g.fillStyle = o.past ? '#7d1a10' : back ? i % 2 ? '#1c2f27' : '#263d33' : !o.load ? '#c9a24a' : i % 2 ? '#e4dfcf' : '#d3cdb9';"),
 ("g.rotate(a0 + st * (i + .5));", "g.rotate(o.a);"),
 ("g.fillStyle = o.past ? '#f1e7cf' : '#141412';", "g.fillStyle = dark ? '#f1e7cf' : '#141412';"),
 ("const L = o.name.split(' '); g.font = F(L.some(t => t.length > 5) ? 34 : 40); L.forEach((t, k) => g.fillText(t.toUpperCase(), 0, (k - (L.length - 1) / 2) * 38));", "const L = (o.face || o.name).split(' '); g.font = F(!o.load ? 48 : L.some(t => t.length > 5) ? 27 : 34); L.forEach((t, k) => g.fillText(t.toUpperCase(), 0, (k - (L.length - 1) / 2) * 34));"),
 ("g.fillStyle = '#d8cda8'; g.font = F(30); g.fillText('ENGINE', 0, R * .62 + 20); g.font = F(25); g.fillText('ORDERS', 0, R * .62 + 52); });",
  "g.fillStyle = '#d8cda8'; const ring = (t, a, k, px) => { g.font = F(px); const W = [...t].map(c => g.measureText(c).width + 2), all = W.reduce((p, q) => p + q, 0) / (R * k); let b = a - all / 2; [...t].forEach((c, i) => { const h = W[i] / (R * k); g.save(); g.rotate(b + h / 2); g.translate(0, -R * k); g.fillText(c, 0, 0); g.restore(); b += h; }); }; ring('AHEAD', 1.0, .31, 32); ring('ASTERN', -1.0, .31, 32); g.save(); g.rotate(-2.52); g.translate(0, -R * .72); g.rotate(Math.PI); g.font = F(27); g.fillText('ENGINE', 0, -16); g.fillText('ORDERS', 0, 16); g.restore(); });\n  // pressure of the starting air: 30 bar full, red below the maker's alarm\n  slot('air', 176, 176, (g, w) => { const R = w / 2, A = -2.36, at = b => A + b / 30 * -2 * A - Math.PI / 2; g.translate(R, R); g.fillStyle = '#e8e2d0'; g.beginPath(); g.arc(0, 0, R, 0, 7); g.fill(); g.strokeStyle = '#a3200f'; g.lineWidth = 13; g.beginPath(); g.arc(0, 0, R * .84, at(0), at(12)); g.stroke(); g.strokeStyle = '#141412'; mid(); g.fillStyle = '#141412'; g.font = F(25); for (let b = 0; b <= 30; b += 5) { const a = at(b), c = Math.cos(a), s = Math.sin(a); g.lineWidth = b % 10 ? 3 : 5; g.beginPath(); g.moveTo(c * R * .92, s * R * .92); g.lineTo(c * R * .74, s * R * .74); g.stroke(); if (b % 10 === 0) g.fillText(b, c * R * .52, s * R * .52); } g.font = F(20); g.fillText('START AIR', 0, R * .50); g.font = F(17); g.fillText('BAR', 0, R * .74); });"))
edit('ui.js',
 ("export const ORDERS = [\n", "// A real telegraph has STOP on top, ahead on one side and astern on the other. Astern goes no further than the maker's full manoeuvring load.\nexport const ORDERS = [\n  { name: 'Full astern', face: 'Full', load: -.35 }, { name: 'Half astern', face: 'Half', load: -.25 }, { name: 'Slow astern', face: 'Slow', load: -.15 }, { name: 'Stop', load: 0 },\n"),
 ("const A0 = -2.25, STEP = 4.5 / ORDERS.length, ang = i => A0 + STEP * (i + .5), clamp", "{ let up = .25, down = -.25; for (const o of ORDERS) if (!o.load) { o.a = 0; o.w = .25; } else if (o.load > 0) { o.w = .182; o.a = up + o.w; up += 2 * o.w; } for (const o of [...ORDERS].reverse()) if (o.load < 0) { o.w = .23; o.a = down - o.w; down -= 2 * o.w; } }   // radians from upright\nexport const START = ORDERS.findIndex(o => o.name === 'Full rating'); const ang = i => ORDERS[i].a, LOW = ORDERS[0].a - ORDERS[0].w, HIGH = ORDERS.at(-1).a + ORDERS.at(-1).w, clamp"),
 ("let order = 5, hand = ang(5),", "let order = START, hand = ang(START),"),
 ("const o = ORDERS[order]; S.setLoad(o.load); tel.setAttribute('aria-valuenow', order); tel.setAttribute('aria-valuetext', `${o.name}, ${turns()} turns a minute, ${kW()} kilowatts`); S.reshake(); S.onorder?.(o); };", "const o = ORDERS[order]; if (!S.man?.give(o)) { S.setLoad(o.load); S.reshake(); } tel.setAttribute('aria-valuenow', order); tel.setAttribute('aria-valuetext', o.load > 0 ? `${o.name}, ${turns()} turns a minute, ${kW()} kilowatts` : o.name); S.onorder?.(o); };"),
 ("order_(5);", "order_(START);"),
 ("let still = 0, mid = [0, 0]; tel.addEventListener('pointerdown', e => {", "let still = 0, mid = [0, 0], finger = null; tel.addEventListener('pointerdown', e => { finger = null;"),
 ("if (Math.abs(a - hand) > 3.3) a = -Math.sign(a) * 3; hand = clamp(a, A0 + .1, -A0 - .1); const i = clamp(Math.floor((hand - A0) / STEP), 0, ORDERS.length - 1);", "if (finger === null) { if (a < (LOW + HIGH) / 2 - Math.PI) a += 2 * Math.PI; } else { while (a - finger > Math.PI) a -= 2 * Math.PI; while (a - finger < -Math.PI) a += 2 * Math.PI; } finger = a; hand = clamp(a, LOW + .1, HIGH - .1); let i = ORDERS.findIndex(o => Math.abs(hand - o.a) <= o.w); if (i < 0) i = order;"),
 ("if (tel.drag && still === order) {", "if (tel.drag && still === order && S.man?.on) S.man.note(); else if (tel.drag && still === order) {"),
 ("talk.update(dt, busy); S.faults?.update?.(dt, busy || !!word);", "const man = !!S.man?.on; talk.update(dt, busy || man); S.faults?.update?.(dt, busy || !!word || man);"),
 ("&& !V.run && !told)", "&& !V.run && !told && !S.man?.on)"),
 ("put(R.standCnt.value, cx, cy, cw * px / .172, .10);", "put(R.standCnt.value, cx, cy, cw * px / .172, .10); S.man?.put(dt, put, cx, cy, cw, tall, px);"),
 ("    time.style.transform = `translateY(${dip * (tall ? 78 : 10)}px)`; const sl =", "    time.style.transform = `translateY(${dip * (tall ? 78 : 10)}px)`; const ship = S.man?.clock; if (ship) { time.classList.add('on'); if (time.textContent !== ship) time.textContent = ship; return; } const sl ="))
print('wired')
