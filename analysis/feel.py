#!/usr/bin/env python3
"""What does a person standing on the platform feel when one cylinder is cut?

The forces are known; how a ship holds the engine is not. So the unknowns are drawn at random inside their ranges, 200 engines-in-ships,
and in each one every cylinder is cut in turn. Before and after are the real ones: full ahead at 102 rpm on fourteen, then 98.3 rpm on
thirteen at full pressure (the propeller lets them go no faster). Same at half and quarter load, where the governor holds the speed.
Yardsticks of a body, published: a change of 10 % (MORIOKA2000) to 13 % (MANSFIELD2000) in strength is just noticed; motion as such is
just felt by half of us at 0.015 m/s2 peak, weighted (ISO 2631-1 annex C).
Not in the model: the engine top also shakes fore and aft, 10.7 mm/s rms measured on the 11RTA96C test bed (WNSD1997 fig. 66). It comes in
as a background the cut does not change, anywhere from none to all of it. It can only hide a change, not make one.
Hand check: at one a turn, 98.3 rpm = 1.64 Hz, a velocity v weighs v * (1.64/5.68) / sqrt(1 + (1.64/5.68)^2) = 0.28 v."""
import json, subprocess, sys
import numpy as np
from common import Engine, cycle, write, param, parent_only, r3, ROOT

e = Engine(); N, rated = e('geometry.cylinders'), e('rating.speed'); DRAWS, SEED = 200, 14
RANGE = {'frame.h_mode_freq': (5.0, 9.0), 'twist_over_rock': (1.0, 1.3), 'frame.damping': (0.02, 0.08), 'frame.moving_share': (0.35, 0.95), 'frame.axial_freq': (6.0, 10.0),
         'shaft.line_length': (100.0, 150.0), 'station_cylinder': (1, 14), 'station_height': (1.0, 8.6), 'fore_and_aft_background': (0.0, 1.0)}
RUN = """import { shake } from '%s'; import fs from 'fs'; const j = JSON.parse(fs.readFileSync(0)), out = [];
const w = f => { const r = f / 5.684; return r / Math.sqrt(1 + r * r); };
for (const d of j.draws) { const E = structuredClone(j.engine); for (const k in d.set) { const [a, b] = k.split('.'); E[a][b].v = d.set[k]; } const rows = [];
  for (const s of j.states) { const one = (cyc, rpm, load, cut) => { const o = shake(E, cyc, { rpm, load, cut, station: d.station, _healthy: true }).platform, dir = ['surge', 'sway', 'heave'], q = k => o[k].harmonics.reduce((v, h) => { const x = h.amp * 2 * Math.PI * h.hz * w(h.hz); return [v[0] + x * x / 2, h.order === 1 ? x : v[1]]; }, [0, 0]), r = dir.map(q);
      return { felt2: r[0][0] + r[1][0] + r[2][0], first: Math.hypot(r[0][1], r[1][1], r[2][1]) * 35.7e-3, order: o.sway.strongest.order, hz: o.sway.strongest.hz }; };
    rows.push({ before: one(s.before.cycle, s.before.rpm, s.load, []), after: Array.from({ length: j.N }, (_, c) => one(s.after.cycle, s.after.rpm, s.load, [c + 1])) }); }
  out.push(rows); }
console.log(JSON.stringify(out));""" % (ROOT / 'page/src/physics/shake.js').as_uri()


def trace(load): c = cycle(e, load); return {'p': c['p'].tolist(), 'p_scav': c['p_scav'], 'motored': {'p': c['p_cut'].tolist()}}


if __name__ == '__main__':
    parent_only('How the platform feels is worked out for the big engine on its test bed frequency and its ship.')
    rng = np.random.default_rng(SEED); keys = list(RANGE); u = np.array([(rng.permutation(DRAWS) + rng.random(DRAWS)) / DRAWS for _ in keys]).T          # Latin hypercube: every slice of every range used once
    L0, X0 = e('shaft.line_length'), None; draws, raw = [], []
    for row in u:
        v = {k: RANGE[k][0] + q * (RANGE[k][1] - RANGE[k][0]) for k, q in zip(keys, row)}; raw.append(v); c = int(np.clip(round(v['station_cylinder']), 1, 14)); f = v['shaft.line_length'] / L0
        from common import stations
        draws.append({'set': {'frame.h_mode_freq': v['frame.h_mode_freq'], 'frame.x_mode_freq': v['frame.h_mode_freq'] * v['twist_over_rock'], 'frame.damping': v['frame.damping'], 'frame.moving_share': v['frame.moving_share'], 'frame.axial_freq': v['frame.axial_freq'],
                              'shaft.line_length': v['shaft.line_length'], 'shaft.line_stiffness': e('shaft.line_stiffness') / f, 'shaft.line_inertia': e('shaft.line_inertia') * f}, 'station': {'x': float(stations(e)[0][c - 1]), 'y': v['station_height']}})
    states = []
    for ld in (1.0, 0.5, 0.25):
        n = rated * ld ** (1 / 3); n1 = min(n, rated * np.sqrt((N - 1) / N)); l1 = min(1.0, ((n1 / rated) ** 2 * N / (N - 1)) ** 1.5)
        states.append({'load': ld, 'before': {'rpm': n, 'cycle': trace(ld)}, 'after': {'rpm': n1, 'cycle': trace(round(l1, 3))}, 'pressures_after_as_at_load': l1})
    r = subprocess.run(['node', '--input-type=module', '-e', RUN], input=json.dumps({'engine': e.d, 'draws': draws, 'states': states, 'N': N}), capture_output=True, text=True)
    if r.returncode: sys.exit(r.stderr[-1500:])
    R = json.loads(r.stdout); lever = e('heights.bedplate_foot'); top = e('heights.crosshead_to_crown') + 4.13 + lever
    # the fore and aft shake nobody could compute: the measured velocity at the top, fifth order mostly (7.8 Hz), less lower down
    back = np.array([v['fore_and_aft_background'] * 10.7 * (v['station_height'] + lever) / top * (7.8 / 5.684) / np.hypot(1, 7.8 / 5.684) for v in raw]); out = {'draws': DRAWS, 'seed': SEED, 'ranges': RANGE, 'yardsticks': {'just noticed change': [0.10, 0.13], 'just felt, m/s2 peak weighted': 0.015}, 'states': []}
    pct = lambda y: [float(q) for q in np.percentile(y, (5, 50, 95))]
    for i, s in enumerate(states):
        b = np.array([q[i]['before']['felt2'] for q in R]); a = np.array([[z['felt2'] for z in q[i]['after']] for q in R]); first = np.array([[z['first'] for z in q[i]['after']] for q in R]); res = {}
        for nm, g in (('model alone', 0 * back), ('with the fore and aft background', back)):
            before, after = np.sqrt(b + g ** 2), np.sqrt(a + (g ** 2)[:, None]); ratio = after / before[:, None]
            res[nm] = {'felt_before_mm_s_5_50_95': pct(before), 'felt_after_mm_s_5_50_95': pct(after), 'ratio_5_50_95': pct(ratio), 'share_noticeably_stronger': float((ratio > 1.13).mean()), 'share_noticeably_weaker': float((ratio < 1 / 1.13).mean()), 'share_not_noticed': float(((ratio <= 1.13) & (ratio >= 1 / 1.13)).mean()),
                       'by_cylinder_median_ratio': np.median(ratio, 0), 'share_stronger_at_10_pct': float((ratio > 1.10).mean())}
        steps = {str(k): float(np.mean([z['order'] == k for q in R for z in q[i]['after']])) for k in range(1, 9)}
        out['states'].append({'load': s['load'], 'rpm_before': s['before']['rpm'], 'rpm_after': s['after']['rpm'], 'feel': res, 'once_a_turn_peak_m_s2_weighted_5_50_95': pct(first), 'share_where_once_a_turn_alone_passes_the_threshold': float((first > 0.015).mean()), 'strongest_order_after': steps})
        m, w = res['model alone'], res['with the fore and aft background']
        print(f"load {s['load']:.0%}, {s['before']['rpm']:.0f} -> {s['after']['rpm']:.0f} rpm: felt {m['felt_before_mm_s_5_50_95'][1]:.1f} -> {m['felt_after_mm_s_5_50_95'][1]:.1f} mm/s (middle case); after/before {m['ratio_5_50_95'][0]:.2f} / {m['ratio_5_50_95'][1]:.2f} / {m['ratio_5_50_95'][2]:.2f}")
        for nm, q in res.items(): print(f"    {nm}: stronger {q['share_noticeably_stronger']:.0%}, weaker {q['share_noticeably_weaker']:.0%}, no difference to a body {q['share_not_noticed']:.0%}; range {q['ratio_5_50_95'][0]:.2f} to {q['ratio_5_50_95'][2]:.2f}")
        print(f"    once a turn on its own: {pct(first)[0]:.4f} / {pct(first)[1]:.4f} / {pct(first)[2]:.4f} m/s2 peak, felt from 0.015; passes in {(first > .015).mean():.0%}; strongest order after:", {k: round(v, 2) for k, v in steps.items() if v > .02})
    # which unknown matters most: rank correlation of the ratio, cylinder 7, full ahead
    a7 = np.sqrt(np.array([q[0]['after'][6]['felt2'] for q in R]) / np.array([q[0]['before']['felt2'] for q in R])); rk = lambda y: np.argsort(np.argsort(y)); out['what_decides_cylinder_7'] = {k: float(np.corrcoef(rk(a7), rk([v[k] for v in raw]))[0, 1]) for k in keys}
    print('  what decides it (cylinder 7, rank correlation):', {k: round(v, 2) for k, v in out['what_decides_cylinder_7'].items()})
    # the whole ship, pushed by a propeller that speeds up and slows down once a turn: thrust goes with speed squared
    J = json.loads((ROOT / 'analysis/torsion.json').read_text())['page_twist']['cases']; q = [c for c in J if c['load'] == 1.0 and c['cut'] == [14]][0]; dT = 2 * e('hull.thrust') * (q['rpm'] / rated) ** 2 * q['speed_swing_rpm']['once a turn, propeller'] / q['rpm']
    out['ship_as_one_block'] = {'thrust_swing_kN': dT / 1e3, 'acceleration_m_s2_peak': dT / e('hull.mass'), 'note': 'unweighted; a deckhouse that rings near 1.6 Hz would feel more, and is not in the model'}
    f0, bk = out['states'][0]['feel']['model alone'], out['states'][0]['feel']['with the fore and aft background']; band = [r3(bk['ratio_5_50_95'][0], 2), r3(f0['ratio_5_50_95'][2], 2)]
    out['for_the_page'] = {'firm': f"The shaft winds up and lets go once a turn, {q['line_swing_deg']:.0f} degrees each way (3 to 7), {2 * q['line_swing_deg']:.0f} from end to end, about a steady {q['line_mean_deg']:.0f}. That slow swing is about a third of what a body can just feel.",
                           'uncertain': f"The quick shake you do feel may grow or shrink: in {DRAWS} ships we made up, x{f0['ratio_5_50_95'][0]:.1f} to x{f0['ratio_5_50_95'][2]:.1f}. In {100 * f0['share_not_noticed']:.0f} % of the cases nobody would notice.",
                           'the_other_run': f"With a fore and aft shake added that the cut does not change (assumed, up to what the test bed showed): x{bk['ratio_5_50_95'][0]:.1f} to x{bk['ratio_5_50_95'][2]:.1f}, and in {100 * bk['share_not_noticed']:.0f} % nobody would notice. Never mix the two runs in one sentence.",
                           'never_print': 'a platform figure without its band'}
    print('  the ship as one block:', {k: (round(v, 4) if isinstance(v, float) else v) for k, v in out['ship_as_one_block'].items()})
    write('feel.json', out); F = 'analysis/feel.py'
    param('feel.ratio_low', r3(f0['ratio_5_50_95'][0], 2), '-', 'computed', f'{F}: platform shake after over before, one cylinder cut at full ahead, 5th percentile over {DRAWS} drawn ships and 14 cylinders; sideways, up and down and thrust only')
    param('feel.ratio_high', r3(f0['ratio_5_50_95'][2], 2), '-', 'computed', f'{F}: the same, 95th percentile')
    param('feel.once_a_turn', r3(out['states'][0]['once_a_turn_peak_m_s2_weighted_5_50_95'][1], 2), 'm/s2', 'computed', f'{F}: once-a-turn motion of the platform, peak, weighted, middle case; half of us feel 0.015')
