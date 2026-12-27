// machine.bin into plain arrays: words, places and, piece by piece in workers, the solids.
import { codec } from './codec.js';
const once = codec();
// decodes one part of the solids; runs in a worker or, sliced, on the page. Uses only its two arguments.
function part(C, bytes) {
  const K = C.makeCoder(bytes), S = C.solidCoder(K), c = K.ctx(K.NUM * 6), n = K.num(c), list = []; let nc = 0, ni = 0;
  for (let i = 0; i < n; i++) { const mesh = K.num(c + K.NUM), k = K.num(c + K.NUM * 2), step = K.num(c + K.NUM * 3) / 65536, err = K.num(c + K.NUM * 4) / 256, lo = [0, 0, 0].map(() => K.sig(c + K.NUM * 5 - 2) / 64), r = S(); list.push({ mesh, k, step, err, lo, pos: r.pos, idx: r.idx, base: nc, first: ni }); nc += r.n; ni += r.idx.length; }
  const pos = new Uint16Array(nc * 4), idx = new Uint32Array(ni); for (const l of list) { pos.set(l.pos, l.base * 4); for (let i = 0, o = l.first; i < l.idx.length; i++) idx[o + i] = l.idx[i] + l.base; l.count = l.idx.length; delete l.pos; delete l.idx; }
  return { pos, idx, list };
}
export function open(bytes) {
  const dv = new DataView(bytes.buffer, bytes.byteOffset); if (dv.getUint32(0, true) !== 0x3134524d) throw Error('not a machine'); const n = dv.getUint32(4, true), parts = []; let o = 8 + n * 4; for (let i = 0; i < n; i++) { const l = dv.getUint32(8 + i * 4, true); parts.push(bytes.subarray(o, o + l)); o += l; }
  const head = JSON.parse(once.text(once.makeCoder(parts[0]))), sum = a => { let s = 0; return a.map(v => s += v); }, R = head.rows; R.n = sum(R.n); R.m = sum(R.m); R.f = sum(R.f); const nl = head.light.length, light = {}; head.light.forEach((k, i) => { light[k] = parts[n - nl + i]; });
  return { head, places: () => places(parts[1], R), solids: parts.slice(2, n - nl), light };
}
function places(bytes, R) {
  const K = once.makeCoder(bytes), c = K.ctx(K.SIG * 40), same = K.ctx(64), total = R.c.reduce((a, b) => a + b, 0), P = new Float32Array(total * 7); let o = 0, old = [0, 0, 0];
  for (let r = 0; r < R.c.length; r++) { const bits = K.num(c), one = 2 ** (bits - 1) - 1; let d1 = [0, 0, 0], q0 = [0, 0, 0, one];
    for (let i = 0; i < R.c[r]; i++, o++) { const z = i ? 1 : 0, d = [0, 0, 0]; for (let a = 0; a < 3; a++) d[a] = (i > 1 ? d1[a] : 0) + K.sig(c + K.SIG * (2 + z * 3 + a + (i > 1 ? 3 : 0))); old = [old[0] + d[0], old[1] + d[1], old[2] + d[2]]; d1 = d;
      if (K.bit(same + z)) { const k = K.tree(same + 4, 2), e = [0, 0, 0, 0]; let s = 0; for (let a = 0; a < 4; a++) if (a !== k) { e[a] = K.sig(c + K.SIG * (12 + k * 4 + a)); s += e[a] * e[a]; } e[k] = Math.round(Math.sqrt(Math.max(0, one * one - s))); q0 = e; }
      const l = Math.hypot(...q0) || 1; for (let a = 0; a < 3; a++) P[o * 7 + a] = old[a] / 8; for (let a = 0; a < 4; a++) P[o * 7 + 3 + a] = q0[a] / l; } }
  return P;
}
// calls got(result, number) for every part, coarse ones first; several workers where allowed
export function solids(list, got, threads) {
  return new Promise((ok, no) => {
    let next = 0, left = list.length, dead = false; const url = () => URL.createObjectURL(new Blob([`const C=(${codec})(),part=${part};onmessage=e=>{const r=part(C,e.data.b);r.i=e.data.i;postMessage(r,[r.pos.buffer,r.idx.buffer])}`], { type: 'text/javascript' }));
    const here = async () => { if (dead) return; dead = true; for (let i = 0; i < list.length; i++) if (!seen[i]) { await new Promise(r => setTimeout(r, 0)); got(part(once, list[i]), i); if (!--left) ok(); } }, seen = [];
    if (!left) return ok(); let W = []; try { const u = url(); W = Array.from({ length: Math.min(threads, list.length) }, () => new Worker(u)); } catch { here(); return; }
    for (const w of W) { const give = () => { if (next < list.length) { const i = next++; w.postMessage({ b: list[i].slice(), i }); } else w.terminate(); }; w.onmessage = e => { if (dead) return; seen[e.data.i] = 1; try { got(e.data, e.data.i); } catch (x) { no(x); return; } if (!--left) ok(); give(); }; w.onerror = e => { e.preventDefault?.(); for (const q of W) q.terminate(); here().catch(no); }; give(); }
  });
}
