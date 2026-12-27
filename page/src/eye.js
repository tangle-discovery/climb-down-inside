// Where you stand. Outside you walk round the engine and come closer; inside, up and down is the ladder and sideways the row of cylinders. Millimetres of cad/dense/layout.py.
const lerp = (a, b, f) => a + (b - a) * f, sm = f => f * f * (3 - 2 * f), clamp = (x, a, b) => Math.min(b, Math.max(a, x)), mix = (p, q, f) => p.map((v, i) => lerp(v, q[i], f)), mod = d => ((d % 360) + 360) % 360;
export const blend = (p, q, f) => ({ eye: mix(p.eye, q.eye, f), at: mix(p.at, q.at, f), fov: lerp(p.fov, q.fov, f) });
const curve = (f, pts) => { const n = pts.length - 1, i = Math.min(n - 1, Math.floor(f * n)), t = f * n - i, a = pts[Math.max(0, i - 1)], b = pts[i], c = pts[i + 1], d = pts[Math.min(n, i + 2)]; return b.map((q, k) => q + .5 * t * (c[k] - a[k] + t * (2 * a[k] - 5 * q + 4 * c[k] - d[k] + t * (3 * (q - c[k]) + d[k] - a[k])))); };
const WALLS = [[-11200, 33200], [-13400, 13400], [-1500, 17500]];      // the engine room; the eye stays in it
export function makeEye(S, C, calm) {
  const X = C.X, n = X.length, Z = C.Z, tall = () => innerWidth < innerHeight, mid = (X[0] + X[n - 1]) / 2, span = X[n - 1] - X[0];
  // the first picture is the painter's, taken from here (cad/dense/scenes.py); what a wider or narrower glass cuts from the picture, the live view cuts too
  const from = (eye, at, half, ratio) => { const d = eye.map((v, k) => v - at[k]), dist = Math.hypot(...d), a = innerWidth / innerHeight; return { at, yaw: Math.atan2(d[0], -d[1]), pitch: Math.asin(d[2] / dist), dist, fov: 360 / Math.PI * Math.atan(half * Math.min(ratio, 1 / a)) }; }, SHOT = C.SHOT || {};
  const home = () => { const s = tall() ? SHOT.tall || { eye: [-9600, -12400, 8200], at: [4600, -600, 3600], half: .2773, ratio: 2.1667 } : SHOT.wide || { eye: [-9600, -12400, 8200], at: [8000, -600, 4400], half: .6923, ratio: .62 }; return from(s.eye, [...s.at], s.half, s.ratio); };
  const V = { inside: false, k: 0, c: 4, cT: 4, w: 0, wT: 0, bay: 0, hold: false, factor: 1, want: 1, slowNow: 1, forceSlow: 0, dragging: false, cutY: null, script: null, touched: false, lookX: 0, lookY: 0, home, tall };
  let o = home(), T = home(), vel = [0, 0], fly = null, left = null, lx = 0, ly = 0;
  const xAt = w => { w = clamp(w, 0, n - 1); const i = Math.min(n - 2, Math.floor(w)); return n < 2 ? X[0] : lerp(X[i], X[i + 1], w - i); }, wAt = x => { let i = 0; while (i < n - 2 && X[i + 1] < x) i++; return clamp(i + (x - X[i]) / (X[i + 1] - X[i] || 1), 0, n - 1); };
  const dir = q => [Math.sin(q.yaw) * Math.cos(q.pitch), -Math.cos(q.yaw) * Math.cos(q.pitch), Math.sin(q.pitch)];
  const outside = q => { const d = dir(q); let L = q.dist; for (let k = 0; k < 3; k++) if (Math.abs(d[k]) > 1e-4) L = Math.min(L, (WALLS[k][d[k] > 0 ? 1 : 0] - q.at[k]) / d[k]); return { eye: q.at.map((v, k) => v + d[k] * L), at: [...q.at], fov: q.fov }; };
  // rooms from the top: eye and target from the middle of the cylinder, opening angle, and how deep the engine is cut open before you there. In the fourth you stand inside, between two columns, where the painter stood, and look up past the rod; from there you step out through the wall to walk to the next cylinder
  const at = (x, y, z, tx, tz, fov, cut, ty = 0) => ({ x, y, z, tx, ty, tz, fov, cut }), top = Z.cover1, crown = Z.crown_tdc, port = Z.port1;
  const WIDE = [at(-1450, -2550, top + 750, 220, top + 50, 52, 0), at(-950, -2350, crown + 420, 350, crown - 80, 46, 0), at(-1250, -1950, port - 750, 120, port - 50, 54, 0), at(-460, -1600, 1350, 240, 2550, 82, -1700, 300), at(-1750, -4300, 2300, 450, 100, 58, -760)];
  const TALL = [at(-950, -2950, top + 750, 100, top - 100, 60, 0), at(-750, -2250, crown + 420, 120, crown - 80, 50, 0), at(-800, -2250, port - 850, 40, port - 150, 62, 0), at(-460, -1600, 1350, 240, 2350, 104, -1700, 300), at(-1000, -4200, 1700, 100, 250, 74, -760)];
  V.rooms = WIDE.length; V.WIDE = WIDE; V.TALL = TALL;
  const room = (c, w) => { const R = tall() ? TALL : WIDE, u = clamp(c - 1, 0, V.rooms - 1), i = Math.min(V.rooms - 2, Math.floor(u)), t = sm(u - i), g = k => lerp(R[i][k], R[i + 1][k], t), x = xAt(w), out = Math.sin(Math.PI * (w - Math.floor(w))) * clamp(1 - Math.abs(c - 4), 0, 1) * 1500; return { eye: [x + g('x'), g('y') - out, g('z')], at: [x + g('tx'), g('ty'), g('tz')], fov: g('fov'), cut: g('cut') }; };
  V.room_ = room;
  // walking round
  V.orbit = (dx, dy) => { fly = null; const near = clamp(o.dist / 9000, .35, 1); T.yaw -= dx / innerHeight * 3.1 * near; T.pitch = clamp(T.pitch + dy / innerHeight * 2.0 * near, -.32, 1.25); vel = [dx, dy]; };
  V.pan = (dx, dy) => { fly = null; const s = 2 * o.dist * Math.tan(o.fov * Math.PI / 360) / innerHeight, cy = Math.cos(o.yaw), sy = Math.sin(o.yaw); T.at[0] = clamp(T.at[0] - dx * s * cy, X[0] - 4500, X[n - 1] + 4000); T.at[1] = clamp(T.at[1] - dx * s * sy, -5000, 5500); T.at[2] = clamp(T.at[2] + dy * s, -1500, 13000); };
  V.zoom = (f, p) => { fly = null; const d = clamp(T.dist * f, 420, 26000), g = 1 - d / T.dist; if (p && g > 0) T.at = mix(T.at, p, clamp(g * 1.15, 0, 1)); T.dist = d; if (d > 15000) { const h = home(); T.at = mix(T.at, h.at, .06); } };
  V.fly = (q, secs = 1.5) => { const to = { ...T, ...q, at: [...(q.at || T.at)] }; to.yaw = o.yaw + Math.atan2(Math.sin(to.yaw - o.yaw), Math.cos(to.yaw - o.yaw)); fly = { from: { ...o, at: [...o.at] }, to, t: 0, secs: calm ? .01 : secs }; };
  // so close that this box fills the picture well; the direction stays, as long as nothing says otherwise
  V.frame = (b, more = {}) => { const s = [0, 1, 2].map(k => b[1][k] - b[0][k]), big = Math.hypot(...s), a = innerWidth / innerHeight; V.fly({ at: [0, 1, 2].map(k => (b[0][k] + b[1][k]) / 2), dist: clamp(big / 2 / Math.tan(o.fov * Math.PI / 360) / Math.min(1, a) * 1.45, 700, 15000), ...more }); };
  V.enter = (c, w) => { V.touch(); if (!V.inside) { V.c = V.cT = c; V.w = V.wT = clamp(Math.round(w), 0, n - 1); V.room = -1; } else { V.cT = c; V.wT = clamp(Math.round(w), 0, n - 1); } V.inside = true; V.onroom?.(); };
  V.leave = () => { if (!V.inside) return; V.touch(); V.inside = false; const x = xAt(V.w), hgt = [0, 9200, 8200, 6200, 3600, 1600][Math.round(V.c)]; o = { at: [x, 0, hgt], yaw: -.42, pitch: .06, dist: 5200, fov: home().fov }; T = { ...o, at: [...o.at] }; setTimeout(() => { if (!V.inside && !fly && !V.dragging) V.fly({ at: [x + 900, 0, Math.min(hgt, 5200)], dist: 9500, pitch: .10 }, 2.4); }, 900); V.onroom?.(); };
  V.out = () => ({ ...o });
  // a hand stops whatever moves by itself
  V.touch = () => { V.touched = true; fly = null; vel = [0, 0]; T.dist = Math.min(T.dist, o.dist * 1.0001 + 0 * T.dist) || T.dist; if (V.script) { const s = V.script; V.script = null; left = { ...V.now, cut: V.cutY, k: 1 }; s.stop?.(); } };
  V.play = s => { V.touch(); V.script = s; };
  // time: ordinary; slowed while a finger rests, slowest while this cylinder's spray lights; and slow for one turn when you step into a room, so that you see what the room is for
  const ARRIVE = { 1: [-48, 250, 1 / 10], 2: [-52, 130, 1 / 10], 3: [96, 150, 1 / 10], 4: [-30, 400, 1 / 8], 5: [0, 360, 1 / 8] }; V.room = -1; V.coming = 0;
  V.slow = dt => { if (V.script?.slow) return V.want = V.factor = V.slowNow = V.forceSlow || V.script.slow(dt); const d = S.deg[V.bay]; let want = 1;
    if (V.hold) { const e = d > 180 ? d - 360 : d, i0 = S.num('injectionStart') || 1; want = e < -75 ? 1 / 8 : e < i0 - 12 ? 1 / 60 : e < i0 - 1 ? 1 / 150 : e < i0 + 2.6 ? 1 / 1000 : e < 27 ? 1 / 180 : e < 106 ? 1 / 55 : e < 140 ? 1 / 90 : e < 205 ? 1 / 35 : 1 / 8; if (S.cut.has(V.bay)) want = 1 / 60; }
    const r = Math.round(V.c), A = V.inside && V.k > .6 && Math.abs(V.c - r) < .3 && Math.abs(V.cT - r) < .3 && ARRIVE[r]; if (!A || V.hold) { if (!V.inside || Math.abs(V.c - V.room) > .7) V.room = -1; if (V.hold) V.coming = 0; }
    else { if (V.room !== r) { V.room = r; V.coming = A[1]; S.turnTo?.(A[0] - d); } if (V.coming > 0) { V.coming -= S.rpm * 6 * dt * V.slowNow; const e = A[0] + A[1] - V.coming; want = Math.min(want, r < 3 && e > -7 && e < 26 ? r === 2 ? 1 / 45 : 1 / 22 : A[2]); } }
    if (S.man) want = S.man.slow(want); V.want = want; if (V.forceSlow) return V.factor = V.slowNow = V.forceSlow;
    const k = 1 - Math.exp(-dt * (V.hold ? 3.2 : 1.8)); V.slowNow = Math.exp(lerp(Math.log(V.slowNow), Math.log(want), k)); return V.factor = V.slowNow; };
  V.update = dt => {
    if (fly) { fly.t += dt; const f = sm(clamp(fly.t / fly.secs, 0, 1)), a = fly.from, b = fly.to; o = { at: mix(a.at, b.at, f), yaw: lerp(a.yaw, b.yaw, f), pitch: lerp(a.pitch, b.pitch, f), dist: Math.exp(lerp(Math.log(a.dist), Math.log(b.dist), f)), fov: lerp(a.fov, b.fov, f) }; T = { ...o, at: [...o.at] }; if (fly.t >= fly.secs) fly = null; }
    else { if (!V.dragging && !V.inside && (vel[0] || vel[1])) { const f = Math.exp(-dt * 4.2); vel = vel.map(v => Math.abs(v * f) < .05 ? 0 : v * f); T.yaw -= vel[0] / innerHeight * 3.1 * clamp(o.dist / 9000, .35, 1); T.pitch = clamp(T.pitch + vel[1] / innerHeight * 2 * .5, -.32, 1.25); }
      const k = 1 - Math.exp(-dt * (calm ? 30 : 11)); o = { at: mix(o.at, T.at, k), yaw: lerp(o.yaw, T.yaw, k), pitch: lerp(o.pitch, T.pitch, k), dist: Math.exp(lerp(Math.log(o.dist), Math.log(T.dist), k)), fov: lerp(o.fov, T.fov, k) }; }
    const e = 1 - Math.exp(-dt * (calm ? 30 : 5)); if (V.inside) { V.c += (V.cT - V.c) * e; V.w += (V.wT - V.w) * e; if (Math.abs(V.cT - V.c) < .002) V.c = V.cT; if (Math.abs(V.wT - V.w) < .002) V.w = V.wT; } else if (V.k < .02) V.w = V.wT = V.near ?? wAt(o.at[0]);
    V.bay = clamp(Math.round(V.w), 0, n - 1); V.k = clamp(V.k + (V.inside ? dt : -dt) / (calm ? .05 : 1.5), 0, 1);
    let P = outside(o), cut = null; V.side = -1; if (V.k > 0) { const q = room(V.c, V.w), f = sm(V.k); P = V.k < 1 ? blend(P, q, f) : q; cut = lerp(-2900, q.cut, sm(clamp(V.k * 1.5, 0, 1))); }
    if (V.script) { const q = V.script.pose(dt, P, cut); if (q) { P = q; V.side = q.side || -1; cut = q.cut === undefined ? cut : q.cut; } else { V.script = null; } }
    else if (left) { left.k -= dt / .7; if (left.k <= 0) left = null; else { const f = sm(left.k); P = blend(P, left, f); if (left.cut != null) cut = lerp(cut ?? -2900, left.cut, f); } }
    V.cutY = cut != null && Math.abs(cut) < 6100 && (V.side > 0 || cut > -5200) ? cut : null;
    V.now = { eye: P.eye, at: P.at, fov: P.fov }; const inn = Math.max(V.k, 0), sw = S.sway(), g = calm ? 0 : .35 + .65 * inn; lx += (V.lookX - lx) * Math.min(1, dt * 4); ly += (V.lookY - ly) * Math.min(1, dt * 4);
    const E = [P.eye[0] + sw[0] * 1000 * g, P.eye[1] - sw[2] * 1000 * g, P.eye[2] + sw[1] * 1000 * g], A = [...P.at]; if (inn > 0) { const L = Math.hypot(...P.at.map((v, k) => v - P.eye[k])); A[0] += lx * .30 * L * inn; A[2] -= ly * .20 * L * inn; }
    V.pose = V.fixed || { eye: E, at: A, fov: P.fov }; return V.pose; };
  V.go = (c, w) => { if (c != null) V.cT = clamp(c, 1, V.rooms); if (w != null) V.wT = clamp(w, 0, n - 1); };
  V.xAt = xAt; V.wAt = wAt;
  // The proof of a cut, brought to where you stand: the eye rides up the piston rod by itself, through the gland, and is there a moment before the top. The piston comes up, the pressure comes up, and nothing lights, while the neighbour beside it burns. Then back. Put back, the same ride shows the first fire. A touch ends it anywhere
  const UP = 1.6, DOWN = 1.4, BEFORE = 36, beside = b => { let best = null; for (const k of [b + 1, b - 1]) if (k >= 0 && k < n) { const l = mod(S.deg[b] - S.deg[k]), lag = l > 180 ? l - 360 : l, cost = Math.abs(lag) + (lag < 0 ? 40 : 0) + (S.cut.has(k) ? 1e3 : 0) + (Math.abs(X[k] - X[b]) > C.PITCH * 1.2 ? 200 : 0); if (!best || cost < best.cost) best = { n: k, lag, cost }; } return best; };
  V.ride = (b, out, done) => { if (n < 2) return false; const nb = beside(b), s = Math.sign(nb.n - b), x = X[b], t_ = tall(), first = out && nb.lag < 0 ? nb.lag - 14 : -BEFORE, end = out ? Math.max(48, nb.lag + 46) : 74, deep = V.inside && V.c > 3.4, cut0 = V.cutY;
    const B = t_ ? { eye: [x - s * 1950, -3000, crown + 620], at: [x + s * 620, 0, crown - 220], fov: 61 } : { eye: [x - s * 1250, -3050, crown + 500], at: [x + s * 720, 0, crown - 200], fov: 47 }, r = { e: S.deg[b] - 360, prev: S.deg[b], t: 0, u: 0, part: 'up', k: 0, told: false }; while (r.e > first - 60) r.e -= 360;
    const w = () => S.rpm * 6, near = (v, p, q) => v > p && v < q;
    V.play({ ride: true, slow(dt) { const a = r.e; let k; if (r.part === 'up') k = clamp((first - a) / Math.max(.12, UP - r.t) / w(), .03, .8); else if (r.part === 'down') k = lerp(1 / 8, 1, r.t / DOWN); else k = near(a, -9, out ? 16 : 26) ? out ? 1 / 22 : 1 / 30 : near(a, -40, 40) ? 1 / 11 : out && near(a - nb.lag, -10, 50) ? near(a - nb.lag, -4, 24) ? 1 / 22 : 1 / 11 : 1 / 4; return r.k = r.k ? lerp(r.k, k, 1 - Math.exp(-dt * 9)) : Math.max(k, .05); },
      pose(dt, P) { const d = mod(S.deg[b] - r.prev); r.prev = S.deg[b]; if (d < 180) r.e += d; r.t += dt; if (r.part === 'up' && (r.u = clamp(r.t / UP, 0, 1)) >= 1 && r.e >= first - 2) { r.part = 'see'; r.t = 0; } if (r.part === 'see' && !r.told && r.e > (out ? 24 : 34)) { r.told = true; done?.(); } if (r.part === 'see' && r.e > end) { r.part = 'down'; r.t = 0; } if (r.part === 'down') { r.u = 1 - clamp(r.t / DOWN, 0, 1); if (r.u <= 0) return null; }
        const f = calm ? +(r.u > .5) : sm(r.u), M = { eye: [x - s * 550, -1750, Z.port0 - 900], at: [x, 0, Z.port0 + 300] }, E = deep ? [P.eye, M.eye, B.eye] : [P.eye, B.eye], A = deep ? [P.at, M.at, B.at] : [P.at, B.at]; return { eye: curve(f, E), at: curve(f, A), fov: lerp(P.fov, B.fov, f), cut: lerp(cut0 ?? -2900, 0, sm(clamp(r.u * 1.6, 0, 1))) }; } }); return true; };
  return V;
}
