// shake.js: what the running gear does to the shaft, the frame, the ship and the person on the grating.
// ES module, no imports, no DOM. Every number comes from the design object (engine.json); a missing one throws.
//
//   shake(design, cycle, { rpm, cut: [3], firingOrder, station })
//   shake(design, { rpm, load, cut })            same thing on the built-in pressure trace
//
// cycle = { theta:[deg after TDC, uniform, 0..360 or -180..180], p:[bar abs], p_scav:bar, motored?:{p:[bar]} } or a result of cycle.js as it is
// Same shaft, same losses and same frame as analysis/torsion.py and analysis/frame.py; analysis/shake_check.py holds the two against each other.
// Angles: crank degrees after top dead centre of cylinder 1. Harmonic n means A*cos(n*theta + phase).
// Page axes: x along the shaft to the free end, y up, z toward the fuel side.

const RAD = Math.PI / 180, G = 9.80665, PATM = 1.013e5;

const read = d => path => {
  let o = d;
  for (const k of path.split('.')) o = o == null ? undefined : o[k];
  const v = o != null && typeof o === 'object' && 'v' in o ? o.v : o;
  if (v == null) throw new Error(`shake.js needs ${path} in engine.json`);
  return v;
};

// ---------- one cylinder ----------
export function slider(r, l, th) {              // th in rad after TDC
  const s = Math.sin(th), c = Math.cos(th), lam = r / l, q = Math.sqrt(1 - lam * lam * s * s);
  const x = r * (1 - c) + l * (1 - q);                                     // down from TDC
  const dx = r * s + r * lam * s * c / q;                                  // dx/dth
  const d2x = r * c + r * lam * ((c * c - s * s) / q + lam * lam * s * s * c * c / (q * q * q));
  return { x, dx, d2x, tan: lam * s / q, cos: q };                         // tan, cos of rod angle
}

// Simple Seiliger trace: used only until cycle.js hands over a computed one.
export function seiliger(design, load = 1, fuel = true, N = 720) {
  const g = read(design), r = g('geometry.stroke') / 2, l = g('geometry.rod_length'), S = 2 * r;
  const pmax = g('rating.pmax_full') * Math.min(1, 0.31 + 0.755 * load - 0.065 * load * load) * 1e5;
  const ps = (1.05 + 2.75 * Math.pow(load, 1.1)) * 1e5, evc = 265, evo = 115, clr = S * 0.0525;
  const vol = d => slider(r, l, d * RAD).x + clr, n1 = 1.36, n2 = 1.30, p = new Float64Array(N);
  const pc = d => ps * Math.pow(vol(evc) / vol(d), n1), pcomp = pc(0);
  const pk = fuel ? Math.max(pmax, pcomp) : pcomp, cut = 24 * Math.pow(load, 0.6);
  const vk = vol(fuel ? cut : 0), pkk = fuel ? pk * 0.86 : pk;
  for (let i = 0; i < N; i++) {
    const d = i * 360 / N;
    let q;
    if (d >= evc) { q = pc(d); if (fuel && d > 350) q += 0; }
    else if (d >= evo) { const pe = pkk * Math.pow(vk / vol(evo), n2); q = ps + (pe - ps) * Math.exp(-(d - evo) / 9); }
    else if (!fuel) q = pkk * Math.pow(vk / vol(d), n1 - 0.01);
    else if (d < 12) q = pcomp + (pk - pcomp) * Math.sin(d / 12 * Math.PI / 2);
    else if (d < cut) q = pk + (pkk - pk) * (d - 12) / Math.max(1e-6, cut - 12);
    else q = pkk * Math.pow(vk / vol(d), n2);
    p[i] = q / 1e5;
  }
  return { theta: Array.from(p, (_, i) => i * 360 / N), p: Array.from(p), p_scav: ps / 1e5 };
}

function motoredFrom(design, cyc) {             // same trapped air, no fuel, valves still working
  if (cyc.motored && cyc.motored.p) return cyc.motored.p;
  const g = read(design), r = g('geometry.stroke') / 2, l = g('geometry.rod_length'), n = cyc.p.length;
  const at = d => cyc.p[Math.round(d * n / 360) % n], step = 360 / n;
  const pc0 = at(330), pc1 = at(345), S = 2 * r;
  // clearance from the compression line itself: p v^1.36 constant between 330 and 345 deg
  const x = d => slider(r, l, d * RAD).x, k = Math.pow(pc1 / pc0, 1 / 1.36);
  let clr = (x(330) - k * x(345)) / (k - 1);
  if (!(clr > 0.01 * S && clr < 0.2 * S)) clr = 0.0525 * S;
  const c = pc0 * Math.pow(x(330) + clr, 1.36);
  return cyc.p.map((q, i) => {
    const d = i * step;
    if (d >= 180) return d > 330 ? c / Math.pow(x(d) + clr, 1.36) : q;
    return Math.max(cyc.p_scav, c * 0.985 / Math.pow(x(d) + clr, 1.36));
  });
}

function fold(design, cyc) {                     // one turn from top dead centre, first sample not repeated at the end
  const g0 = cyc.theta ? cyc.theta[0] : 0, m = cyc.p.length, whole = cyc.theta && Math.abs(cyc.theta[m - 1] - g0 - 360) < 1e-6, n = whole ? m - 1 : m, k = Math.round(-g0 * n / 360);
  const turn = y => Array.from({ length: n }, (_, i) => y[(i + k + n) % n]), dead = cyc.motored || cyc.cut || cyc.dead, out = { p: turn(cyc.p), p_scav: cyc.p_scav ?? cyc.pscav };
  if (dead && dead.p) out.motored = { p: turn(dead.p) };
  return out;
}

function fourier(y, orders) {                    // y over one turn; returns [a0,[{c,s}]] y = a0 + sum c cos + s sin
  const N = y.length, out = [0], C = new Float64Array(N), S = new Float64Array(N);
  for (let i = 0; i < N; i++) { out[0] += y[i] / N; C[i] = Math.cos(2 * Math.PI * i / N); S[i] = Math.sin(2 * Math.PI * i / N); }
  for (let n = 1; n <= orders; n++) {
    let c = 0, s = 0;
    for (let i = 0, q = 0; i < N; i++, q = (q + n) % N) { c += y[i] * C[q]; s += y[i] * S[q]; }
    out.push([2 * c / N, 2 * s / N]);
  }
  return out;
}

// complex helpers: harmonic A cos(n th + ph) is Re(Z e^{i n th}), Z = c - i s
const add = (a, b) => [a[0] + b[0], a[1] + b[1]], mul = (a, b) => [a[0] * b[0] - a[1] * b[1], a[0] * b[1] + a[1] * b[0]];
const div = (a, b) => { const d = b[0] * b[0] + b[1] * b[1]; return [(a[0] * b[0] + a[1] * b[1]) / d, (a[1] * b[0] - a[0] * b[1]) / d]; };
const sc = (a, k) => [a[0] * k, a[1] * k], abs = a => Math.hypot(a[0], a[1]), rot = (a, ph) => mul(a, [Math.cos(ph), Math.sin(ph)]);
const amp = (z, order, hz) => ({ order, hz, amp: abs(z), phase: Math.atan2(z[1], z[0]) });

// ---------- shaft: propeller, line in NL pieces, flywheel, cylinders 1..N with the gear wheel between, free end, damper ----------
const NL = 8;
export function shaftModel(design, N, lineLength) {
  const g = read(design), k = g('shaft.throw_stiffness'), Jc = g('shaft.throw_inertia'), gap = g('geometry.gear_after_cyl'), L0 = g('shaft.line_length'), len = (lineLength || L0) / L0;
  const pitch = g('geometry.pitch'), bay = g('geometry.gear_bay'), kl = g('shaft.line_stiffness') / len, Jl = g('shaft.line_inertia') * len;
  const J = [], K = [], C = [], name = [], cylAt = [];          // K[i] joins mass i and i+1; C is damping inside that shaft
  const push = (nm, j, kNext, cNext = 0) => { name.push(nm); J.push(j); K.push(kNext); C.push(cNext); };
  push('propeller', g('shaft.propeller_inertia_wet') + Jl / 2 / NL, kl * NL);
  for (let i = 1; i < NL; i++) push('line', Jl / NL, kl * NL);
  push('flywheel', g('shaft.flywheel_inertia') + Jl / 2 / NL, k * 1.2);
  const kg = k * 2 * pitch / (pitch + bay);                       // half of the long gap between the two middle cylinders
  for (let c = 1; c <= N; c++) {
    cylAt[c - 1] = J.length;
    push(`cyl ${c}`, Jc, c === gap ? kg : c === N ? k * 1.6 : k);
    if (c === gap && c < N) push('gear wheel', g('shaft.gear_inertia'), kg);
  }
  push('free end', g('shaft.free_end_inertia'), g('shaft.damper_stiffness'), g('shaft.damper_damping'));
  push('damper ring', g('shaft.damper_inertia'), 0);
  return { J, K, C, name, cylAt, fly: NL, loss: 2 * g('shaft.internal_loss') };
}

// forced response at angular frequency w to complex torques T[i]; tridiagonal, complex Thomas
const spring = (m, w, i) => [m.K[i], w * m.C[i] + m.loss * m.K[i]];
function forced(m, w, T, cProp) {
  const n = m.J.length, a = [], b = [], x = [];
  for (let i = 0; i < n; i++) {
    let d = [-w * w * m.J[i], i === 0 ? w * cProp : 0];
    if (i > 0) d = add(d, spring(m, w, i - 1));
    if (i < n - 1) d = add(d, spring(m, w, i));
    a.push(d); b.push(T[i]);
  }
  for (let i = 1; i < n; i++) { const k = spring(m, w, i - 1), f = div(sc(k, -1), a[i - 1]); a[i] = add(a[i], mul(f, k)); b[i] = add(b[i], sc(mul(f, b[i - 1]), -1)); }
  x[n - 1] = div(b[n - 1], a[n - 1]);
  for (let i = n - 2; i >= 0; i--) x[i] = div(add(b[i], mul(spring(m, w, i), x[i + 1])), a[i]);
  return x;
}

// ---------- hull: free-free beam, vertical bending ----------
function hullModes(design) {
  const g = read(design), L = g('hull.length'), M = g('hull.mass') * 1e3, f2 = g('hull.two_node_freq'), z = g('hull.damping');
  const out = [{ f: 0, z: 0, m: M, phi: () => 1, dphi: () => 0 }, { f: 0, z: 0, m: M / 12, phi: s => s - 0.5, dphi: () => 1 / L }];
  for (let j = 1; j <= 12; j++) {
    const B = j === 1 ? 4.73004 : (j + 0.5) * Math.PI, sg = (Math.cosh(B) - Math.cos(B)) / (Math.sinh(B) - Math.sin(B));
    const phi = s => Math.cosh(B * s) + Math.cos(B * s) - sg * (Math.sinh(B * s) + Math.sin(B * s));
    const phiS = s => B * s > 12 ? Math.cos(B * s) - Math.sin(B * s) + (s > 0.8 ? phi(1 - s) * (j % 2 ? 1 : -1) : 0) : phi(s);
    const dphi = s => (phiS(Math.min(1, s + 1e-4)) - phiS(Math.max(0, s - 1e-4))) / (2e-4 * L);
    out.push({ f: f2 * j, z: z * Math.sqrt(j), m: M, phi: phiS, dphi });      // f rises about linearly with nodes (shear, added water)
  }
  return out;
}

export function shake(design, cycle, opt) {
  if (cycle && !cycle.p) { opt = cycle; cycle = opt.cycle || null; }
  opt = opt || {};
  const g = read(design), N = g('geometry.cylinders'), r = g('geometry.stroke') / 2, l = g('geometry.rod_length');
  const rpmMax = g('rating.speed'), rpm = opt.rpm || rpmMax, load = opt.load != null ? opt.load : Math.pow(rpm / rpmMax, 3);
  const cut = new Set(opt.cut || opt.cutCylinders || []), order = opt.firingOrder || g('running.firing_order');
  if (order.length !== N || new Set(order).size !== N) throw new Error(`firing order must name all ${N} cylinders once`);
  const cyc = cycle ? fold(design, cycle) : seiliger(design, Math.max(0.05, load)), mot = cycle ? motoredFrom(design, cyc) : seiliger(design, Math.max(0.05, load), false).p;
  const I = cyc.p.length, w = rpm * 2 * Math.PI / 60, hz = rpm / 60, H = opt.orders || 24;
  const A = Math.PI / 4 * g('geometry.bore') ** 2, mrec = g('masses.reciprocating');
  const mrot = g('masses.crank_unbalance') + g('masses.conrod_rotating_share') * g('masses.connecting_rod');
  const pitch = g('geometry.pitch'), bay = g('geometry.gear_bay'), gap = g('geometry.gear_after_cyl');
  const X = Array.from({ length: N }, (_, i) => i * pitch + (i >= gap ? bay : 0)), xc = (X[0] + X[N - 1]) / 2;
  const fire = Array(N); order.forEach((c, j) => { fire[c - 1] = j * 360 / N; });

  // one cylinder, firing and cut, over a turn
  const one = p => {
    const o = { gas: [], net: [], side: [], rod: [], tangential: [], radial: [], torque: [] };
    for (let i = 0; i < I; i++) {
      const s = slider(r, l, 2 * Math.PI * i / I), gas = (p[i] - cyc.p_scav) * 1e5 * A;
      const F = gas + mrec * G - mrec * w * w * s.d2x, th = 2 * Math.PI * i / I;
      o.gas.push(gas); o.net.push(F); o.side.push(F * s.tan); o.rod.push(F / s.cos);
      o.torque.push(F * s.dx);
      o.tangential.push(F * s.dx / r); o.radial.push(F * Math.cos(th) - F * s.tan * Math.sin(th) - mrot * r * w * w);
    }
    return o;
  };
  const on = one(cyc.p), off = one(mot);
  const run = Array.from({ length: N }, (_, k) => cut.has(k + 1) ? off : on);
  const shift = Array.from({ length: N }, (_, k) => fire[k] / 360 * I);
  const lag = (y, k, i) => { const s = i - shift[k], a = Math.floor(s), f = s - a, m = q => ((q % I) + I) % I; return y[m(a)] * (1 - f) + y[m(a + 1)] * f; };

  // torque at the flywheel if the shaft were rigid
  const fT = { on: fourier(on.torque, H), off: fourier(off.torque, H) }, fN = { on: fourier(on.side, H), off: fourier(off.side, H) };
  const pick = (f, k) => cut.has(k + 1) ? f.off : f.on;
  const vec = (f, k, n) => rot([pick(f, k)[n][0], -pick(f, k)[n][1]], -n * fire[k] * RAD);
  const mean = run.reduce((s, _, k) => s + pick(fT, k)[0], 0);

  // free moments of the moving masses: these do not know whether a cylinder fires
  const lam = r / l, mv = [0, 0], mh = [0, 0], m2 = [0, 0], f1 = [0, 0], f2 = [0, 0];
  for (let k = 0; k < N; k++) {
    const a = -fire[k] * RAD, e1 = [Math.cos(a), Math.sin(a)], e2 = [Math.cos(2 * a), Math.sin(2 * a)], x = X[k] - xc;
    const F1 = (mrec + mrot) * r * w * w, F2 = mrec * lam * r * w * w;
    mv[0] += F1 * x * e1[0]; mv[1] += F1 * x * e1[1]; mh[0] += mrot * r * w * w * x * e1[0]; mh[1] += mrot * r * w * w * x * e1[1];
    m2[0] += F2 * x * e2[0]; m2[1] += F2 * x * e2[1]; f1[0] += F1 * e1[0]; f1[1] += F1 * e1[1]; f2[0] += F2 * e2[0]; f2[1] += F2 * e2[1];
  }

  // shaft twist, order by order, on top of the steady wind-up. A throw that swings drags its piston along, and the guide feels that too.
  const sm = shaftModel(design, N), cProp = 2.2 * Math.abs(mean) / w, drag = 0.5 * mrec * r * r;
  const push = n => { const q = sm.J.map(() => [0, 0]); for (let k = 0; k < N; k++) q[sm.cylAt[k]] = n === 1 ? add(vec(fT, k, 1), rot([0, -mrot * G * r], -fire[k] * RAD)) : vec(fT, k, n); return q; };        // gas, inertia, and the weight of what hangs on the crank
  const tw = [], prop = [], T = [], Hm = [], Xm = [], Xg = [];
  for (let n = 1; n <= H; n++) {
    const Tq = push(n), x = forced(sm, n * w, Tq, cProp); tw.push(x); prop.push(x[0]);
    let t = [0, 0], hm = [0, 0], xm = [0, 0];
    for (let k = 0; k < N; k++) { const i = sm.cylAt[k], q = add(vec(fT, k, n), sc(x[i], drag * (n * w) ** 2)); t = add(t, vec(fT, k, n)); hm = add(hm, q); xm = add(xm, sc(q, (X[k] - xc) / pitch)); }
    let xg = [0, 0]; for (let k = 0; k < N; k++) xg = add(xg, sc(vec(fN, k, n), X[k] - xc));                                    // the moment makers print: guide force times distance along the engine
    T.push(amp(t, n, n * hz)); Hm.push(hm); Xm.push(xm); Xg.push(xg);
  }
  const wind = sm.J.map(() => 0); { let q = -mean; for (let i = 0; i < sm.J.length - 2; i++) { const c = sm.cylAt.indexOf(i); if (c >= 0) q += pick(fT, c)[0]; wind[i + 1] = wind[i] - q / sm.K[i]; } wind[wind.length - 1] = wind[wind.length - 2]; }
  // section torque in each span, worst alternating sum over a turn
  const span = i => {
    let hi = -1e99, lo = 1e99; const s = tw.map((x, j) => mul(spring(sm, (j + 1) * w, i), add(x[i + 1], sc(x[i], -1))));
    for (let j = 0; j < 180; j++) { let q = 0; for (let n = 1; n <= H; n++) { const a = n * j * 2 * RAD; q += s[n - 1][0] * Math.cos(a) - s[n - 1][1] * Math.sin(a); } hi = Math.max(hi, q); lo = Math.min(lo, q); }
    return { all: (hi - lo) / 2, order: s.map(abs) };
  };
  const dj = g('geometry.main_journal_diameter'), Wp = Math.PI / 16 * dj ** 3;
  const crank = [], line = []; for (let i = 0; i < sm.J.length - 2; i++) (i < sm.fly ? line : crank).push(span(i));
  const crankAlt = Math.max(...crank.map(q => q.all)), lineWorst = line.reduce((a, b) => b.all > a.all ? b : a), lineAlt = lineWorst.all, lineOrder = 1 + lineWorst.order.indexOf(Math.max(...lineWorst.order));
  const dl = g('shaft.line_diameter'), Wl = Math.PI / 16 * dl ** 3;

  // how unevenly the crank turns, once a turn: the part a missing cylinder makes. Speed swing is A cos(theta + phase), theta from top dead centre of cylinder 1.
  const unevenly = (len, damp) => { const m = len ? shaftModel(design, N, len) : sm, x = forced(m, w, push(1), cProp * damp), c = sc(m.cylAt.reduce((q, i) => add(q, x[i]), [0, 0]), 1 / N); return { speed: mul(c, [0, 1]), twist: add(x[m.fly], sc(x[0], -1)) }; };
  const s1 = unevenly(0, 1), tries = [[100, 1], [150, 1], [0, 0.67], [0, 1.5], [0, 1]].map(q => unevenly(...q)), range = f => { const v = tries.map(f); return [Math.min(...v), Math.max(...v)]; };
  // the shaft seen from outside, free end to propeller: every mass, its place, its steady wind-up under the brake torque (free end zero) and its swing by order
  const rub = g('friction.fmep') * 1e5 * A * 2 * r / (2 * Math.PI), brake = mean - N * rub, seen = sm.J.map((_, i) => i).slice(0, -1).reverse(), flange = -g('shaft_line.flange_to_cyl1') / 1000, Ll = g('shaft.line_length');
  const steady = sm.J.map(() => 0); { let q = -brake; for (let i = 0; i < sm.J.length - 2; i++) { const c = sm.cylAt.indexOf(i); if (c >= 0) q += pick(fT, c)[0] - rub; steady[i + 1] = steady[i] - q / sm.K[i]; } }
  const place = i => i <= sm.fly ? flange - Ll * (1 - i / NL) : sm.cylAt.includes(i) ? X[sm.cylAt.indexOf(i)] : sm.name[i] === 'gear wheel' ? (X[gap - 1] + X[gap]) / 2 : X[N - 1] + g('shaft_line.last_cyl_to_damper') / 1000;
  const twist = { masses: seen.map(i => sm.name[i]), x_m: seen.map(place), mean_deg: seen.map(i => (steady[i] - steady[sm.J.length - 2]) / RAD), line_mean_deg: (steady[sm.fly] - steady[0]) / RAD,
    harmonics: seen.map(i => tw.map((x, j) => amp(sc(x[i], 1 / RAD), j + 1, (j + 1) * hz))),                                     // [mass][order-1] = { order, hz, amp (deg), phase }: amp * cos(order * theta + phase)
    osc: deg => seen.map(i => tw.reduce((q, x, j) => q + x[i][0] * Math.cos((j + 1) * deg * RAD) - x[i][1] * Math.sin((j + 1) * deg * RAD), 0) / RAD),
    speed_rpm: deg => seen.map(i => tw.reduce((q, x, j) => q - (j + 1) * (x[i][0] * Math.sin((j + 1) * deg * RAD) + x[i][1] * Math.cos((j + 1) * deg * RAD)), 0) * rpm) };
  const swing = { order: 1, hz, speed_pct: abs(s1.speed) * 100, speed_rpm: abs(s1.speed) * rpm, phase_rad: Math.atan2(s1.speed[1], s1.speed[0]), line_twist_deg: abs(s1.twist) / RAD, line_twist_phase_rad: Math.atan2(s1.twist[1], s1.twist[0]),
    band: { speed_pct: range(q => abs(q.speed) * 100), line_twist_deg: range(q => abs(q.twist) / RAD), why: 'shaft line of 100 to 150 m instead of 121, propeller damping a third less to half more' } };

  // the platform: rocking (H), twisting (X), hull bending (heave), thrust pulsation (surge)
  const Mdry = g('geometry.mass_dry') * 1e3, share = g('frame.moving_share'), zf = g('frame.damping'), foot = g('heights.bedplate_foot') / 1000, top = l + r + g('heights.crosshead_to_crown') / 1000;       // cylinder-top level, where the maker measured
  const st = Object.assign({ x: X[Math.min(N, 3) - 1], y: g('frame.station_height') }, opt.station || {});
  const sdof = (F, m, f, z, n) => { const wn = 2 * Math.PI * f, q = n * w; return div(F, [m * (wn * wn - q * q), m * 2 * z * wn * q]); };
  const lever = top + foot, fh = g('frame.h_mode_freq'), fx = g('frame.x_mode_freq'), yy = Math.max(0, (st.y + foot) / lever), half = (X[N - 1] - X[0]) / 2, xx = (st.x - xc) / half;
  const hull = hullModes(design), s0 = g('hull.engine_position'), Lh = g('hull.length'), thrust = g('hull.thrust') * (rpm / rpmMax) ** 2;
  // sideways velocity on the platform, mm/s rms, if the frame rang at f0 instead: the number the cut changes, and the number nobody has published for a ship
  const swayAt = (f0, HH, XX) => Math.sqrt(HH.reduce((q, _, j) => { const n = j + 1, a = add(sc(sdof(sc(HH[j], 1 / lever), Mdry * share, f0, zf, n), yy), sc(sdof(sc(XX[j], pitch / half / lever), Mdry * share / 3, f0 * fx / fh, zf, n), yy * xx)); return q + (abs(a) * 1e3 * n * w) ** 2 / 2; }, 0));
  const surge = [], sway = [], swayH = [], swayX = [], heave = [], roll = [];
  for (let n = 1; n <= H; n++) {
    const f = n * hz;
    const h = sdof(sc(Hm[n - 1], 1 / lever), Mdry * share, fh, zf, n);
    const x = sdof(sc(Xm[n - 1], pitch / half / lever), Mdry * share / 3, fx, zf, n);
    const sH = sc(h, yy * 1e3), sX = sc(x, yy * xx * 1e3), s = add(sH, sX);
    swayH.push(amp(sH, n, f)); swayX.push(amp(sX, n, f)); sway.push(amp(s, n, f));
    roll.push(amp(sc(add(h, sc(x, xx)), 1e3 / lever), n, f));                 // mrad
    let v = [0, 0]; const M = n === 1 ? mv : n === 2 ? m2 : null, Fv = n === 1 ? f1 : n === 2 ? f2 : null;
    if (M) for (const o of hull) {
      const sp = s0 + (st.x - xc) / Lh, Q = add(sc(M, o.dphi(s0)), sc(Fv, o.phi(s0))), wn = 2 * Math.PI * o.f, q = n * w;
      v = add(v, sc(div(Q, [o.m * (wn * wn - q * q), o.m * 2 * o.z * wn * q]), o.phi(sp) * 1e3));
    }
    heave.push(amp(v, n, f));
    const dT = sc(mul(prop[n - 1], [0, n * w]), 2 * thrust / w);              // square-law propeller: thrust follows its speed
    surge.push(amp(sc(sdof(dT, Mdry * 1.5, g('frame.axial_freq'), zf, n), 1e3), n, f));
  }

  const wave = (hs, a) => hs.reduce((q, h) => q + h.amp * Math.cos(h.order * a + h.phase), 0);
  const stats = hs => {
    let pk = 0, v2 = 0, a2 = 0, v2band = 0, vw = 0;
    for (let j = 0; j < 360; j++) pk = Math.max(pk, Math.abs(wave(hs, j * RAD)));
    for (const h of hs) { const o = 2 * Math.PI * h.hz, felt = h.hz / 5.684; vw += (h.amp * o) ** 2 / 2 * felt * felt / (1 + felt * felt); v2 += (h.amp * o) ** 2 / 2; a2 += (h.amp * o * o) ** 2 / 2; if (h.hz >= 1 && h.hz <= 80) v2band += (h.amp * o) ** 2 / 2; }
    const top = hs.reduce((m, h) => h.amp * h.hz > m.amp * m.hz ? h : m, hs[0]);
    return { peak_mm: pk, rms_mm_s: Math.sqrt(v2), rms_1_80_mm_s: Math.sqrt(v2band), felt_mm_s: Math.sqrt(vw), rms_m_s2: Math.sqrt(a2) / 1e3, strongest: { order: top.order, hz: top.hz, mm: top.amp } };
  };
  const platform = {}; for (const [k, h] of Object.entries({ surge, sway, heave })) platform[k] = Object.assign({ harmonics: h }, stats(h));
  platform.roll = { unit: 'mrad', harmonics: roll };
  const rms = Math.hypot(platform.surge.rms_mm_s, platform.sway.rms_mm_s, platform.heave.rms_mm_s);

  const felt = Math.max(platform.surge.felt_mm_s, platform.sway.felt_mm_s, platform.heave.felt_mm_s);
  platform.comfort = { felt_mm_s: felt, verdict: felt < 4 ? 'few would complain' : felt < 8 ? 'some would complain' : 'most would complain', limits_mm_s: [4, 8], src: 'ISO 6954:2000 work spaces, worst direction, weighted for what a body feels (table in ABS2006 p. 66)' };

  // artist's list: the few modes worth moving the camera with
  const modes = [], put = (name, h, dir, extra) => { if (h.amp > 2e-4) modes.push(Object.assign({ name, order: h.order, f_Hz: h.hz, amp_mm: dir.map(d => d * h.amp), phase_rad: h.phase }, extra || {})); };
  const big = (hs, k) => hs.slice().sort((a, b) => b.amp * b.hz - a.amp * a.hz).slice(0, k);
  big(swayH, 6).forEach(h => put(`${h.order}. order rocking (H)`, h, [0, 0, 1]));
  big(swayX, 6).forEach(h => put(`${h.order}. order twisting (X)`, h, [0, 0, 1], { per_m: xx ? 1 / (half * xx) : 0 }));
  big(heave, 2).forEach(h => put(`${h.order}. order hull bending`, h, [0, 1, 0]));
  big(surge, 4).forEach(h => put(`${h.order}. order thrust pulsation`, h, [1, 0, 0]));

  const at = deg => {                                                         // everything at one crank angle of cylinder 1
    const a = deg * RAD, i = deg / 360 * I;
    const twist = sm.cylAt.map((m, c) => (wind[m] - wind[1]) / RAD + tw.reduce((q, x, j) => q + x[m][0] * Math.cos((j + 1) * a) - x[m][1] * Math.sin((j + 1) * a), 0) / RAD);
    return {
      surge: wave(surge, a), sway: wave(sway, a), heave: wave(heave, a), roll: wave(roll, a), twist_deg: twist,
      torque: run.reduce((q, o, k) => q + lag(o.torque, k, i), 0), torque_cyl: run.map((o, k) => lag(o.torque, k, i)),
      side: run.map((o, k) => lag(o.side, k, i)), crosshead: run.map((o, k) => lag(o.rod, k, i)),
      crankpin: run.map((o, k) => Math.hypot(lag(o.tangential, k, i), lag(o.radial, k, i))),
    };
  };
  const max = y => y.reduce((m, q) => Math.max(m, Math.abs(q)), 0);
  const out = {
    rpm, load, cut: [...cut], firingOrder: order, at, platform, modes, station: st,
    torque: { mean, unit: 'N m', harmonics: T, power_W: mean * w },
    rpm_if_fuel_held: rpm * Math.sqrt(mean / (pick({ on: fT.on, off: fT.on }, 0)[0] * N)),   // propeller torque goes with speed squared
    torsion: { cylinders: sm.cylAt.map((m, c) => tw.map((x, j) => amp(sc(x[m], 1 / RAD), j + 1, (j + 1) * hz))), windup_deg: sm.cylAt.map(m => (wind[m] - wind[1]) / RAD),
      crank_alt_MPa: crankAlt / Wp / 1e6, line_alt_Nm: lineAlt, line_alt_MPa: lineAlt / Wl / 1e6, line_order: lineOrder, line_order_MPa: Math.max(...lineWorst.order) / Wl / 1e6, twist_mdeg: max(sm.cylAt.map((m, c) => Math.hypot(...tw.map(x => abs(x[m]))))) / RAD * 1e3 },
    swing, twist,
    guide_moments: { H: Hm.map((z, j) => amp(z, j + 1, (j + 1) * hz)), X: Xg.map((z, j) => amp(z, j + 1, (j + 1) * hz)), unit: 'N m' },
    free_moments: { M1V: abs(mv), M1H: abs(mh), M2V: abs(m2), F1V: abs(f1), F2V: abs(f2), unit: 'N m, N' },
    peaks: { side_N: max(on.side), rod_N: max(on.rod), crankpin_N: max(on.radial.map((q, i) => Math.hypot(q, on.tangential[i]))), torque_cyl_Nm: max(on.torque) },
    traces: { firing: on, cut: off },
    rms_mm_s: rms, loose_g: 0,
    src: 'computed, page/src/physics/shake.js on engine.json; frame frequency from a measurement on the sister engine (analysis/frame.json), hull modes assumed',
  };
  let pk = 0; for (let j = 0; j < 180; j++) { const a = 2 * j * RAD, acc = hs => hs.reduce((q, h) => q + h.amp * (2 * Math.PI * h.hz) ** 2 * Math.cos(h.order * a + h.phase), 0) / 1e3; pk = Math.max(pk, Math.hypot(acc(surge), acc(sway), acc(heave))); }
  out.loose_g = pk / G;
  Object.defineProperty(out, '_push', { value: { Hm, Xm, Xg }, enumerable: false });
  if (cut.size && !opt._healthy) {
    const h = shake(design, cycle, Object.assign({}, opt, { cut: [], cutCylinders: [], _healthy: true })), [f1_, f2_] = g('frame.band'), ratios = [];
    out.healthy = h;
    for (let f = f1_; f <= f2_ + 1e-9; f += 0.25) ratios.push([f, swayAt(f, Hm, Xm) / swayAt(f, h._push.Hm, h._push.Xm)]);
    out.platform_band = { frame_Hz: [f1_, f2_], ratio: [Math.min(...ratios.map(q => q[1])), Math.max(...ratios.map(q => q[1]))], ratio_at: ratios, here: swayAt(fh, Hm, Xm) / swayAt(fh, h._push.Hm, h._push.Xm), why: 'nobody has published where this frame rings in a ship' };
    out.certain = {                                                            // what changes whatever the ship: forces, from pressure, mass and firing order alone
      torque_once_a_turn_kNm: { before: abs(h._push.Hm[0]) < 1 ? 0 : h.torque.harmonics[0].amp / 1e3, after: T[0].amp / 1e3 },
      twisting_moment_once_a_turn_kNm: { before: abs(h._push.Xg[0]) / 1e3, after: abs(Xg[0]) / 1e3 },
      free_moments: 'unchanged: the masses still move', guide_force_of_that_cylinder_kN: { before: max(on.side) / 1e3, after: max(off.side) / 1e3 } };
    for (const m of modes) { const q = h.modes.find(k => k.name === m.name); m.healthy_amp_mm = q ? Math.hypot(...q.amp_mm) : 0; }
    const [lo, hi] = out.platform_band.ratio.map(q => Math.round((q - 1) * 100)), f = out.platform.sway.strongest.hz.toFixed(1), pc = q => `${Math.abs(q)} %`;
    out.notes = 'Once a turn the whole shaft now winds up and lets go. ' + (hi <= 3 ? `Under your feet the shake does not grow; it may fall by up to ${pc(lo)}.` : lo < -3 ? `Under your feet the shake may fall by ${pc(lo)} or grow by ${pc(hi)}: it depends on how the ship holds the engine.` : `Under your feet the shake grows by between ${lo <= 3 ? 'nothing' : pc(lo)} and ${pc(hi)}: it depends on how the ship holds the engine.`) + ` The strongest beat is ${f} a second.`;
  } else out.notes = `A fine, quick tremble; the strongest beat is ${out.platform.sway.strongest.hz.toFixed(1)} a second.`;
  return out;
}

// The angle of the shaft along its length at one crank angle, degrees: { masses, x_m, mean_deg, osc_deg, speed_rpm }, free end first.
// opt = { rpm, load, cut, theta, cycle }; the solution is kept until rpm, load, cut or cycle change, so it can be called every frame.
let kept = null;
export function twist(design, opt = {}) {
  const same = kept && kept.design === design && kept.cycle === opt.cycle && kept.rpm === opt.rpm && kept.load === opt.load && String(kept.cut) === String(opt.cut || []);
  if (!same) kept = { design, cycle: opt.cycle, rpm: opt.rpm, load: opt.load, cut: [...(opt.cut || [])], out: shake(design, opt.cycle || null, Object.assign({}, opt, { _healthy: true })).twist };
  const t = kept.out, th = opt.theta || 0;
  return { masses: t.masses, x_m: t.x_m, mean_deg: t.mean_deg, osc_deg: t.osc(th), speed_rpm: t.speed_rpm(th) };
}

export default shake;
