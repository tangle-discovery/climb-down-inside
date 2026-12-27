// cycle.js: one cylinder of a uniflow two-stroke, crank degree by crank degree, matched to its turbochargers.
// No dependencies. ES module. A load point takes some tens of milliseconds.
//
//   import { solve, rated, PRESETS } from './cycle.js'
//   const r = solve(engine, { load: 0.75 });   if (!r.ok) show(r.reason)
//
// The same model as analysis/cycle.py, written a second time: other gas data (NIST Shomate instead of NASA polynomials),
// another integrator (Heun, and a stabilised Chebyshev method while the ports are open, instead of fourth-order Runge-Kutta),
// another way to find the match (Broyden from physical gains instead of Newton). validation/two_codes.csv compares them.
// Agreement shows that the arithmetic is right. It says nothing about the physics; validation/README.md does that.
//
// engine  parsed engine.json. Needs geometry.{bore,stroke,rod_length,cylinders} and rating.{power_per_cylinder,speed,pmax_full,fuel_lcv}.
//         Missing numbers are filled from DEFAULTS and listed in r.assumed. Without turbo.turbine_area the engine is first set up
//         for its own rating (rated): turbine area for the trapped air, injection start for the firing pressure.
// inputs  every field optional, see INPUTS.
//
// With governor or fuelHeld the result also has lever (the load asked for), before (the engine with every cylinder firing) and, for governor,
// atStop: whether the fuel stop holds the engine back. load, rpm and power are then what is left.
//
// returns { ok, reason, warnings[], assumed[],
//   theta -180..180 deg after top; p bar, T K, V m3, burn MW, xb share of fuel burned, injection kg/s, valveLift m, valveArea m2,
//   portArea m2, mdotIn kg/s, mdotOut kg/s, mass kg, purity share of air, heatFlux W/m2 into the crown, Tfresh, Tmixed, Tburned K
//     (fresh air zone, zone with the burned gas, flame-side gas), all per crank angle for one firing cylinder
//   dead: { theta, p, T, V, valveLift } of a cylinder without fuel, or null
//   power, powerPerCylinder kW; imep, bmep, fmep, pmax, pcomp bar; thetaPmax deg; bsfc g/kWh; rpm; pscav, pexh bar abs; Tscav,
//   TexhBeforeTurbine, TexhAfterTurbine, TcompressorOut K; tcRpm; airFlow, exhaustFlow kg/s of the engine; efficiency; lambdaTrapped;
//   surgeMargin (compressor flow over surge flow at this speed, less 1; below 0 it surges), surgeMarginAtPressure (the same at this
//   pressure ratio, the way turbocharger makers quote it); tcOperatingPoint; settled (false: the match with the turbochargers did not close)
//   heat: { fuel, brake, exhaust, cooler, jacket, piston, friction, residual } kW of the engine; blowersOn; cycles }

export const INPUTS = {
  load: [1, 0, 1.15, 'share of rated engine power'], rpm: [null, 0, 0, 'rpm; default propeller law, rated speed x cube root of load'],
  ambientT: [298.15, 230, 340, 'K at the compressor inlet'], ambientP: [1.0, 0.6, 1.1, 'bar'], coolerWaterT: [298.15, 270, 350, 'K, water into the air cooler'],
  exhaustValveClose: [null, -150, -30, 'deg after top (so -90 is 90 before), fully shut; default from engine.json'], exhaustValveOpen: [null, 60, 150, 'deg after top'],
  injectionStart: [null, -30, 30, 'deg after top, overrides the timing table'], injectionOffset: [0, -15, 15, 'deg added to the table, + is later'],
  lcv: [null, 15, 60, 'MJ/kg'], turboEfficiency: [1, 0.5, 1.2, 'factor on turbocharger efficiency'], turbosCutOut: [0, 0, 20, 'turbochargers blanked off'],
  blowby: [0, 0, 0.3, 'share of the charge lost past the rings at full load'], cutCylinders: [0, 0, 20, 'number, or list of cylinder numbers, without fuel'], cylindersCut: [0, 0, 20, 'same as cutCylinders'],
  fuelHeld: [false, 0, 1, 'true: with cylinders cut, the live ones keep the fuel they had at this load, and power and speed fall down the propeller curve'],
  governor: [false, 0, 1, 'true: with cylinders or turbochargers cut, hold the ordered speed until its fuel limits stop it; past them the engine slows down the propeller curve'],
  railPressure: [null, 300, 2000, 'bar'], bypass: [0, 0, 0.5, 'share of the exhaust that skips the turbine'], blowers: [null, 0, 1, 'true or false forces the auxiliary blowers'], blowersBefore: [null, 0, 1, 'were they running before? Between the pressures that switch them they stay as they were; default: yes below 45 % load'], step: [1, 0.1, 1, 'deg']
};
export const DEFAULTS = {
  'gas_exchange.compression_ratio': 18.862, 'gas_exchange.port_width_share': 0.62, 'gas_exchange.port_cd': 0.7, 'gas_exchange.valve_cd': 0.7, 'gas_exchange.valve_open': 121.5,
  'gas_exchange.valve_close': [[0.25, 0.5, 0.75, 1], [-117, -94, -88, -84]], 'gas_exchange.valve_open_time': 0.042, 'gas_exchange.valve_close_time': 0.071, 'gas_exchange.valve_drive': 'hydraulic',
  'gas_exchange.mix_fraction': 0.2, 'gas_exchange.short_exponent': 3, 'combustion.injection_start': 0.163,
  'combustion.timing_offset': [[0.25, 0.5, 0.7, 0.85, 1, 1.1], [0.6, -0.8, -2.3, -1, 0, 0.6]], 'combustion.rail_pressure': [[0.25, 0.7, 0.85, 1], [600, 600, 799, 815]], 'combustion.injection_duration': 18.5,
  'combustion.mix_constant': 1.45, 'combustion.spray_delay': 0.0049, 'combustion.cloud_exponent': 0.5, 'combustion.dissipation': 0.35, 'combustion.swirl_energy': 0.02,
  'fuel.carbon': 0.863, 'fuel.hydrogen': 0.123, 'fuel.density': 868.6, 'heat.film_factor': 0.59, 'heat.hot_face_ratio': 1, 'heat.crown_temperature': 658, 'heat.cover_temperature': 600, 'heat.liner_temperature': 480,
  'turbo.efficiency_full': 0.68, 'turbo.compressor_factor': 0.956, 'turbo.speed_factor': 1.039, 'turbo.size': 1, 'turbo.bearing_loss': 0.02, 'turbo.lambda_full': 2.173, 'turbo.cooler_effectiveness': 0.97,
  'turbo.cooler_loss': 1570, 'turbo.filter_loss': 670, 'turbo.back_pressure': 2390, 'turbo.blower_head': 4500, 'turbo.blower_on': 0.34, 'turbo.blower_off': 0.46, 'friction.fmep': 1,
  'governor.torque_limit': [[0.725, 0.936], [0.682, 1]], 'governor.scavenge_limit': [[0, 2.9], [0.58, 1.085]],
  'governor.air_band': [[0.5, 0.75, 0.85, 1], [1.04, 0.98, 1.01, 0.92], [1.06, 1.01, 1.03, 0.96], [1.22, 1.1, 1.06, 1.03]], 'governor.fuel_band': [1.05, 1, 0.99] // share of the fuel of full load, over share of rated speed and over scavenge pressure; the bands are scavenge pressure by load, and fuel asked for, measured over computed: worst, middle, best, bar gauge
};
const preset = (name, bore, stroke, rod, cylinders, power_per_cylinder, speed, pmax_full, more = {}) => {
  const f = (o, u) => Object.fromEntries(Object.entries(o).map(([k, v]) => [k, { v, u: u[k] || '-', kind: 'assumed', src: 'preset in cycle.js' }]));
  return { name, geometry: f({ bore, stroke, rod_length: rod, cylinders }, { bore: 'm', stroke: 'm', rod_length: 'm' }), rating: f({ power_per_cylinder, speed, pmax_full, fuel_lcv: 42.7 }, { power_per_cylinder: 'kW', speed: 'rpm', pmax_full: 'bar', fuel_lcv: 'MJ/kg' }), ...more };
};
export const PRESETS = {
  small50: preset('Half-metre bore, 2.2 m stroke, six cylinders', 0.5, 2.2, 2.42, 6, 1620, 115, 145),
  k98: preset('MAN B&W 7K98MC, from its published rating', 0.98, 2.66, 3.22, 7, 5729, 94, 140, { gas_exchange: { valve_close: { v: -84 }, valve_drive: { v: 'cam' } }, turbo: { count: { v: 3 } } })
};

class Bad extends Error {}
const need = (ok, why) => { if (!ok) throw new Bad(why); };
const get = (e, path) => { let o = e; for (const k of path.split('.')) { if (o == null || typeof o !== 'object' || !(k in o)) return undefined; o = o[k]; } return o && typeof o === 'object' && 'v' in o ? o.v : o; };
const number = (v, name, lo, hi, unit = '') => { need(typeof v === 'number' && isFinite(v), `${name} must be a number, got ${JSON.stringify(v)}.`); need(v >= lo && v <= hi, `${name} is ${v}; it has to lie between ${lo} and ${hi}${unit ? ' ' + unit : ''}.`); return v; };
const table = (t, x) => { if (!Array.isArray(t)) return t; const [X, Y] = t; if (x <= X[0]) return Y[0]; for (let i = 1; i < X.length; i++) if (x <= X[i]) return Y[i - 1] + (Y[i] - Y[i - 1]) * (x - X[i - 1]) / (X[i] - X[i - 1]); return Y[Y.length - 1]; };
const smoothMin = Math.min, PI = Math.PI;

// ---- gas: cp from NIST Shomate fits, tabulated every 10 K for air and for the products of burning in exactly enough air ----
const RU = 8.314462618, TLO = 150, NT = 486;
const SHOMATE = { // upper temperature, A, B, C, D, E: cp = A + Bt + Ct2 + Dt3 + E/t2, t = T/1000, J/mol K
  N2: [[500, 28.98641, 1.853978, -9.647459, 16.63537, 0.000117], [2000, 19.50583, 19.88705, -8.598535, 1.369784, 0.527601], [6000, 35.51872, 1.128728, -0.196103, 0.014662, -4.55376]],
  O2: [[700, 31.32234, -20.23531, 57.86644, -36.50624, -0.007374], [2000, 30.03235, 8.772972, -3.988133, 0.788313, -0.741599], [6000, 20.91111, 10.72071, -2.020498, 0.146449, 9.245722]],
  CO2: [[1200, 24.99735, 55.18696, -33.69137, 7.948387, -0.136638], [6000, 58.16639, 2.720074, -0.492289, 0.038844, -6.447293]],
  H2O: [[1700, 30.092, 6.832514, 6.793435, -2.53448, 0.082139], [6000, 41.96426, 8.622053, -1.49978, 0.098119, -11.15764]],
  Ar: [[6000, 20.786, 0, 0, 0, 0]]
};
const MOLAR = { N2: 0.0280134, O2: 0.0319988, CO2: 0.0440095, H2O: 0.01801528, Ar: 0.039948 }, AIR = { N2: 0.78084, O2: 0.20946, Ar: 0.00934, CO2: 0.00036 };
function shomate(s, T) { // below 298 K the fits are not meant to be used; cp is held there
  const t = Math.max(T, 298) / 1000, r = SHOMATE[s].find(q => t * 1000 <= q[0]) || SHOMATE[s].at(-1);
  return r[1] + t * (r[2] + t * (r[3] + t * r[4])) + r[5] / (t * t);
}
function gasTables(fuelC, fuelH) { // G: cp of air, cp products minus air, h of air, h products minus air; h is zero at 298.15 K
  const C = fuelC / 0.012011, H = fuelH / 0.00100794, n = (C + H / 4) / AIR.O2, burnt = { N2: n * AIR.N2, Ar: n * AIR.Ar, CO2: C + n * AIR.CO2, H2O: H / 2 };
  const kg = x => Object.entries(x).reduce((a, [s, v]) => a + v * MOLAR[s], 0), mol = x => Object.values(x).reduce((a, b) => a + b, 0), cp = (x, T) => Object.entries(x).reduce((a, [s, v]) => a + v * shomate(s, T), 0) / kg(x);
  const G = new Float64Array(NT * 4); let ha = 0, hb = 0;
  for (let i = 0; i < NT; i++) {
    const T = TLO + 10 * i, a = cp(AIR, T), b = cp(burnt, T);
    if (i) { const am = cp(AIR, T - 5), bm = cp(burnt, T - 5), j = 4 * (i - 1); ha += 10 / 6 * (G[j] + 4 * am + a); hb += 10 / 6 * (G[j] + G[j + 1] + 4 * bm + b); }
    G[4 * i] = a; G[4 * i + 1] = b - a; G[4 * i + 2] = ha; G[4 * i + 3] = hb - ha;
  }
  const at = (TREF, c) => { const k = (TREF - TLO) / 10, i = k | 0; return G[4 * i + c] + (G[4 * i + 4 + c] - G[4 * i + c]) * (k - i); }, a0 = at(298.15, 2), b0 = at(298.15, 3);
  for (let i = 0; i < NT; i++) { G[4 * i + 2] -= a0; G[4 * i + 3] -= b0; }
  return { G, Ra: RU * mol(AIR) / kg(AIR), Rp: RU * mol(burnt) / kg(burnt), afr: n * kg(AIR) };
}
const slot = T => { const k = (T - TLO) / 10; return k < 0 ? 0 : k > NT - 1.001 ? NT - 1.001 : k; };
const cpOf = (G, x, T) => { const k = slot(T), i = k | 0, f = k - i, j = 4 * i; return G[j] + f * (G[j + 4] - G[j]) + x * (G[j + 1] + f * (G[j + 5] - G[j + 1])); };
const hOf = (G, x, T) => { const k = slot(T), i = k | 0, f = k - i, j = 4 * i; return G[j + 2] + f * (G[j + 6] - G[j + 2]) + x * (G[j + 3] + f * (G[j + 7] - G[j + 3])); };
const tOf = (G, x, h, T) => { for (let n = 0; n < 20; n++) { const e = (hOf(G, x, T) - h) / cpOf(G, x, T); T -= e; if (T < TLO) T = TLO; if (T > 4999) T = 4999; if (e < 2e-3 && e > -2e-3) break; } return T; };

// Orifice: mass flow = area x upstream pressure / sqrt(R T) x psi(downstream/upstream). Tables in sqrt(1 - ratio), where psi is nearly
// a straight line; over the last 1 % of pressure ratio it runs linearly to zero so that wide open ports do not chatter.
const psiTable = g => {
  const crit = Math.pow(2 / (g + 1), g / (g - 1)), top = Math.sqrt(1 - crit), a = new Float64Array(402), raw = r => Math.sqrt(Math.max(0, 2 * g / (g - 1) * (Math.pow(r, 2 / g) - Math.pow(r, (g + 1) / g))));
  for (let i = 0; i <= 400; i++) a[i] = raw(1 - (top * i / 400) ** 2); a[401] = a[400];
  return { a, k: 400 / top, edge: raw(0.99) * 100 };
};
const AIRFLOW = psiTable(1.4), GASFLOW = psiTable(1.34);
const psi = (t, pd, pu) => { const u = 1 - pd / pu; if (u <= 0) return 0; if (u < 0.01) return t.edge * u; const k = Math.sqrt(u) * t.k; if (k >= 400) return t.a[400]; const i = k | 0; return t.a[i] + (t.a[i + 1] - t.a[i]) * (k - i); };

// ---- turbocharger: Mitsubishi MET83 compressor map (GUAN2014 figure 2), four numbers to a speed line, scaled by size ----
const MAP = [[5700, 12.28, 18.95, 1.758, 0.852], [6700, 15.4, 22.8, 2.097, 0.857], [7680, 19.9, 28.15, 2.613, 0.862], [8750, 26.9, 33.9, 3.367, 0.868], [9220, 29.4, 36.3, 3.685, 0.866], [9750, 33.8, 38.8, 4.117, 0.861], [10200, 37.5, 40.2, 4.484, 0.851], [10700, 39.4, 40.8, 4.673, 0.835]];
const LOW = [[0, 2500, 3800, 5000, 5700], [0.7, 0.76, 0.8, 0.835, 0.852]], CPA = 1006, headOf = (pr, T) => CPA * T * (Math.pow(pr, 2 / 7) - 1), HEADS = MAP.map(m => headOf(m[3], 298.15));
function speedLine(n) { // [surge flow m3/s, flow at the right-hand end, head at surge J/kg, best efficiency]
  if (n <= 5700) { const s = n / 5700; return [MAP[0][1] * s, MAP[0][2] * s, HEADS[0] * s * s, table(LOW, n)]; }
  if (n >= 10700) { const s = n / 10700, m = MAP[7]; return [m[1] * s, m[2] * s, HEADS[7] * s * s, m[4] - 0.3 * (s - 1)]; }
  let i = 0; while (n > MAP[i + 1][0]) i++;
  const a = MAP[i], b = MAP[i + 1], f = (n - a[0]) / (b[0] - a[0]), ha = HEADS[i] / (a[0] * a[0]), hb = HEADS[i + 1] / (b[0] * b[0]);
  return [a[1] + f * (b[1] - a[1]), a[2] + f * (b[2] - a[2]), (ha + f * (hb - ha)) * n * n, a[4] + f * (b[4] - a[4])];
}
function compressor(flow, T0, p1, pr, size, factor) {
  const V = flow * 287 * T0 / p1 * Math.sqrt(298.15 / T0) / size, H = headOf(Math.max(pr, 1.0001), 298.15);
  const over = n => { const [s, e, h] = speedLine(n), t = (V - s) / (e - s); return h * (t < 0 ? 1 : t > 1 ? 0.805 - 0.73 * (t - 1) : 1 - 0.11 * t * t - 0.085 * t ** 6) - H; };
  let lo = 300, hi = 12500; for (let i = 0; i < 44; i++) { const m = (lo + hi) / 2; if (over(m) < 0) lo = m; else hi = m; }
  const n = (lo + hi) / 2, [s, e, , best] = speedLine(n), t = Math.min((V - s) / (e - s), 1.6), drop = t < 0.45 ? 0.05 * ((0.45 - t) / 0.45) ** 2 : 0.09 * ((t - 0.45) / 0.55) ** 3;
  return { n, rpm: n * Math.sqrt(T0 / 298.15) / Math.sqrt(size), eta: Math.max(0.4, best - drop) * factor, surge: V / s - 1, V, surgeFlow: s };
}

const surgeFlowAt = pr => { const H = headOf(pr, 298.15); let lo = 100, hi = 12500; for (let i = 0; i < 40; i++) { const m = (lo + hi) / 2; if (speedLine(m)[2] < H) lo = m; else hi = m; } return speedLine((lo + hi) / 2)[0]; }; // surge line of the map at this pressure ratio

// ---- the engine as the model needs it ----
function design(engine) {
  need(engine && typeof engine === 'object', 'No engine given: pass the parsed engine.json.');
  const req = (k, lo, hi, u) => { const v = get(engine, k); need(v !== undefined && v !== null, `engine.json has no ${k}.`); return number(v, k, lo, hi, u); };
  const d = { assumed: [], bore: req('geometry.bore', 0.05, 1.5, 'm'), stroke: req('geometry.stroke', 0.05, 5, 'm'), rod: req('geometry.rod_length', 0.05, 8, 'm'), nCyl: req('geometry.cylinders', 1, 20, 'cylinders'), P0: req('rating.power_per_cylinder', 1, 1e4, 'kW') * 1e3, n0: req('rating.speed', 20, 3000, 'rpm'), pmaxFull: req('rating.pmax_full', 40, 300, 'bar'), lcv: req('rating.fuel_lcv', 15, 60, 'MJ/kg') };
  need(Number.isInteger(d.nCyl), 'geometry.cylinders must be a whole number.');
  need(d.rod >= 0.55 * d.stroke, `Connecting rod ${d.rod} m is too short for a ${d.stroke} m stroke: the crank cannot turn.`);
  for (const k in DEFAULTS) { let v = get(engine, k); if (v === undefined || v === null) { v = DEFAULTS[k]; d.assumed.push(k); } d[k.split('.')[1]] = v; }
  need(d.compression_ratio > 5 && d.compression_ratio < 40, `Compression ratio ${d.compression_ratio} is outside 5 to 40.`);
  d.A = PI / 4 * d.bore ** 2; d.Vd = d.A * d.stroke; d.Vc = d.Vd / (d.compression_ratio - 1);
  const ph = get(engine, 'liner.port_height'); d.hport = (ph ? ph - (get(engine, 'liner.port_drop') ?? 0) : 57.6 * d.stroke) / 1000; d.disc = (get(engine, 'valve.disc_diameter') ?? 536 * d.bore) / 1000;
  d.seat = 0.934 * d.disc; d.lift = get(engine, 'gas_exchange.valve_lift') ?? 0.123 * d.bore; d.throat = PI / 4 * ((0.875 * d.disc) ** 2 - (0.214 * d.disc) ** 2);
  d.count = get(engine, 'turbo.count') ?? Math.max(1, Math.round(d.nCyl / 3.6)); d.area = get(engine, 'turbo.turbine_area');
  d.sizeTC = d.P0 * d.nCyl / d.count / (62920e3 / 3) * d.size;
  const bmep = d.P0 / (d.Vd * d.n0 / 60) / 1e5; need(bmep > 2 && bmep < 32, `Rated mean effective pressure works out at ${bmep.toFixed(1)} bar; a turbocharged two-stroke lies between 2 and 32. Check power, speed, bore and stroke.`);
  const key = d.carbon + '/' + d.hydrogen; d.gas = GAS[key] || (GAS[key] = gasTables(d.carbon, d.hydrogen));
  const f0 = d.P0 * 0.1733 / 3.6e6 / (d.n0 / 60); d.rail0 = table(d.rail_pressure, 1); // rated fuel per turn in injection_duration degrees sets the nozzle
  d.nozzle = f0 / (d.injection_duration / (6 * d.n0)) / Math.sqrt(2 * d.density * (d.rail0 - 140) * 1e5);
  return d;
}
const GAS = {};

// ---- one cylinder ----
// State: 0 air, 1 products, 2 enthalpy of the zone that holds the burned gas; 3, 4, 5 the same for the fresh zone; 6 fuel burned;
// 7 ignition integral; 8 spray turbulence J; 9 work; 10, 11, 12 heat to crown, cover, liner; 13 net air in; 14 gas out; 15 its enthalpy;
// 16 its products; 17, 18, 19 mass, enthalpy, products waiting in the ports; 20 blown back in all; 21 lost past the rings
const NY = 22, OUT = 20;
class Cylinder {
  constructor(d) { this.d = d; this.y = new Float64Array(NY); this.k = Array.from({ length: 6 }, () => new Float64Array(NY)); this.z = [new Float64Array(NY), new Float64Array(NY), new Float64Array(NY)]; this.o = new Float64Array(OUT); this.TM = 600; this.TU = 340; this.two = true; }
  charge(ps) { // a first guess of what is in the cylinder at bottom dead centre
    const { d, y } = this, G = d.gas.G, m = ps * (d.Vc + d.Vd) / (287 * 360); y.fill(0); y[0] = 0.08 * m; y[1] = 0.05 * m; y[2] = 0.13 * m * hOf(G, 0.05 / 0.13, 650); y[3] = 0.87 * m; y[5] = 0.87 * m * hOf(G, 0, 335);
  }
  // Rates of change at crank angle th. c holds the running conditions.
  rates(th, y, k, c, main) {
    const d = this.d, { G, Ra, Rp, afr } = d.gas, a = th * PI / 180, s = Math.sin(a), co = Math.cos(a), r = d.stroke / 2, q = Math.sqrt(d.rod * d.rod - r * r * s * s), x = r * (1 - co) + d.rod - q, V = d.Vc + d.A * x, dV = d.A * r * s * (1 + r * co / q) * c.w * PI / 180;
    for (let i = 0; i < NY; i++) k[i] = 0;
    const mM = y[0] + y[1], xM = y[1] / mM, two = this.two, mU = two ? y[3] + y[4] : 0, U = mU > 1e-7, xU = U ? y[4] / mU : 0;
    const TM = tOf(G, xM, y[2] / mM, this.TM), TU = U ? tOf(G, xU, y[5] / mU, this.TU) : c.Ts, RM = Ra + xM * (Rp - Ra), RU_ = Ra + xU * (Rp - Ra);
    if (main) { this.TM = TM; if (U) this.TU = TU; }
    const nM = mM * RM * TM, nU = U ? mU * RU_ * TU : 0, m = mM + (U ? mU : 0), B = 8.5e-4, p = (nM + nU) / (V - m * B), VM = nM / p, VU = nU / p, fv = VU / (VU + VM);
    const hAir = T => hOf(G, 0, T), hPro = T => hOf(G, 1, T);
    let aM = 0, bM = 0, eM = 0, aU = 0, bU = 0, eU = 0, flowIn = 0, flowOut = 0, lift = 0;
    const open = x - (d.stroke - d.hport); let area = 0;
    if (open > 0) { // scavenge ports
      area = PI * d.bore * d.port_width_share * open; const Ap = area * d.port_cd;
      if (c.ps > p) {
        flowIn = Ap * c.ps / Math.sqrt(Ra * c.Ts) * psi(AIRFLOW, p, c.ps); let back = 0;
        if (y[17] > 1e-9) { const xp = y[19] / y[17], hp = y[18] / y[17]; back = flowIn * y[17] / (y[17] + 3 * flowIn / c.w); aM += back * (1 - xp); bM += back * xp; eM += back * hp; k[17] = -back; k[18] = -back * hp; k[19] = -back * xp; } // gas blown back earlier returns first, its last part within some 3 degrees
        const fresh = flowIn - back, stir = two ? d.mix_fraction * fresh : fresh; aM += stir; eM += stir * c.hs; aU += fresh - stir; eU += (fresh - stir) * c.hs;
      } else { const o = Ap * p / Math.sqrt(RM * TM) * psi(GASFLOW, c.ps, p), h = hOf(G, xM, TM); flowIn = -o; aM -= o * (1 - xM); bM -= o * xM; eM -= o * h; k[17] = o; k[18] = o * h; k[19] = o * xM; k[20] = o; }
    }
    const t = th > 0 ? th : th + 360, shut = c.evc + 360;
    if (t > c.evo && t < shut) { // exhaust valve
      const up = 1 - (t - c.evo) / c.wo, dn = (shut - t) / c.wc; lift = d.lift * Math.min(up > 0 ? 1 - Math.pow(up, 1.7) : 1, dn < 1 ? Math.pow(dn, 1.7) : 1);
      const Av = d.valve_cd * Math.min(PI * d.seat * lift * 0.85, d.throat);
      if (p > c.pe) {
        const fu = U ? (d.short_exponent === 3 ? fv * fv * fv : Math.pow(fv, d.short_exponent)) : 0; flowOut = Av * p / Math.sqrt((fu * RU_ + (1 - fu) * RM) * (fu * TU + (1 - fu) * TM)) * psi(GASFLOW, c.pe, p);
        const oU = fu * flowOut, oM = flowOut - oU, hM = hOf(G, xM, TM), hU = U ? hOf(G, xU, TU) : 0;
        aM -= oM * (1 - xM); bM -= oM * xM; eM -= oM * hM; aU -= oU * (1 - xU); bU -= oU * xU; eU -= oU * hU; k[15] = oM * hM + oU * hU; k[16] = oM * xM + oU * xU;
      } else { flowOut = -Av * c.pe / Math.sqrt(c.Re * c.Te) * psi(GASFLOW, p, c.pe); aM -= flowOut * (1 - c.xe); bM -= flowOut * c.xe; eM -= flowOut * c.he; k[15] = flowOut * c.he; k[16] = flowOut * c.xe; }
    }
    let inj = 0;
    if (c.fuel > 0 && th >= c.soi - 1 && th < 170) { // injection and burning
      const done = c.nozz / c.w * (Math.min(Math.max(th, c.soi), c.soe) - c.soi), T = TM; inj = c.inj;
      const go = 2 * (th - c.soi) - 2 * d.spray_delay * c.w + 0.5; if (go > 0) k[7] = Math.pow(p * 1e-5, 1.02) * Math.exp(-2100 / T) / 3.45e-3 * (go < 1 ? go : 1);
      const ln = Math.cbrt(V), u = Math.sqrt(Math.max(0, y[8]) / m + d.swirl_energy * c.cm * c.cm);
      k[8] = 0.5 * inj * c.vin * c.vin - d.dissipation * y[8] * u / ln;
      const lit = y[7] - 0.5, left = done - y[6];
      if (lit > 0 && left > 0) { // fuel burns as fast as the spray's own turbulence mixes it with what air is left
        const e = d.cloud_exponent; let b = (lit < 1 ? lit : 1) * (e === 0.5 ? Math.sqrt(left * c.fuel) : Math.pow(left, e) * Math.pow(c.fuel, 1 - e)) * u / (d.mix_constant * ln) * Math.sqrt(Math.max(0, y[0]) / mM);
        b = Math.min(b, Math.max(0, y[0]) / afr * c.w / 4); k[6] = b; eM += b * c.lcv; aM -= afr * b; bM += (1 + afr) * b;
      }
    }
    const T = (nM + nU) / (mM * RM + (U ? mU * RU_ : 0)), film = c.film * Math.exp(0.8 * Math.log(p * 1e-5) - 0.4 * Math.log(T) - 0.06 * Math.log(V)); // Hohenberg
    const hot = film * d.hot_face_ratio, q0 = hot * 1.05 * d.A * (T - c.Tw[0]), q1 = hot * 1.25 * d.A * (T - c.Tw[1]), q2 = film * PI * d.bore * (x + 0.02 * d.stroke) * (T - c.Tw[2]), Q = q0 + q1 + q2; eM -= Q * (1 - fv); eU -= Q * fv;
    if (c.blow > 0 && p > 4e5) { const l = c.blow * 6.1e-5 * p / Math.sqrt(TM) * d.Vd; aM -= l * (1 - xM); bM -= l * xM; eM -= l * hOf(G, xM, TM); k[21] = l; }
    // pressure rate from the two enthalpy balances and the shared volume
    const cM = cpOf(G, xM, TM), kM = RM / cM; let top = (Ra * aM + Rp * bM) * TM + kM * (eM - hAir(TM) * aM - hPro(TM) * bM) - p * (dV - B * (aM + bM + aU + bU)), low = VM * (1 - kM);
    if (U) { const kU = RU_ / cpOf(G, xU, TU); top += (Ra * aU + Rp * bU) * TU + kU * (eU - hAir(TU) * aU - hPro(TU) * bU); low += VU * (1 - kU); } else if (two) top += Ra * aU * c.Ts;
    const dp = top / low;
    k[0] = aM; k[1] = bM; k[2] = eM + VM * dp; if (two) { k[3] = aU; k[4] = bU; k[5] = eU + VU * dp; }
    k[9] = p * dV; k[10] = q0; k[11] = q1; k[12] = q2; k[13] = flowIn; k[14] = flowOut;
    if (main) { const o = this.o; o[0] = p; o[1] = T; o[2] = V; o[3] = TM; o[4] = U ? TU : c.Ts; o[5] = flowIn; o[6] = flowOut; o[7] = lift; o[8] = inj; o[9] = k[6]; o[10] = q0; o[11] = area; o[12] = m; o[13] = (y[0] + (U ? y[3] : 0)) / m; o[14] = open; }
  }
  stir(c, V) { // valve shut: both zones become one at constant volume and energy
    const { y, d } = this, { G, Ra, Rp } = d.gas, m1 = y[0] + y[1], m2 = y[3] + y[4], x1 = y[1] / m1, x2 = m2 > 1e-7 ? y[4] / m2 : 0, E = y[2] - m1 * (Ra + x1 * (Rp - Ra)) * this.TM + y[5] - m2 * (Ra + x2 * (Rp - Ra)) * this.TU, m = m1 + m2, x = (y[1] + y[4]) / m, R = Ra + x * (Rp - Ra);
    let T = (m1 * this.TM + m2 * this.TU) / m; for (let i = 0; i < 10; i++) T -= (m * (hOf(G, x, T) - R * T) - E) / (m * (cpOf(G, x, T) - R));
    y[0] += y[3]; y[1] += y[4]; y[2] = m * hOf(G, x, T); y[3] = y[4] = y[5] = 0; this.TM = T; this.two = false;
    c.trapped = m; c.trapX = x; c.trapT = T; c.trapP = m * R * T / (V - 8.5e-4 * m);
  }
  // One turn from bottom to bottom. Heun's method; Chebyshev stages while valve or ports are open, where the pressure is stiff.
  turn(c, trace) {
    const { y, k, z, o } = this, n = Math.round(360 / c.step), h = 360 / n, dt = h / c.w, cheb = CHEB[Math.min(6, 3 + Math.round(c.step * this.d.n0 * 6 / c.w * 1.1))];
    for (let j = 6; j < 17; j++) y[j] = 0; y[20] = y[21] = 0; this.two = true; this.TM = 600; this.TU = 340; c.pmax = 0; c.pBefore = 0;
    for (let i = 0; i <= n; i++) {
      const th = -180 + i * h; c.inj = c.fuel > 0 ? c.nozz * Math.max(0, Math.min(th + h, c.soe) - Math.max(th, c.soi)) / h : 0;
      this.rates(th, y, k[0], c, true);
      if (this.two && th >= c.evc - 1e-9 && th < 90) { this.stir(c, o[2]); this.rates(th, y, k[0], c, true); }
      else if (!this.two && th > 90 && o[14] > 0) { this.two = true; c.pOpen = o[0] - c.ps; c.TOpen = o[1]; }
      if (o[0] > c.pmax) { c.pmax = o[0]; c.thPmax = th; } if (th <= Math.max(0, 0) && th <= Math.max(c.soi, -30) && o[0] > c.pBefore) c.pBefore = o[0];
      if (trace) trace.add(th, o, y, c);
      if (i === n) break;
      need(y[0] + y[1] > 0 && isFinite(y[2]) && isFinite(o[0]), `The cycle fell apart at ${th.toFixed(0)} degrees: the inputs ask for something this engine cannot do.`);
      if (th < c.evc || th + h > c.evo) { // Chebyshev, second order, S stages
        const S = cheb.S; let y0 = z[0], y1 = z[1], y2 = z[2]; y0.set(y); for (let j = 0; j < NY; j++) y1[j] = y[j] + cheb.mt[1] * dt * k[0][j];
        let a = y0, b = y1, e = y2; for (let q = 2; q <= S; q++) { this.rates(th + cheb.c[q - 1] * h, b, k[1], c, false); const { mu, nu, mt, gt } = cheb; for (let j = 0; j < NY; j++) e[j] = (1 - mu[q] - nu[q]) * y[j] + mu[q] * b[j] + nu[q] * a[j] + mt[q] * dt * k[1][j] + gt[q] * dt * k[0][j]; const w = a; a = b; b = e; e = w; }
        y.set(b);
      } else {
        const parts = c.fuel > 0 && th + h > c.soi && th < c.soi + 25 ? Math.ceil(h / 0.25) : 1, hs = h / parts, ds = dt / parts, g = z[0]; // quarter degrees while the fuel catches: the peak is sharp at low load
        for (let q = 0; q < parts; q++) {
          if (parts > 1) { const t = th + q * hs; c.inj = c.nozz * Math.max(0, Math.min(t + hs, c.soe) - Math.max(t, c.soi)) / hs; this.rates(t, y, k[0], c, true); if (o[0] > c.pmax) { c.pmax = o[0]; c.thPmax = t; } }
          for (let j = 0; j < NY; j++) g[j] = y[j] + ds * k[0][j]; this.rates(th + (q + 1) * hs, g, k[1], c, false); for (let j = 0; j < NY; j++) y[j] += 0.5 * ds * (k[0][j] + k[1][j]);
        }
      }
      if (y[6] > c.fuel) y[6] = c.fuel;
      for (const j of [0, 1, 3, 4, 17, 18, 19]) if (y[j] < 0 && j !== 18) y[j] = 0;
    }
    return y;
  }
}
const CHEB = {}; // coefficients of the second-order Runge-Kutta-Chebyshev method (Sommeijer, Shampine and Verwer 1998)
for (const S of [3, 4, 5, 6]) {
  const w0 = 1 + 2 / 13 / (S * S), T = [1, w0], D = [0, 1], E = [0, 0]; for (let j = 2; j <= S; j++) { T[j] = 2 * w0 * T[j - 1] - T[j - 2]; D[j] = 2 * T[j - 1] + 2 * w0 * D[j - 1] - D[j - 2]; E[j] = 4 * D[j - 1] + 2 * w0 * E[j - 1] - E[j - 2]; }
  const w1 = D[S] / E[S], b = []; for (let j = 2; j <= S; j++) b[j] = E[j] / (D[j] * D[j]); b[0] = b[1] = b[2]; const mu = [], nu = [], mt = [0, b[1] * w1], gt = [], c = [0];
  for (let j = 2; j <= S; j++) { mu[j] = 2 * b[j] * w0 / b[j - 1]; nu[j] = -b[j] / b[j - 2]; mt[j] = 2 * b[j] * w1 / b[j - 1]; gt[j] = -(1 - b[j - 1] * T[j - 1]) * mt[j]; c[j] = w1 * E[j] / D[j]; } c[1] = c[2] / (4 * w0);
  CHEB[S] = { S, mu, nu, mt, gt, c };
}
const TRACES = ['theta', 'p', 'T', 'V', 'burn', 'xb', 'injection', 'valveLift', 'valveArea', 'portArea', 'mdotIn', 'mdotOut', 'mass', 'purity', 'heatFlux', 'Tmixed', 'Tfresh'];
class Trace {
  constructor(d) { this.d = d; for (const k of TRACES) this[k] = []; }
  add(th, o, y, c) {
    const d = this.d; this.theta.push(th); this.p.push(o[0] / 1e5); this.T.push(o[1]); this.V.push(o[2]); this.burn.push(o[9] * c.lcv / 1e6); this.xb.push(c.fuel > 0 ? y[6] / c.fuel : 0); this.injection.push(o[8]); this.valveLift.push(o[7]); this.valveArea.push(Math.min(PI * d.seat * o[7] * 0.85, d.throat));
    this.portArea.push(o[11]); this.mdotIn.push(o[5]); this.mdotOut.push(o[6]); this.mass.push(o[12]); this.purity.push(o[13]); this.heatFlux.push(o[10] / (1.05 * d.A)); this.Tmixed.push(o[3]); this.Tfresh.push(o[4]);
  }
}

// ---- engine and turbocharger together ----
export function solve(engine, inputs = {}) {
  try {
    if (engine && typeof engine === 'object' && (get(engine, 'turbo.turbine_area') ?? null) === null) engine = setUp(engine);
    return inputs && (inputs.governor || inputs.fuelHeld) ? limited(engine, inputs) : match(engine, inputs || {});
  } catch (e) { if (e instanceof Bad) return { ok: false, reason: e.message }; throw e; }
}
/** The engine set up for its own rating: turbine area for turbo.lambda_full trapped air, injection start for rating.pmax_full. Use after changing bore, stroke, speed or power. */
export function rated(engine) { try { return setUp(engine); } catch (e) { if (e instanceof Bad) return { ok: false, reason: e.message }; throw e; } }
const withValues = (e, kv) => { const o = { ...e }; for (const k in kv) { const [g, n] = k.split('.'); o[g] = { ...(o[g] || {}), [n]: { v: kv[k], u: '-', kind: 'computed', src: 'rated() in cycle.js' } }; } return o; };
// Cylinders or turbochargers cut out. governor: the governor holds the ordered speed and gives the cylinders that still fire more fuel, up to its limits: the fuel of
// full load (OPS11 sheet 0500-1), a torque limit by speed and a limit by scavenge pressure (settings of the test engine, FD11 PDF 60 and 61). Past them the engine
// slows down the propeller curve. fuelHeld: the lever stays where it was, so the fuel of a stroke does too.
// The limits turn on an air pressure and a fuel that this model misses by several percent, so they are asked three times: with the air and the fuel at the worst, the
// middle and the best of what the tests read against the model (governor.air_band, governor.fuel_band; analysis/cycle_validate.py). The result is the middle one; band
// holds the two ends, or null when all three agree.
function limited(engine, inputs) {
  const all = { ...inputs, cutCylinders: 0, cylindersCut: 0, turbosCutOut: 0 }, whole = match(engine, all), lever = whole.load, d = design(engine), p0 = inputs.ambientP ?? 1, seen = new Map();
  const full = inputs.governor ? match(engine, { ...all, load: 1, rpm: null }).fuelPerCycle : whole.fuelPerCycle, blowersBefore = inputs.blowersBefore ?? whole.blowersOn; // the engine comes down from the lever, so the blowers start as they were
  const at = load => { if (!seen.has(load)) { let r; try { r = match(engine, { ...inputs, blowersBefore, load, rpm: inputs.rpm ? inputs.rpm * Math.cbrt(load / lever) : null }); } catch (q) { if (!(q instanceof Bad && load > 0.1)) throw q; r = { settled: false, load }; } seen.set(load, r); } return seen.get(load); };
  const stop = (r, k) => inputs.governor ? full * Math.min(Math.min(1, table(d.torque_limit, r.rpm / d.n0)) / d.fuel_band[k - 1], table(d.scavenge_limit, Math.max(0, r.pscav - p0) * table([d.air_band[0], d.air_band[k]], r.load))) : full;
  const over = (r, k) => r.settled ? Math.log(r.fuelPerCycle / stop(r, k)) : 0.05; // no balance at that load: ask for less
  const highest = (k, top) => { // the highest load from top down at which the engine asks for no more than it may have
    let hi = top, fh = over(at(hi), k), lo = hi, fl = fh; if (fh <= (inputs.fuelHeld ? 2e-4 : 2e-3)) return at(top);
    while (fl > 0) { if (lo === 0.03) return at(lo); hi = lo; fh = fl; lo = Math.max(0.03, lo * Math.min(0.95, Math.exp(-1.7 * fl))); fl = over(at(lo), k); }
    for (let i = 0; hi - lo > 1e-3; i++) { // where a blower starts the two sides do not meet: then the lower one, which the limits allow
      const m = lo + (hi - lo) * (i > 3 ? 0.5 : Math.min(0.95, Math.max(0.05, fl / (fl - fh)))), f = over(at(m), k); if (Math.abs(f) < 1e-3) return at(m);
      if (f > 0) { hi = m; fh = f; } else { lo = m; fl = f; }
    }
    return at(lo);
  };
  const r = highest(2, lever), ends = inputs.governor ? [highest(1, r.load), highest(3, lever)] : null, band = ends && ends[1].load - ends[0].load > 0.01 ? Object.fromEntries(['load', 'rpm', 'power', 'fuelPerCycle'].map(k => [k, ends.map(q => q[k])])) : null;
  return { ...r, lever, atStop: r.load < lever, band, before: { power: whole.power, rpm: whole.rpm, bsfc: whole.bsfc, pmax: whole.pmax, pscav: whole.pscav, tcRpm: whole.tcRpm, surgeMargin: whole.surgeMargin } };
}
const memory = new Map();
function setUp(engine) {
  const d = design(engine), key = JSON.stringify([d.bore, d.stroke, d.rod, d.nCyl, d.P0, d.n0, d.pmaxFull, d.lcv, d.hport, d.disc, d.lift, d.count, ...Object.keys(DEFAULTS).map(k => d[k.split('.')[1]])]);
  if (memory.has(key)) return memory.get(key);
  let A = 0.332 / 80080e3 * d.P0 * d.nCyl, floor = 0, soi = d.injection_start, cr = d.compression_ratio, e = engine, good = false, slope = 5, last = 0;
  for (let i = 0; i < 40 && !good; i++) {
    e = withValues(engine, { 'turbo.turbine_area': A, 'combustion.injection_start': soi, 'gas_exchange.compression_ratio': cr });
    const r = match(e, { load: 1 }), g = r.lambdaTrapped / d.lambda_full, miss = r.pmax - d.pmaxFull, near = r.surgeMargin < 0.05 || !r.settled; // never closer to surge than 5 %: then the turbine stays larger and the engine gets less air
    if ((Math.abs(g - 1) < 2e-3 || (g < 1 && !near && A < floor * 1.012)) && Math.abs(miss) < 0.2) { good = true; break; }
    if (near) { floor = Math.max(floor, A); A *= 1.03; } else A = Math.max(A * Math.min(1.35, Math.max(0.85, Math.pow(g, 1.05))), floor * 1.01);
    if (r.pcomp > d.pmaxFull / 1.03) { cr *= Math.pow(d.pmaxFull / 1.05 / r.pcomp, 0.75); continue; } // timing cannot lower what compression alone gives
    if (miss * last < 0) slope *= 1.4; last = miss; soi = Math.min(12, Math.max(-15, soi + Math.max(-3, Math.min(3, miss / slope)))); // 5 to 11 bar for a degree; smaller steps after an overshoot
  }
  need(good, `No turbine and injection timing found that hold ${d.pmaxFull} bar at the rating of this engine.`);
  if (memory.size > 40) memory.clear(); memory.set(key, e); return e;
}
function match(engine, inputs) {
  const I = {}, warnings = [];
  for (const k in inputs) need(k in INPUTS, `There is no input called "${k}". Inputs are: ${Object.keys(INPUTS).join(', ')}.`);
  for (const k in INPUTS) { const [def, lo, hi, u] = INPUTS[k], v = inputs[k] ?? def; I[k] = v === null || typeof v === 'boolean' || Array.isArray(v) || k === 'rpm' ? v : number(v, k, lo, hi, u.length < 12 ? u : ''); }
  const d = design(engine), { G, Ra, Rp, afr } = d.gas, load = I.load, rpm = number(I.rpm ?? d.n0 * Math.cbrt(Math.max(load, 0.02)), 'rpm', 0.1 * d.n0, 1.15 * d.n0, 'rpm');
  const list = v => { if (!Array.isArray(v)) return v; for (const c of v) need(Number.isInteger(c) && c >= 1 && c <= d.nCyl, `There is no cylinder ${c}.`); return new Set(v).size; }, cut = Math.max(list(I.cutCylinders), list(I.cylindersCut));
  need(Number.isInteger(cut) && cut < d.nCyl, `Cannot cut ${cut} of ${d.nCyl} cylinders: at least one has to fire.`); need(I.turbosCutOut < d.count, `Cannot cut out ${I.turbosCutOut} turbochargers: the engine has ${d.count} and needs at least one.`);
  const T0 = I.ambientT, p0 = I.ambientP * 1e5, Tw = I.coolerWaterT, lcv = (I.lcv ?? d.lcv) * 1e6, tcOn = d.count - I.turbosCutOut, firing = d.nCyl - cut, f = rpm / 60, w = rpm * 6;
  const evc = I.exhaustValveClose ?? table(d.valve_close, load), evo = I.exhaustValveOpen ?? table(d.valve_open, load), rail = I.railPressure ?? table(d.rail_pressure, load), soi = (I.injectionStart ?? d.injection_start + table(d.timing_offset, load)) + I.injectionOffset;
  const vin = Math.sqrt(2 * (rail - 140) * 1e5 / d.density), nozz = d.nozzle * d.density * vin, wv = d.valve_drive === 'cam' ? d.n0 * 6 : w, cm = 2 * d.stroke * f, hot = Math.sqrt(Math.max(load, 0.05)), target = load * d.P0 * d.nCyl, scale = Math.max(target, 0.05 * d.P0 * d.nCyl), Pfr = d.fmep * 1e5 * d.Vd * f * d.nCyl;
  const c = { w, evo, evc, wo: d.valve_open_time * wv, wc: d.valve_close_time * wv, soi, nozz, vin, lcv, cm, film: d.film_factor * 130 * Math.pow(cm + 1.4, 0.8), Tw: ['crown', 'cover', 'liner'].map(k => 340 + (d[k + '_temperature'] - 340) * hot), blow: I.blowby, step: I.step, ps: 0, Ts: Tw + 8, pe: 0, Te: 690, xe: 0.3, fuel: 0 };
  const cd = cut ? { ...c } : null, fire = new Cylinder(d), dead = cut ? new Cylinder(d) : null, unit = d.P0 * 0.175 / 3.6e6 / (d.n0 / 60), mRef = 7.15 / 3.6e6 * d.P0 * d.nCyl, r = {};
  let on = !!(I.blowers ?? I.blowersBefore ?? load < 0.45), cycles = 0;
  const run = x => { // a turn of the engine at scavenge pressure, exhaust pressure and fuel x; how far off balance it is
    c.ps = p0 * Math.exp(x[0]); c.pe = p0 * Math.exp(x[1]); c.fuel = Math.max(0, x[2]) * unit; c.soe = soi + c.fuel / nozz * w; c.hs = hOf(G, 0, c.Ts); c.he = hOf(G, c.xe, c.Te); c.Re = Ra + c.xe * (Rp - Ra);
    const y = fire.turn(c), s = i => f * (y[i] * firing + (yd ? yd[i] * cut : 0)); let yd = null; if (cut) { Object.assign(cd, { ps: c.ps, pe: c.pe, Ts: c.Ts, Te: c.Te, xe: c.xe, hs: c.hs, he: c.he, Re: c.Re, fuel: 0, soe: soi }); yd = dead.turn(cd); } cycles++;
    const air = Math.max(1e-6, s(13)), exh = Math.max(1e-6, s(14)), xe = Math.min(1, Math.max(0, s(16) / exh)), Te = tOf(G, xe, s(15) / exh, c.Te), cpe = cpOf(G, xe, Te), Re = Ra + xe * (Rp - Ra), P = s(9) - Pfr;
    const rel = (air / mRef) ** 2, one = rel * (d.count / tcOn) ** 2, p1 = p0 - d.filter_loss * one, pout = p0 + d.back_pressure * rel, pe = Math.max(c.pe, pout * 1.0001), swallow = d.area * tcOn / d.count * pe / Math.sqrt(Re * Te) * psi(GASFLOW, pout, pe) / (1 - I.bypass);
    const drop = cpe * Te * (1 - Math.pow(pout / pe, Re / cpe)), share = air / mRef / 0.35, blow = on ? d.blower_head * Math.max(0, 1.15 - 0.15 * share - 0.35 * Math.max(0, share - 1)) : 0, p2 = c.ps + d.cooler_loss * one * 3.9e5 / Math.max(c.ps, 1e5) * c.Ts / 320 - blow, pr = Math.max(p2 / p1, 1.0005);
    const k = compressor(air / tcOn, T0, p1, pr, d.sizeTC, d.compressor_factor * Math.sqrt(I.turboEfficiency)), u = k.n * Math.sqrt(T0 / 298.15) / 9818 / Math.sqrt(Math.max(drop, 1) / 2.05e5), etaT = d.efficiency_full / (0.862 * 0.956 * (1 - d.bearing_loss)) * Math.sqrt(I.turboEfficiency) * Math.max(0.3, 1 - (u - 1) ** 2);
    const Pt = exh * (1 - I.bypass) * drop * etaT, Pb = d.bearing_loss * 2.2e4 * mRef * tcOn / d.count * 6.8 * Math.pow(k.n / 9818, 1.8), dh = headOf(pr, T0) / k.eta, Pc = air * dh, T2 = T0 + dh / CPA;
    Object.assign(r, { air, exh, xe, Te, P, p1, pout, drop, k, etaT, pr, T2, blow, s, eT: headOf(pr, T0) * air / (drop * exh * (1 - I.bypass)) });
    return [(Pt - Pb - Pc) / (0.02 * scale + Pc) * 0.4 + Math.max(0, 1 - p2 / p1) * 20, (exh - swallow) / exh, (P - target) / scale];
  };
  const settle = () => { const Ts = r.T2 - d.cooler_effectiveness * (r.T2 - Tw) + r.blow * 1.25 / 1.15 / CPA, ch = Math.abs(Ts - c.Ts) + 0.1 * Math.abs(r.Te - c.Te); c.Ts = Ts; c.Te = r.Te; c.xe = r.xe; return ch; };
  // Broyden's method on scavenge pressure, exhaust pressure and fuel. It starts from the gains physics suggests, so no slopes are computed.
  const find = x => {
    let B = null, x0 = null, r0 = null, best = 1e9, wait = 0;
    const gains = () => { const ps = Math.exp(x[0]), pe = Math.exp(x[1]); return [[-0.4 * Math.min(1, 2 * ps - 1.8), 0, 0], [0, -1 / (1.5 + 0.5 * pe / Math.max(ps - pe, 0.02)), 0], [0, 0, 0.9 * Math.max(load, 0.05) * d.n0 / rpm * d.nCyl / firing]]; }; // correction is -B r
    for (let it = 0; it < 140; it++) {
      let e; try { e = run(x); } catch (q) { if (!(q instanceof Bad) || !x0) throw q; x = x.map((v, i) => (v + x0[i]) / 2); B = null; r0 = null; fire.charge(p0 * Math.exp(x[0])); if (dead) dead.charge(p0 * Math.exp(x[0])); continue; }
      const ch = settle(), size = Math.max(Math.abs(e[0]), Math.abs(e[1]), Math.abs(e[2]));
      if (size < 1.5e-4 && ch < 0.1) return [x, true];
      if (B && r0 && it > 3) { const dx = x.map((v, i) => v - x0[i]), dr = e.map((v, i) => v - r0[i]), Bd = B.map(b => b[0] * dr[0] + b[1] * dr[1] + b[2] * dr[2]), den = dx[0] * Bd[0] + dx[1] * Bd[1] + dx[2] * Bd[2], nn = Math.hypot(...dx) * Math.hypot(...Bd);
        if (den > 0.05 * nn) { const L = [0, 1, 2].map(j => dx[0] * B[0][j] + dx[1] * B[1][j] + dx[2] * B[2][j]); for (let i = 0; i < 3; i++) for (let j = 0; j < 3; j++) B[i][j] += (dx[i] - Bd[i]) * L[j] / den; } }
      if (size < best) { best = size; wait = 0; } else if (++wait > 12) { B = null; wait = 0; best = 1e9; }
      if (!B) B = gains();
      let st = B.map(b => -(b[0] * e[0] + b[1] * e[1] + b[2] * e[2])); const big = Math.max(...st.map(Math.abs)); if (big > 0.12) st = st.map(v => v * 0.12 / big);
      x0 = x.slice(); r0 = e; x = x.map((v, i) => v + st[i]); x[0] = Math.max(x[0], 1e-3); x[1] = Math.min(Math.max(x[1], 1.2e-3), x[0] + 0.05); x[2] = Math.min(Math.max(x[2], 0), 2.2);
    }
    return [x, false];
  };
  const ps0 = p0 * (1.02 + 2.9 * Math.pow(load, 1.55)); fire.charge(ps0); if (dead) dead.charge(ps0);
  let [x, good] = find([Math.log(ps0 / p0), Math.log(1 + 0.82 * (ps0 / p0 - 1)), load * d.nCyl / firing * d.n0 / rpm]);
  if (I.blowers === null) { // switched off at the higher pressure, on at the lower one
    const over = () => c.ps - p0;
    if (on && over() > d.blower_off * 1e5) { on = false; const keep = x.slice(); [x, good] = find(x); if (over() < d.blower_on * 1e5) { on = true; [x, good] = find(keep); } } else if (!on && over() < d.blower_on * 1e5) { on = true; [x, good] = find(x); }
  }
  if (!good) warnings.push('The match did not settle fully; read the numbers as approximate.');
  const tr = new Trace(d); fire.turn(c, tr); let trd = null; if (dead) { trd = new Trace(d); dead.turn(cd, trd); }
  const { air, exh, xe, Te, P, k, s, T2, pr } = r, burnt = c.fuel * f * firing, TeOut = tOf(G, xe, hOf(G, xe, Te) - r.drop * r.etaT * (1 - I.bypass), 550), pmax = c.pmax / 1e5, lambdaTrapped = c.trapped * (1 - c.trapX) / Math.max(1e-12, c.fuel * afr);
  const Tburned = tr.T.slice(); if (c.fuel > 0) for (let i = 0; i < tr.theta.length; i++) { const th = tr.theta[i], b = tr.xb[i]; if (b > 0.002 && th > -30 && th < 120) { const Tu = c.trapT * Math.pow(tr.p[i] * 1e5 / c.trapP, 0.265), Tf = Math.min(2850, tOf(G, 1, (lcv * 0.9 + afr * hOf(G, 0, Tu)) / (1 + afr), 2500)), fade = b > 0.97 || th > 30 ? Math.min(1, Math.max(0, (th - 20) / 60)) : 0; Tburned[i] = Math.max(tr.T[i], Tf - (Tf - tr.T[i]) * fade); } }
  if (pmax > d.pmaxFull * 1.05) warnings.push(`Firing pressure ${pmax.toFixed(0)} bar is above the ${d.pmaxFull} bar the engine is built for.`);
  if (k.surge < 0) warnings.push('The compressor is past its surge line: it would bark and lose its flow.');
  if (Te > 788.15) warnings.push(`Exhaust before the turbine is ${(Te - 273.15).toFixed(0)} C; the maker's limit is 515 C.`);
  if (load > 0 && lambdaTrapped < 1.6) warnings.push(`Only ${lambdaTrapped.toFixed(2)} times the air the fuel needs: black smoke.`);
  const heat = { fuel: burnt * lcv, brake: P, exhaust: exh * (hOf(G, xe, TeOut) - hOf(G, xe, T0)), cooler: air * CPA * (T2 - c.Ts), jacket: s(11) + s(12), piston: s(10), friction: Pfr }; heat.residual = heat.fuel - heat.brake - heat.exhaust - heat.cooler - heat.jacket - heat.piston - heat.friction; for (const q in heat) heat[q] /= 1e3;
  const deadTrace = trd && { theta: trd.theta, p: trd.p, T: trd.T, V: trd.V, valveLift: trd.valveLift, mdotIn: trd.mdotIn, mdotOut: trd.mdotOut };
  return { ok: true, reason: '', warnings, settled: good, assumed: d.assumed, ...Object.fromEntries(TRACES.map(q => [q, tr[q]])), Tburned, dead: deadTrace, cut: deadTrace, load, rpm, power: P / 1e3, powerPerCylinder: P / 1e3 / d.nCyl, imep: fire.y[9] / d.Vd / 1e5, bmep: P / d.nCyl / (d.Vd * f) / 1e5, fmep: d.fmep, pmax, thetaPmax: c.thPmax, pcomp: c.pBefore / 1e5, bsfc: P > 0 ? burnt * 3.6e9 / P : NaN,
    pscav: c.ps / 1e5, Tscav: c.Ts, pexh: c.pe / 1e5, TexhBeforeTurbine: Te, TexhAfterTurbine: TeOut, TcompressorOut: T2, tcRpm: k.rpm * d.speed_factor, airFlow: air, exhaustFlow: exh, efficiency: burnt > 0 ? P / (burnt * lcv) : 0, lambdaTrapped, trappedMass: c.trapped, trappedPurity: 1 - c.trapX, fuelPerCycle: c.fuel, injectionStart: soi, injectionDuration: c.fuel / nozz * w, rail, evo, evc,
    blowback: fire.y[20], pAtPortOpening: c.pOpen / 1e5, TAtPortOpening: c.TOpen, surgeMargin: k.surge, surgeMarginAtPressure: k.V / surgeFlowAt(pr) - 1, tcOperatingPoint: { flow: k.V * d.sizeTC, surgeFlow: k.surgeFlow * d.sizeTC, pressureRatio: pr, speed: k.n / Math.sqrt(d.sizeTC) * d.speed_factor, efficiency: k.eta, turbineEfficiency: r.etaT, totalEfficiency: r.eT, turbochargers: tcOn }, heat, blowersOn: on, turbineArea: d.area, compressionRatio: d.compression_ratio, cylindersCut: cut, cycles };
}
/** Compressor map for drawing: speed lines as [corrected rpm, [flow m3/s, pressure ratio] points], first point at surge, for one compressor of this engine. */
export function compressorMap(engine) {
  const d = design(engine); return [3000, 4500, ...MAP.map(m => m[0])].map(n => { const [s, e, h] = speedLine(n), pts = []; for (let i = 0; i <= 20; i++) { const t = i / 20; pts.push([(s + t * (e - s)) * d.sizeTC, Math.pow(1 + h * (1 - 0.11 * t * t - 0.085 * t ** 6) / (CPA * 298.15), 3.5)]); } return [n / Math.sqrt(d.sizeTC) * d.speed_factor, pts]; });
}

/** The same turn from top centre round to top centre, 0..360, for whoever drives a crank with it. */
export function oneTurn(engine, r) {
  const d = design(engine), n = r.theta.length - 1, h = n / 2, roll = a => { const o = new Array(n + 1); for (let i = 0; i <= n; i++) o[i] = a[(i + h) % n]; return o; }, w = r.rpm * 6, port = PI * d.bore * d.port_width_share * d.hport, th = Array.from({ length: n + 1 }, (_, i) => i * 360 / n), rad = d.stroke / 2;
  return { n, dcrank: 360 / n, theta: th, p: roll(r.p), T: roll(r.T), Tb: roll(r.Tburned), valve: roll(r.valveLift).map(v => v / d.lift), ports: roll(r.portArea).map(v => v / port), inj: roll(r.injection), hrr: roll(r.burn).map(v => v * 1e6 / w), xb: roll(r.xb), mexh: roll(r.mdotOut), mscav: roll(r.mdotIn), purity: roll(r.purity), x: th.map(t => { const a = t * PI / 180; return rad * (1 - Math.cos(a)) + d.rod - Math.sqrt(d.rod ** 2 - (rad * Math.sin(a)) ** 2); }),
    p_scav: r.pscav, motored: r.dead ? { p: roll(r.dead.p), T: roll(r.dead.T), valve: roll(r.dead.valveLift).map(v => v / d.lift) } : null, rpm: r.rpm, power_kW: r.power, pmax: r.pmax, pcomp: r.pcomp, pscav: r.pscav, texh_K: r.TexhBeforeTurbine, tc_rpm: r.tcRpm, bsfc: r.bsfc, fuel_per_stroke_g: r.fuelPerCycle * 1000, imep: r.imep, mech_eff: r.bmep / r.imep };
}
