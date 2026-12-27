// manoeuvre.js: stop, start, brake and reverse. What turns the shaft, second by second: fuel, starting air, or the ship through her propeller.
// ES module, no imports, no DOM. Numbers from engine.json (ship.*, starting.*, shaft.*, governor.*) and the full-load rows of cycles.json.
//
//   const m = makeManoeuvre(engine, cycles)      cycles: page/assets/cycles.json, or its rows; only the rows with all cylinders firing are read
//   m.reset(load)                                steady at that load, signed; 0 = stopped in still water
//   m.order(x, { emergency })                    x = load wanted, 0 is STOP, minus is astern, held to starting.astern_load. Ordered speed = rated x cube root of |x|
//   m.step(dt)                                   seconds of ship's time, any length; returns m.state
//   m.state = { rpm, ship_kn, fuel 0..1, firing, air_bar, air_flow, braking, drive: fuel|air|propeller|none, phase: run|coast|stand|air|brake|nostart, starts_left,
//               load, rpm_ordered, time_s, way_m, torque_MNm: {fuel, air, propeller, friction}, air_alarm, why }
//
// What is in it: one inertia (engine, line, propeller with its water), one ship with drag as speed squared, a propeller in all four quadrants, friction, a governor with
// the engine's own fuel limits, and starting air let into each cylinder in turn. What is not: rudder, wind, waves, shallow water, the twist of the shaft, the hull's
// wake changing when the propeller runs backwards. Not yet held against a measured stop.
// analysis/manoeuvre.py is a second sum for the coasting only; its air is an older, simpler one.

// Wageningen B4-70, pitch ratio 1.0, torque and thrust over all four quadrants, van Lammeren 1969, as printed in SMOGELI2006 table A.3 (PDF p. 263): k, AT, BT, AQ, BQ.
const B470 = [2.5350e-2, 0, 2.4645e-3, 0, 1.7820e-1, -7.4777e-1, 2.6718e-2, -1.1081e-1, 1.4674e-2, -1.3822e-2, 1.6056e-3, 1.5909e-4, 2.8054e-2, 1.0077e-1, 6.5822e-3, 1.6455e-2,
  -1.6328e-2, -1.1318e-2, -2.2497e-3, -2.0601e-3, -5.3041e-2, 4.7186e-2, -7.8062e-3, 8.5343e-3, 6.0605e-4, 1.0666e-2, 2.4126e-4, 8.7856e-4, 3.6823e-2, -9.0239e-3, 6.1475e-3, -3.1327e-3,
  -2.5429e-3, -7.8452e-3, -1.6065e-3, -9.6650e-4, -1.7680e-2, 2.3941e-2, -3.3291e-3, 4.3190e-3, 2.7331e-3, 8.0787e-3, 1.2311e-3, 1.2453e-3, 2.1436e-2, -1.4942e-4, 3.1123e-3, 9.5986e-5,
  -2.4782e-3, -3.1925e-3, -1.2559e-3, -7.9986e-4, 1.2317e-3, 9.2620e-3, 1.3948e-3, 1.5073e-3, 5.0980e-3, 1.5527e-3, 8.8397e-4, 2.4595e-4, 7.8076e-3, -6.5683e-3, 5.0358e-5, -1.6918e-3,
  -3.7816e-3, -6.1655e-4, -7.9990e-4, 5.1603e-4, 3.5353e-3, 5.1033e-3, 1.3345e-3, 1.1504e-3, 5.3014e-3, -6.0263e-4, 1.1928e-3, -4.7976e-4, 2.1940e-3, -8.2244e-3, -1.3556e-4, -1.4566e-3,
  -2.8306e-3, -6.3789e-4, -7.0825e-4, 2.3280e-4];
const STEPS = 720, CT = new Float64Array(STEPS + 1), CQ = new Float64Array(STEPS + 1);
for (let i = 0; i <= STEPS; i++) for (let k = 0; k <= 20; k++) { const a = k * i * 2 * Math.PI / STEPS, c = Math.cos(a), s = Math.sin(a); CT[i] += B470[4 * k] * c + B470[4 * k + 1] * s; CQ[i] += B470[4 * k + 2] * c + B470[4 * k + 3] * s; }
/** Thrust (N) and torque (N m) a propeller of diameter D takes at n turns a second in water that comes at Va m/s. Torque with the sign of n loads the shaft; against it, the water drives. */
export function propeller(D, n, Va, rho = 1025) {
  const u = 0.7 * Math.PI * n * D, b = (Math.atan2(Va, u) / (2 * Math.PI) + 1) % 1 * STEPS, i = Math.min(STEPS - 1, Math.floor(b)), f = b - i, q = 0.5 * rho * (Va * Va + u * u) * Math.PI / 4 * D * D;
  return { thrust: q * (CT[i] + f * (CT[i + 1] - CT[i])), torque: q * D * (CQ[i] + f * (CQ[i + 1] - CQ[i])) };
}

const KN = 0.514444, ATM = 1.013e5, TAU = 2 * Math.PI;
const table = ([X, Y], x) => { if (x <= X[0]) return Y[0]; for (let i = 1; i < X.length; i++) if (x <= X[i]) return Y[i - 1] + (Y[i] - Y[i - 1]) * (x - X[i - 1]) / (X[i] - X[i - 1]); return Y[Y.length - 1]; };

export function makeManoeuvre(engine, cycles) {
  const g = path => { let o = engine; for (const k of path.split('.')) o = o == null ? undefined : o[k]; if (o != null && typeof o === 'object' && 'v' in o) o = o.v; if (o == null) throw new Error(`manoeuvre.js needs ${path} in engine.json`); return o; };
  const rows = (cycles.rows || cycles).filter(r => !r.cut).sort((a, b) => a.fuel_per_stroke_g - b.fuel_per_stroke_g), rated = rows.find(r => r.load === 1), N = g('geometry.cylinders'), S = g('geometry.stroke'), L = g('geometry.rod_length');
  const A = Math.PI / 4 * g('geometry.bore') ** 2, Vd = A * S, n0 = g('rating.speed') / 60, P0 = g('rating.power_per_cylinder') * 1e3 * N, Q0 = P0 / (TAU * n0), perBar = 1e5 * Vd * N / TAU; // N m of shaft torque for one bar of mean pressure
  const J = N * g('shaft.throw_inertia') + g('shaft.line_inertia') + g('shaft.propeller_inertia_wet') + g('shaft.flywheel_inertia') + g('shaft.gear_inertia') + g('shaft.free_end_inertia') + g('shaft.damper_inertia');
  const idle = g('starting.idle_loss'), IMEP = [[0, ...rows.map(r => r.fuel_per_stroke_g / rated.fuel_per_stroke_g)], [-idle, ...rows.map(r => r.imep)]], SCAV = [[0, ...rows.map(r => r.load)], [0, ...rows.map(r => r.pscav - 1)]], fric = g('friction.fmep') * perBar;
  const M = g('ship.displacement') * 1e3 * (1 + g('ship.added_mass')), w = 1 - g('ship.wake'), t = 1 - g('ship.thrust_deduction'), Vr = g('ship.speed_at_rating') * KN;
  // The propeller is the B4-70 of the diameter that takes the rated torque at rated turns and the ship's speed at that power; the drag is what then balances its thrust.
  let D = 0.5 * Math.cbrt(P0 / 1e6 / n0); for (let lo = D * 0.5, hi = D * 8, i = 0; i < 60; i++) { D = (lo + hi) / 2; if (propeller(D, n0, w * Vr).torque > Q0) hi = D; else lo = D; }
  const drag = propeller(D, n0, w * Vr).thrust * t / Vr ** 2, VB = g('starting.bottle_volume'), pFull = g('starting.bottle_pressure'), alarm = g('starting.air_alarm'), tries = g('starting.attempts');
  const brakeAt = { false: g('starting.brake_speed') * n0, true: g('starting.brake_speed_emergency') * n0 }, fuelAt = g('starting.fuel_on_speed') * n0, startFuel = g('starting.start_fuel'), slowest = g('starting.lowest_speed') * n0, astern = g('starting.astern_load'), timeout = g('starting.air_time_limit'), Vc = Vd / (g('gas_exchange.compression_ratio') - 1);
  const x = a => { const s = Math.sin(a), q = Math.sqrt(1 - (S / 2 / L * s) ** 2); return S / 2 * (1 - Math.cos(a)) + L * (1 - q); }, rad = Math.PI / 180, V = a => Vc + A * x(a);
  const airOn = g('starting.valve_open') * rad, airOff = g('starting.valve_close') * rad, outOn = g('starting.exhaust_open') * rad, outOff = g('starting.exhaust_close') * rad, lift = g('starting.valve_lift') * g('geometry.bore'), seat = g('starting.valve_bore') * g('geometry.bore');
  const hole = g('starting.flow_factor') * Math.PI * lift * (seat + lift / 2), Vtrap = V(outOff), GAMMA = 1.4, RA = 287, ROOM = 298, gas = new Float64Array(N), mass = new Float64Array(N); let s, omega, U, theta, bottle, integral, scav, clock, fails, held, sinceFire, wantLoad, emergency, phase, why, airT, usedNm3, startedAt;
  const speedOf = l => Math.sign(l) * n0 * Math.cbrt(Math.abs(l)), limitAt = n => Math.min(1, table(g('governor.torque_limit'), Math.abs(n) / n0), table(g('governor.scavenge_limit'), Math.max(0, scav)));

  function reset(load = 0) {
    wantLoad = Math.max(-astern, Math.min(1.1, load)); omega = TAU * speedOf(wantLoad); theta = 0.1; bottle = pFull; integral = 0; clock = 0; fails = 0; held = 0; sinceFire = 99; emergency = false; why = null; airT = 0; usedNm3 = 0; startedAt = 0;
    if (omega >= 0) U = Vr * omega / TAU / n0; else { let lo = -Vr, hi = 0; for (let i = 0; i < 40; i++) { U = (lo + hi) / 2; if (propeller(D, omega / TAU, w * U).thrust * t > drag * U * Math.abs(U)) lo = U; else hi = U; } } // the speed the ship settles at
    scav = table(SCAV, Math.abs(wantLoad)); gas.fill(ATM); phase = omega ? 'run' : 'stand';
    s = { rpm: 0, ship_kn: 0, fuel: 0, firing: !!omega, air_bar: bottle, air_flow: false, braking: false, drive: 'none', phase, starts_left: 0, load: 0, rpm_ordered: 0, time_s: 0, way_m: 0, torque_MNm: { fuel: 0, air: 0, propeller: 0, friction: 0 }, air_alarm: false, why: null };
    if (omega) { let lo = 0, hi = 1.2; const need = Math.abs(propeller(D, omega / TAU, w * U).torque) + fric; for (let i = 0; i < 40; i++) { const m = (lo + hi) / 2; if (table(IMEP, m) * perBar > need) hi = m; else lo = m; } integral = s.fuel = hi; }
    return tell(0, 0, 0);
  }
  function order(l, opt = {}) { wantLoad = Math.max(-astern, Math.min(1.1, +l || 0)); emergency = !!opt.emergency; clock = 0; s.way_m = 0; fails = 0; held = 0; why = null; if (phase === 'nostart' || (s.firing && wantLoad * omega <= 0)) { phase = 'coast'; s.firing = false; s.fuel = 0; } return s; }

  // Starting air. Each cylinder in turn has its small valve open from just after top centre to starting.valve_close, seen in the direction wanted. Turning that way the air pushes the
  // piston down; dragged the other way the piston comes up against it (OPS11 PDF 182). The valve is a hole, a tenth of the bore wide: the faster the engine turns, the less air gets through
  // in time, and that sets the speed air alone can reach. Between valves the gas in the cylinder is a spring; the exhaust valve is open over the bottom of the stroke. WIRZ2011 ch. 4, tables A.1, A.2.
  const angle = (th, i, dir) => { const a = (dir * th - i * TAU / N) % TAU; return a < 0 ? a + TAU : a; }, trap = i => { const v = V(angle(theta, i, 1)), p = ATM * (1 + Math.max(0, scav)); gas[i] = v > Vtrap || Math.abs(omega) < 0.2 ? p : p * Math.pow(Vtrap / v, GAMMA); mass[i] = gas[i] * v / RA / (gas[i] > p ? 320 * Math.pow(Vtrap / v, GAMMA - 1) : 320); };
  const PSI = Math.sqrt(GAMMA) * Math.pow(2 / (GAMMA + 1), (GAMMA + 1) / 2 / (GAMMA - 1)), CRIT = Math.pow(2 / (GAMMA + 1), GAMMA / (GAMMA - 1));
  const jet = (from, T, to) => { const q = to / from; return hole * from / Math.sqrt(RA * T) * (q < CRIT ? PSI : Math.sqrt(Math.max(0, 2 * GAMMA / (GAMMA - 1) * (Math.pow(q, 2 / GAMMA) - Math.pow(q, (GAMMA + 1) / GAMMA))))); }; // kg/s through the open valve
  function air(dt, dir) {
    const line = ATM + bottle * 1e5; let torque = 0, kg = 0; const old = theta; theta += omega * dt;
    for (let i = 0; i < N; i++) {
      const a = angle(theta, i, dir), v = V(a), was = V(angle(old, i, dir));
      if (a > outOn && a < outOff) { gas[i] = ATM * (1 + Math.max(0, scav)); mass[i] = gas[i] * v / RA / 320; }
      else {
        gas[i] *= Math.pow(was / v, GAMMA);
        if (a > airOn && a < airOff) { const inn = gas[i] < line, T = inn ? ROOM : gas[i] * v / RA / mass[i], full = Math.abs(line - gas[i]) * v / GAMMA / RA / T, m = Math.min(full, dt * (inn ? jet(line, T, gas[i]) : jet(gas[i], T, line))) * (inn ? 1 : -1); gas[i] += GAMMA * RA * T * m / v; mass[i] += m; kg += m; }
      }
      torque += dir * (gas[i] - ATM) * A * (x(a + 1e-4) - x(a - 1e-4)) / 2e-4;
    }
    usedNm3 += kg * RA * ROOM / ATM; bottle = Math.max(0, bottle - kg * RA * ROOM / VB / 1e5); return torque;
  }

  function tell(fuelT, propT, frT) {
    const n = omega / TAU, still = Math.abs(n) < 0.002; s.rpm = n * 60; s.ship_kn = U / KN; s.air_bar = bottle; s.phase = phase; s.why = why; s.air_flow = phase === 'air' || phase === 'brake'; s.braking = phase === 'brake';
    s.drive = s.firing ? 'fuel' : s.air_flow ? 'air' : !still && propT * omega > 0 ? 'propeller' : 'none'; s.rpm_ordered = speedOf(wantLoad) * 60; s.load = (fuelT + airT + frT) * omega / P0; s.time_s = clock; s.air_alarm = bottle < alarm;
    s.torque_MNm = { fuel: fuelT / 1e6, air: airT / 1e6, propeller: propT / 1e6, friction: frT / 1e6 };
    const per = startUse(); s.starts_left = bottle <= alarm ? 0 : Math.floor(Math.log((bottle + 1) / (alarm + 1)) / per + 1e-9); return s;
  }
  let use = 0; const startUse = () => use || 0.18; // share of the bottle one start takes, as a logarithm; measured on a start from rest when the thing is made

  function sub(dt) {
    const n = omega / TAU, dir = Math.sign(wantLoad), fwd = n * dir, prop = propeller(D, n, w * U); clock += dt; s.way_m += Math.abs(U) * dt; bottle = Math.min(pFull, bottle + pFull * dt / 3600 * (phase === 'air' || phase === 'brake' ? 0 : 1));
    // what the engine is doing about the order
    if (!dir) { s.firing = false; phase = Math.abs(n) < 0.002 ? 'stand' : 'coast'; }
    else if (s.firing) { sinceFire += dt; if (fwd < 0.5 * slowest && sinceFire > 0.5) { s.firing = false; phase = 'coast'; held = 0; if (++fails >= tries) { phase = 'nostart'; why = 'shaft_too_fast'; } } else phase = 'run'; }
    else if (phase === 'nostart') { if (why === 'no_air' && bottle > alarm * 1.2) { phase = 'coast'; fails = 0; why = null; } }
    else if (fwd >= fuelAt) { s.firing = true; sinceFire = 0; integral = startFuel; s.fuel = startFuel; phase = 'run'; }
    else if (phase === 'air' || phase === 'brake') { held += dt; phase = fwd < 0 ? 'brake' : 'air'; if (bottle < 3) { phase = 'nostart'; why = 'no_air'; } else if (held > timeout) { phase = 'coast'; held = -5; if (++fails >= tries) { phase = 'nostart'; why = 'shaft_too_fast'; } } }
    else if (held < 0) { held += dt; phase = 'coast'; }
    else if (-fwd <= brakeAt[emergency || fails > 0]) { if (bottle < alarm) { phase = 'nostart'; why = 'no_air'; } else { phase = fwd < 0 ? 'brake' : 'air'; held = 0; for (let i = 0; i < N; i++) trap(i); } }
    else phase = 'coast';
    // fuel: a governor of gain 2 and 5 s, never past the limits of the engine, and the start charge for the first turns
    let fuelT = 0; if (s.firing) { const e = (Math.abs(speedOf(wantLoad)) - fwd) / n0, cap = sinceFire * Math.abs(n) < 2 && sinceFire < 8 && !emergency && !fails ? startFuel : limitAt(n) * (Math.abs(wantLoad) > 1 ? 1.1 : 1);
      integral = Math.max(0, Math.min(cap, integral + 2 * e * dt / 5)); const f = Math.max(0, Math.min(cap, integral + 2 * e)); s.fuel += Math.max(-dt * 2, Math.min(dt * 0.25, f - s.fuel)); fuelT = dir * table(IMEP, s.fuel) * perBar; } else s.fuel = 0;
    const drive = s.firing ? s.fuel * Math.abs(n) / n0 : 0; scav += (table(SCAV, drive) - scav) * dt / g('starting.turbo_lag');
    airT = phase === 'air' || phase === 'brake' ? air(dt, dir) : 0; if (!airT) theta += omega * dt;
    // the shaft: friction holds it until something is stronger
    const load = fuelT + airT - prop.torque, rub = fric + (s.firing || airT ? 0 : idle * perBar); let frT;
    if (Math.abs(omega) < 0.01 && Math.abs(load) <= rub) { frT = -load; omega = 0; } else { const way = Math.abs(omega) < 0.01 ? Math.sign(load) : Math.sign(omega); frT = -way * rub; const next = omega + (load + frT) * dt / J; omega = omega && next * omega < 0 && Math.abs(load) <= rub ? 0 : next; }
    U += (prop.thrust * t - drag * U * Math.abs(U)) * dt / M; tell(fuelT, -prop.torque, frT);
  }
  function step(dt) { let left = Math.max(0, +dt || 0); while (left > 1e-9) { const h = Math.min(left, phase === 'air' || phase === 'brake' ? 0.002 : 0.04); sub(h); left -= h; } return s; }

  reset(0); wantLoad = 0.1; const full = bottle; for (let i = 0; i < 7500 && !s.firing; i++) sub(0.002); use = Math.max(0.01, Math.log((full + 1) / (bottle + 1))); reset(0);
  return { get state() { return s; }, order, step, reset, get air_used_Nm3() { return usedNm3; }, diameter: D, inertia: J, drag, propeller: (n, U_) => propeller(D, n, w * U_) };
}
