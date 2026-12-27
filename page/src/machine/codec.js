// The machine's own packing: one adaptive binary range coder for everything (solids, places, words, light).
// `makeCoder(bytes)` reads, `makeCoder(null)` writes: the same functions describe the format for both ways, so writer and reader cannot drift apart.
// Everything stands inside one function without outside names, so that its text can be sent to a worker.
export function codec() {
  // ---- range coder, every bit with two probabilities (a quick and a slow learner)
  function makeCoder(src) {
    const W = !src; let cap = 1 << 16, pf = new Uint16Array(cap).fill(32768), ps = new Uint16Array(cap).fill(32768), top = 0;
    let range = 0xffffffff, code = 0, p = 0, low = 0, cache = 0, pend = 1, out = W ? new Uint8Array(1 << 20) : null, n = 0;
    if (!W) { p = 1; for (let i = 0; i < 4; i++) code = (code << 8 | src[p++]) >>> 0; }
    const ctx = k => { const a = top; top += k; if (top > cap) { while (cap < top) cap *= 2; const f = new Uint16Array(cap).fill(32768), s = new Uint16Array(cap).fill(32768); f.set(pf); s.set(ps); pf = f; ps = s; } return a; };
    const put = b => { if (n === out.length) { const o = new Uint8Array(n * 2); o.set(out); out = o; } out[n++] = b; };
    const shift = () => { if (low < 0xff000000 || low > 0xffffffff) { const c = low > 0xffffffff ? 1 : 0; let v = cache; do { put(v + c & 255); v = 255; } while (--pend); cache = low >>> 24; } pend++; low = (low & 0x00ffffff) * 256; };
    const bit = W ? (i, b) => { const q = pf[i] + ps[i] >>> 5, r = (range >>> 12) * (q < 1 ? 1 : q); if (b) { low += r; range = range - r >>> 0; pf[i] -= pf[i] >> 4; ps[i] -= ps[i] >> 7; } else { range = r; pf[i] += 65535 - pf[i] >> 4; ps[i] += 65535 - ps[i] >> 7; } while (range < 0x1000000) { range = range << 8 >>> 0; shift(); } return b; }
      : i => { const q = pf[i] + ps[i] >>> 5, r = (range >>> 12) * (q < 1 ? 1 : q); let b; if (code < r) { b = 0; range = r; pf[i] += 65535 - pf[i] >> 4; ps[i] += 65535 - ps[i] >> 7; } else { b = 1; code = code - r >>> 0; range = range - r >>> 0; pf[i] -= pf[i] >> 4; ps[i] -= ps[i] >> 7; } if (range < 0x1000000) { range = range << 8 >>> 0; code = (code << 8 | src[p++]) >>> 0; if (range < 0x1000000) { range = range << 8 >>> 0; code = (code << 8 | src[p++]) >>> 0; } } return b; };
    const raw = W ? (k, v) => { while (k--) { range = range >>> 1; if (v / 2 ** k & 1) low += range; while (range < 0x1000000) { range = range << 8 >>> 0; shift(); } } return v; }
      : k => { let v = 0; while (k--) { range = range >>> 1; let b = 0; if (code >= range) { code = code - range >>> 0; b = 1; } v = v * 2 + b; if (range < 0x1000000) { range = range << 8 >>> 0; code = (code << 8 | src[p++]) >>> 0; } } return v; };
    // a small number below 2^k through a tree of contexts (2^k of them)
    const tree = (c, k, v) => { let m = 1; for (let i = k - 1; i >= 0; i--) m = m << 1 | bit(c + m, W ? v >> i & 1 : 0); return m - (1 << k); };
    // any whole number >= 0: its length in bits by steps, the two leading bits learned, the rest as it is. Needs 24 + 3 * 24 contexts
    const NUM = 96, num = (c, v) => { let k = 0; if (W) { const w = v + 1; k = 31 - Math.clz32(w); for (let i = 0; i < k; i++) bit(c + i, 1); bit(c + k, 0); const lead = Math.min(k, 2); let m = 1; for (let i = 0; i < lead; i++) m = m << 1 | bit(c + 24 + k * 3 + m - 1, w >> k - 1 - i & 1); if (k > 2) raw(k - 2, w & (1 << k - 2) - 1); return v; }
      while (bit(c + k)) k++; const lead = k < 2 ? k : 2; let m = 1; for (let i = 0; i < lead; i++) m = m << 1 | bit(c + 24 + k * 3 + m - 1); if (k > 2) m = m * 2 ** (k - 2) + raw(k - 2); return m - 1; };
    const sig = (c, v) => { if (W) { bit(c, v !== 0 ? 1 : 0); if (v) { bit(c + 1, v < 0 ? 1 : 0); num(c + 2, Math.abs(v) - 1); } return v; } if (!bit(c)) return 0; const s = bit(c + 1), a = num(c + 2) + 1; return s ? -a : a; };
    const end = () => { for (let i = 0; i < 5; i++) shift(); return out.slice(0, n); };
    return { W, ctx, bit, raw, tree, num, sig, NUM, SIG: NUM + 2, end };
  }
  // ---- words: each letter guessed from the one and the two before it
  function text(K, s) {
    const { W } = K, b = W ? new TextEncoder().encode(s) : null, cl = K.ctx(K.NUM), n = K.num(cl, W ? b.length : 0), a = K.ctx(65536), h = K.ctx(1 << 20), o = W ? b : new Uint8Array(n); let p1 = 0, p2 = 0, p3 = 0;
    for (let i = 0; i < n; i++) { const c = (p1 * 31 + p2 * 997 + p3 * 7919 & 4095) << 8, v = W ? b[i] : 0; const known = i > 2; let r = K.tree(known ? h + c : a + (p1 << 8), 8, v); o[i] = r; p3 = p2; p2 = p1; p1 = r; }
    return W ? s : new TextDecoder().decode(o);
  }
  // ---- one closed solid: whole-number corners, triangles, and which edges are soft
  function solidCoder(K) {
    const { W, bit, num, sig, NUM, SIG } = K, cN = K.ctx(NUM * 6), cSym = K.ctx(8 * 8 * 8 * 8), cEq = K.ctx(3 * 8 * 8), cRes = K.ctx(SIG * 3 * 3), cFirst = K.ctx(SIG * 3), cRef = K.ctx(NUM), cSoft = K.ctx(12 * 4 * 2), cMore = K.ctx(2);
    // m: { nv, nt, P: Int32Array(3 nv), T: Uint32Array(3 nt) in the order found, soft(face, k): is the edge k -> k+1 of that face soft } when writing
    return function solid(m) {
      const nv = num(cN, m?.nv), nt = num(cN + NUM, m?.nt), P = new Int32Array(nv * 3), T = new Uint32Array(nt * 3), FN = new Float32Array(nt * 4), par = new Uint32Array(nt * 3);
      const outH = new Int32Array(nv).fill(-1), inH = new Int32Array(nv).fill(-1), nextOut = new Int32Array(nt * 3), nextIn = new Int32Array(nt * 3), open = new Uint8Array(nt * 3), val = new Uint8Array(nv), stack = new Int32Array(nt * 3 + 3); let sp = 0, vn = 0, tn = 0, last = 0, lastSoft = 1;
      for (let i = 0; i < nt * 3; i++) par[i] = i;
      const root = i => { while (par[i] !== i) { par[i] = par[par[i]]; i = par[i]; } return i; }, join = (a, b) => { a = root(a); b = root(b); if (a !== b) par[a < b ? b : a] = a < b ? a : b; };
      // writer: where every directed edge lies, and new numbers for corners in the order they appear
      let newOf, oldOf, edge, seen, order; if (W) { newOf = new Int32Array(nv).fill(-1); oldOf = new Int32Array(nv); seen = new Uint8Array(nt); order = new Int32Array(nt * 2); edge = new Map(); for (let f = 0; f < nt; f++) for (let k = 0; k < 3; k++) { const key = m.T[f * 3 + k] * nv + m.T[f * 3 + (k + 1) % 3], l = edge.get(key); if (l === undefined) edge.set(key, f * 3 + k); else if (typeof l === 'number') edge.set(key, [l, f * 3 + k]); else l.push(f * 3 + k); } }
      const face = key => { const l = edge.get(key); if (l === undefined) return -1; if (typeof l === 'number') return seen[l / 3 | 0] ? -1 : l; for (const q of l) if (!seen[q / 3 | 0]) return q; return -1; };
      const res = new Int32Array(3), hist = [0, 0, 0];
      const place = (a, b, o, oldv) => {   // a new corner next to the edge a-b whose other side is o
        const v = vn++; for (let k = 0; k < 3; k++) { const pa = P[a * 3 + k], pb = P[b * 3 + k], po = P[o * 3 + k], g = pa + pb - po, x = W ? m.P[oldv * 3 + k] : 0; let c = cEq + (k * 8 + hist[k]) * 8, r;
          const same = pa === pb ? 1 : 0, y = k ? (res[k - 1] !== 0 ? 1 : 0) : 0; c += y * 4;
          if (!bit(c, W ? x !== g ? 1 : 0 : 0)) { r = g; hist[k] = hist[k] << 1 & 7; }
          else { hist[k] = hist[k] << 1 & 7 | 1; if (pa !== g && !bit(c + 1, W ? x !== pa ? 1 : 0 : 0)) r = pa; else if (!same && pb !== g && !bit(c + 2, W ? x !== pb ? 1 : 0 : 0)) r = pb; else if (po !== pa && po !== pb && !bit(c + 3, W ? x !== po ? 1 : 0 : 0)) r = po;
            else { const d = Math.abs(pa - pb) + Math.abs(po - pa), z = d < 16 ? 0 : d < 256 ? 1 : 2; r = g + sig(cRes + (k * 3 + z) * SIG, x - g); } }
          res[k] = r - g; P[v * 3 + k] = r; }
        return v; };
      const lone = (q, oldv) => { const v = vn++; for (let k = 0; k < 3; k++) { const g = q >= 0 ? P[q * 3 + k] : 0; P[v * 3 + k] = g + sig(cFirst + k * SIG, W ? m.P[oldv * 3 + k] - g : 0); } return v; };
      const add = (h, u, v) => { open[h] = 1; nextOut[h] = outH[u]; outH[u] = h; nextIn[h] = inH[v]; inH[v] = h; stack[sp++] = h; };
      const drop = (h, u, v) => { open[h] = 0; let q = outH[u]; if (q === h) outH[u] = nextOut[h]; else { while (nextOut[q] !== h) q = nextOut[q]; nextOut[q] = nextOut[h]; } q = inH[v]; if (q === h) inH[v] = nextIn[h]; else { while (nextIn[q] !== h) q = nextIn[q]; nextIn[q] = nextIn[h]; } };
      const find = (u, v) => { let q = outH[u]; while (q >= 0) { const f = q / 3 | 0, k = q - f * 3; if (T[f * 3 + (k + 1) % 3] === v) return q; q = nextOut[q]; } return -1; };
      const normal = f => { const a = T[f * 3] * 3, b = T[f * 3 + 1] * 3, c = T[f * 3 + 2] * 3, ux = P[b] - P[a], uy = P[b + 1] - P[a + 1], uz = P[b + 2] - P[a + 2], vx = P[c] - P[a], vy = P[c + 1] - P[a + 1], vz = P[c + 2] - P[a + 2], x = uy * vz - uz * vy, y = uz * vx - ux * vz, z = ux * vy - uy * vx, l = Math.sqrt(x * x + y * y + z * z) || 1; FN[f * 4] = x / l; FN[f * 4 + 1] = y / l; FN[f * 4 + 2] = z / l; FN[f * 4 + 3] = l; };
      // two faces meet: h in the face already there, g in the new one. Soft edges let the shading run across
      const meet = (h, g) => { const f = h / 3 | 0, e = g / 3 | 0, d = FN[f * 4] * FN[e * 4] + FN[f * 4 + 1] * FN[e * 4 + 1] + FN[f * 4 + 2] * FN[e * 4 + 2], c = d > .9999 ? 0 : d > .999 ? 1 : d > .99 ? 2 : d > .97 ? 3 : d > .93 ? 4 : d > .87 ? 5 : d > .8 ? 6 : d > .72 ? 7 : d > .6 ? 8 : d > .3 ? 9 : d > -.1 ? 10 : 11;
        const s = bit(cSoft + c * 4 + lastSoft, W ? m.soft(order[e * 2] * 3 + (g - e * 3 + order[e * 2 + 1]) % 3) ? 1 : 0 : 0); lastSoft = lastSoft << 1 & 3 | s; if (s) { const k = h - f * 3, j = g - e * 3; join(h, e * 3 + (j + 1) % 3); join(f * 3 + (k + 1) % 3, g); } };
      const close = (f, k0) => { normal(f); for (let k = 0; k < 3; k++) { const h = f * 3 + k, u = T[h], v = T[f * 3 + (k + 1) % 3]; if (val[u] < 255) val[u]++; const q = find(v, u); if (q >= 0 && (q / 3 | 0) !== f) { drop(q, v, u); meet(q, h); } else add(h, u, v); } };
      let scan = 0;
      while (tn < nt) {
        if (!sp) { const f = tn++; let q = vn - 1, w = -1; if (W) { while (seen[scan]) scan++; w = scan; seen[w] = 1; order[f * 2] = w; order[f * 2 + 1] = 0; }
          for (let k = 0; k < 3; k++) { const old = W ? m.T[w * 3 + k] : 0; if (!bit(cMore, W ? newOf[old] >= 0 ? 1 : 0 : 0)) { const v = lone(q, old); if (W) { newOf[old] = v; oldOf[v] = old; } T[f * 3 + k] = v; q = v; } else { T[f * 3 + k] = vn - 1 - num(cRef, W ? vn - 1 - newOf[old] : 0); q = T[f * 3 + k]; } }
          close(f); continue; }
        const h = stack[--sp]; if (!open[h]) continue; const f0 = h / 3 | 0, k0 = h - f0 * 3, a = T[h], b = T[f0 * 3 + (k0 + 1) % 3], o = T[f0 * 3 + (k0 + 2) % 3];
        // which corner lies across a -> b: a new one, a neighbour on the border, any other, or none
        let c1 = -1, c2 = -1, q = inH[a]; if (q >= 0) c1 = T[q]; q = outH[b]; if (q >= 0) { const f = q / 3 | 0; c2 = T[f * 3 + (q - f * 3 + 1) % 3]; } if (c2 === c1) c2 = -1;
        let s = 0, w = -1, old = 0; if (W) { w = face(oldOf[b] * nv + oldOf[a]); if (w < 0) s = 4; else { old = m.T[(w / 3 | 0) * 3 + (w % 3 + 2) % 3]; const v = newOf[old]; s = v < 0 ? 0 : v === c1 ? 1 : v === c2 ? 2 : 3; } }
        const va = val[a] > 7 ? 7 : val[a], vb = val[b] > 7 ? 7 : val[b], c = cSym + ((last * 8 + va) * 8 + vb) * 8;
        if (!bit(c, s !== 0 ? 1 : 0)) s = 0; else if (!bit(c + 1, s !== 1 ? 1 : 0)) s = 1; else if (c2 >= 0 && !bit(c + 2, s !== 2 ? 1 : 0)) s = 2; else s = 3 + bit(c + 3, s === 4 ? 1 : 0);
        last = s; if (s === 4) { drop(h, a, b); continue; }
        let v; if (s === 0) { v = place(a, b, o, old); if (W) { newOf[old] = v; oldOf[v] = old; } } else if (s === 1) v = c1; else if (s === 2) v = c2; else v = vn - 1 - num(cRef, W ? vn - 1 - newOf[old] : 0);
        const f = tn++; T[f * 3] = b; T[f * 3 + 1] = a; T[f * 3 + 2] = v; if (W) { const g = w / 3 | 0; seen[g] = 1; order[f * 2] = g; order[f * 2 + 1] = w % 3; } close(f);
      }
      // corners that share their shading become one vertex
      const id = new Int32Array(nt * 3).fill(-1), idx = new Uint32Array(nt * 3); let n = 0; for (let i = 0; i < nt * 3; i++) { const r = root(i); if (id[r] < 0) id[r] = n++; idx[i] = id[r]; }
      const nor = new Float32Array(n * 3), pos = new Uint16Array(n * 4); for (let i = 0; i < nt * 3; i++) { const j = idx[i], f = i / 3 | 0, l = FN[f * 4 + 3], v = T[i] * 3; nor[j * 3] += FN[f * 4] * l; nor[j * 3 + 1] += FN[f * 4 + 1] * l; nor[j * 3 + 2] += FN[f * 4 + 2] * l; pos[j * 4] = P[v]; pos[j * 4 + 1] = P[v + 1]; pos[j * 4 + 2] = P[v + 2]; }
      for (let j = 0; j < n; j++) { let x = nor[j * 3], y = nor[j * 3 + 1], z = nor[j * 3 + 2]; const s = Math.abs(x) + Math.abs(y) + Math.abs(z) || 1; x /= s; y /= s; if (z < 0) { const q = x; x = (1 - Math.abs(y)) * (q >= 0 ? 1 : -1); y = (1 - Math.abs(q)) * (y >= 0 ? 1 : -1); } pos[j * 4 + 3] = Math.round(x * 127) + 128 << 8 | Math.round(y * 127) + 128; }
      return { nv, nt, n, pos, idx, order, nor };
    };
  }
  return { makeCoder, text, solidCoder };
}
