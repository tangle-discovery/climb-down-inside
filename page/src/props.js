// What the page adds to the CAD: the gallery you stand on, lamps, the fuel levers, number plates, the hall. Same surface shader, same units.
import { MAT } from './mats.js';
export class Mesh {
  constructor() { this.p = []; this.n = []; this.m = []; this.l = []; this.i = []; }
  v(p, n, m, l = [1, .6, .5]) { this.p.push(...p); this.n.push(...n); this.m.push(m); this.l.push(...l); return this.m.length - 1; }
  quad(a, b, c, d, m, l) { const u = [b[0] - a[0], b[1] - a[1], b[2] - a[2]], w = [d[0] - a[0], d[1] - a[1], d[2] - a[2]], n = [u[1] * w[2] - u[2] * w[1], u[2] * w[0] - u[0] * w[2], u[0] * w[1] - u[1] * w[0]], k = Math.hypot(...n) || 1; n.forEach((x, i) => n[i] = x / k); const s = [a, b, c, d].map(q => this.v(q, n, m, l)); this.i.push(s[0], s[1], s[2], s[0], s[2], s[3]); return this; }
  box(x0, x1, y0, y1, z0, z1, m, l) { const q = (a, b, c, d) => this.quad(a, b, c, d, m, l);
    q([x0, y0, z1], [x1, y0, z1], [x1, y1, z1], [x0, y1, z1]); q([x1, y0, z0], [x0, y0, z0], [x0, y1, z0], [x1, y1, z0]); q([x1, y0, z1], [x1, y0, z0], [x1, y1, z0], [x1, y1, z1]);
    q([x0, y0, z0], [x0, y0, z1], [x0, y1, z1], [x0, y1, z0]); q([x0, y1, z1], [x1, y1, z1], [x1, y1, z0], [x0, y1, z0]); q([x0, y0, z0], [x1, y0, z0], [x1, y0, z1], [x0, y0, z1]); return this; }
  tube(pts, r, m, seg = 8, l) { const P = pts.map(p => [...p]); let prev = null, up = [0, 1, 0];
    for (let k = 0; k < P.length; k++) { const a = P[Math.max(0, k - 1)], b = P[Math.min(P.length - 1, k + 1)], t = [b[0] - a[0], b[1] - a[1], b[2] - a[2]], L = Math.hypot(...t) || 1; t.forEach((x, i) => t[i] = x / L);
      if (Math.abs(t[1]) > .95) up = [1, 0, 0]; else if (Math.abs(t[0]) > .95) up = [0, 1, 0]; const u = cross(up, t), ul = Math.hypot(...u) || 1; u.forEach((x, i) => u[i] = x / ul); const w = cross(t, u), ring = [], rr = Array.isArray(r) ? r[k] : r;
      for (let j = 0; j < seg; j++) { const c = Math.cos(j / seg * 6.2832), s = Math.sin(j / seg * 6.2832), nn = [u[0] * c + w[0] * s, u[1] * c + w[1] * s, u[2] * c + w[2] * s]; ring.push(this.v([P[k][0] + nn[0] * rr, P[k][1] + nn[1] * rr, P[k][2] + nn[2] * rr], nn, m, l)); }
      if (prev) for (let j = 0; j < seg; j++) { const q = (j + 1) % seg; this.i.push(prev[j], prev[q], ring[q], prev[j], ring[q], ring[j]); } prev = ring; if (!k || k === P.length - 1) { const f = k ? 1 : -1, c = this.v(P[k], t.map(q => q * f), m, l), o = ring.map(q => this.v([this.p[q * 3], this.p[q * 3 + 1], this.p[q * 3 + 2]], t.map(z => z * f), m, l)); for (let j = 0; j < seg; j++) this.i.push(c, o[k ? j : (j + 1) % seg], o[k ? (j + 1) % seg : j]); } } return this; }
  // turned shape about an axis pointing at you: [radius, z] pairs
  spin(pr, m, seg = 32, l) { for (let k = 0; k + 1 < pr.length; k++) { const [r0, z0] = pr[k], [r1, z1] = pr[k + 1], L = Math.hypot(r1 - r0, z1 - z0) || 1, nr = -(z1 - z0) / L * -1, nz = -(r1 - r0) / L, s0 = this.m.length; for (let j = 0; j <= seg; j++) { const a = j / seg * 6.2832, c = Math.cos(a), s = Math.sin(a), n = [nr * c, nr * s, nz]; this.v([r0 * c, r0 * s, z0], n, m, l); this.v([r1 * c, r1 * s, z1], n, m, l); } for (let j = 0; j < seg; j++) { const a = s0 + j * 2; this.i.push(a, a + 2, a + 3, a, a + 3, a + 1); } } return this; }
  ball(c, r, m, l, sq = 1) { const s0 = this.m.length, U = 10, V = 6; for (let j = 0; j <= V; j++) for (let k = 0; k <= U; k++) { const a = k / U * 6.2832, b = j / V * 3.1416, n = [Math.sin(b) * Math.cos(a), Math.cos(b), Math.sin(b) * Math.sin(a)]; this.v([c[0] + n[0] * r, c[1] + n[1] * r * sq, c[2] + n[2] * r], n, m, l); }
    for (let j = 0; j < V; j++) for (let k = 0; k < U; k++) { const a = s0 + j * (U + 1) + k; this.i.push(a, a + 1, a + U + 2, a, a + U + 2, a + U + 1); } return this; }
}
const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];

// one bay of small things, repeated fourteen times, x from the cylinder axis
export function bayProps(S) {
  const g = new Mesh(), H = S.H, col = H.column_top;
  const lamp = (x, y, z) => { g.ball([x, y, z], .035, MAT.bulb, [1, 1, 1], 1.5); g.tube([[x, y + .05, z], [x, y + .15, z]], [.03, .022], MAT.rubber, 8);
    for (let k = 0; k < 5; k++) { const a = k * 1.2566, c = Math.cos(a) * .052, s = Math.sin(a) * .052; g.tube([[x + c * .6, y + .06, z + s * .6], [x + c, y + .03, z + s], [x + c, y - .04, z + s], [x, y - .085, z]], .0032, MAT.turned, 4); }
    g.tube([[x, y + .15, z], [x + .02, y + .3, z + .03], [x - .1, y + .42, z + .12]], .007, MAT.rubber, 5); };
  lamp(-.58, 3.55, 1.02); lamp(.70, col + 5, -1.30);
  return g;
}
// lever that takes the fuel off one cylinder; origin at its pivot, handle up when the fuel is on
export function lever() { const g = new Mesh(); g.tube([[0, 0, 0], [0, .30, 0]], [.016, .011], MAT.turned, 8); g.tube([[0, .29, 0], [0, .31, 0], [0, .40, 0], [0, .42, 0]], [.012, .019, .021, .010], MAT.redlead, 10); g.tube([[-.03, 0, 0], [.03, 0, 0]], .035, MAT.brass, 12); return g; }
export function leverPlate() { const g = new Mesh(); g.box(-.10, .10, -.13, .10, -.075, -.045, MAT.brass); g.tube([[0, -.13, -.06], [0, -1.6, -.06]], .010, MAT.turned, 6); g.box(-.05, .05, -.25, .30, -.12, -.075, MAT.green); return g; }

export function hall(S) {
  const g = new Mesh(), gr = new Mesh(), f = new Mesh(), H = S.H, x0 = -5, x1 = S.X.at(-1) + 5, dim = [.5, 0, .25];
  const yf = H.oil_pan_bottom;                                             // tank top plates
  for (let k = -8; k < 22; k++) for (let j = 0; j < 14; j++) { const a = x0 + k * 1.6, z = 9.6 - j * 1.6, l = z < -3 ? dim : [z > 2.6 || z < -.5 ? .9 : .5, .5, .5]; if (a < x1 + 12) g.quad([a, yf, z], [a + 1.6, yf, z], [a + 1.6, yf, z - 1.6], [a, yf, z - 1.6], MAT.plate, l); }
  for (const y of [H.platform_top, H.platform_middle]) { gr.quad([x0 + 2, y, 3.2], [x1 - 2, y, 3.2], [x1 - 2, y, 1.32], [x0 + 2, y, 1.32], MAT.grating, [1, .5, .6]); f.box(x0 + 2, x1 - 2, y - .16, y - .01, 3.18, 3.24, MAT.green, [1, .5, .5]); f.box(x0 + 2, x1 - 2, y - .12, y - .01, 1.30, 1.34, MAT.green, [1, .5, .5]); }
  for (let k = 0; k < 11; k++) { const x = x0 - 4 + k * 3.4; g.box(x - .12, x + .12, yf, 16, -12.6, -11.9, MAT.green, dim); g.box(x - .12, x + .12, 13.2, 13.7, -12, 4, MAT.green, dim); }
  g.quad([x0 - 8, yf, -12.6], [x1 + 8, yf, -12.6], [x1 + 8, 16, -12.6], [x0 - 8, 16, -12.6], MAT.green, dim);
  for (const y of [1.2, 4.6, 8.2]) { g.box(x0 - 8, x1 + 8, y - .1, y, -12.4, -10.8, MAT.grating, dim); g.tube([[x0 - 8, y + 1.05, -10.8], [x1 + 8, y + 1.05, -10.8]], .025, MAT.yellow, 6, dim); g.tube([[x0 - 8, y + .55, -10.8], [x1 + 8, y + .55, -10.8]], .02, MAT.yellow, 6, dim); for (let k = 0; k < 12; k++) { const x = x0 - 4 + k * 3; g.box(x - .5, x + .5, y + 2.6, y + 2.66, -11.9, -11.75, MAT.bulb, [1, 1, 1]); } }
  for (const [y, r, m, z] of [[12.4, .28, MAT.lagging, -7.2], [11.6, .16, MAT.green, -7.8], [2.7, .32, MAT.green, -9.5], [.2, .22, MAT.redlead, -9.2]]) g.tube([[x0 - 6, y, z], [x1 + 6, y, z]], r, m, 12, dim);
  for (let k = 0; k < 8; k++) { const z = -12 + k * 3; g.box(x1 + 7.6, x1 + 7.9, yf, 16, z - .12, z + .12, MAT.green, dim); } g.quad([x1 + 8, yf, 10], [x1 + 8, yf, -13], [x1 + 8, 16, -13], [x1 + 8, 16, 10], MAT.green, dim); for (const y of [1.6, 5.2, 9]) for (const z of [-7, -2, 3]) g.box(x1 + 7.4, x1 + 7.5, y, y + .08, z - .5, z + .5, MAT.bulb, [1, 1, 1]);
  return [g, gr, f];
}
// climbing irons between the storeys, driving end side of every bay post
export function ladder(S) { const g = new Mesh(), H = S.H, y0 = H.bedplate_foot - .1, y1 = H.platform_top + 1.1; for (const x of [-.21, .21]) g.tube([[x, y0, 0], [x, y1, 0]], .022, MAT.yellow, 8, [1, .8, .6]); for (let y = y0 + .3; y < y1; y += .3) g.tube([[-.21, y, 0], [.21, y, 0]], .011, MAT.turned, 6, [1, .8, .6]); return g; }
// ---- things with lettering: corners carry their place on the sign sheet in the light channels
const S4 = (g, p, n, r) => { const u = [[r[0], r[3]], [r[2], r[3]], [r[2], r[1]], [r[0], r[1]]], s = p.map((q, i) => g.v(q, n, MAT.sign, [u[i][0], u[i][1], 0])); g.i.push(s[0], s[1], s[2], s[0], s[2], s[3]); };
export const signQuad = (g, x, y, z, w, h, r, n = [0, 0, 1]) => S4(g, [[x - w / 2, y - h / 2, z], [x + w / 2, y - h / 2, z], [x + w / 2, y + h / 2, z], [x - w / 2, y + h / 2, z]], n, r);

// The order telegraph and the hours counter ride with you on the gallery rail. Metres, facing you, origin at the dial centre.
export function telegraph(rects) {
  const g = new Mesh(), s = new Mesh(), seg = 40, disc = (r, z, m) => { const c = g.v([0, 0, z], [0, 0, 1], m), q = []; for (let k = 0; k < seg; k++) q.push(g.v([Math.cos(k / seg * 6.2832) * r, Math.sin(k / seg * 6.2832) * r, z], [0, 0, 1], m)); for (let k = 0; k < seg; k++) g.i.push(c, q[k], q[(k + 1) % seg]); };
  g.spin([[.07, -.055], [.092, -.052], [.098, -.044], [.098, .002], [.0965, .008], [.092, .011], [.0885, .009], [.0868, .001]], MAT.brass, seg); disc(.087, -.0005, MAT.enamel);
  const r = rects.dial, cu = (r[0] + r[2]) / 2, cv = (r[1] + r[3]) / 2, h = (r[2] - r[0]) / 2, at = (a, k) => [Math.round((cu + Math.cos(a) * h * k) * 255) / 255, Math.round((cv - Math.sin(a) * h * k) * 255) / 255], c = s.v([0, 0, .001], [0, 0, 1], MAT.sign, [cu, cv, 0]), q = [];
  for (let k = 0; k < seg; k++) { const a = k / seg * 6.2832, u = at(a, .985); s.v([(u[0] - cu) / h * .0866, -(u[1] - cv) / h * .0866, .001], [0, 0, 1], MAT.sign, [u[0], u[1], 0]); q.push(c + 1 + k); } for (let k = 0; k < seg; k++) s.i.push(c, q[k], q[(k + 1) % seg]);
  g.tube([[0, -.09, -.028], [0, -.135, -.028], [0, -.15, -.028], [0, -.6, -.028]], [.030, .018, .024, .024], MAT.brass, 14);
  return [g, s];
}
export function telegraphHand() { const g = new Mesh(); g.spin([[.020, .002], [.020, .016], [.016, .021], [0, .022]], MAT.brass, 20); g.tube([[0, .012, .012], [0, .060, .012], [0, .082, .010]], [.0065, .0042, .0015], MAT.rubber, 8); g.tube([[0, .085, .016], [0, .118, .016]], [.0050, .0050], MAT.brass, 10); g.tube([[0, .012, .017], [0, .085, .017]], [.0055, .0050], MAT.brass, 8);
  g.tube([[0, .112, .010], [0, .112, .014], [0, .112, .050], [0, .112, .062], [0, .112, .066]], [.004, .010, .0135, .011, .003], MAT.redlead, 14); return g; }
export function counterCase(rects) { const g = new Mesh(), s = new Mesh(); g.box(-.082, .082, -.040, .046, -.050, -.012, MAT.rubber); g.box(-.086, .086, .0112, .050, -.05, .004, MAT.brass); g.box(-.086, .086, -.034, -.0112, -.05, .004, MAT.brass); g.box(-.086, -.072, -.0112, .0112, -.05, .004, MAT.brass); g.box(.072, .086, -.0112, .0112, -.05, .004, MAT.brass); g.tube([[0, -.044, -.03], [0, -.5, -.03]], .010, MAT.brass, 10); signQuad(s, 0, .031, .0046, .115, .0190, rects.hours); return [g, s]; }
export function drum(rects) { const g = new Mesh(), r = rects.drum, n = 20, R = .0275, w = .0112; for (let k = 0; k < n; k++) { const a0 = (k / n - .05) * 6.2832, a1 = ((k + 1) / n - .05) * 6.2832, v0 = r[1] + (r[3] - r[1]) * k / n, v1 = r[1] + (r[3] - r[1]) * (k + 1) / n, q = (a, x) => [x, -Math.sin(a) * R, Math.cos(a) * R - R - .001], nn = a => [0, -Math.sin(a), Math.cos(a)];
  const s = [g.v(q(a0, -w), nn(a0), MAT.sign, [r[0], v0, 0]), g.v(q(a0, w), nn(a0), MAT.sign, [r[2], v0, 0]), g.v(q(a1, w), nn(a1), MAT.sign, [r[2], v1, 0]), g.v(q(a1, -w), nn(a1), MAT.sign, [r[0], v1, 0])]; g.i.push(s[0], s[3], s[2], s[0], s[2], s[1]); } return g; }

// Telephone, sound powered: the voice makes the current. It hangs on the handrail with the telegraph, origin in the middle of its box.
export function phone(rects) { const g = new Mesh(), s = new Mesh();
  g.box(-.075, .075, -.115, .115, -.045, .025, MAT.green); g.box(-.085, .085, -.125, .125, -.055, -.040, MAT.turned); g.tube([[0, -.12, -.03], [0, -.5, -.03]], .011, MAT.turned, 8);
  for (const [a, b] of [[-.062, .10], [.062, .10], [-.062, -.10], [.062, -.10]]) g.tube([[a, b, .015], [a, b, .033]], .007, MAT.brass, 6);
  signQuad(s, .022, -.062, .0255, .092, .069, rects.cutout); const o = new Mesh(); signQuad(o, .022, -.062, .0255, .092, .069, rects.putback); signQuad(o, .078, .060, .050, .088, .110, rects.cuttag); g.tube([[.0, .0, .02], [.045, .0, .042]], .009, MAT.brass, 8); return [g, [s, o]]; }
export const phoneNumber = (rects, i) => { const s = new Mesh(); signQuad(s, .022, .060, .0255, .066, .066, rects['n' + i]); return s; };
export function handset() { const g = new Mesh(), X = -.047, z = .025; g.tube([[X, -.085, z + .020], [X, -.06, z + .030], [X, 0, z + .034], [X, .06, z + .030], [X, .085, z + .020]], [.013, .012, .0105, .012, .013], MAT.rubber, 10);
  g.tube([[X, .082, z + .030], [X, .080, z + .004], [X, .080, z - .004]], [.016, .027, .024], MAT.rubber, 14); g.tube([[X, -.082, z + .030], [X, -.080, z + .004], [X, -.080, z - .004]], [.016, .027, .024], MAT.rubber, 14); return g; }
export function cord() { const g = new Mesh(), z = .035; g.tube([[-.047, -.098, z], [-.055, -.15, z + .01], [-.03, -.19, z], [.0, -.165, z - .02], [.005, -.12, z - .03]], .0045, MAT.rubber, 6); return g; }

// The stub of fuel rail left standing between two cylinders, with that cylinder's injection control unit and its two rail valves.
export const RAIL = [.22, 7.50, .95];
export function railUnit(rects, S) { const g = new Mesh(), s = new Mesh(), [x, y, z] = RAIL, mm = k => S.v(k) / 1000, u = S.v('geometry.bore') / .96, J = S.H.liner_top, tilt = S.v('cover.injector_tilt') * Math.PI / 180, pipe = mm('layout.injection_sheath') / 2;
  g.tube([[x - .24, y, z], [x + .30, y, z]], .078, MAT.turned, 20); for (const e of [-.24, .30]) g.tube([[x + e - .004, y, z], [x + e + .004, y, z]], [.0785, .0785], MAT.redlead, 20); g.tube([[x, 6.97, z], [x, y - .07, z]], [.035, .03], MAT.green, 10); g.box(x - .09, x + .09, 6.97, 7.0, z - .09, z + .09, MAT.green);
  g.box(x - .15, x + .15, y + .07, y + .20, z - .085, z + .085, MAT.turned); g.box(x - .10, x + .10, y + .20, y + .30, z - .06, z + .06, MAT.castskin); for (let k = -1; k < 2; k++) g.tube([[x + k * .06, y + .30, z], [x + k * .06, y + .335, z]], [.018, .018], MAT.turned, 6);
  for (const k of [-1, 1]) { g.tube([[x + k * .075, y + .135, z + .085], [x + k * .075, y + .135, z + .128]], .030, MAT.bronze, 14); g.tube([[x + k * .075, y + .135, z + .128], [x + k * .075, y + .135, z + .142]], .018, MAT.brass, 12); }
  // one pipe to each of the three fuel valves: over the top to the two that stand in front of the cut, round the valve cage to the one behind it
  const bend = (P, n = 5) => { const o = []; for (let i = 0; i + 1 < P.length; i++) { const a = P[Math.max(0, i - 1)], b = P[i], c = P[i + 1], d = P[Math.min(P.length - 1, i + 2)]; for (let j = 0; j < n; j++) { const t = j / n; o.push([0, 1, 2].map(q => .5 * (2 * b[q] + (c[q] - a[q]) * t + (2 * a[q] - 5 * b[q] + 4 * c[q] - d[q]) * t * t + (3 * b[q] - a[q] - 3 * c[q] + d[q]) * t * t * t))); } } o.push(P.at(-1)); return o; };
  S.v('cover.injector_angles').forEach(deg => { const a = deg * Math.PI / 180, at = h => { const q = mm('cover.injector_tip_radius') + h * u * Math.sin(tilt); return [Math.cos(a) * q, J + .078 * u + h * u * Math.cos(tilt), -Math.sin(a) * q]; }, [X, Y, Z] = at(.752), back = Z < 0, left = X < -.1, k = back ? 1 : left ? -1 : 0, s = [x + k * .06, y + .335, z], up = [s[0], s[1] + .13, z];
    if (back) { const e = at(.690); g.tube(bend([s, up, [.76 * u, J + .10, z - .36], [.88 * u, J + .78 * u, .34 * u], [.80 * u, Y + .14 * u, -.16 * u], [.46 * u, Y + .03 * u, -.52 * u], [.09 * u, e[1], e[2]]]), pipe, MAT.turned, 8); }
    else { g.tube(bend(left ? [s, up, [.60 * u, J + .16, z - .24], [.54 * u, J + .82 * u, z - .36], [.16 * u, Y + .40 * u, .48 * u], [X * .72, Y + .36 * u, Z + .10 * u], [X, Y + .14 * u, Z], [X, Y - .01, Z]] : [s, up, [.68 * u, J + .12, z - .30], [.70 * u, J + .74 * u, z - .50], [X + .07 * u, Y + .21 * u, Z + .04 * u], [X, Y + .12 * u, Z], [X, Y - .01, Z]]), pipe, MAT.turned, 8);
      g.tube([[X, Y - .012, Z], [X, Y + .05 * u, Z]], pipe * 1.75, MAT.turned, 6); } });
  g.box(x + .17, x + .23, y - .02, y + .36, z - .02, z + .04, MAT.rubber); signQuad(s, x, y + .035, z + .0795, .16, .0235, rects.rail); return [g, s]; }
// the two plugs with their leads: at rest on the valves, or pulled and hanging
export function plugs(out) { const g = new Mesh(), [x, y, z] = RAIL; for (const k of [-1, 1]) { const X = x + k * .075, Y = y + .135, Z = z + .13; if (!out) { g.tube([[X, Y, Z], [X, Y, Z + .012], [X, Y, Z + .05], [X, Y, Z + .062]], [.021, .026, .026, .012], MAT.rubber, 14); g.tube([[X, Y, Z + .055], [X, Y + .01, Z + .11], [X + .06, Y - .05, Z + .13], [x + .20, y + .02 + k * .02, z + .08], [x + .20, y + .06 + k * .05, z + .03]], .0075, MAT.rubber, 7); }
    else { const a = X + .03 * k + .05, b = y - .20 - .05 * k; g.tube([[a, b, z + .13], [a, b - .012, z + .13], [a, b - .05, z + .13], [a, b - .062, z + .13]].reverse(), [.012, .026, .026, .021], MAT.rubber, 14); g.tube([[a, b - .062, z + .13], [a, b - .075, z + .13]], .016, MAT.brass, 10); g.tube([[a, b, z + .13], [a - .005, b + .12, z + .14], [a + .03, b + .22, z + .13], [x + .20, y + .06 + k * .05, z + .03]], .0075, MAT.rubber, 7); } } return g; }
export function numbers(rects, X) { const s = new Mesh(); X.forEach((x, i) => { const r = rects['n' + (i + 1)]; signQuad(s, x + .60, 9.45, .12, .16, .16, r); signQuad(s, x + RAIL[0] + .20, RAIL[1] + .30, RAIL[2] + .0415, .055, .055, r); signQuad(s, x, 7.10, 3.245, .20, .20, r); signQuad(s, x - .84, .92, .07, .46, .085, rects.aft); }); return s; }
