#!/usr/bin/env python3
"""The page's shaking (page/src/physics/shake.js) against the Python it was written from, on the same computed pressures, and what cutting each cylinder does.

1. Six running states, same pressures into both: stress in crank and line, free moments, guide moments. Pass line 2 %.
2. Each cylinder cut in turn at the fastest speed thirteen can hold: shaft line, crank speed swing, platform. The platform is given as a
   band over the frame frequency, because no ship's value is published.
3. Which cylinder is kindest to lose?"""
import json, subprocess, sys
import numpy as np
from common import Engine, cycle, write, two_or_more, ROOT
import torsion as t, forces as F

e = Engine(); N, rated, order = e('geometry.cylinders'), e('rating.speed'), e('running.firing_order')
RUN = """import { shake, twist } from '%s'; import fs from 'fs'; const j = JSON.parse(fs.readFileSync(0)); const out = [];
for (const c of j.cases) { const t0 = performance.now(), o = shake(j.engine, c.cycle, c.opt); out.push({ ms: performance.now() - t0, crank: o.torsion.crank_alt_MPa, line: o.torsion.line_alt_MPa, line_order: o.torsion.line_order, line_order_MPa: o.torsion.line_order_MPa, M1V: o.free_moments.M1V, M1H: o.free_moments.M1H, M2V: o.free_moments.M2V,
  X3: o.guide_moments.X[2].amp, X1: o.guide_moments.X[0].amp, T1: o.torque.harmonics[0].amp, guide: o.peaks.side_N, mean: o.torque.mean, rms: o.rms_mm_s, sway: o.platform.sway.rms_mm_s, strongest: o.platform.sway.strongest, heave: o.platform.heave.rms_mm_s, surge: o.platform.surge.rms_mm_s, felt: o.platform.comfort, swing: o.swing, band: o.platform_band, certain: o.certain, tw: { masses: o.twist.masses, mean: o.twist.mean_deg, osc: Array.from({ length: 36 }, (_, i) => twist(j.engine, { ...c.opt, cycle: c.cycle, theta: 10 * i }).osc_deg) }, notes: o.notes, healthy: o.healthy && { sway: o.healthy.platform.sway.rms_mm_s, rms: o.healthy.rms_mm_s } }); }
console.log(JSON.stringify(out));""" % (ROOT / 'page/src/physics/shake.js').as_uri()


def js(cases):
    r = subprocess.run(['node', '--input-type=module', '-e', RUN], input=json.dumps({'engine': e.d, 'cases': cases}), capture_output=True, text=True)
    if r.returncode: sys.exit(r.stderr[-1500:])
    return json.loads(r.stdout)


def state(load, rpm, cut=()):
    c = cycle(e, load); return {'cycle': {'theta': c['theta'].tolist(), 'p': c['p'].tolist(), 'p_scav': c['p_scav'], 'motored': {'p': c['p_cut'].tolist()}}, 'opt': {'rpm': rpm, 'load': load, 'cut': list(cut)}}


def shaft():
    """The chain of masses out of engine.json, as shake.js builds it."""
    ff = e('shaft.free_flange_inertia'); base = dict(prop=e('shaft.propeller_inertia_wet'), fly=e('shaft.flywheel_inertia'), gear=e('shaft.gear_inertia'), free=ff, Jl=e('shaft.line_inertia'), nl=8)
    dm = dict(Ji=e('shaft.free_end_inertia') - ff, Jo=e('shaft.damper_inertia'), k=e('shaft.damper_stiffness'), c=e('shaft.damper_damping'))
    return t.chain(N, e('geometry.gear_after_cyl'), e('shaft.throw_inertia'), e('shaft.throw_stiffness'), e('shaft.line_stiffness'), damper=dm, **base)


def python(load, rpm, cut=()):
    s, zc = shaft(), e('shaft.internal_loss')
    old = t.load_of; t.load_of = lambda *a, **k: load
    try: Q = t.respond(s, order, rpm, rated, zc, cut)[0]
    finally: t.load_of = old
    m = F.moments(rpm, load, order, cut, mu=e('masses.crank_unbalance')); on = F.case(load, rpm)[0]
    return {'crank': Q[8:-1].max() / t.WP / 1e6, 'line': Q[:8].max() / (np.pi / 16 * e('shaft.line_diameter') ** 3) / 1e6, 'M1V': m['M1V'], 'M1H': m['M1H'], 'M2V': m['M2V'], 'X3': m['X'][2], 'X1': m['X'][0], 'guide': np.abs(on['side']).max()}


if __name__ == '__main__':
    two_or_more('The comparison of page and Python')
    reach, mid = rated * np.sqrt((N - 1) / N), (N + 1) // 2
    st = [(1.0, rated, ()), (1.0, reach, (N,)), (1.0, reach, (mid,)), (0.5, rated * .5 ** (1 / 3), (min(3, N),)), (0.25, rated * .25 ** (1 / 3), ()), (0.1, rated * .1 ** (1 / 3), (N - 1,))]
    got = js([state(*q) for q in st]); rows, worst = [], 0
    for q, g in zip(st, got):
        p = python(*q); nil = 1e-6 * p['guide'] * e('geometry.length'); r = {k: {'python': float(v), 'page': g[k], 'off_pct': 100 * (g[k] - v) / max(abs(v), nil)} for k, v in p.items()}      # nil: six cylinders balance some moments to nothing, and nothing divided by nothing is not a miss; rows.append({'load': q[0], 'rpm': q[1], 'cut': list(q[2]), 'compare': r})
        w = max(r, key=lambda k: abs(r[k]['off_pct'])); worst = max(worst, abs(r[w]['off_pct']))
        print(f"load {q[0]:.0%} {q[1]:.0f} rpm cut {list(q[2])}: line {p['line']:.1f} / {g['line']:.1f}, crank {p['crank']:.1f} / {g['crank']:.1f} N/mm2; furthest apart {w} {r[w]['off_pct']:+.2f} %; {g['ms']:.0f} ms")
    print(f'python and page agree within {worst:.2f} % on everything compared (pass line 2)')
    pg = t.page_twist(shaft(), e('shaft.internal_loss'), e('shaft.line_diameter'), e('shaft.line_stiffness')); off = []                   # the live twist against the table torsion.py writes
    ld = [q for q in pg['cases'] if q['load'] == 1.0]; live = js([state(1.0, q['rpm'], q['cut']) for q in ld])
    for q, g in zip(ld, live):
        a, b = np.array(q['osc_deg']).T, np.array(g['tw']['osc']); d = 100 * np.abs(a - b).max() / np.abs(a).max(); m = 100 * np.abs(np.array(q['mean_deg']) - np.array(g['tw']['mean'])).max() / np.abs(q['mean_deg']).max(); off += [d, m]
        print(f"  twist, cut {q['cut']}: table and page.twist() differ by {d:.2f} % of the largest swing, {m:.2f} % of the wind-up; masses in the same order: {g['tw']['masses'] == pg['masses']}")
    each = js([state(1.0, reach, (c,)) for c in range(1, N + 1)]); tab = []
    for c, g in zip(range(1, N + 1), each): tab.append({'cylinder': c, 'line_MPa': g['line'], 'line_order': g['line_order'], 'crank_MPa': g['crank'], 'swing': g['swing'], 'platform_ratio': g['band']['ratio'], 'platform_ratio_at_test_bed_frequency': g['band']['here'], 'platform_mm_s': g['sway'], 'healthy_mm_s': g['healthy']['sway'], 'certain': g['certain'], 'felt': g['felt'], 'notes': g['notes']})
    for r in tab: print(f"  cyl {r['cylinder']:2d}: line {r['line_MPa']:.1f} (order {r['line_order']}), crank speed +/-{r['swing']['speed_pct']:.1f} % ({r['swing']['band']['speed_pct'][0]:.1f} to {r['swing']['band']['speed_pct'][1]:.1f}), platform x{r['platform_ratio'][0]:.2f} to x{r['platform_ratio'][1]:.2f}, {r['healthy_mm_s']:.1f} -> {r['platform_mm_s']:.1f} mm/s at the test bed's frequency")
    h = {k: v for k, v in got[0].items() if k != 'ms'}; print(f'healthy at {rated:.0f}:', h['notes'], h['felt'], 'surge', round(h['surge'], 2), 'heave', round(h['heave'], 2)); print(each[mid - 1]['certain'])
    write('shake.json', {'pass_line_pct': 2.0, 'worst_pct': worst, 'twist_worst_pct': max(off), 'states': rows, 'cut_each_at_rpm': reach, 'each_cylinder_cut': tab, 'healthy_full_load': h,
                         'platform_ratio_all_cylinders': [min(r['platform_ratio'][0] for r in tab), max(r['platform_ratio'][1] for r in tab)]})
