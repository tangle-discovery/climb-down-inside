// The running engine: crank angle, orders, cut cylinders, and what every cylinder is doing at this instant.
import { shake } from './physics/shake.js';
const TAU = Math.PI * 2, RAD = Math.PI / 180;
export function makeEngine(data) {
  const { engine: E, layout: L, cycles } = data, v = k => k.split('.').reduce((o, p) => o?.[p], E)?.v;
  const n = v('geometry.cylinders'), R = v('geometry.stroke') / 2, l = v('geometry.rod_length'), order = v('running.firing_order') || Array.from({ length: n }, (_, i) => i + 1);
  const lag = new Float64Array(n); order.forEach((c, k) => { lag[c - 1] = k * 360 / n; });
  const X = L.cylinder_x_m, H = L.heights_m, loads = [...new Set(cycles.rows.map(r => r.load))].sort((a, b) => a - b);
  const row = (load, cut, traces) => cycles.rows.find(r => r.load === load && r.cut === cut && (!traces || r.p)) || (cut ? row(load, cut - 1, traces) : cycles.rows.find(r => r.load === load));   // up to three cylinders out; beyond one the traces are those of one out
  const S = {
    n, R, l, X, H, lag, order, v, th: 0, rpm: 0, load: 0, order_: null, cut: new Set(), lit: new Uint8Array(n).fill(1), dir: 1, hours: 0, spin: 1, slow: 1, t: 0,
    s: new Float64Array(n), beta: new Float64Array(n), deg: new Float64Array(n), modes: null,
    loadA: null, loadB: null, f: 0, heave: [0, 0], rpmNow: 0,
  };
  const pair = load => { let i = 0; while (i < loads.length - 2 && loads[i + 1] < load) i++; const a = loads[i], b = loads[Math.min(i + 1, loads.length - 1)]; return [a, b, b > a ? Math.min(1, Math.max(0, (load - a) / (b - a))) : 0]; };
  S.minLoad = loads[0]; S.maxLoad = loads.at(-1);
  // blend two solved loads; k is a trace name, d degrees after top of that cylinder
  S.at = (k, d, cutCyl = false) => {
    const c = S.cut.size || cutCyl ? 1 : 0, one = r => { let a = r[k]; if (cutCyl) { if (k === 'inj' || k === 'hrr' || k === 'xb') return 0; if (r.motored && r.motored[k]) a = r.motored[k]; else if (k === 'Tb') return 0; } const m = a.length - 1, x = ((d % 360) + 360) % 360 * m / 360, i = Math.floor(x); return a[i] + (a[i + 1] - a[i]) * (x - i); };
    if (S.over) return one(S.over); return one(row(S.loadA, c, 1)) * (1 - S.f) + one(row(S.loadB, c, 1)) * S.f;
  };
  S.over = null;   // a cycle solved on this page, because somebody has turned a screw (tune.js)
  S.num = (k, c = Math.min(3, S.cut.size)) => { if (S.over && k in S.over) return S.over[k]; return row(S.loadA, c)[k] * (1 - S.f) + row(S.loadB, c)[k] * S.f; };
  // the solved row nearest to now, whole: figures of this many cylinders out, traces of one out where only those are kept
  S.rowNow = () => { if (S.over) return S.over; const l = S.f < .5 ? S.loadA : S.loadB, r = row(l, Math.min(3, S.cut.size)); return r.p ? r : { ...row(l, 1, 1), ...r }; };
  S.setLoad = load => { S.load = Math.min(S.maxLoad, Math.max(loads[0], load)); [S.loadA, S.loadB, S.f] = pair(S.load); };
  // the forces that move the platform are the same computed pressures the gas is drawn from
  const trace = (k, motored) => { if (S.over) { const a = motored ? S.over.motored?.[k] : S.over[k]; return a ? a.slice(0, 360) : null; } const c = S.cut.size ? 1 : 0, get = r => motored ? r.motored?.[k] : r[k], a = get(row(S.loadA, c, 1)), b = get(row(S.loadB, c, 1)); if (!a || !b) return null; const m = a.length % 2 ? a.length - 1 : a.length; return Array.from({ length: m }, (_, i) => a[i] * (1 - S.f) + b[i] * S.f); };
  S.cycleNow = () => { const p = trace('p'), q = trace('p', true); return { theta: p.map((_, i) => i * 360 / p.length), p, p_scav: S.num('pscav'), motored: q ? { p: q } : undefined }; };
  S.reshake = () => { try { S.modes = shake(E, S.cycleNow(), { rpm: S.num('rpm'), load: S.load, cut: [...S.cut].map(c => c + 1) }); } catch (e) { S.modes = null; console.warn('shake', e.message); } };
  S.setLoad(1);
  S.setCut = (i, on, how) => { if (on === S.cut.has(i)) return; on ? S.cut.add(i) : S.cut.delete(i); S.faults?.cut?.(i, on, how); S.reshake(); };
  // no fire in it: cut by hand, or not lit again since the last STOP. And the angle its cycle has reached, counted the way the shaft turns
  S.dead = i => S.cut.has(i) || !S.lit[i]; S.turn = i => S.dir < 0 ? (360 - S.deg[i]) % 360 : S.deg[i];
  S.travel = d => { const a = d * RAD, q = R / l * Math.sin(a); return R * (1 - Math.cos(a)) + l * (1 - Math.sqrt(1 - q * q)); };
  S.pose = () => { for (let i = 0; i < n; i++) { const d = ((S.th - lag[i]) % 360 + 360) % 360, a = d * RAD; S.deg[i] = d; S.beta[i] = Math.asin(R / l * Math.sin(a)); S.s[i] = R * (1 - Math.cos(a)) + l * (1 - Math.cos(S.beta[i])); } };
  S.step = (dt, slow) => { const target = S.num('rpm');   // with a cylinder out the row itself is slower: the others keep the fuel they had
    S.rpm += (target - S.rpm) * (1 - Math.exp(-dt / 2.2)); S.slow = slow; S.t += dt * slow;
    // a missing cylinder leaves one push a turn unanswered: the crank hurries and lags by the computed swing, which builds up over a few turns
    const w = S.modes?.swing, k = 1 - Math.exp(-dt * slow / 1.6), A = w ? w.speed_pct / 100 : 0, ph = w ? w.phase_rad : 0; S.heave[0] += (A * Math.cos(ph) - S.heave[0]) * k; S.heave[1] += (A * Math.sin(ph) - S.heave[1]) * k;
    const a = S.th * RAD; S.rpmNow = S.rpm * (1 + S.heave[0] * Math.cos(a) - S.heave[1] * Math.sin(a)); S.th = (S.th + S.rpmNow * 6 * dt * slow) % 360000; S.pose(); };
  // move the whole engine on by so many degrees between two glances, as if you had stepped off the ladder a moment later
  S.turnTo = d => { S.th = (S.th + ((d % 360) + 360) % 360) % 360000; S.pose(); };
  // platform motion in metres from the summed modes, page time slowed with the engine
  S.sway = () => { const o = [0, 0, 0]; if (!S.modes) return o; for (const m of S.modes.modes || []) { const c = Math.cos(TAU * m.f_Hz * S.t + (m.phase_rad || 0)); for (let k = 0; k < 3; k++) o[k] += (m.amp_mm?.[k] || 0) * c / 1000; } return o; };
  // crown surface: measured 370 to 400 C on the big bores, falling with load. No colour shows in lamplight below about 550 C.
  S.crownK = i => (S.cut.has(i) ? 420 : 530 + 143 * S.load) ;
  S.rpm = S.rpmNow = S.num('rpm'); S.pose();
  return S;
}
