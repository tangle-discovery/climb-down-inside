// node encode.mjs raw.bin out.bin [check.json]: the second half of page/pack.py. Levels of detail for every solid, then everything through codec.js.
import fs from 'node:fs'; import os from 'node:os'; import { Worker, isMainThread, parentPort, workerData } from 'node:worker_threads'; import { MeshoptSimplifier as MS } from 'meshoptimizer'; import { codec } from './codec.js'; import { motion } from './motion.js';
const C = codec();
export function open(file) { const b = fs.readFileSync(file), buf = b.buffer.slice(b.byteOffset, b.byteOffset + b.length), l = new Uint32Array(buf, 0, 1)[0], info = JSON.parse(new TextDecoder().decode(new Uint8Array(buf, 8, l))); let o = 8 + l; const places = new Float64Array(buf, o, info.np * 7); o += info.np * 56; for (const m of info.meshes) { m.o = o; o += m.nv * 24 + m.nt * 12; } return { buf, info, places }; }
const mesh = (buf, m) => ({ V: new Float32Array(buf, m.o, m.nv * 3), N: new Float32Array(buf, m.o + m.nv * 12, m.nv * 3), T: new Uint32Array(buf, m.o + m.nv * 24, m.nt * 3) });
// ---- one solid into its levels: whole numbers on a grid of `step`, welded, with the soft edges marked
function level(V, N, T, step, lo) {
  const nt0 = T.length / 3, map = new Map(), P = [], w = new Uint32Array(T.length), at = new Int32Array(V.length / 3).fill(-1);
  for (let i = 0; i < T.length; i++) { const v = T[i]; if (at[v] < 0) { const x = Math.round((V[v * 3] - lo[0]) / step), y = Math.round((V[v * 3 + 1] - lo[1]) / step), z = Math.round((V[v * 3 + 2] - lo[2]) / step), k = (x * 65536 + y) * 65536 + z; let q = map.get(k); if (q === undefined) { q = P.length / 3; map.set(k, q); P.push(x, y, z); } at[v] = q; } w[i] = at[v]; }
  const t = [], cn = [], once = new Set(); for (let f = 0; f < nt0; f++) { const a = w[f * 3], b = w[f * 3 + 1], c = w[f * 3 + 2]; if (a === b || b === c || c === a) continue; const m = Math.min(a, b, c), key = m === a ? `${a},${b},${c}` : m === b ? `${b},${c},${a}` : `${c},${a},${b}`; if (once.has(key)) continue; once.add(key); t.push(a, b, c); cn.push(T[f * 3], T[f * 3 + 1], T[f * 3 + 2]); }
  // corners nobody uses any more fall out
  const nu = new Int32Array(P.length / 3).fill(-1), Q = []; for (let i = 0; i < t.length; i++) { if (nu[t[i]] < 0) { nu[t[i]] = Q.length / 3; Q.push(P[t[i] * 3], P[t[i] * 3 + 1], P[t[i] * 3 + 2]); } t[i] = nu[t[i]]; }
  const nv = Q.length / 3, nt = t.length / 3, edge = new Map(); for (let f = 0; f < nt; f++) for (let k = 0; k < 3; k++) edge.set(t[f * 3 + k] * nv + t[f * 3 + (k + 1) % 3], f * 3 + k);
  const soft = new Uint8Array(nt * 3), dot = (a, b) => N[a * 3] * N[b * 3] + N[a * 3 + 1] * N[b * 3 + 1] + N[a * 3 + 2] * N[b * 3 + 2]; let shut = 0;
  for (let f = 0; f < nt; f++) for (let k = 0; k < 3; k++) { const a = t[f * 3 + k], b = t[f * 3 + (k + 1) % 3], q = edge.get(b * nv + a); if (q === undefined) { shut++; continue; } const g = q / 3 | 0, j = q - g * 3, a0 = cn[f * 3 + k], b0 = cn[f * 3 + (k + 1) % 3], b1 = cn[g * 3 + j], a1 = cn[g * 3 + (j + 1) % 3]; if (dot(a0, a1) > .966 && dot(b0, b1) > .966) soft[f * 3 + k] = 1; }
  return { nv, nt, P: Int32Array.from(Q), T: Uint32Array.from(t), soft, step, lo, open: shut };
}
function levels(m, info, k) {
  const { V, N, T } = m, lo = [1e9, 1e9, 1e9], hi = [-1e9, -1e9, -1e9]; for (let i = 0; i < V.length; i++) { const a = i % 3; if (V[i] < lo[a]) lo[a] = V[i]; if (V[i] > hi[a]) hi[a] = V[i]; }
  const size = Math.hypot(hi[0] - lo[0], hi[1] - lo[1], hi[2] - lo[2]) * info.big, wide = Math.max(hi[0] - lo[0], hi[1] - lo[1], hi[2] - lo[2]), out = []; let e = Math.max(.06, Math.min(1.6, size * .0014)) * k, t = T, err = 0;
  const step = q => Math.max(wide / 65000, Math.min(q, size / 700)), cut = (tt, e, w) => MS.simplifyWithAttributes(tt, V, 3, N, 3, [w, w, w], null, 0, e, ['ErrorAbsolute', 'Prune']);
  let [t1, e1] = cut(T, e / info.big, e * 1.5); if (t1.length < 12) t1 = T; out.push({ ...level(V, N, t1, step(e * .35), lo), err: Math.max(e1, e * .3) }); t = t1;
  for (let i = 0; i < 9 && out.length < 4; i++) { e *= 2.6; if (e > size * .3) break; const [q, er] = cut(t, e, e * .5); if (q.length < 12) break; if (q.length > out.at(-1).nt * 3 * .62) continue; const l = level(V, N, q, step(e * .25), lo); if (l.nt < 4) break; out.push({ ...l, err: Math.max(er, e * .4) }); t = q; if (l.nt <= 14) break; }
  return { lo, hi, levels: out };
}
if (!isMainThread) {
  await MS.ready; const { file } = workerData, { buf, info } = open(file);
  parentPort.on('message', q => {
    if (q.make) { const r = q.make.map(i => [i, levels(mesh(buf, info.meshes[i]), info.meshes[i], info.k)]); parentPort.postMessage({ made: r }); }
    if (q.code) { const K = C.makeCoder(null), S = C.solidCoder(K), c = K.ctx(K.NUM * 6); let nt = 0, n = 0; K.num(c, q.code.length); const marks = [];
      for (const { mesh, l } of q.code) { K.num(c + K.NUM, mesh); K.num(c + K.NUM * 2, l.k); K.num(c + K.NUM * 3, Math.round(l.step * 65536)); K.num(c + K.NUM * 4, Math.round(l.err * 256)); for (let a = 0; a < 3; a++) K.sig(c + K.NUM * 5 - 2, Math.round(l.lo[a] * 64)); const r = S({ ...l, soft: e => l.soft[e] }); nt += r.nt; n += r.n; }
      const bytes = K.end(); parentPort.postMessage({ coded: bytes, id: q.id, nt, n }); }
  });
} else if (process.argv[2]) {
  const t0 = Date.now(), say = (...a) => console.log(((Date.now() - t0) / 1000).toFixed(1).padStart(6) + ' s', ...a), [, , file, outFile, checkFile] = process.argv, { info, places } = open(file);
  if (checkFile) { let worst = 0; for (const [mv, c, th, ...w] of JSON.parse(fs.readFileSync(checkFile))) { const g = motion(info.head.K, mv, c, th); g.forEach((v, i) => { const d = Math.abs(v - w[i]); if (d > worst) worst = d; if (d > .01) say('MOTION differs', mv, c, th, g, w); }); } say('motion: largest difference from Python', worst.toExponential(2)); if (worst > .01) process.exit(1); }
  const P = Math.max(2, Math.min(12, os.cpus().length - 1)), pool = Array.from({ length: P }, () => new Worker(new URL(import.meta.url), { workerData: { file } }));
  const run = jobs => new Promise((ok, no) => { const out = []; let next = 0, left = jobs.length; if (!left) ok(out); for (const w of pool) { w.removeAllListeners('message'); w.removeAllListeners('error'); w.on('error', no); const give = () => { if (next < jobs.length) w.postMessage(jobs[next++]); }; w.on('message', r => { out.push(r); give(); if (!--left) ok(out); }); give(); } });
  const byWork = info.meshes.map((m, i) => i).sort((a, b) => info.meshes[b].nt - info.meshes[a].nt), jobs = []; { let j = [], n = 0; for (const i of byWork) { j.push(i); n += info.meshes[i].nt; if (n > 60000) { jobs.push({ make: j }); j = []; n = 0; } } if (j.length) jobs.push({ make: j }); }
  const L = []; for (const r of await run(jobs)) for (const [i, q] of r.made) L[i] = q; const count = [0, 0, 0, 0], open_ = []; L.forEach((q, i) => q.levels.forEach((l, k) => { count[k] += l.nt; if (l.open && !k) open_.push(i); })); say('levels', count.map(Math.round).join(' / '), 'triangles; solids not closed after welding', open_.length, 'of', L.length);
  // sections: first the coarsest level of every solid, then finer ones, large solids first
  const all = []; L.forEach((q, i) => q.levels.forEach((l, k) => all.push({ mesh: i, l: { ...l, k }, last: k === q.levels.length - 1, size: Math.hypot(...[0, 1, 2].map(a => q.hi[a] - q.lo[a])) * info.meshes[i].big }))); const coarse = all.filter(a => a.last).sort((a, b) => a.mesh - b.mesh), fine = all.filter(a => !a.last).sort((a, b) => (b.l.err > 1) - (a.l.err > 1) || Math.round(Math.log2(b.size)) - Math.round(Math.log2(a.size)) || a.mesh - b.mesh);
  const codes = [], chunk = (l, lim) => { let j = [], n = 0; for (const a of l) { j.push(a); n += a.l.nt; if (n > lim) { codes.push({ code: j, id: codes.length }); j = []; n = 0; } } if (j.length) codes.push({ code: j, id: codes.length }); }; chunk(coarse, 80000); const nc = codes.length; chunk(fine, 120000);
  const done = (await run(codes)).sort((a, b) => a.id - b.id); const tri = done.reduce((a, d) => a + d.nt, 0), by = done.reduce((a, d) => a + d.coded.length, 0); say(`solids: ${tri} triangles, ${done.reduce((a, d) => a + d.n, 0)} corners, ${by} bytes, ${(by / tri).toFixed(3)} bytes a triangle; first ${nc} of ${codes.length} parts (${done.slice(0, nc).reduce((a, d) => a + d.coded.length, 0)} bytes) hold the coarse machine`);
  // places
  const K = C.makeCoder(null), rows = info.rows, c = K.ctx(K.SIG * 40), same = K.ctx(64); let o = 0, old = [0, 0, 0], q0 = [0, 0, 0, 1], b0 = 0; const Q = 1 / 8;
  for (const r of rows) { const ml = L[r.m], rad = Math.hypot(...[0, 1, 2].map(a => (ml.hi[a] - ml.lo[a]) * (r.s ? r.s[a] : 1))) / 2, bits = Math.max(9, Math.min(17, Math.ceil(Math.log2(rad / .08) + 1))), one = 2 ** (bits - 1) - 1; let d1 = [0, 0, 0], n = 0; q0 = [0, 0, 0, one]; K.num(c, bits);
    for (let i = 0; i < r.c; i++, o++) { const p = [0, 1, 2].map(a => Math.round(places[o * 7 + a] / Q)), q = [3, 4, 5, 6].map(a => Math.round(places[o * 7 + a] * one)), z = n ? 1 : 0, dd = [0, 1, 2].map(a => p[a] - old[a]);
      for (let a = 0; a < 3; a++) { const guess = n > 1 ? d1[a] : 0; K.sig(c + K.SIG * (2 + z * 3 + a + (n > 1 ? 3 : 0)), dd[a] - guess); } d1 = dd; old = p;
      // the turn: as the last one, or its four numbers (the largest from the others)
      const eq = q.every((v, a) => v === q0[a]); if (K.bit(same + z, eq ? 0 : 1)) { let k = 0; for (let a = 1; a < 4; a++) if (Math.abs(q[a]) > Math.abs(q[k])) k = a; const s = q[k] < 0 ? -1 : 1; K.tree(same + 4, 2, k); for (let a = 0, j = 0; a < 4; a++) if (a !== k) { K.sig(c + K.SIG * (12 + k * 4 + a), q[a] * s); j++; } const e = q.map(v => v * s), rest = e.reduce((t, v, a) => a === k ? t : t + v * v, 0); e[k] = Math.round(Math.sqrt(Math.max(0, one * one - rest))); q0 = e; } n++; } }
  const placed = K.end(); say(`${o} places in ${placed.length} bytes`);
  // words
  const col = (k, d) => rows.map(r => r[k] ?? d), nm = [], ni = new Map(); for (const r of rows) if (!ni.has(r.n)) { ni.set(r.n, nm.length); nm.push(r.n); } const mats = Object.keys(info.head.mats).filter(m => rows.some(r => r.t === m)), moves = [...new Set(rows.map(r => r.v))];
  const head = { ...info.head, mats: mats.map(m => [m, ...info.head.mats[m]]), moves, names: nm, solids: L.length, mb: L.flatMap(q => [...q.lo.map(v => Math.floor(v * 4) / 4), ...q.hi.map(v => Math.ceil(v * 4) / 4)]), nc, tri, corners: done.reduce((a, d) => a + d.n, 0), rows: { f: col('f'), n: rows.map(r => ni.get(r.n)), m: col('m'), t: rows.map(r => mats.indexOf(r.t)), p: col('p'), v: rows.map(r => moves.indexOf(r.v)), k: col('fast'), s: col('s', 0), c: col('c') }, light: info.light.map(f => f.split('/').pop()) };
  const delta = a => a.map((v, i) => i ? v - a[i - 1] : v); head.rows.n = delta(head.rows.n); head.rows.m = delta(head.rows.m); head.rows.f = delta(head.rows.f); const T = C.makeCoder(null); C.text(T, JSON.stringify(head)); const words = T.end();
  const parts = [words, placed, ...done.map(d => d.coded), ...info.light.map(f => fs.readFileSync(f))], h = new Uint32Array(2 + parts.length); h[0] = 0x3134524d; h[1] = parts.length; parts.forEach((p, i) => { h[2 + i] = p.length; }); const outb = Buffer.concat([Buffer.from(h.buffer), ...parts.map(p => Buffer.from(p.buffer, p.byteOffset, p.length))]); fs.writeFileSync(outFile, outb);
  fs.writeFileSync(outFile.replace(/\.bin$/, '.json'), JSON.stringify({ bytes: outb.length, solids: by, places: placed.length, words: words.length, light: info.light.length ? parts.slice(2 + done.length).reduce((a, p) => a + p.length, 0) : 0, triangles: tri, levels: count, pieces: info.head.pieces, kinds: rows.length, files: info.head.files }, null, 1));
  say(`${outFile}: ${outb.length} bytes (words ${words.length}, places ${placed.length}, solids ${by})`); for (const w of pool) w.terminate();
}
