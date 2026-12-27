// What an engineer on watch may change on this engine: when the exhaust valve shuts, when the fuel goes in, how warm the cooling water is. The cycle is then solved again here, on your machine, by the same sum as everywhere (physics/cycle.js), in about a tenth of a second.
import { solve, oneTurn } from './physics/cycle.js';
const KEEP = ['p', 'T', 'Tb', 'valve', 'ports', 'inj', 'hrr', 'xb', 'mexh', 'mscav'], NUM = ['rpm', 'power_kW', 'pmax', 'pcomp', 'pscav', 'texh_K', 'tc_rpm', 'bsfc', 'fuel_per_stroke_g', 'imep', 'mech_eff'], MORE = ['thetaPmax', 'injectionStart', 'injectionDuration', 'rail', 'airFlow', 'efficiency', 'lambdaTrapped', 'surgeMargin'];
export function makeTune(S, words, data) {
  const E = data.engine, T = { valve: 0, fire: 0, sea: 0, get any() { return !!(T.valve || T.fire || T.sea); } }, limit = S.v('rating.pmax_full') || 145;
  const shut = load => { const [L, D] = S.v('gas_exchange.valve_close'); let i = 0; while (i < L.length - 2 && L[i + 1] < load) i++; const f = Math.min(1, Math.max(0, (load - L[i]) / (L[i + 1] - L[i]))); return D[i] + (D[i + 1] - D[i]) * f; };
  T.solve = () => { S.over = null; if (!T.any) { S.reshake(); return true; } const o = { load: S.load }; if (T.valve) o.exhaustValveClose = shut(S.load) + T.valve; if (T.fire) o.injectionOffset = T.fire; if (T.sea) o.coolerWaterT = 298.15 + T.sea; if (S.cut.size) { o.cylindersCut = S.cut.size; o.governor = true; }
    let r; try { r = solve(E, o); } catch (x) { r = { ok: false, reason: String(x) }; } if (!r.ok) return false; const c = oneTurn(E, r), q = { load: S.load, cut: S.cut.size, warnings: r.warnings || [] }; for (const k of NUM) q[k] = c[k]; for (const k of KEEP) q[k] = c[k]; for (const k of MORE) if (typeof r[k] === 'number') q[k] = r[k]; if (c.motored) q.motored = c.motored; if (r.band) q.band = { rpm: r.band.rpm, power_kW: r.band.power }; S.over = q; S.reshake(); return true; };
  // one turn of the screw, and what it did to the fire, the fuel and the exhaust
  T.turn = (k, d, what) => { const was = [S.num('pmax'), S.num('bsfc'), S.num('texh_K')], old = T[k]; T[k] = Math.max(-16, Math.min(16, T[k] + d)); if (T[k] === old || !T.solve()) { T[k] = old; T.solve(); return words.now('Further it will not go.'); }
    const p = S.num('pmax'), g = S.num('bsfc') - was[1], t = S.num('texh_K') - was[2]; T.over = p > limit * 1.08; words.now(`${what} ${Math.round(p)} bar of fire, ${Math.abs(g) < .15 ? 'the same fuel' : `${Math.abs(g).toFixed(1)} g ${g < 0 ? 'less' : 'more'} fuel for each kilowatt hour`}${Math.abs(t) > 4 ? `, exhaust ${Math.round(Math.abs(t))} degrees ${t > 0 ? 'hotter' : 'cooler'}` : ''}.`); };
  T.back = () => { T.valve = T.fire = T.sea = 0; T.over = false; T.solve(); };
  const set = S.setLoad; S.setLoad = l => { S.over = null; set(l); if (T.any) { clearTimeout(T.later); T.later = setTimeout(T.solve, 60); } }; const cut = S.setCut; S.setCut = (...a) => { S.over = null; cut(...a); if (T.any) T.solve(); };
  return T;
}
