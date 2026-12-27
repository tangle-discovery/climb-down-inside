// Where you stand. Up and down is the ladder, sideways is the row of bays, holding still slows time.
const lerp = (a, b, f) => a + (b - a) * f, sm = f => f * f * (3 - 2 * f), clamp = (x, a, b) => Math.min(b, Math.max(a, x));
import { makeRide } from './ride.js';
export function makeView(S, R, data) {
  const H = S.H, el = document.getElementById('stage'), n = S.n;
  const V = { c: 0, w: (data.poster?.bay || 5) - 1, cT: 0, wT: (data.poster?.bay || 5) - 1, bay: 0, hold: false, latch: false, slowNow: 1 / 200, film: false, quiet: 0, lookX: 0, lookY: 0, lx: 0, ly: 0, moved: false, factor: 1 };
  const xAt = w => { w = clamp(w, 0, n - 1); const i = Math.min(n - 2, Math.floor(w)); return lerp(S.X[i], S.X[i + 1], w - i); };
  const calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
  // rooms from the top, for a wide glass and a tall one: the eye, what it looks at (x from the middle of the bay), the opening angle and where the engine is cut in front of you.
  // you never stand square to a cylinder: turned by a third, a little low, so the cut has thickness and the next bays stand behind at other heights
  const at = (x, y, z, tx, ty, fov) => ({ x, y, z, tx, ty, fov }), top = H.cover_top, crown = H.crown_rim_tdc, port = H.port_top, pin = H.crosshead_pin_tdc;
  const WIDE = [at(-1.45, top + .75, 2.55, .22, top + .05, 52), at(-.95, crown + .42, 2.35, .35, crown - .08, 46), at(-1.25, port - .75, 1.95, .12, port - .05, 54), at(-1.50, 2.15, 3.60, .15, 2.72, 50), at(-2.05, 2.30, 4.10, .55, .10, 58)];
  const TALL = [at(-.95, top + .75, 2.95, .10, top - .10, 60), at(-.75, crown + .42, 2.25, .12, crown - .08, 50), at(-.80, port - .85, 2.25, .04, port - .15, 62), at(-1.05, 2.38, 3.40, .05, 2.76, 72), at(-1.20, 1.60, 3.90, .10, .25, 74)];
  V.rooms = WIDE.length; V.WIDE = WIDE; V.TALL = TALL; const aft = () => S.tunnel && V.cT > 4.5 ? -1 : 0, bend = (f, pts) => { const i = Math.min(pts.length - 2, Math.floor(f * (pts.length - 1))), t = f * (pts.length - 1) - i, a = pts[Math.max(0, i - 1)], b = pts[i], c = pts[i + 1], d = pts[Math.min(pts.length - 1, i + 2)]; return b.map((q, k) => q + .5 * t * (c[k] - a[k] + t * (2 * a[k] - 5 * q + 4 * c[k] - d[k] + t * (3 * (q - c[k]) + d[k] - a[k])))); };
  const wide = () => innerWidth / innerHeight;
  function outside() { const a = wide(), P = a > 1 ? data.poster?.wide : data.poster?.tall; if (P) { const own = P.size[0] / P.size[1], half = Math.tan(P.fov * Math.PI / 360) * (a > own ? own / a : 1); return { position: P.position, target: P.target, fov: Math.atan(half) * 360 / Math.PI }; }
    if (a > 1) return { position: [-3.4, .7, 17.6], target: [8.7, 3.75, 0], fov: 41 };
    return { position: [-3.9, -1.1, 6.6], target: [2.35, 3.6, -.5], fov: 79 }; }
  const p = [0, 0, 0], q = [0, 0, 0];
  V.pose = (c, w) => { const o = outside(), x = xAt(w), tall = wide() < 1, rooms = tall ? TALL : WIDE; let P, T, f;
    const room = k => { const r = rooms[clamp(k, 0, V.rooms - 1)]; return r; };
    const u = clamp(c - 1, 0, V.rooms - 1), i = Math.min(V.rooms - 2, Math.floor(u)), t = sm(u - i), a = room(i), b = room(i + 1), g = k => lerp(a[k], b[k], t);
    V.mateX = x - .84; P = [x + g('x'), g('y'), g('z')]; T = [x + g('tx'), g('ty'), 0]; f = g('fov'); if (V.eye) { const e = V.eye; return [[x + e[0], e[1], e[2]], [x + e[3], e[4], e[5]], e[6]]; }
    if (c < 1) { const e = sm(clamp(c, 0, 1)); P = P.map((v, k) => lerp(o.position[k], v, e)); T = T.map((v, k) => lerp(o.target[k], v, e)); f = lerp(o.fov, f, e); }
    if (w < 0 && S.tunnel) { const e = -w, t = S.tunnel.pose(e, tall), X = S.tunnel.x, door = t.position[2], y = t.position[1];   // over the shaft's end, through the door in the bulkhead, on to the walkway
      T = bend(e, [T, [X.flange - 1.5, .1, .2], [X.bulkhead - 3, .2, door * .7], t.target]); P = bend(e, [P, [X.flange - .3, 1.55, 1.3], [X.bulkhead + 1.5, y + .25, door], t.position]); f = lerp(f, t.fov, e); }
    return [P, T, f]; };
  // time: ordinary, or slowed to suit what the cylinder in front of you is doing
  const ARRIVE = { 1: [-48, 250, 1 / 10], 2: [-52, 130, 1 / 12], 3: [96, 150, 1 / 12], 4: [-30, 400, 1 / 8], 5: [0, 360, 1 / 7] };   // from this angle, for so many degrees, so slowly
  V.room = -1; V.coming = 0;
  const ride = V.ride = makeRide(S, V, calm);
  V.slow = dt => { if (ride.on) return V.want = V.factor = V.slowNow = V.forceSlow || ride.slow(dt); const d = S.deg[V.bay], held = V.hold || V.latch; let want = 1;
    if (V.c < .5 && !held) want = V.moved ? 1 / 12 : 1 / 200; else if (R.soft) want = 1 / 12;   // a machine that draws five pictures a second shows a slowed engine, and the words say so
    if (held) { const e = d > 180 ? d - 360 : d, i0 = S.num('injectionStart') || 1;   // one stroke in about twenty seconds, slowest while the spray lights
      want = e < -75 ? 1 / 6 : e < i0 - 12 ? 1 / 60 : e < i0 - 1 ? 1 / 150 : e < i0 + 2.6 ? 1 / 1000 : e < 27 ? 1 / 180 : e < 106 ? 1 / 55 : e < 140 ? 1 / 90 : e < 205 ? 1 / 35 : 1 / 6; if (S.cut.has(V.bay)) want = 1 / 60; }
    // you step off the ladder just before this cylinder does what the room is for; it goes slowly once, then it lets go
    const at = Math.round(V.c), A = !V.run && V.w > -.3 && Math.abs(V.c - at) < .3 && Math.abs(V.cT - at) < .3 && ARRIVE[at]; if (!A || held) { if (Math.abs(V.c - V.room) > .7) V.room = -1; if (held || V.run) V.coming = 0; }
    else { if (V.room !== at) { V.room = at; V.coming = A[1]; S.turnTo?.(A[0] - d); } if (V.coming > 0) { V.coming -= S.rpm * 6 * dt * V.slowNow; const e = A[0] + A[1] - V.coming; want = Math.min(want, at < 3 && e > -7 && e < 26 ? at === 2 ? 1 / 45 : 1 / 22 : A[2]); } }
    V.want = want; if (V.forceSlow) return V.factor = V.slowNow = V.forceSlow;
    const k = 1 - Math.exp(-dt * (held ? 3.2 : 1.8)); V.slowNow = Math.exp(lerp(Math.log(V.slowNow), Math.log(want), k)); V.factor = V.slowNow; return V.slowNow; };
  // after a cut, one swipe towards the propeller carries you the whole way: along the row, past every crosshead, down a rung and through the bulkhead. A touch stops it.
  V.run = false; V.mayRun = false; const aftRun = w => { if (V.mayRun && S.tunnel && V.c > .7 && w < V.wT - .2) { V.run = true; V.mayRun = false; } }; V.halt = () => { ride.stop(); if (V.run) { V.run = false; V.wT = Math.max(0, Math.round(V.w)); } };
  V.go = (c, w) => { if (w != null && c == null) aftRun(w); if (data.poster?.bay && V.cT < .5 && w != null && !(c > .5)) c = Math.abs(w - V.wT) > .25 ? 1 : c; if (c != null) V.cT = clamp(c, 0, V.rooms); if (w != null) V.wT = clamp(w, aft(), n - 1); if (V.wT < 0 && V.cT < 4.5) V.wT = 0; V.moved = true; };
  // while a full picture is being drawn: has a hand asked for something else?
  V.track = dt => {}; let seenC = 0, seenW = 0; V.busy = () => Math.abs(V.cT - V.c) > .004 || Math.abs(V.wT - V.w) > .004 || V.dragging && !V.hold || (V.settled ? Math.hypot(V.lookX - V.mark[0], V.lookY - V.mark[1]) > .12 : Math.abs(V.lookX - V.lx) + Math.abs(V.lookY - V.ly) > .03);
  V.update = dt => { const U = R.U, cam = R.cam;
    const k = R.soft ? 1 : 1 - Math.exp(-dt * (calm ? 30 : 5)); if (R.soft && !V.dragging) { V.wT = Math.round(V.wT); V.cT = V.cT < .5 ? 0 : Math.max(1, Math.round(V.cT)); } V.c += (V.cT - V.c) * k; V.w += (V.wT - V.w) * k; if (Math.abs(V.cT - V.c) < .002) V.c = V.cT; if (data.poster?.bay && V.c < .8) V.c = .8;   // the closed engine is only ever the painter's picture
    if (Math.abs(V.wT - V.w) < .002) V.w = V.wT; if (!V.dragging) { const r = Math.round(V.wT); V.wT += (r - V.wT) * Math.min(1, dt * 3); if (V.cT > .02) { const q = Math.max(1, Math.round(V.cT)); if (V.cT > .5) V.cT += (q - V.cT) * Math.min(1, dt * 2.2); else V.cT += (0 - V.cT) * Math.min(1, dt * 2.2); } }
    if (V.run) { V.pace += (1.75 - V.pace) * Math.min(1, dt * 1.6); if (V.w > .02) { V.cT = 4; V.wT = V.w = Math.max(0, V.w - V.pace * dt); } else { V.cT = 5; V.wT = Math.abs(V.c - 5) < .25 ? -1 : 0; if (V.w < -.98) V.run = false; } } else V.pace = 0;
    if (ride.on) ride.step(dt); V.bay = clamp(Math.round(V.w), 0, n - 1); // stand still at the crosshead for a second and the eye settles: straight ahead, and the film may come in
    V.quiet = V.busy() ? 0 : V.quiet + dt; const settle = V.canFilm && Math.abs(V.c - 4) < .004 && V.quiet > .9; if (settle !== V.settled) { V.settled = settle; if (settle) V.mark = [V.lookX, V.lookY]; } V.film = settle && Math.hypot(V.lx, V.ly) < .02 && V.slowNow < .3 && V.slowNow > 1 / 45;
    const lX = settle ? 0 : V.lookX, lY = settle ? 0 : V.lookY; V.lx += (lX - V.lx) * Math.min(1, dt * 4); V.ly += (lY - V.ly) * Math.min(1, dt * 4);
    const [P, T, f] = ride.on ? ride.pose(V.pose, wide() < 1) : ride.settle(V.pose(V.c, V.w), dt), inside = clamp(V.c, 0, 1), sway = S.sway(), sk = calm ? 0 : inside;
    if (V.pace && !calm && V.w > 0) P[1] += .016 * Math.abs(Math.sin(V.w * 7.2)) * Math.min(1, V.pace);   // footsteps on the grating
    cam.fov = f; cam.near = .04; cam.far = 90; cam.position.set(P[0] + sway[0] * sk, P[1] + sway[1] * sk, P[2] + sway[2] * sk);
    const lx = V.lx * lerp(.02, .34, inside), ly = V.ly * lerp(.015, .22, inside), dx = T[0] - P[0], dy = T[1] - P[1], dz = T[2] - P[2], yaw = Math.atan2(dx, -dz) + lx, pit = Math.atan2(dy, Math.hypot(dx, dz)) - ly;
    cam.up.set(0, 1, 0); cam.lookAt(cam.position.x + Math.sin(yaw) * Math.cos(pit), cam.position.y + Math.sin(pit), cam.position.z - Math.cos(yaw) * Math.cos(pit)); cam.aspect = innerWidth / innerHeight; cam.updateProjectionMatrix(); cam.updateMatrixWorld();
    // the section is the same plane everywhere; only the light closes round you as you climb into the crankcase
    const close = clamp((V.c - 3.15) / .7, 0, 1); U.uCut.value.x = V.eye?.[7] || 0; U.uCut.value.y = 0;
    U.uCap.value.set(P[0] + .12, P[1] + .10, P[2], lerp(0, .9, inside)); U.uCapDir.value.set(Math.sin(yaw) * Math.cos(pit), Math.sin(pit), -Math.cos(yaw) * Math.cos(pit));
    U.uCamX.value = P[0]; R.light?.({ c: V.c, w: V.w, inside, close });
    R.drops.visible = V.c > 3.2 && V.w > -.3; R.glow.visible = V.c < 3.4; R.gas.visible = V.c < 3.7;
    const half = Math.tan(f * Math.PI / 360) * cam.aspect; if (V.c > .6) { const deep = V.c > 3.7, x = xAt(V.w); R.visible(x - 2.2, x + (deep ? 9 : 5), false, deep ? /^(top|valve)/ : V.c < 2.4 ? /^(frame|side|throw|journal|rod)/ : null, V.bay); } else R.visible(-99, 99, true, V.c < .5 ? /^(grates|gallery|ladder|rail|numbers|phone_sign)/ : null);
  };
  // hands. A finger either climbs or walks, never both, and every swipe counts, however short and quick: at least one storey, one bay
  let id = null, x0 = 0, y0 = 0, t0 = 0, c0 = 0, w0 = 0, timer = 0, moved = false, axis = '';
  const far = q => Math.max(1, Math.round(Math.abs(q))), climb = (c, by) => { const to = c + by; if (to > V.rooms && V.w > -.3) V.bottom?.(); V.go(clamp(to, 0, V.rooms)); }, walk = (w, by) => V.go(null, clamp(w + by, aft(), n - 1));
  const begin = (dx, dy) => { moved = true; V.hold = false; clearTimeout(timer); axis = Math.abs(dy) >= Math.abs(dx) ? 'y' : 'x'; };
  el.addEventListener('pointerdown', e => { if (id !== null && !e.isPrimary) return; id = e.pointerId; try { el.setPointerCapture(id); } catch {} x0 = e.clientX; y0 = e.clientY; t0 = performance.now(); V.halt(); c0 = V.cT; w0 = V.wT; moved = false; V.dragging = true; clearTimeout(timer); timer = setTimeout(() => { if (!moved) { V.hold = true; V.onhold?.(); } }, 260); });
  el.addEventListener('pointermove', e => { V.lookX = e.clientX / innerWidth * 2 - 1; V.lookY = e.clientY / innerHeight * 2 - 1; if (e.pointerId !== id) return; const dx = e.clientX - x0, dy = e.clientY - y0; if (!moved && Math.hypot(dx, dy) > (V.hold ? 12 : 9)) begin(dx, dy);   // a slow finger is still a climb
    if (!moved) return; const first = c0 < .5 && !V.moved0; if (c0 < .5) V.go((axis === 'y' ? first ? Math.abs(dy) : Math.max(0, -dy) : Math.abs(dx)) / innerHeight * 2.4); else if (axis === 'y') V.go(clamp(c0 - dy / innerHeight * 2.4, 0, V.rooms)); else V.go(null, w0 - dx / innerWidth * 2.2); });
  const up = e => { if (e.pointerId !== id) return; id = null; clearTimeout(timer); V.dragging = false; const dx = e.clientX - x0, dy = e.clientY - y0, held = V.hold; V.hold = false; if (e.pointerType !== 'mouse') V.lookX = V.lookY = 0; if (!moved && !held && Math.hypot(dx, dy) > 12) begin(dx, dy);
    if (!moved) { if (!held && e.type === 'pointerup') V.tap?.(e.clientX, e.clientY); return; } const go = axis === 'y' ? dy : dx, quick = performance.now() - t0 < 300, did = Math.abs(go) > (quick ? 12 : 26), c = Math.round(c0), w = Math.round(w0);
    if (c < 1) { if (did && (axis === 'x' || dy < 0 || !V.moved0)) V.go(1); else V.go(0); if (V.cT > .5) V.moved0 = true; } else if (axis === 'y') did ? climb(c, -Math.sign(dy) * far(dy / innerHeight * 2.4)) : V.go(c); else { did ? walk(w, -Math.sign(dx) * far(dx / innerWidth * 2.2)) : V.go(null, w); if (dx > 26) aftRun(-9); } };
  el.addEventListener('pointerup', up); el.addEventListener('pointercancel', up);
  // one notch of a wheel is a storey as well; a pad that rolls on is a climb
  let wheel = 0, wc = 0, ww = 0; el.addEventListener('wheel', e => { e.preventDefault(); if (!wheel) { wc = Math.round(V.cT); ww = Math.round(V.wT); V.halt(); } const s = e.deltaMode ? 30 : 1, side = Math.abs(e.deltaX) > Math.abs(e.deltaY) || e.shiftKey; if (side) V.go(null, V.wT + (e.deltaX || e.deltaY) * s / 500); else V.go(V.cT + e.deltaY * s / 620); V.dragging = true;
    clearTimeout(wheel); wheel = setTimeout(() => { wheel = 0; V.dragging = false; const c = V.cT - wc, w = V.wT - ww; if (wc === V.rooms && !side && e.deltaY > 0) V.bottom?.(); if (Math.abs(c) > .08 && Math.round(V.cT) === wc) climb(wc, Math.sign(c)); if (Math.abs(w) > .08 && Math.round(V.wT) === ww) walk(ww, Math.sign(w)); }, 160); }, { passive: false });
  addEventListener('keydown', e => { if (e.target.closest?.('[role=slider],[role=spinbutton],input')) return; const k = e.key; const step = { ArrowDown: [1, 0], ArrowUp: [-1, 0], ArrowRight: [0, 1], ArrowLeft: [0, -1], s: [1, 0], w: [-1, 0], d: [0, 1], a: [0, -1], PageDown: [1, 0], PageUp: [-1, 0] }[k]; if (step) { e.preventDefault(); V.halt(); if (step[0]) climb(Math.round(V.cT), step[0]); else walk(Math.round(V.wT), step[1]); } else if (k === 'Home') V.go(0); else if (k === ' ' && !e.target.closest('button')) { e.preventDefault(); if (!e.repeat) { V.hold = true; V.onhold?.(); } } else if (k === 'l' || k === 'h') { V.latch = !V.latch; } });
  addEventListener('keyup', e => { if (e.key === ' ') V.hold = false; }); addEventListener('blur', () => { V.hold = false; });
  return V;
}
