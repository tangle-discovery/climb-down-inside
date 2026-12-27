// The lamps of the opening picture, in page axes, read off page/still/render.py: same places, same watts, same colours. Everything follows the cylinder positions, so another engine is lit the same way.
// A panel of P watts and area A has radiance P / 4A, a bare lamp of P watts throws P / 4 pi a steradian, both as Cycles counts them.
const sub = (a, b) => a.map((v, i) => v - b[i]), norm = a => { const l = Math.hypot(...a) || 1; return a.map(v => v / l); }, cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
export const WARM = [1, .505, .132], KEY = [.86, .94, 1], SKY = [.42, .62, 1];
export function lamps(S) {
  const x0 = S.X[0], x1 = S.X.at(-1), mid = (x0 + x1) / 2, step = (x1 - x0) / 22.75 * 8, panels = [];
  const panel = (at, aim, size, watts, col) => { const n = norm(sub(aim, at)), u = norm(cross(n, [0, 1, 0])), v = cross(u, n), L = watts / (4 * size * size); panels.push({ at, n, u, v, half: size / 2, L: col.map(c => c * L) }); };
  for (let k = 0; k < 4; k++) { const x = x0 - 9 + k * step; panel([x, 10.5, 8.5], [x + 9.5, 3, 0], 2.6, [330, 210, 110, 70][k], KEY); }
  panel([mid - 4, 13, 20], [mid, 2, 0], 16, 620, SKY);
  const low = S.X.map((x, i) => i % 3 === 2 ? 60 : 0), high = S.X.map((x, i) => i % 4 === 1 && i < 6 || i % 4 === 0 && i > 6 ? 60 : 0);      // which bays have a caged lamp in the picture
  // the flood under each fire, a disc in front of the bore that looks down: Cycles gathers its power into the cone
  const h = 105 * Math.PI / 360, t = Math.tan(h), up = norm([-.3, S.H.liner_top + .15 - S.H.oil_pan_bottom, -.52]), flood = { up, tan: t, gain: t / (t - h) };
  return { flood, panels, low, high, lowAt: [-.58, 3.55, 1.02], deepAt: [-.80, -1.5, 1.25], highAt: [.70, S.H.column_top + 5, -1.30], hand: 260 };
}
