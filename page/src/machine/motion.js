// cad/dense/layout.py motion(), the same sums; K comes from there with every pack, and pack.py holds the two against each other.
const rad = Math.PI / 180;
export const slider = (K, th) => { const a = th * rad, s = K.R * Math.sin(a) / K.rod; return [K.R * Math.cos(a) + K.rod * Math.sqrt(1 - s * s) - K.R - K.rod, -Math.asin(s) / rad]; };
export const lift = (K, a) => { const [o, c, to, tc, h] = K.valve; a = (a % 360 + 360) % 360; const f = v => Math.min(1, Math.max(0, v)), u = f((a - o) / to) * f((c - a) / tc); return h * u * u * (3 - 2 * u); };
const knee = (K, dz) => { const { P: [py, pz], E: [ey, e0], low: a, up: b } = K.knee, ez = e0 + dz, d = Math.hypot(ey - py, ez - pz), q = (a * a - b * b + d * d) / (2 * d), h = Math.sqrt(a * a - q * q), u = (ey - py) / d, w = (ez - pz) / d; return [py + q * u - h * w, pz + q * w + h * u]; };
// everything turns about an axis along X and slides across it: [cos, sin, y, z] with y' = c y - s z + Y, z' = s y + c z + Z. c counts from 1
export function motion(K, move, c, th) {
  const about = (d, y, z, dy = 0, dz = 0) => { const q = d * rad, C = Math.cos(q), S = Math.sin(q); return [C, S, y + dy - C * y + S * z, z + dz - S * y - C * z]; };
  if (move === 'knee_low') move = 'lever_low'; if (move === 'knee_high') move = 'lever_up';
  if (move === 'fixed') return [1, 0, 0, 0]; if (move === 'shaft') return about(th, 0, 0); if (move === 'rotor') return about(th * 94, ...K.turbo);
  const a = th + K.angle[c - 1]; if (move === 'crank') return about(a, 0, 0); if (move === 'valve') return [1, 0, 0, -lift(K, a)]; const [dz, sw] = slider(K, a);
  if (move === 'piston' || move === 'crosshead') return [1, 0, 0, dz]; if (move === 'con_rod') return about(sw, 0, K.cross, 0, dz);
  if (move === 'lever_low' || move === 'lever_up') { const [py, pz] = K.knee.P, [ey, ez] = K.knee.E, k0 = knee(K, 0), k1 = knee(K, dz), at = Math.atan2; return move === 'lever_low' ? about((at(k1[1] - pz, k1[0] - py) - at(k0[1] - pz, k0[0] - py)) / rad, py, pz) : about((at(k1[1] - ez - dz, k1[0] - ey) - at(k0[1] - ez, k0[0] - ey)) / rad, ey, ez, 0, dz); }
  throw Error('no motion called ' + move);
}
