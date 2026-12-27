// node page/still/state.mjs [crank deg ATDC of cylinder 1] > state.json
// One instant of the whole engine, for the path traced still. Every number comes from engine.json and
// page/src/physics/cycle.js at full load. Nothing here is set by eye.
import fs from 'fs';
import { fileURLToPath } from 'url';
import path from 'path';
import { solve } from '../src/physics/cycle.js';

const here = path.dirname(fileURLToPath(import.meta.url));
const eng = JSON.parse(fs.readFileSync(path.join(here, '../../engine.json')));
const crank = Number(process.argv[2] ?? 8);
const g = k => eng.geometry[k].v;
const n = g('cylinders'), R = g('stroke') / 2, L = g('rod_length');
const order = eng.running.firing_order.v;
// a design number may be a table against load, [[loads], [values]]; this still wants its value at one load
const LOAD = 1;
for (const o of Object.values(eng.gas_exchange ?? {})) if (Array.isArray(o.v?.[0])) {
  const [x, y] = o.v, k = Math.max(0, x.findLastIndex(q => q <= LOAD));
  o.v = k >= x.length - 1 ? y.at(-1) : y[k] + (y[k + 1] - y[k]) * (LOAD - x[k]) / (x[k + 1] - x[k]);
}
const r = solve(eng, { load: LOAD });
if (!r.ok) { console.error(r.reason); process.exit(1); }
const wrap = a => ((a + 180) % 360 + 360) % 360 - 180;
const at = (arr, a) => { const k = a + 180, i = Math.min(359, Math.floor(k)); return arr[i] + (arr[i + 1] - arr[i]) * (k - i); };
const portMax = Math.max(...r.portArea), burnMax = Math.max(...r.burn), liftMax = Math.max(...r.valveLift);
const cylinders = [];
for (let c = 1; c <= n; c++) {
  const a = wrap(crank - order.indexOf(c) * 360 / n), t = a * Math.PI / 180, s = R / L * Math.sin(t);
  cylinders.push({
    cyl: c, angle: a, drop: R * (1 - Math.cos(t)) + L * (1 - Math.sqrt(1 - s * s)), rod: -Math.asin(s),
    p_bar: at(r.p, a), T: at(r.T, a), Tb: at(r.Tburned, a), burn: at(r.burn, a) / burnMax, xb: at(r.xb, a),
    inj: at(r.injection, a), lift: at(r.valveLift, a), valve: at(r.valveLift, a) / liftMax, port: at(r.portArea, a) / portMax,
    mass: at(r.mass, a), V: at(r.V, a), purity: at(r.purity, a),
  });
}
// cylinder 1 through its own firing, degree by degree: the page strengthens the light of the still with this, never by eye
const trace = [];
for (let a = -5; a <= 60; a++) trace.push({ angle: a, burn: at(r.burn, a) / burnMax, inj: at(r.injection, a), T: at(r.T, a), Tb: at(r.Tburned, a), xb: at(r.xb, a) });
// the whole cycle, degree by degree from -180 to 180, so a film can put every cylinder anywhere in it
const table = {}; for (const [k, a, d] of [['T', r.T], ['Tb', r.Tburned], ['burn', r.burn, burnMax], ['xb', r.xb], ['inj', r.injection], ['lift', r.valveLift], ['port', r.portArea, portMax]]) table[k] = Array.from(a, v => +(v / (d ?? 1)).toPrecision(6));
const flat = {};
const walk = (o, p = '') => { for (const k in o) { if (o[k] && typeof o[k] === 'object') { if ('v' in o[k]) flat[p + k] = o[k].v; else walk(o[k], p + k + '.'); } } };
walk(eng);
console.log(JSON.stringify({ crank, R, L, order, pscav: r.pscav, Tscav: r.Tscav, pmax: r.pmax, power: r.power, cylinders, trace, table, engine: flat }, null, 1));
