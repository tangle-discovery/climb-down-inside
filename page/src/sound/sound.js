// sound.js: the engine as you hear it, synthesised from the computed cycle. No audio files, no dependencies.
//
//   const s = createSound(engine)          engine: parsed engine.json
//   await s.start()                        call it inside a click or a key press
//   s.mute(true)                           fades, does not cut
//   s.update({ t, theta, omega, slow, storey, height, bay, cycle, firingOrder, cut, faults })   once a frame; any field may be left out
//       theta   deg after top centre of cylinder 1           omega  rad/s as shown, after slowing time; negative astern, 0 stopped
//       slow    1 (true speed) to 1000                       height m above the shaft; storey 'top|fire|scavenge|crosshead|crank' if you have no height
//       bay     1..14, fractional while walking              cycle  solve() or oneTurn() of cycle.js, or one row of cycles.json (keep the same object until it changes)
//       cut     [cylinders without fuel]                     faults { ringBlowby, scavengeFire, valveLeak, looseTieRod: cyl, hotBearing: { part, cyl, C }, surge, overspeed: bool,
//                                                                     tcRunaway: bool (climbs for seven seconds, then bursts; false gives you a new rotor), cutStillFiring: cyl, scuffing: cyl,
//                                                                     failure: { id, cyl, C, at_deg }, or a list of them: an id from analysis/failures.json, played by the voice that fits it }
//       air     [cylinders whose starting valve is open now] or null; its clack, rush and puff are made here, no once() needed
//       tcRpm   turbocharger speed now, if you know it; left out, it follows the cycle and runs down by itself when nothing fires
//       blowers true or false to overrule the cycle
//   s.once('answer' | 'alarm' | 'noair' | 'explosion' | 'telephone' | 'lever' | 'relief' | 'bark' | 'telegraph' | 'airstart' | 'railrelief', { cyl, gain })
//   s.renderOffline(state, seconds, { rate, raw, mix, once: [{ t, name, cyl }] }) -> Float32Array (mono) with .left .right .sampleRate; state may be a function of time
//   s.level()                              { peak, thread: 'audio' | 'page' | 'off' } of the last tenth of a second, for a meter
//   HEAR[fault]                            what to listen for, in one sentence; HEAR_SRC[fault] says who says so
//
// THE LAW OF SLOW TIME. Rhythm is true: at 1/N speed every event is N times longer and N times further apart.
// Pitch is held: it falls only by N^HOLD, an octave and a half at a thousand. Struck steel rings N^RING longer.
// So each source is a carrier (a gas column, a jet, a steel bar) whose loudness, pitch and brightness follow the computed
// pressure, temperature, flow and piston position at that crank angle. At true speed that is a thump or a puff.
// Slowed, you hear the quantity itself. README.md says what is published, computed and assumed.

export const HOLD = 0.15, RING = 0.5;

// Loudness of each family. The first row was fitted to published octave bands by balance.mjs; the second is assumed.
export const MIX = {
  frame: 0.35, column: 0.77, exhaust: 0.25, ports: 0.47, struck: 1.23, rotor: 2.51, intake: 2.12, room: 0.98, hull: 2.35,
  spray: 1, slide: 1, webs: 1, rain: 1, gear: 1, blower: 1, groan: 1
};

// Everything in core() runs in the audio thread. Its text is sent there, so it must not touch anything outside itself.
function core(sr, HOLD, RING) {
  const B = 64, PI = Math.PI, TAU = 2 * PI, NN = 65536, noise = new Float32Array(NN + B); let seed = 1234567;
  const rnd = () => (seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0) / 4294967296, clamp = (x, a, b) => x < a ? a : x > b ? b : x;
  for (let i = 0; i < NN; i++) noise[i] = rnd() * 2 - 1; for (let i = 0; i < B; i++) noise[NN + i] = noise[i];
  let G = null, C = null, K = {}, S = { x: 0, y: 8, u: 1, lev: 1, cut: [], f: {} }, n = 14, th = 0, om = 612, omT = 612, slow = 1, slowT = 1, err = 0, age = 0, master = 0, muted = false, time = 0, tick = 0, hld = 1;
  const L5 = [0, 1, 2, 3, 4], bus = L5.map(() => [new Float32Array(B), new Float32Array(B)]), lp = L5.map(() => new Float64Array(6)); // one pair of lines for each storey
  // noise through a filter that can be swept without complaint, into storey lev. gl, gr are the gains to reach by the end of the block.
  const SVF = () => ({ a: 0, b: 0, l: 0, r: 0, off: (rnd() * NN) | 0 });
  function flow(v, lev, f, q, gl, gr, low) {
    if (gl + gr + v.l + v.r < 6e-4) { v.l = v.r = 0; return; }
    f = clamp(f, 20, sr * .4); const g = Math.tan(PI * f / sr), k = 1 / q, a1 = 1 / (1 + g * (g + k)), L = bus[lev][0], R = bus[lev][1], dl = (gl - v.l) / B, dr = (gr - v.r) / B, norm = .4 * Math.sqrt(sr / clamp(f, 40, 12000)) * (low ? 1 : Math.sqrt(k)); // equal power whatever the width
    let { a, b, l, r } = v; const o = v.off = (v.off + 461) % NN;
    for (let i = 0; i < B; i++) { const bp = (a + g * (noise[o + i] - b)) * a1, lo = b + g * bp; a = 2 * bp - a; b = 2 * lo - b; const y = (low ? lo : bp) * norm; l += dl; r += dr; L[i] += y * l; R[i] += y * r; }
    v.a = a; v.b = b; v.l = l; v.r = r;
  }
  // struck steel: two decaying modes, each a rotating pair, and a burst of noise at the blow
  const pool = Array.from({ length: 24 }, () => ({ on: 0 }));
  function strike(lev, q, k, f1, f2, mix, dec, hiss, att = .0006, bell = false) {
    const gl = q[0] * k, gr = q[1] * k; if (gl + gr < .004) return; const N = bell ? 1 : Math.pow(slow, RING), H = bell ? 1 : hld, D = dec * N, v = pool.find(v => !v.on) || pool.reduce((a, b) => a.on * (a.l + a.r) < b.on * (b.l + b.r) ? a : b), w1 = TAU * f1 * H / sr, w2 = TAU * f2 * H / sr, d1 = Math.exp(-1 / (D * sr)), d2 = Math.exp(-1.7 / (D * sr));
    Object.assign(v, { on: 1, N, lev, l: gl, r: gr, c1: d1 * Math.cos(w1), s1: d1 * Math.sin(w1), c2: d2 * Math.cos(w2), s2: d2 * Math.sin(w2), x1: 0, y1: 1, x2: mix * .7, y2: mix * .7, a: 0, da: 1 / Math.max(8, att * N * sr), h: hiss, dh: Math.exp(-1 / (.004 * N * sr)), nz: 0, o: (rnd() * NN) | 0, life: Math.ceil(5.5 * D * sr / B) });
  }
  function ring() { const N2 = 2 * Math.pow(slow, RING); for (const v of pool) if (v.on) { if (v.N > N2) { v.l *= .95; v.r *= .95; } const L = bus[v.lev][0], R = bus[v.lev][1], { l, r, c1, s1, c2, s2, da, dh, o } = v; let { x1, y1, x2, y2, a, h, nz } = v;
    for (let i = 0; i < B; i++) { let t = x1 * c1 - y1 * s1; y1 = x1 * s1 + y1 * c1; x1 = t; t = x2 * c2 - y2 * s2; y2 = x2 * s2 + y2 * c2; x2 = t; if (a < 1) a += da; h *= dh; nz += .35 * (noise[o + i] - nz); const y = a * (x1 + x2 + h * nz); L[i] += y * l; R[i] += y * r; }
    Object.assign(v, { x1, y1, x2, y2, a, h, nz }); v.o = (o + 461) % NN; v.on = Math.abs(x1) + Math.abs(y1) + h; if (--v.life <= 0) v.on = 0; } }
  // one turn of something that turns, as a wave of 2048 steps: f(angle)
  const wave = f => { const w = new Float32Array(2049); let p = 0; for (let i = 0; i <= 2048; i++) { w[i] = f(TAU * i / 2048); p = Math.max(p, Math.abs(w[i])); } return w.map(x => x / p); };
  function tone(w, v, lev, hz, gl, gr) { if (gl + gr + v.l + v.r < 4e-4) { v.l = v.r = 0; return; } const L = bus[lev][0], R = bus[lev][1], inc = hz * 2048 / sr, dl = (gl - v.l) / B, dr = (gr - v.r) / B; let { p, l, r } = v;
    for (let i = 0; i < B; i++) { p += inc; if (p >= 2048) p -= 2048; const k = p | 0, y = w[k] + (w[k + 1] - w[k]) * (p - k); l += dl; r += dr; L[i] += y * l; R[i] += y * r; } v.p = p; v.l = l; v.r = r; }
  const osc = () => ({ p: rnd() * 2047, l: 0, r: 0 });
  let rotor, fan, mesh, cyl = [], tc = [], gear, blow, one$ = {}, bark = 0, surgeIn = 0, runT = 0, tcNow = -1, dir = 1, drain = 0, relief = { l: 0, r: 0, e: 0, lev: 0, hz: 3200 }, rail = 0, timers = [], fr = [[0, 0, 0, 0, 0], [0, 0, 0, 0, 0]];
  const rv = [1423, 1877, 2311, 2741].map(m => ({ b: new Float32Array(Math.round(m * sr / 48000)), i: 0, l: 0 })), dly = [new Float32Array(B), new Float32Array(B)]; let gainNow = 1, hold = 1, peak = 0;
  const at = (a, d) => { d = ((d % 360) + 360) % 360; const i = d | 0; return a[i] + (a[i + 1] - a[i]) * (d - i); };
  // how loud a thing at x (along), y (up), z (out from the centre line) is to a listener 2 m out: distance and side
  const near = (x, y, z) => { const dx = x - S.x, dy = y - S.y, dz = z - 2, g = Math.pow(1.8 / Math.max(1.2, Math.sqrt(dx * dx + dy * dy + dz * dz + .5)), 1.25), p = clamp(dx / (Math.abs(dx) + 1.6), -.92, .92); return [g * Math.sqrt(1 - p), g * Math.sqrt(1 + p)]; };
  function init(g) { G = g; K = g.mix; n = g.x.length; const Z = g.blades;
    // blades, then splitters between them (twice the note), and the uneven shocks of a supersonic wheel ("buzz saw") at every turn of the shaft
    rotor = wave(a => { let s = Math.sin(Z * a) + .8 * Math.sin(2 * Z * a + 1) + .12 * Math.sin(4 * Z * a); for (let m = 2; m < Z; m++) s += .13 * Math.sin(m * a + m * m * 1.7) / Math.sqrt(m); return s; });
    fan = wave(a => Math.sin(10 * a) + .4 * Math.sin(20 * a) + .3 * Math.sin(a)); mesh = wave(a => Math.sin(8 * a) + .4 * Math.sin(16 * a + .2) + .15 * Math.sin(24 * a));
    if (cyl.length !== n) cyl = g.x.map(() => { const v = { p: null, me: 0, g: null, air: 0, open: false }; for (const k of ['c1', 'c2', 'ex', 'po', 'sp', 'sl', 'wb', 'bl', 'gr', 'ai']) v[k] = SVF(); return v; }); for (const k of ['room', 'hull', 'intake', 'rain', 'fire', 'bark', 'rel', 'rail', 'blow', 'scuff']) one$[k] = SVF();
    tc = g.tcx.map((x, i) => ({ x, v: osc(), k: 1 + (i % 2 ? -1 : 1) * .0021 * (i + 1), dip: 0, b: 0 })); gear = osc(); blow = osc(); }
  function set(m) {
    if (m.G) init(m.G); if (m.C) C = m.C; if (m.muted != null) muted = m.muted;
    if (m.S) { Object.assign(S, m.S); age = 0; if (m.S.om != null) omT = m.S.om; if (m.S.slow) slowT = m.S.slow; if (m.S.th != null) { let e = ((m.S.th - th) % 360 + 540) % 360 - 180; if (Math.abs(e) > 70 || time < .05) { th += e; e = 0; } err = e; } if (time < .05) { om = omT; slow = slowT; } }
    if (m.once) one(m.once, m.o || {});
  }
  const later = (s, f) => timers.push([time + s, f]), tcAt = () => near(tc[tc.length >> 1].x, G.yTc, G.zTc);
  function doBark(g) { bark = g; for (const t of tc) t.dip = .10; strike(0, tcAt(), g * 3.5, 62, 118, .7, .16, .8, .004); }
  function one(name, o) { const x = G.x[clamp((o.cyl || Math.round(S.bay || 1)) - 1, 0, n - 1)], g = o.gain || 1, L = S.lev, bell = (k, f1, f2, dec) => strike(L, [k * g, k * g * .8], 1, f1, f2, .6, dec, .2, .0006, true), tele = () => { bell(.13, 1870, 2960, .32); bell(.05, 4730, 5010, .11); };
    if (name === 'lever') { const q = near(x, S.y, 1); strike(L, q, g * .35, 310, 905, .6, .05, .9); later(.11, () => strike(L, q, g * .5, 148, 640, .5, .09, .7)); }
    else if (name === 'relief' || name === 'airstart') { const q = near(x, G.yTop, .4), k = name === 'relief' ? 1 : .7; relief = { l: q[0] * g * k, r: q[1] * g * k, e: 2 - k, lev: 0, hz: 3200 }; if (k === 1) strike(0, q, g * .8, 820, 2210, .6, .05, 1.5); }
    else if (name === 'explosion') { const q = near(x, G.yCrank, 0); relief = { l: q[0] * 4 * g, r: q[1] * 4 * g, e: 2, lev: 4, hz: 240 }; for (const h of [34, 61, 143]) strike(4, q, 5 * g, h, h * 2.2, .7, .35, 1.2, .004); }
    else if (name === 'railrelief') rail = g; else if (name === 'bark') doBark(g);
    else if (name === 'telegraph') for (let i = 0; i < 6; i++) later(i * .13, tele);
    else if (name === 'answer') tele(); // the same bell, struck once
    else if (name === 'alarm') for (let i = 0; i < 30; i++) later(i * .055, () => bell(.10, 2350, 3870, .07));
    else if (name === 'noair') { const q = near(x, G.yTop, .3); relief = { l: q[0] * g, r: q[1] * g, e: .3, lev: 0, hz: 900, tau: .4 }; }
    else if (name === 'telephone') for (let i = 0; i < 28; i++) later((i % 14) * .062 + (i > 13 ? 1.9 : 0), () => bell(.09, i % 2 ? 1320 : 1120, i % 2 ? 3540 : 3010, .16)); }

  function block(oL, oR) {
    const dt = B / sr, f = S.f || {}, ease = 1 - Math.exp(-dt / .02); time += dt; age += dt; tick++;
    om += (omT - om) * ease; slow *= Math.exp((Math.log(slowT) - Math.log(slow)) * ease); hld = Math.pow(slow, -HOLD);
    const cor = err * Math.min(1, dt * 2.5); err -= cor; const run = clamp(Math.abs(om) * slow / G.dps, 0, 1.4), way = run < .002 ? dir : om < 0 ? -1 : 1, flip = way !== dir; dir = way;
    // astern the timing is mirrored: every cylinder is read by the angle it has come since its top centre, whichever way it came
    const dth = run < .002 ? 0 : Math.max(0, dir * (om * dt + cor)), th0 = th; th += run < .002 ? cor : dir * dth;
    // go: gas moves only when the shaft does. Whole from 12% of full speed up, nothing at rest (the 12% is assumed)
    const g0 = Math.min(1, run / .12), go = g0 * g0 * (3 - 2 * g0), te = dt / slow, fires = go > 0 && S.cut.length < n;
    // turbochargers: told, or following the cycle, or running down against their own air (13 s to half speed; README.md)
    if (tcNow < 0) tcNow = S.tcRpm ?? (fires ? S.tc : 0) ?? 0; else if (S.tcRpm != null) tcNow += (S.tcRpm - tcNow) * (1 - Math.exp(-dt / .08)); else if (fires) tcNow += ((S.tc || 0) - tcNow) * (1 - Math.exp(-te / 4)); else tcNow -= tcNow * te * (tcNow / (60 * G.tcRps) / 13 + 1 / 90);
    for (const b of bus) { b[0].fill(0); b[1].fill(0); }
    for (let i = timers.length; i--;) if (timers[i][0] <= time) timers.splice(i, 1)[0][1]();
    const long = clamp(Math.log10(slow) / 2, 0, 1), Q = 9 + 26 * long; // long: 0 at true speed, 1 from a hundredth down
    let sL = 0, sR = 0;
    // a cylinder without fuel is charged only as well as the turbochargers still blow
    const low = C ? (1 + (C.psc - 1) * Math.min(1, (tcNow / (S.tc || 1)) ** 2)) / C.psc : 1;
    if (C) for (let i = 0; i < n; i++) {
      const v = cyl[i], d = dir * (th - G.lag[i]), off = S.cut.includes(i + 1), T = off ? C.cut : C, x = G.x[i];
      if (!v.g || (tick + i) % 8 === 0) v.g = [near(x, G.yTop, .3), near(x, G.yFire, 0), near(x, G.yPort, .4), near(x, G.yXh, 0), near(x, G.yCrank, 0)];
      const [gT, gF, gP, gX, gC] = v.g, q = off ? low : 1, p = at(T.p, d) * q, Tg = at(T.T, d), xb = at(C.x, d), mach = at(T.mach, d), me = at(T.mex, d) * q * go, ms = at(T.msc, d) * q * go, lift = at(T.lift, d), dpd = Math.abs(at(T.dp, d));
      // starting air: the valve opens, the cylinder fills, and what is left goes out when the exhaust opens
      const open = !!S.air?.includes(i + 1); if (open !== v.open) { v.open = open; strike(0, gT, open ? .5 : .25, 620, 1710, .6, .03, 1); }
      const out = lift > .03 ? v.air / 22 * lift : 0; v.air += open ? (22 - v.air) * (1 - Math.exp(-te / .15)) : -v.air * (1 - Math.exp(-te * (.5 + 12 * lift))); const ka = (open ? .55 : 0) + out * .9; flow(v.ai, 0, (open ? 1500 : 500) * hld, .6, ka * gT[0], ka * gT[1]);
      // 1. the pressure itself, and the slug of exhaust, straight through the frame as a waveform
      const pa = p + v.air; if (flip || v.p === null) { v.p = pa; v.me = me; } const dp = (pa - v.p) / (dt * 6000), dm = (me - v.me) / (dt * 60); v.p = pa; v.me = me; sL += dp * (.35 + .65 * gF[0]) + dm * .9 * gT[0]; sR += dp * (.35 + .65 * gF[1]) + dm * .9 * gT[1];
      // 2. the gas column: the first cross mode of the bore, and the length mode, which slides down as the piston goes
      const c = 20.05 * Math.sqrt(Tg), a = go * K.column * (Math.sqrt(at(T.burn, d)) + .10 * Math.sqrt(Math.max(0, p - 3) / 140)) * (.10 + .30 * long);
      flow(v.c1, 1, .586 * c / G.bore * hld, Q, a * (1 - .5 * long) * gF[0], a * (1 - .5 * long) * gF[1]); flow(v.c2, 1, c / (2 * (xb + G.clear)) * hld, Q, a * gF[0], a * gF[1]);
      // the frame takes up the load: only when time is slow enough to hear steel stretch
      const st = go * K.groan * long * .16 * Math.sqrt(dpd); flow(v.gr, 2, 105 * Math.pow(hld, .4) * (1 + p / 900), 14, st * gP[0], st * gP[1]);
      // 3. exhaust past the valve: a jet whose note falls as the gap opens (0.2 of speed over gap)
      const je = K.exhaust * me * Math.pow(mach, 1.5) * (.9 + .3 * long); flow(v.ex, 0, clamp(.2 * mach * c / (2 * Math.max(.004, lift * G.lift)), 90, 8500) * hld, .8, je * gT[0], je * gT[1]);
      // 4. scavenge air through the ports, and the short blow back before it
      const jp = K.ports * Math.pow(Math.abs(ms), 1.5) * .42; flow(v.po, 2, (260 + 700 * Math.abs(ms)) * hld, .9, jp * gP[0], jp * gP[1]);
      // 5. the spray: mostly above hearing at true speed
      const js = go * K.spray * at(T.inj, d) * (.05 + .22 * long); flow(v.sp, 1, 8500 * Math.sqrt(hld), .7, js * gF[0], js * gF[1]);
      // 6. guide shoes on their film, silent at the ends of the stroke; 7. the webs coming round
      const vel = Math.abs(at(C.v, d)) * run, gl = K.slide * vel * (.3 + .7 * Math.abs(at(T.side, d))) * .05, web = Math.pow(.5 + .5 * Math.cos(d * PI / 180 + PI), 3) * run * run, w = K.webs * web * .26;
      flow(v.sl, 3, (240 + 500 * vel) * hld, .7, gl * gX[0], gl * gX[1]); flow(v.wb, 4, (170 + 330 * web) * hld, .7, w * gC[0], w * gC[1]);
      // 8. struck steel, each at its own computed angle
      const E = T.ev, oil = G.fOil * (1 + .02 * ((i * 5) % 7 - 3)), e = (dir * (th0 - G.lag[i]) % 360 + 360) % 360, hit = a => ((a - e) % 360 + 360) % 360 < dth; if (dth < 60 && dth > 0) { const k = K.struck;
        if (hit(E.open - 4)) strike(0, gT, k * .30, oil * 3, oil * 5, .6, .02, .9, .0012);
        if (hit(E.close0)) strike(0, gT, k * .12, oil * 5, oil * 9, .4, .014, .7);
        if (hit(E.shut)) strike(0, gT, k * E.seat * .34, G.fSpindle, G.fSpindle * 2, .45, .022, .8);
        if (!off && hit(C.inj0 - 2)) strike(0, gT, k * .12, 1150, 3100, .5, .008, .6); if (!off && hit(C.inj1)) strike(0, gT, k * .10, 980, 2700, .5, .008, .5);
        for (const z of [0, 180]) if (hit(z)) strike(3, gX, k * clamp(Math.abs(at(T.side, z + 6) - at(T.side, z - 6)) * .22, .01, .2), 98, 226, .5, .05, .25, .006); // the shoe crosses its clearance as the side force changes sign
        if (f.looseTieRod === i + 1) { if (hit(6)) strike(2, gP, .13, 88, 237, .7, .07, .5, .003); if (hit(58)) strike(2, gP, .06, 132, 410, .6, .05, .4, .002); }
        if (f.cutStillFiring === i + 1 && (v.mg = (v.mg || 0) - dt / slow) <= 0) { v.mg = .085 * (.94 + .12 * rnd()); strike(0, gT, .22, 1480, 3900, .6, .012, 1, .0004); }
        const hb = f.hotBearing, xh = /cross/.test(hb?.part); if (hb?.cyl === i + 1 && hb.C > 140 && hit(hb.at_deg ?? (xh ? 320 : 4))) strike(xh ? 3 : 4, xh ? gX : gC, clamp((f.hotBearing.C - 140) / 60, 0, 1) * .5, 96, 310, .5, .07, .6, .003); }
      // faults that are gas: past the rings, past a burnt seat, a fire under the piston
      if (f.ringBlowby === i + 1) { const k = go * Math.pow(p / 145, 1.1) * .4; flow(v.bl, 2, 4200 * Math.sqrt(hld), .8, k * gP[0], k * gP[1]); }
      else { const k = f.valveLeak === i + 1 && lift < .01 ? Math.pow(Math.max(0, p - 4) / 140, .8) * .28 * go : 0; flow(v.bl, 0, (2100 + 900 * p / 145) * hld, 5, k * gT[0], k * gT[1]); }
      if (f.scuffing === i + 1) { const k = .3 * vel * vel; flow(one$.scuff, 2, 900 * hld * (1 + .04 * vel), 30, k * gP[0], k * gP[1]); }
      if (f.scavengeFire === i + 1) { const k = (.5 + .5 * lift) * (.18 + .14 * noise[(time * 900 | 0) & 65535]); flow(one$.fire, 2, 130 * hld, .8, k * gP[0], k * gP[1], 1); if (rnd() < dt * 9 / Math.sqrt(slow)) strike(2, gP, .1 * rnd(), 900 + 1500 * rnd(), 3000, .5, .006, 1.2); }
    }
    // the frame: high-passed at 18 Hz, plus its panels, which radiate best near 125 Hz; pressed a little so that small loudspeakers show the harmonics
    { const a = Math.exp(-TAU * 18 / sr), g = Math.tan(PI * 135 / sr), q = 1.1, a1 = 1 / (1 + g * (g + q)); [sL, sR].forEach((s, c) => { const o = bus[1][c], F = fr[c], s0 = F[0]; let [, h, y, u, w] = F; for (let i = 0; i < B; i++) { const x = s0 + (s - s0) * (i + 1) / B; y = a * (y + x - h); h = x; const bp = (u + g * (y - w)) * a1, lo = w + g * bp; u = 2 * bp - u; w = 2 * lo - w; const z = y * .3 + bp * 2.4; o[i] += K.frame * z / (1 + .4 * Math.abs(z)); } fr[c] = [s, h, y, u, w]; }); }
    // turbochargers. When time is so slow that blades pass one by one, you hear them pass one by one.
    const rps = tcNow / 60, tl = Math.pow(rps / G.tcRps, 3), bp = rps * G.blades / slow; let ia = 0, ib = 0;
    // a rotor running away: seven seconds, exponential, no let up until it bursts (ATSB reports 186 and 191); 1.5 times service speed is assumed
    const was = runT; runT = f.tcRunaway ? runT + dt / slow : 0; const climb = 1 + .5 * (Math.exp(3 * Math.min(1, runT / 7)) - 1) / 19.09, mid = tc[tc.length >> 1]; if (was < 7.25 && runT >= 7.25) { doBark(2); relief = { l: 1.2, r: 1.2, e: 3, lev: 0, hz: 3200 }; for (const f of [47, 180, 690]) strike(0, tcAt(), 5, f, f * 2.3, .7, .3, 1.5, .002); }
    for (const t of tc) { const up = t !== mid ? 1 : runT > 7 ? 0 : climb; t.dip *= Math.exp(-dt / (.5 * slow)); t.b = (t.b + bp * t.k * dt) % 1; const q = near(t.x, G.yTc, G.zTc), a = up ** 4 * K.rotor * tl * .16 * (1 - .5 * long) * (bp < 25 ? 1 - .8 * (1 - bp / 25) * (.5 + .5 * Math.cos(TAU * t.b)) : 1); tone(rotor, t.v, 0, rps * t.k * Math.max(.1, up) * (1 - t.dip) * hld, a * q[0], a * q[1]); ia += q[0]; ib += q[1]; }
    const ik = K.intake * tl * .10; flow(one$.intake, 0, 1500 * hld, .5, ia * ik, ib * ik);
    // surge: the wheel lets go, the receiver blows back out through it, and it cannot bark again until the receiver has filled
    if (f.surge) { surgeIn -= dt / slow; if (surgeIn <= 0) { surgeIn = (C ? C.surge : 1.5) * (.93 + .14 * rnd()); doBark(1); } } else surgeIn = .15;
    bark *= Math.exp(-dt / (.22 * slow)); if (bark > 1e-4) { const q = tcAt(), e = bark * 6; flow(one$.bark, 0, (90 + 420 * bark) * hld, 1.1, e * q[0], e * q[1], 1); }
    relief.e *= Math.exp(-dt / ((relief.tau || .12) * slow)); flow(one$.rel, relief.lev, relief.hz * Math.sqrt(hld), .6, relief.e * relief.l, relief.e * relief.r);
    rail *= Math.exp(-dt / (1.2 * slow)); flow(one$.rail, 1, 2700 * hld, 22, rail * .3, rail * .4);
    // auxiliary blowers, gear mesh, rain in the crankcase, the hall, the ship
    { const q = near(G.x[n >> 1], G.yPort, 3.5), a = K.blower * .05 * (S.blowers == null ? S.blow ? go : 0 : +S.blowers); tone(fan, blow, 2, G.fanRps * hld, a * q[0], a * q[1]); flow(one$.blow, 2, 700 * hld, .6, a * 1.5 * q[0], a * 1.5 * q[1]); }
    { const q = near(G.gearX, G.yCrank + 1.5, 0), a = K.gear * .05 * run; tone(mesh, gear, 3, Math.abs(om) * slow / 360 * G.teeth / 8 * hld, a * q[0], a * q[1]); }
    const wet = run * run, bed = K.rain * wet * .05 * (1 - .8 * long); flow(one$.rain, 4, 2600 * Math.sqrt(hld), .5, bed, bed);
    if (S.u > 2 && rnd() < dt * 170 * wet / Math.pow(slow, .62)) { const r = Math.pow(rnd(), 2), k = K.rain * (.02 + .10 * r) * (1 + 1.2 * long), p = rnd(); strike(4, [1 - p, p], k, 1100 + 3800 * (1 - r) * rnd(), 5200, .2, .004 + .008 * r, .35, .001); }
    // after the last turn oil goes on dropping from the webs for a while: all that is left to hear down there
    drain = run > .05 ? 1 : drain * Math.exp(-te / 25); if (S.u > 2 && run <= .05 && rnd() < te * 2.5 * drain) { const p = rnd(); strike(4, [1 - p, p], .03, 1300 + 2200 * rnd(), 5200, .2, .009, .3, .001); }
    const pb = run * run * K.hull * .22 * (.8 + .2 * Math.sin(TAU * 6 * th / 360)); flow(one$.hull, 4, 33, .9, pb, pb, 1); flow(one$.room, 1, 320, .5, go * K.room * .035, go * K.room * .035);
    ring(); mix(oL, oR);
  }
  // steel between storeys: each deck takes level and top. Then the hall. Then a limiter that looks one block ahead.
  function mix(oL, oR) { oL.fill(0); oR.fill(0);
    for (const k of L5) { const dk = Math.abs(k - S.u), l = lp[k], L = bus[k][0], R = bus[k][1], gT = Math.pow(10, -dk / 4), fT = 15000 * (dk < 1 ? 1 - .8 * dk : .2 * Math.pow(.42, dk - 1)); l[4] += (1 - Math.exp(-TAU * fT / sr) - l[4]) * (tick < 9 ? 1 : .05); const g0 = l[5], g1 = tick < 9 ? gT : g0 + (gT - g0) * .05, q = l[4], dg = (g1 - g0) / B; let g = g0, [a, b, c, d] = l;
      for (let i = 0; i < B; i++) { g += dg; a += q * (L[i] * g - a); b += q * (a - b); c += q * (R[i] * g - c); d += q * (c - d); oL[i] += b; oR[i] += d; } l[0] = a; l[1] = b; l[2] = c; l[3] = d; l[5] = g1; }
    const [r0, r1, r2, r3] = rv, fb = .8; let pk = 0; for (let i = 0; i < B; i++) { const x = (oL[i] + oR[i]) * .2, a = r0.b[r0.i], b = r1.b[r1.i], c = r2.b[r2.i], d = r3.b[r3.i], h = (a + b + c + d) * .5;
      r0.l += .4 * (a - h - r0.l); r1.l += .4 * (b - h - r1.l); r2.l += .35 * (c - h - r2.l); r3.l += .35 * (d - h - r3.l); r0.b[r0.i] = x + fb * r0.l; r1.b[r1.i] = x + fb * r1.l; r2.b[r2.i] = fb * r2.l - x; r3.b[r3.i] = x + fb * r3.l;
      if (++r0.i >= r0.b.length) r0.i = 0; if (++r1.i >= r1.b.length) r1.i = 0; if (++r2.i >= r2.b.length) r2.i = 0; if (++r3.i >= r3.b.length) r3.i = 0;
      const y = oL[i] += (a + c) * .8, z = oR[i] += (b + d) * .8; pk = Math.max(pk, y < 0 ? -y : y, z < 0 ? -z : z); }
    const m0 = master; master += ((muted || age > 1.5 ? 0 : 1) - master) * .012; if (G.raw) { master = 1; return; }
    const want = Math.min(1, .89 / (pk * G.gain + 1e-9)); hold = Math.min(want, hold + (1 - hold) * .004); const g0 = gainNow, g1 = hold; let top = 0;
    for (let i = 0; i < B; i++) { const k = (i + 1) / B, g = (g0 + (Math.min(g1, g0) - g0) * k) * G.gain * (m0 + (master - m0) * k), a = dly[0][i] * g, b = dly[1][i] * g; dly[0][i] = oL[i]; dly[1][i] = oR[i]; oL[i] = clamp(a, -.98, .98); oR[i] = clamp(b, -.98, .98); if (a > top) top = a; }
    gainNow = g1; peak = Math.max(top, peak * .97); }
  const tL = new Float32Array(B), tR = new Float32Array(B); let have = 0; // any block length
  function process(L, R) { for (let i = 0; i < L.length;) { if (!have) { if (G) block(tL, tR); have = B; } const k = Math.min(have, L.length - i), o = B - have; for (let j = 0; j < k; j++) { L[i + j] = tL[o + j]; R[i + j] = tR[o + j]; } have -= k; i += k; } }
  return { set, process, meter: () => peak };
}

// analysis/failures.json, told to the voices above
const VOICE = { 'broken-ring': c => ({ ringBlowby: c }), 'scavenge-fire': c => ({ scavengeFire: c }), 'broken-tie-rod': c => ({ looseTieRod: c }), scuffing: c => ({ scuffing: c }), surge: () => ({ surge: true }), overspeed: () => ({ overspeed: true }), 'crosshead-wipe': (c, o) => ({ hotBearing: { part: 'crosshead_shell', cyl: c, C: o.C ?? 200, at_deg: o.at_deg } }) };
const LEVEL = { top: 0, fire: 1, scavenge: 2, crosshead: 3, crank: 4 };

// What the audio thread needs to know about the iron, from engine.json where it is there.
function iron(E) {
  const v = (k, d) => { const q = k.split('.').reduce((o, p) => o?.[p], E)?.v; return typeof q === 'number' && isFinite(q) ? q : d; };
  const n = v('geometry.cylinders', 14), pitch = v('geometry.pitch', 1.68), ga = v('geometry.gear_after_cyl', 7), gb = v('geometry.gear_bay', .91), stroke = v('geometry.stroke', 2.5), rod = v('geometry.rod_length', 2.88), R = stroke / 2;
  const x = Array.from({ length: n }, (_, i) => i * pitch + (i >= ga ? gb : 0)), order = E?.running?.firing_order?.v || x.map((_, i) => i + 1), xh = R + rod, top = xh + v('heights.crosshead_to_crown', 4465) / 1000, jack = xh + (v('heights.column_top_above_tdc_crosshead', 670) + v('heights.jacket_height', 2200)) / 1000, m = Math.max(1, v('turbo.count', Math.round(n / 3.5)));
  return { x, order, lag: x.map((_, i) => Math.max(0, order.indexOf(i + 1)) * 360 / n), R, rod, bore: v('geometry.bore', .96), clear: stroke / (v('gas_exchange.compression_ratio', 18) - 1), lift: v('gas_exchange.valve_lift', .118), dps: v('rating.speed', 102) * 6, mass: v('masses.reciprocating', 17834),
    yTop: v('geometry.height_above_shaft', 10.9) - .9, yFire: top - .3, yPort: top - stroke, yXh: xh - R, yCrank: 0, yTc: jack + v('layout.turbocharger_z_above_jacket', 1184) / 1000, zTc: -v('layout.turbocharger_y', 4020) / 1000, tcx: Array.from({ length: m }, (_, i) => (i + .5) / m * x[n - 1]),
    tcRps: v('sound.rotor_speed_full', 10203) / 60, blades: v('sound.compressor_blades', 11), fanRps: 59, gearX: x[Math.min(n - 1, ga - 1)] + (pitch + gb) / 2, teeth: E?.layout?.gear_teeth?.v?.[0] || 122,
    fSpindle: v('sound.valve_steel_speed', 5000) / (2 * v('valve.spindle_length', 1865) / 1000), fOil: v('sound.oil_speed', 1300) / (4 * v('sound.servo_pipe', 3)), receiver: v('sound.receiver_area', 3.1) * (x[n - 1] + pitch), rooms: [jack + 3.4, top - .15, top - stroke + .27, xh - 1.55, 1.05], gain: 1.2, mix: MIX };
}

// Whatever shape the cycle comes in, turn it into 361 steps after top centre, scaled to about 1.
function tables(cy, I) {
  const D = [...Array(361).keys()], F = f => Float32Array.from(D, f), peak = a => a.reduce((m, x) => Math.max(m, Math.abs(x)), 1e-9), centred = (cy.theta?.[0] ?? (cy.valveLift ? -180 : 0)) < -1;
  const get = (c, ...ks) => { const a = c[ks.find(k => c[k]?.length)]; return a && F(d => { const x = ((d + (centred ? 180 : 0)) % 360) / 360 * (a.length - 1), i = Math.floor(x); return a[i] + ((a[i + 1] ?? a[i]) - a[i]) * (x - i); }); };
  const psc = cy.pscav || cy.p_scav || (cy.pexh || 3.6) / .92, pex = cy.pexh || psc * .92, area = Math.PI * I.bore * I.bore / 4, w = I.dps * Math.PI / 180, rr = I.R / I.rod, sn = d => Math.sin(d * Math.PI / 180), cs = d => Math.cos(d * Math.PI / 180);
  const L0 = get(cy, 'valve', 'valveLift') || F(() => 0), A0 = get(cy, 'ports', 'portArea') || F(() => 0), lm = peak(L0), am = peak(A0);
  const one = (c, fuel) => { const p = get(c, 'p'), T = get(c, 'T') || p.map(x => 300 + 8 * x), lift = (get(c, 'valve', 'valveLift') || L0).map(x => x / lm), mach = p.map(x => Math.min(1, Math.sqrt(6 * (Math.pow(Math.max(1.0001, x / pex), .25) - 1))));
    // flow past the valve, about 1 at the height of blowdown; flow through the ports, negative when it blows back
    const mex = F(d => lift[d] * Math.PI * .4 * I.lift * p[d] * 1e5 * mach[d] * .7 / Math.sqrt(287 * T[d]) / 60), msc = F(d => { const q = psc - p[d]; return Math.sign(q) * A0[d] / am * Math.min(1.3, Math.sqrt(Math.abs(q) / .35)); });
    const side = F(d => { const b = rr * sn(d); return ((p[d] - psc) * 1e5 * area - I.mass * I.R * w * w * (cs(d) + rr * cs(2 * d))) * b / Math.sqrt(1 - b * b) / 2.2e6; });
    let open = 120, shut = 270, close0 = 240, seat = .6; for (let d = 60; d < 300; d++) { if (lift[d] < .02 && lift[d + 1] >= .02) open = d; if (lift[d] > .97 && lift[d + 1] <= .97) close0 = d; if (lift[d] > .02 && lift[d + 1] <= .02) { shut = d + 1; seat = Math.min(1.2, .4 + 12 * Math.max(0, lift[d - 1] - lift[d])); } }
    return { p, T, lift, mach, mex, msc, side, dp: F(d => p[Math.min(360, d + 1)] - p[Math.max(0, d - 1)]).map(x => x / 2), ev: { open, shut, close0, seat }, inj: fuel ? fuel[0] : F(() => 0), burn: fuel ? fuel[1] : F(() => 0) }; };
  const inj = get(cy, 'inj', 'injection') || F(d => d > 1 && d < 20 ? 1 : 0), burn = get(cy, 'hrr', 'burn') || inj, bm = Math.max(cy.hrr ? 3e5 : 180, peak(burn)), im = peak(inj), M = one(cy, [inj.map(x => x / im), burn.map(x => Math.max(0, x) / bm)]), k = cy.cut?.p ? cy.cut : cy.motored?.p ? cy.motored : null;
  M.cut = one(k || { ...cy, p: D.map(d => { const q = d < 180 ? 360 - d : d; return M.p[Math.min(359, q)]; }), T: null, theta: null }); M.inj0 = Math.max(0, M.inj.findIndex(x => x > .05)); M.inj1 = M.inj0 + M.inj.filter(x => x > .05).length;
  M.x = F(d => { const q = rr * sn(d); return I.R * (1 - cs(d)) + I.rod * (1 - Math.sqrt(1 - q * q)); }); M.v = F(d => sn(d) * (1 + rr * cs(d)));
  // one breath of surge: the receiver loses 15% of its pressure and the wheel makes it up with a fifth of its flow
  M.psc = psc; M.surge = Math.min(4, I.receiver * psc * 1e5 * .15 / (1.4 * 287 * (cy.Tscav || 315)) / (.2 * (cy.airFlow || 43 * psc))); return M;
}

export const HEAR = {
  ringBlowby: 'A hiss from the scavenge space, once a turn, strongest as that cylinder fires.', surge: 'A bark from the turbocharger, and again each time the receiver has refilled.', scavengeFire: 'Little of its own. Listen for the turbochargers: they may begin to surge.',
  valveLeak: 'A thin blowing at the cover while the valve should be shut. The thermometer tells you sooner.', looseTieRod: 'You will feel it before you hear it. Lay a finger across the nut and the jacket.', hotBearing: 'Nothing. A bearing on its way out makes no sound you can hear over this.', overspeed: 'Every beat too close to the last.',
  scuffing: 'A dry squeal, twice a turn, loudest at mid stroke.', tcRunaway: 'The whine climbs and does not stop climbing. Do not look at it. Move.', cutStillFiring: 'Lay a hand on its fuel pipe. It is still beating, fast, like a machine gun.'
};
export const HEAR_SRC = { ringBlowby: 'published', surge: 'published', scavengeFire: 'published sign; the low rumble is assumed', valveLeak: 'published sign is temperature; the sound is assumed', looseTieRod: 'published sign is movement; the thud is assumed', hotBearing: 'assumed', overspeed: 'computed', scuffing: 'assumed', tcRunaway: 'published', cutStillFiring: 'published as felt; the tick is assumed' };

export function createSound(engine) {
  const I = iron(engine); let ctx = null, node = null, dsp = null, lastC = null, sentC = null, peak = 0, muted = false, orderKey = I.order.join();
  function pack(st) { const S = {}, m = { S }, n = I.x.length, r = I.rooms; if (st.theta != null) S.th = st.theta; if (st.omega != null) S.om = st.omega * 180 / Math.PI; S.slow = Math.max(1, Math.min(2000, st.slow || 1));
    const w = Math.max(1, Math.min(n, st.bay || 1)), i = Math.max(0, Math.min(n - 2, Math.floor(w - 1))); S.bay = w; S.x = I.x[i] + ((I.x[i + 1] ?? I.x[i]) - I.x[i]) * (w - 1 - i);
    if (st.height != null) { S.y = st.height; let u = 0; while (u < 3 && st.height < r[u + 1]) u++; S.u = Math.max(0, Math.min(4, u + (r[u] - st.height) / (r[u] - r[u + 1]))); } else { S.u = LEVEL[st.storey] ?? 1; S.y = r[S.u]; } S.lev = Math.round(S.u);
    S.air = st.air?.length ? [...st.air] : null; S.tcRpm = st.tcRpm ?? null; S.blowers = st.blowers ?? null; S.cut = [...(st.cut || [])]; S.f = { ...(st.faults || {}) }; for (const o of [].concat(S.f.failure || [])) Object.assign(S.f, VOICE[o.id]?.(o.cyl || Math.round(w), o)); delete S.f.failure; const c = st.cycle || sentC; if (c && c !== sentC) { sentC = c; S.tc = c.tcRpm ?? c.tc_rpm ?? 9900; S.blow = !!(c.blowersOn ?? ((c.pscav || c.p_scav || 9) < 1.46)); m.C = tables(c, I); }
    const o = st.firingOrder; if (o?.length === n && o.join() !== orderKey) { orderKey = o.join(); I.lag = I.x.map((_, k) => Math.max(0, o.indexOf(k + 1)) * 360 / n); m.G = I; } return m; }
  const send = m => { if (dsp) dsp.set(m); else node?.port.postMessage(m); };
  return {
    async start() { if (ctx) { await ctx.resume(); return; }
      ctx = new (globalThis.AudioContext || globalThis.webkitAudioContext)({ latencyHint: 'interactive' });
      const src = `const core=${core.toString()};registerProcessor('engine-sound',class extends AudioWorkletProcessor{constructor(){super();this.c=core(sampleRate,${HOLD},${RING});this.k=0;this.port.onmessage=e=>this.c.set(e.data)}process(i,o){const a=o[0];this.c.process(a[0],a[1]||a[0]);if(++this.k%40==0)this.port.postMessage(this.c.meter());return true}});`;
      // a page opened from disk may load a module from a data: address but not from a blob; a strict server may be the other way round
      try { const W = ctx.audioWorklet; await W.addModule('data:text/javascript;charset=utf-8,' + encodeURIComponent(src)).catch(() => W.addModule(URL.createObjectURL(new Blob([src], { type: 'text/javascript' })))); node = new AudioWorkletNode(ctx, 'engine-sound', { numberOfInputs: 0, outputChannelCount: [2] }); node.port.onmessage = e => { peak = e.data; }; }
      catch { dsp = core(ctx.sampleRate, HOLD, RING); node = ctx.createScriptProcessor(2048, 0, 2); node.onaudioprocess = e => dsp.process(e.outputBuffer.getChannelData(0), e.outputBuffer.getChannelData(1)); } // older browsers
      send({ G: I, muted }); sentC = null; if (lastC) send(pack(lastC)); node.connect(ctx.destination); await ctx.resume(); },
    mute(on) { muted = !!on; if (node) send({ muted }); },
    update(st) { lastC = st; if (node) send(pack(st)); },
    once(name, o) { if (node) send({ once: name, o }); },
    level: () => ({ peak: dsp ? dsp.meter() : peak, thread: dsp ? 'page' : node ? 'audio' : 'off' }),
    stop() { ctx?.close(); ctx = node = dsp = null; },
    renderOffline(state, seconds, { rate = 48000, once = [], raw = false, mix = MIX } = {}) { const keep = sentC, c = core(rate, HOLD, RING), n = Math.round(seconds * rate), L = new Float32Array(n), R = new Float32Array(n), hop = 800, live = typeof state === 'function'; sentC = null; let th = null;
      for (let i = 0; i < n; i += hop) { const t = i / rate, st = live ? state(t) : state; th ??= st.theta || 0; const m = pack({ ...st, theta: th }); if (!i || m.G) c.set({ G: { ...I, raw, mix: { ...MIX, ...mix } } }); delete m.G; c.set(m); for (const o of once) if (o.t >= t && o.t < t + hop / rate) c.set({ once: o.name, o }); const e = Math.min(n, i + hop); c.process(L.subarray(i, e), R.subarray(i, e)); th += (st.omega || 0) * 180 / Math.PI * hop / rate; }
      sentC = keep; const out = L.map((x, i) => (x + R[i]) / 2); return Object.assign(out, { left: L, right: R, sampleRate: rate }); }
  };
}
