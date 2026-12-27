// The one who stands there with a lamp, so that size stays in the picture. He turns his back: seen against his own lamp, nearly black, a rim of light on helmet, shoulder and sleeve.
// He stands on the bedplate between two cranks, where the section has taken the front of the column away. The webs reach 0.61 m to each side of a cylinder and the next bay is 1.68 m on,
// so between them there is room for a man and no more. Nobody stands there while it runs.
import { Mesh } from './props.js';
import { MAT } from './mats.js';
import { MATE } from './pick.js';
const FEET = .40, Z = 1.25, TURN = .58, LAMP = [.56, 1.836, -.174];      // he faced along the engine; turned in towards it by TURN. The lamp's glass, from between his feet
const c = Math.cos(TURN), s = Math.sin(TURN), swing = (x, z) => [x * c + z * s, -x * s + z * c];
export function makeMate(S, R) {
  const src = R.groups.person_lamp; if (!src) return null; const A = src.mesh.geometry.attributes, u = src.mesh.material.uniforms, own = a => a.array.slice(0, a.count * 4), size = u.uSize.value, n = A.aPos.count;
  // the figure of the opening picture, left and right exchanged, then turned
  const pos = own(A.aPos), nor = own(A.aNor), lit = own(A.aLit), idx = src.mesh.geometry.index.array.slice(), lo = u.uLo.value.x, back = u.uLo.value.z - R.U.uMan.value.z + LAMP[2], P = new Float32Array(n * 2), Q = [9, 9, -9, -9];
  for (let i = 0; i < n; i++) { const p = swing(-(lo + pos[i * 4] / 65535 * size.x), back + pos[i * 4 + 2] / 65535 * size.z); P[i * 2] = p[0]; P[i * 2 + 1] = p[1]; Q[0] = Math.min(Q[0], p[0]); Q[1] = Math.min(Q[1], p[1]); Q[2] = Math.max(Q[2], p[0]); Q[3] = Math.max(Q[3], p[1]); }
  const w = Q[2] - Q[0], d = Q[3] - Q[1], oct = (x, y, z) => { const a = Math.abs(x) + Math.abs(y) + Math.abs(z) || 1; x /= a; y /= a; return z < 0 ? [(1 - Math.abs(y)) * (x < 0 ? -1 : 1), (1 - Math.abs(x)) * (y < 0 ? -1 : 1)] : [x, y]; };
  for (let i = 0; i < n; i++) { const k = i * 4; pos[k] = Math.round((P[i * 2] - Q[0]) / w * 65535); pos[k + 2] = Math.round((P[i * 2 + 1] - Q[1]) / d * 65535);
    let x = nor[k] / 127, y = nor[k + 1] / 127, z = 1 - Math.abs(x) - Math.abs(y); if (z < 0) { const t = x; x = (1 - Math.abs(y)) * (x < 0 ? -1 : 1); y = (1 - Math.abs(t)) * (y < 0 ? -1 : 1); } const q = swing(-x, z), e = oct(q[0], y, q[1]); nor[k] = Math.round(e[0] * 127); nor[k + 1] = Math.round(e[1] * 127); nor[k + 2] = MATE; }
  for (let i = 0; i < idx.length; i += 3) { const t = idx[i]; idx[i] = idx[i + 1]; idx[i + 1] = t; }
  const man = R.addGroup('mate', { pos, nor, lit, idx, lo: [Q[0], FEET, Z + Q[1]], size: [w, size.y, d] }, 9, [[0, 0]]);
  // his own light: none of yours, little of the caged lamps, all of the one in his hand
  const m = man.material.uniforms, U = R.U, low = new Float32Array(U.uLampK.value.length); m.uCap = { value: U.uCap.value.clone().set(0, 0, 0, 0) }; m.uMan = { value: U.uMan.value.clone() }; m.uLampK = { value: low };
  const g = new Mesh(), h = .20, d0 = Z - .30, d1 = Z + .42, y = FEET; for (const x of [-h, h]) g.box(x - .012, x + .012, y - .05, y, d0, d1, MAT.plate); for (const z of [d0, d1]) g.box(-h, h, y - .05, y, z - .012, z + .012, MAT.plate); for (let k = 1; k < 9; k++) { const x = -h + 2 * h * k / 9; g.box(x - .003, x + .003, y - .035, y - .002, d0, d1, MAT.turned); }
  const deck = R.addGroup('mate_deck', R.raw(g), 9, [[0, 0]]), at = [R.groups.mate, R.groups.mate_deck], L = swing(LAMP[0], LAMP[2]);
  return { update(x, on) { man.visible = deck.visible = on; R.mate = on ? [x + L[0], FEET + LAMP[1], Z + L[1]] : null; if (!on) return; for (const q of at) { q.at.array[0] = x; q.at.needsUpdate = true; }
    U.uLampK.value.forEach((v, i) => { low[i] = v * .16; }); m.uMan.value.copy(U.uMan.value); m.uMan.value.w *= 9; } };
}
