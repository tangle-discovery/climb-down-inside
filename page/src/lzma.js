// Unpacks LZMA "alone" data (Python: lzma.compress(data, format=lzma.FORMAT_ALONE)). The engine's solids come out 40 % smaller than with deflate.
// Written from the format description in the public domain LZMA SDK (lzma-specification.txt). Input and output are Uint8Array.
export function unlzma(src) {
  let d = src[0]; const lc = d % 9; d = d / 9 | 0; const lp = d % 5, pb = d / 5 | 0, v = new DataView(src.buffer, src.byteOffset);
  let size = v.getUint32(5, true) + v.getUint32(9, true) * 2 ** 32; const known = size < 2 ** 40, dict = v.getUint32(1, true);
  let out = new Uint8Array(known ? size : Math.max(1 << 20, src.length * 6)), n = 0, p = 14, range = -1 >>> 0, code = v.getUint32(p) >>> 0; p += 4;
  const probs = k => new Uint16Array(k).fill(1024), lit = probs(0x300 << lc + lp), isMatch = probs(192), isRep = probs(12), rep0 = probs(12), rep1 = probs(12), rep2 = probs(12), rep0Long = probs(192), slot = probs(256), special = probs(128), align = probs(16);
  const lens = () => ({ c: probs(2), low: probs(128), mid: probs(128), high: probs(256) }), L = lens(), RL = lens();
  const bit = (a, i) => { const q = a[i], b = (range >>> 11) * q; let r; if (code < b) { range = b; a[i] = q + (2048 - q >>> 5); r = 0; } else { range = range - b >>> 0; code = code - b >>> 0; a[i] = q - (q >>> 5); r = 1; } if (range < 0x1000000) { range = range << 8 >>> 0; code = (code << 8 | src[p++]) >>> 0; } return r; };
  const direct = k => { let r = 0; while (k--) { range >>>= 1; let b = 0; if (code >= range) { code = code - range >>> 0; b = 1; } r = r << 1 | b; if (range < 0x1000000) { range = range << 8 >>> 0; code = (code << 8 | src[p++]) >>> 0; } } return r; };
  const tree = (a, o, k) => { let m = 1; for (let i = 0; i < k; i++) m = m << 1 | bit(a, o + m); return m - (1 << k); }, back = (a, o, k) => { let m = 1, r = 0; for (let i = 0; i < k; i++) { const b = bit(a, o + m); m = m << 1 | b; r |= b << i; } return r; };
  const length = (t, s) => !bit(t.c, 0) ? tree(t.low, s << 3, 3) : !bit(t.c, 1) ? 8 + tree(t.mid, s << 3, 3) : 16 + tree(t.high, 0, 8);
  let r0 = 0, r1 = 0, r2 = 0, r3 = 0, st = 0; const pm = (1 << pb) - 1, lm = (1 << lp) - 1;
  while (!known || n < size) {
    if (n + 300 > out.length && !known) { const b = new Uint8Array(out.length * 2); b.set(out); out = b; }
    const ps = n & pm;
    if (!bit(isMatch, (st << 4) + ps)) {
      const o = 0x300 * (((n & lm) << lc) + ((n ? out[n - 1] : 0) >> 8 - lc)); let s = 1;
      if (st >= 7) { let m = out[n - r0 - 1]; do { const b = m >> 7 & 1; m <<= 1; const c = bit(lit, o + (1 + b << 8) + s); s = s << 1 | c; if (b !== c) break; } while (s < 256); }
      while (s < 256) s = s << 1 | bit(lit, o + s);
      out[n++] = s; st = st < 4 ? 0 : st < 10 ? st - 3 : st - 6; continue;
    }
    let len;
    if (bit(isRep, st)) {
      if (!bit(rep0, st)) { if (!bit(rep0Long, (st << 4) + ps)) { st = st < 7 ? 9 : 11; out[n] = out[n - r0 - 1]; n++; continue; } }
      else { let q; if (!bit(rep1, st)) q = r1; else { if (!bit(rep2, st)) q = r2; else { q = r3; r3 = r2; } r2 = r1; } r1 = r0; r0 = q; }
      len = length(RL, ps); st = st < 7 ? 8 : 11;
    } else {
      r3 = r2; r2 = r1; r1 = r0; len = length(L, ps); st = st < 7 ? 7 : 10;
      const sl = tree(slot, Math.min(len, 3) << 6, 6);
      if (sl < 4) r0 = sl; else { const k = (sl >> 1) - 1; r0 = (2 | sl & 1) << k >>> 0; r0 = sl < 14 ? r0 + back(special, r0 - sl, k) : (r0 + (direct(k - 4) << 4 >>> 0) >>> 0) + back(align, 0, 4) >>> 0; }
      if (r0 === 0xffffffff) break;   // the marker at the end
    }
    if (r0 >= n) throw Error('damaged data'); len += 2; if (known && n + len > size) len = size - n;
    for (let f = n - r0 - 1; len--;) out[n++] = out[f++];
  }
  return known ? out : out.slice(0, n);
}
