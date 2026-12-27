// Runs the computed cycle at each telegraph load, all firing and with one cylinder out and the fuel of the others held, once per change of cycle.js or engine.json, and stores the traces the page plays.
// node page/tables.mjs   writes page/assets/cycles.json
import fs from 'node:fs'; import path from 'node:path'; import { createHash } from 'node:crypto'; import { fileURLToPath } from 'node:url';
const here = path.dirname(fileURLToPath(import.meta.url)), root = path.join(here, '..');
export const LOADS = [0.1, 0.15, 0.25, 0.35, 0.5, 0.65, 0.75, 0.85, 0.95, 1, 1.05, 1.1];
const KEEP = ['p', 'T', 'Tb', 'valve', 'ports', 'inj', 'hrr', 'xb', 'mexh', 'mscav'];
const NUM = ['rpm', 'power_kW', 'pmax', 'pcomp', 'pscav', 'texh_K', 'tc_rpm', 'bsfc', 'fuel_per_stroke_g', 'imep', 'mech_eff'];
export async function tables() {
  const src = path.join(here, 'src/physics/cycle.js'), eng = fs.readFileSync(path.join(root, 'engine.json'), 'utf8');
  const e = JSON.parse(eng), used = JSON.stringify([e.geometry, e.rating, e.gas_exchange, e.combustion, e.turbo, e.friction, e.governor]);
  const key = createHash('sha1').update('governor, up to three out').update(fs.readFileSync(src)).update(used).digest('hex').slice(0, 12), out = path.join(here, 'assets/cycles.json');
  if (fs.existsSync(out)) { const o = JSON.parse(fs.readFileSync(out)); if (o.key === key) return o; }
  const { solve, oneTurn } = await import(src + '?' + key), sig = (v, n = 4) => v === 0 || !isFinite(v) ? 0 : +v.toPrecision(n), rows = [];
  // Cylinders out: the governor feeds the others more and holds the speed, up to the fuel they burn at full load and never past it (OPS11 p82). From there on the engine slows.
  for (const load of LOADS) for (const cut of [0, 1, 2, 3]) {
    const t = Date.now(); let r; try { r = solve(e, cut ? { load, cylindersCut: cut, governor: true } : { load }); } catch (x) { r = { ok: false, reason: String(x) }; }
    if (!r.ok) { if (rows.length || load === LOADS[0]) console.error(`load ${load} cut ${cut}: ${r.reason}`); continue; }
    const c = oneTurn(e, r), o = { load, cut, warnings: r.warnings || [] }; if (r.atStop) o.atStop = true; if (r.band) o.band = { rpm: r.band.rpm.map(v => sig(v, 4)), power_kW: r.band.power.map(v => sig(v, 4)) };   // where the answer is soft, how soft
    for (const k of NUM) o[k] = sig(c[k], 5); if (cut < 2) for (const k of KEEP) o[k] = c[k].map(v => sig(v)); if (cut === 1 && c.motored) o.motored = { p: c.motored.p.map(v => sig(v)), T: c.motored.T.map(v => sig(v)) };
    for (const k of ['thetaPmax', 'injectionStart', 'injectionDuration', 'rail', 'airFlow', 'efficiency', 'lambdaTrapped', 'surgeMargin']) if (typeof r[k] === 'number') o[k] = sig(r[k]);
    if (r.before) o.before = Object.fromEntries(Object.entries(r.before).map(([k, v]) => [k, sig(v)]));
    if (load <= 1 && o.warnings.length) { console.error(`load ${load} cut ${cut}: ${o.warnings.join(' ')}`); if (load === 1 && !cut) throw new Error('the full load row carries a warning: not stored'); }
    if (cut > 1) o.traces = 'those of one cylinder out'; rows.push(o); if (cut < 2) console.log(`load ${load} cut ${cut}: ${Math.round(o.rpm)} rpm, ${Math.round(o.pmax)} bar, ${Date.now() - t} ms`);
  }
  if (rows.length < LOADS.length) { const old = fs.existsSync(out) && JSON.parse(fs.readFileSync(out)); console.error(`cycle.js solved ${rows.length} of ${LOADS.length * 4} points`); if (process.env.STRICT || !old) throw new Error('cycle.js gave too few usable load points'); console.error('keeping the last good traces: they are older than cycle.js'); return old; }
  const o = { key, rows }; fs.mkdirSync(path.dirname(out), { recursive: true }); fs.writeFileSync(out, JSON.stringify(o)); return o;
}
if (process.argv[1] === fileURLToPath(import.meta.url)) await tables();
