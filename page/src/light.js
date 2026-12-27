// How bright and what colour the gas looks, from the computed cycle. One place, used by the live engine and by the still that wakes.
const L = [.61, .55, .465], c0 = L.map(l => 1 / (Math.exp(14388 / (l * 6500)) - 1) / l ** 5);
// black body colour, linear light, white at 6500 K
export function planck(T, out = [0, 0, 0]) { for (let i = 0; i < 3; i++) { const x = 14388 / (L[i] * T); out[i] = x > 60 ? 0 : 1 / (Math.exp(x) - 1) / L[i] ** 5 / c0[i]; } return out; }
const lum = T => { planck(T, tmp); return tmp[0] * .21 + tmp[1] * .72 + tmp[2] * .07; }, tmp = [0, 0, 0], full = lum(2600);
// what the still shows for a glowing gas: Planck through the CIE curves, red one, with a little red spilled into green as film does (render.py, glow). T, green, blue
const HUE = [[900, .062, .006], [1000, .079, .006], [1200, .124, .006], [1400, .171, .006], [1700, .245, .006], [2000, .317, .014], [2300, .387, .046], [2600, .453, .089], [2850, .505, .132], [3200, .570, .200]];
const hue = (T, k) => { let i = 0; while (i < HUE.length - 2 && HUE[i + 1][0] < T) i++; const a = HUE[i], b = HUE[i + 1], f = Math.min(1, Math.max(0, (T - a[0]) / (b[0] - a[0]))); return a[k] + (b[k] - a[k]) * f; };
let peak = 120; export const setPeak = MW => { if (MW > 1) peak = MW; };      // hardest burning at full load: soot is counted against it, as in the still
// burn heat release MW, xb burned share, T gas K, Tb burned gas K, d degrees after top. Returns [r, g, b, thickness].
// Visible light falls ten million times between 2600 K and 1000 K; no screen holds that. The fourth root folds it so every cylinder can be seen. That is the one large exaggeration, the same as in page/still/render.py; the hue is black body.
export function gasLook(burn, xb, T, Tb, d, out = [0, 0, 0, 0]) {
  const hot = Math.max(T, Tb), fresh = d > 115 ? Math.max(0, 1 - (d - 115) / 70) : 1; if (d > 185 || xb <= 0 || hot < 700) { out.fill(0); return out; }
  const soot = 1 - Math.exp(-2.5 * burn / peak - .35 * Math.exp(-d / 45)), e = Math.max(soot, .02), grow = d < 60 ? Math.min(1, xb / .22) ** .7 : 1, b = grow * Math.pow(e * lum(hot) / full, .25) * fresh, k = Math.pow(b, 1.6);
  out[0] = k; out[1] = hue(hot, 1) * k; out[2] = hue(hot, 2) * k; out[3] = Math.min(1, .25 + soot) * fresh; return out;
}
