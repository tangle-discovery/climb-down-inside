// The hall round the engine, the same plates, ribs and beams as page/still/render.py, in page axes. Each face knows where it lies on the picture of its wall.
import * as THREE from 'three';
export function room(S) {
  const F = S.H.oil_pan_bottom, x0 = S.X[0] - 11, x1 = S.X.at(-1) + 13.25, top = 23, p = [], n = [], uv = [], ly = [], ix = [];
  const span = [[x0, x1, F, top], [-14, 14, F, top], [-14, 14, F, top], [x0, x1, -14, 14], [x0, x1, -7, 19]];
  const at = (l, x, y, z) => l === 0 ? [(x - x0) / (x1 - x0), (y - F) / (top - F)] : l === 1 ? [(14 - z) / 28, (y - F) / (top - F)] : l === 2 ? [(z + 14) / 28, (y - F) / (top - F)] : l === 3 ? [(x - x0) / (x1 - x0), (z + 14) / 28] : [(x - x0) / (x1 - x0), (19 - z) / 26];
  const quad = (l, a, b, c, d, nn) => { const k = p.length / 3; for (const q of [a, b, c, d]) { p.push(...q); n.push(...nn); uv.push(...at(l, ...q)); ly.push(l); } ix.push(k, k + 1, k + 2, k, k + 2, k + 3); };
  const box = (l, a0, a1, b0, b1, c0, c1) => { quad(l, [a0, b0, c1], [a1, b0, c1], [a1, b1, c1], [a0, b1, c1], [0, 0, 1]); quad(l, [a1, b0, c0], [a0, b0, c0], [a0, b1, c0], [a1, b1, c0], [0, 0, -1]); quad(l, [a1, b0, c1], [a1, b0, c0], [a1, b1, c0], [a1, b1, c1], [1, 0, 0]); quad(l, [a0, b0, c0], [a0, b0, c1], [a0, b1, c1], [a0, b1, c0], [-1, 0, 0]); quad(l, [a0, b0, c0], [a1, b0, c0], [a1, b0, c1], [a0, b0, c1], [0, -1, 0]); quad(l, [a0, b1, c1], [a1, b1, c1], [a1, b1, c0], [a0, b1, c0], [0, 1, 0]); };
  quad(0, [x0, F, -13], [x1, F, -13], [x1, top, -13], [x0, top, -13], [0, 0, 1]);
  for (let x = x0 - 2; x < x1; x += 3.2) { if (x < x0) continue; box(0, x - .012, x + .012, F, top, -13, -12.2); box(0, x - .12, x + .12, F, top, -12.2, -12.18); }
  for (const y of [1.2, 4.6, 8, 11.4, 14.8]) { box(0, x0, x1, y, y + .015, -13, -12.45); box(0, x0, x1, y - .08, y + .08, -12.45, -12.43); }
  quad(1, [x0, F, 14], [x0, F, -14], [x0, top, -14], [x0, top, 14], [1, 0, 0]); quad(2, [x1, F, -14], [x1, F, 14], [x1, top, 14], [x1, top, -14], [-1, 0, 0]);
  for (let k = 0; k < 24; k++) { const z = 12 - 1.1 * k; box(1, x0, x0 + .25, F, top, z - .015, z); box(2, x1 - .25, x1, F, top, z - .015, z); }
  quad(3, [x0, top, -14], [x1, top, -14], [x1, top, 14], [x0, top, 14], [0, -1, 0]);
  for (let k = 0; k < 14; k++) { const x = x0 - 1 + 3.6 * k; if (x < x0 || x > x1) continue; box(3, x, x + .02, top - 1, top, -13, 14); box(3, x - .12, x + .14, top - 1.02, top - 1, -13, 14); }
  for (let i = 0; i < 24; i++) for (let j = 0; j < 14; j++) { const a = x0 + (x1 - x0) * i / 24, b = x0 + (x1 - x0) * (i + 1) / 24, c = 19 - 26 * j / 14, d = 19 - 26 * (j + 1) / 14; quad(4, [a, F, c], [b, F, c], [b, F, d], [a, F, d], [0, 1, 0]); }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(p, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(n, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2)); g.setAttribute('layer', new THREE.Float32BufferAttribute(ly, 1)); g.setIndex(ix); return g;
}
