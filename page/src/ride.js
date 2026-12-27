// The proof of a cut, brought to where you stand. A cylinder is cut out from below: the eye rides up its piston rod by itself, through the gland, and is there a moment before its top.
// The piston comes up, the pressure comes up, and nothing lights, while the neighbour beside it burns. Then down the rod again. Put back, the same ride shows the first fire. A touch ends it anywhere.
const clamp = (x, a, b) => Math.min(b, Math.max(a, x)), mod = d => ((d % 360) + 360) % 360, lerp = (a, b, f) => a + (b - a) * f, ease = f => f * f * (3 - 2 * f);
const curve = (f, pts) => { const n = pts.length - 1, i = Math.min(n - 1, Math.floor(f * n)), t = f * n - i, a = pts[Math.max(0, i - 1)], b = pts[i], c = pts[i + 1], d = pts[Math.min(n, i + 2)]; return b.map((q, k) => q + .5 * t * (c[k] - a[k] + t * (2 * a[k] - 5 * q + 4 * c[k] - d[k] + t * (3 * (q - c[k]) + d[k] - a[k])))); };
const UP = 1.5, DOWN = 1.35, BEFORE = 36;                                // seconds up, seconds down, degrees before the top at which you arrive
export function makeRide(S, V, calm) {
  const H = S.H; let r = null, last = null, left = null; const R = { get on() { return !!r; }, said: null };
  // the neighbour whose fire falls nearest behind this one's top; from him the picture gets its other half
  const beside = b => { let best = null; for (const n of [b + 1, b - 1]) if (n >= 0 && n < S.n) { const l = mod(S.deg[b] - S.deg[n]), lag = l > 180 ? l - 360 : l, cost = Math.abs(lag) + (lag < 0 ? 40 : 0) + (S.cut.has(n) ? 1e3 : 0); if (!best || cost < best.cost) best = { n, lag, cost }; } return best; };
  R.go = (b, out, done) => { if (V.w < -.3 || V.c < 3.4 || S.n < 2) return false; const nb = beside(b), side = Math.sign(nb.n - b), first = out && nb.lag < 0 ? nb.lag - 14 : -BEFORE, end = out ? Math.max(48, nb.lag + 46) : 74;
    let e = S.deg[b] - 360; while (e > first - 60) e -= 360; r = { b, out, side, lag: nb.lag, from: Math.round(V.c), e, first, end, prev: S.deg[b], t: 0, u: 0, part: 'up', done }; return true; };
  R.stop = () => { if (!r) return; left = last && { ...last, k: 1 }; const to = r.part === 'down' ? r.from : Math.round(V.c); V.cT = to; V.w = V.wT = r.b; r = null; V.room = to; V.coming = 0; };
  // how fast the engine turns while you ride: up to the top in time, slowly past both fires
  R.slow = dt => { const w = S.rpm * 6, a = r.e; let k; if (r.part === 'up') k = clamp((r.first - a) / Math.max(.12, UP - r.t) / w, .03, .8); else if (r.part === 'down') k = lerp(1 / 8, 1, r.t / DOWN); else { const near = (x, p, q) => x > p && x < q; k = near(a, -9, r.out ? 16 : 26) ? r.out ? 1 / 16 : 1 / 30 : near(a, -40, 40) ? 1 / 11 : r.out && near(a - r.lag, -10, 50) ? near(a - r.lag, -4, 24) ? 1 / 22 : 1 / 11 : 1 / 4; }
    r.k = r.k ? lerp(r.k, k, 1 - Math.exp(-dt * 9)) : Math.max(k, .05); return r.k; };
  R.step = dt => { const d = mod(S.deg[r.b] - r.prev); r.prev = S.deg[r.b]; if (d < 180) r.e += d; r.t += dt;
    if (r.part === 'up' && (r.u = clamp(r.t / UP, 0, 1)) >= 1 && r.e >= r.first - 2) { r.part = 'see'; r.t = 0; }
    if (r.part === 'see' && !r.told && r.e > (r.out ? 24 : 34) && r.e > (r.out ? 0 : -1)) { r.told = true; r.done?.(); }
    if (r.part === 'see' && r.e > r.end) { r.part = 'down'; r.t = 0; }
    if (r.part === 'down') { r.u = 1 - clamp(r.t / DOWN, 0, 1); if (r.u <= 0) { const { from, b } = r; r = null; V.c = V.cT = from; V.w = V.wT = b; V.room = from; V.coming = 0; return; } }
    const u = calm ? +(r.u > .5) : r.u; V.c = V.cT = lerp(r.from, 2, ease(u)); V.w = V.wT = r.b; V.lookX = V.lookY = 0; };
  R.pose = (pose, tall) => { if (r) { const x = S.X[r.b], s = r.side, a = pose(r.from, r.b), B = tall ? [[x - s * 1.95, H.crown_rim_tdc + .62, 3.0], [x + s * .62, H.crown_rim_tdc - .22, 0], 61] : [[x - s * 1.25, H.crown_rim_tdc + .50, 3.05], [x + s * .72, H.crown_rim_tdc - .20, 0], 47];
      const P = [a[0]], T = [a[1]]; if (r.from > 4) { const m = pose(4, r.b); P.push(m[0]); T.push(m[1]); } P.push([x - s * .55, H.gland_top - .1, 1.75], B[0]); T.push([x, H.gland_top + 1.2, 0], B[1]); const f = calm ? +(r.u > .5) : ease(r.u); last = { P: curve(f, P), T: curve(f, T), f: lerp(a[2], B[2], f) }; return [last.P, last.T, last.f]; }
    return null; };
  // taken over by a hand: the eye slides from where it was into the room
  R.settle = (q, dt) => { if (!left) return q; left.k -= dt / .7; if (left.k <= 0) { left = null; return q; } const k = ease(left.k); return [q[0].map((v, i) => lerp(v, left.P[i], k)), q[1].map((v, i) => lerp(v, left.T[i], k)), lerp(q[2], left.f, k)]; };
  return R;
}
