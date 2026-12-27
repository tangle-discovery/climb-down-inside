// Where a point of a piece stands now, or was drawn: the renderer's own sums (machine/motion.js, from cad/dense/layout.py), used for words and streams that ride along.
import { motion, slider } from './machine/motion.js';
export function makeMotion(K) {
  const at = (move, unit, th, p, back = false) => { if (!move || move === 'fixed') return p; const [c, s, Y, Z] = motion(K, move, unit || 1, th); if (back) { const y = p[1] - Y, z = p[2] - Z; return [p[0], c * y + s * z, c * z - s * y]; } return [p[0], c * p[1] - s * p[2] + Y, s * p[1] + c * p[2] + Z]; };
  return { at, slide: th => slider(K, th) };
}
// boxes come as x0 x1 y0 y1 z0 z1; the page thinks in two corners
export const corners = b => !b ? null : Array.isArray(b[0]) ? b : [[b[0], b[2], b[4]], [b[1], b[3], b[5]]];
