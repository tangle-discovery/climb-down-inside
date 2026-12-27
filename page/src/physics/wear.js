// wear.js: what the hours take from the liner. ES module, no DOM, no fetch.
//
//   wear(design, { hours, load, sulphur, jacketK, oilRate })
//     hours 0 to 60000 at one steady state; load 0.1 to 1; sulphur in per cent; jacketK water outlet, K; oilRate cylinder oil, g/kWh
//     -> { z, wear, max, rate, state, words, lobes, quills, acidShare, alkaliOverAcid, wallC }
//        z metres below the top ring's turning point, wear mm off the bore there, rate mm in 1,000 h at the worst place, lobes 0 (round) to 1 (clover)
//
// Same law as wear_rate() in analysis/liner.py: rubbing by ring load, and iron taken by acid that the oil's alkali has not caught, hardest where water has
// thinned the acid. Three tuned numbers, three published data; analysis/liner.py prints how far the two files are apart. The table is written by
// analysis/liner.py --page. Assumed, not measured: the limits between the four words, one kelvin on the wall for each kelvin on the outlet, ten quills.
import T from './wear_table.js';

const at = (o, path) => { for (const k of path.split('.')) o = o?.[k]; const v = o != null && typeof o === 'object' && 'v' in o ? o.v : o; if (v == null) throw new Error(`wear.js needs ${path} in engine.json`); return v; };
const clamp = (x, a, b) => Math.min(b, Math.max(a, x));
const spot = (xs, x) => { x = clamp(x, xs[0], xs[xs.length - 1]); let i = 0; while (i < xs.length - 2 && x > xs[i + 1]) i++; return [i, (x - xs[i]) / (xs[i + 1] - xs[i])]; };
const line = (xs, ys, x) => { const [i, f] = spot(xs, x); return ys[i] * (1 - f) + ys[i + 1] * f; };
const logmix = (a, b, f) => Math.exp(Math.log(a + 1e-3) * (1 - f) + Math.log(b + 1e-3) * f) - 1e-3;       // the water changes tenfold in ten degrees

export function wear(design, { hours = 0, load = .25, sulphur = 2.7, jacketK, oilRate } = {}) {
  load = clamp(load, .1, 1); sulphur = clamp(sulphur, 0, 5); hours = Math.max(0, hours);
  const stroke = at(design, 'geometry.stroke'), bn = at(design, 'oil.alkali'), { bite, acid: more, koh, knee, curve } = T.tune;
  oilRate ??= at(design, 'oil.feed_service');
  const [i, f] = spot(T.loads, load), mix = a => a[i] * (1 - f) + a[i + 1] * f, row = a => a[i].map((v, k) => v * (1 - f) + a[i + 1][k] * f);
  const warm = jacketK == null ? 0 : jacketK - mix(T.outlet), [j, g] = spot(T.shift, warm), s = sulphur / 2.7;
  const cell = (A, k, log) => { const m = log ? logmix : (a, b, h) => a * (1 - h) + b * h; return m(m(A[i][j][k], A[i][j + 1][k], g), m(A[i + 1][j][k], A[i + 1][j + 1][k], g), f); };
  const total = [i, i + 1].map(q => T.total[q][j] * (1 - g) + T.total[q][j + 1] * g), need = more * s * koh * (total[0] * (1 - f) / T.kwh[i] + total[1] * f / T.kwh[i + 1]);
  const over = oilRate * bn / Math.max(need, 1e-9), missed = Math.min(1, Math.max(over, .2) ** -knee), turns = mix(T.rpm) * 60e3, wall = row(T.wall).map(t => t + warm);
  const rub = row(T.rub), dry = clamp((.4 - oilRate) / .1, 0, 3);                                         // under 0.4 g/kWh the film fails: assumed
  const acid = T.depth.map((_, k) => {
    const m = cell(T.acid, k) * s, neat = clamp(cell(T.strong, k), .01, 1), held = cell(T.acid, k) * (1 - neat) / neat, free = Math.max(0, cell(T.water, k, true) - held), c = 100 * m / Math.max(m + m * (1 - neat) / neat + free, 1e-9);
    return m > 1e-6 ? 2e3 * bite * more * m * 1e-6 * missed * line(curve[0], curve[1], c) * turns / 7200 : 0;
  });
  const rates = rub.map((r, k) => r * (1 + 12 * dry) + acid[k]), rate = Math.max(...rates), worst = rates.indexOf(rate), h = hours / 1000, share = acid[worst] / rate, max = rate * h;
  const state = dry > .2 && hours > 20 ? 'scuffed' : share > .5 && max > .05 ? 'clover-leaf' : over > 8 && hours > 2000 ? 'polished' : 'sound';
  const words = { sound: 'Sound. The hone marks still hold oil.',
    polished: 'Polished. More alkali than the acid needs bakes hard on the piston and rubs the bore to a mirror.',
    'clover-leaf': 'Clover-leaf. The acid eats between the oil quills, where the alkali is spent.',
    scuffed: 'Scuffed. The oil film broke and ring and liner tore at each other.' }[state];
  return { z: T.depth.map(d => .01 + d * (stroke - .02)), wear: rates.map(r => r * h), max, rate, state, words, lobes: clamp(share * max / .3, 0, 1), quills: 10, acidShare: share, alkaliOverAcid: over, wallC: wall[0] };
}
