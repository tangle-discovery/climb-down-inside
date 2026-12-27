// Sets the start of injection so that the firing pressure at full load lands on rating.pmax_full, as the timing gear of the real engine does.
//   node tools/set_timing.mjs engine.json      prints one line of JSON: before, after, or why it cannot be done. Changes no file; tools/variant.py writes the angle.
// Later fuel lowers the peak of the fire, but it leaves more heat for the turbine, the scavenge pressure rises and the compression with it. So there is a lowest
// peak that timing can reach, a few degrees later than usual; after that the compression alone is the highest pressure and later fuel only makes it worse.
import fs from 'node:fs';
import { solve } from '../page/src/physics/cycle.js';
const NEAR = 2, FAR = 8, DEAR = 0.03;   // bar that need no change; the most degrees it will move; the most fuel it will spend, share
const e = JSON.parse(fs.readFileSync(process.argv[2])), x0 = e.combustion.injection_start.v, cr = e.gas_exchange.compression_ratio.v, want = e.rating.pmax_full.v;
const at = x => { const f = structuredClone(e); f.combustion.injection_start.v = x; const r = solve(f, { load: 1 }); return { x, ok: r.ok, reason: r.reason, pmax: r.pmax, pcomp: r.pcomp, bsfc: r.bsfc }; };
const say = o => { console.log(JSON.stringify(o)); process.exit(0); }, bar = v => v.toFixed(0);
const first = at(x0); if (!first.ok) say({ ok: false, why: `The cycle does not run at full load: ${first.reason}` });
if (Math.abs(first.pmax - want) <= NEAR) say({ ok: true, moved: false, before: first, after: first });
const dir = first.pmax > want ? 1 : -1; let a = first, b = first, low = first;
for (let d = 0.5; d <= FAR + 1e-9; d += 0.5) {
  b = at(x0 + dir * d); if (!b.ok) say({ ok: false, why: `With injection ${d} degrees ${dir > 0 ? 'later' : 'earlier'} the cycle does not run: ${b.reason}` });
  if (dir * (b.pmax - want) <= 0) break;
  if (dir > 0 && b.pmax > low.pmax) break;
  a = low = b;
}
if (dir * (b.pmax - want) > 0) {
  const lower = cr * Math.pow(want / 1.05 / low.pcomp, 0.75);
  say({ ok: false, before: first, why: dir > 0
    ? `Firing pressure at full load is ${bar(first.pmax)} bar and the rating is ${want}. Later injection brings it down to ${bar(low.pmax)} bar, ${(low.x - x0).toFixed(1)} degrees later, and no further: from there the compression alone makes ${bar(low.pcomp)} bar.`
    + ` What helps: a lower compression ratio, about --compression ${lower.toFixed(1)} instead of ${cr.toFixed(1)}, or an engine built for more, --pmax ${Math.ceil(low.pmax + 1)}.`
    : `Firing pressure at full load is ${bar(first.pmax)} bar and the rating is ${want}. Injection ${FAR} degrees earlier still gives only ${bar(b.pmax)} bar. What helps: a higher --compression than ${cr.toFixed(1)}, or a lower --pmax.` });
}
for (let i = 0; i < 12 && Math.abs(b.x - a.x) > 0.005; i++) { const m = at((a.x + b.x) / 2); if (dir * (m.pmax - want) > 0) a = m; else b = m; }
if (b.bsfc / first.bsfc - 1 > DEAR) say({ ok: false, before: first, why: `Holding ${want} bar needs injection ${(b.x - x0).toFixed(1)} degrees later, and that costs ${(b.bsfc - first.bsfc).toFixed(1)} g/kWh, ${(100 * (b.bsfc / first.bsfc - 1)).toFixed(1)} % more fuel; the limit here is ${100 * DEAR} %. What helps: a lower compression ratio than ${cr.toFixed(1)} (--compression), or a higher --pmax than ${want}.` });
say({ ok: true, moved: true, before: first, after: b });
