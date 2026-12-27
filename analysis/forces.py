#!/usr/bin/env python3
"""Every bearing load in the running gear, crank degree by crank degree, and what shakes the ship: free moments and guide-force moments.

1. One cylinder: gas, inertia and weight give the rod load, the sideways push on the guide, crankpin load, torque.
2. Bearing pressures on projected area, and how light the crosshead ever gets: that lightness is the only moment oil can get in.
3. The crosshead at top centre when the firing pressure falls with load, and when it is held up (Dragsted 2013, MAN May 2014).
4. Main bearings: each carries half of its two throws (statically determinate, as class rules assume).
5. Free forces and moments of the moving masses, orders 1 and 2, all cylinders firing and one cut: the same number.
6. Guide-force moments H (rocking) and X (twisting), order by order, all firing and one cut.
7. Outside check: the same vector sums against the X-moments MAN prints for the K90ME9 with 6 to 12 cylinders.
Hand check: force on the crown 145 bar x pi/4 x 0.96^2 = 10.5 MN; inertia at top centre m r w^2 (1 + r/l) = 3.65 MN at 102 rpm."""
import numpy as np
from common import Engine, stations, cycle, kin, harmonics, write, param, r3, G0

e = Engine(); R, L = e('geometry.stroke') / 2, e('geometry.rod_length'); A = np.pi / 4 * e('geometry.bore') ** 2
MREC, MROD, SH = e('masses.reciprocating'), e('masses.connecting_rod'), e('masses.conrod_rotating_share'); MROT = SH * MROD
RHO = 7850.0; N = e('geometry.cylinders'); RATED = e('rating.speed')


def throw_unbalance():
    """Two webs and the pin, kg at crank radius, from the measured outline (analysis/torsion.py does the integral)."""
    from torsion import throw_from_geometry
    q = throw_from_geometry(); return q['unbalance_at_crank_radius'], q['mass_throw']


def cylinder(p, ps, rpm):
    """Forces on one cylinder over a turn, N, from pressure in bar abs. Down is plus; side is toward the exhaust side when the rod leans that way."""
    n = len(p); th = np.arange(n) * 2 * np.pi / n; w = rpm * np.pi / 30; x, dx, d2x, tan, cos = kin(R, L, th)
    gas = (p - ps) * 1e5 * A; ma = MREC * w * w * d2x
    F = gas + MREC * G0 - ma                                                   # along the cylinder, on the crankpin side
    mup = MREC - (1 - SH) * MROD; Fx = gas + mup * (G0 - w * w * d2x)          # on the crosshead shell: only what sits above it moves it
    side = F * tan; rod = F / cos
    cx, cy = side + 0 * th, F                                                  # rod force on the crankpin: sideways and down
    c, s = np.cos(th), np.sin(th); FR, FT = F * c - side * s, F * dx / R       # toward the shaft, and turning it
    FRc = FR - MROT * R * w * w                                                # rod's rotating end pulls outward
    pin_h, pin_v = side + MROT * R * w * w * s, F - MROT * R * w * w * c       # crankpin load in ship's axes, down plus
    return dict(th=np.degrees(th), gas=gas, inertia=-ma, crosshead=Fx / cos, axial=F, side=side, rod=rod, pin=np.hypot(FRc, FT), pin_h=pin_h, pin_v=pin_v, torque=F * dx)


def case(load, rpm=None, key='p', **kw):
    c = cycle(e, load, **kw); return cylinder(c[key], c['p_scav'], rpm or RATED * load ** (1 / 3)), c


AREA = {'crosshead': e('geometry.crosshead_pin_diameter') * e('crosshead.pin_center_length'), 'crankpin': e('geometry.crankpin_diameter') * e('con_rod.big_end_thickness'),
        'main': e('geometry.main_journal_diameter') * e('geometry.main_bearing_shell_width'), 'shoe': 2 * (e('crosshead.shoe_x_out') - e('crosshead.shoe_x_in')) * e('crosshead.shoe_height')}


def phases(order): f = np.empty(N); f[np.array(order) - 1] = np.arange(N) / N; return f


def main_bearings(load, rpm, mthrow, cut=()):
    """Peak load of every main bearing, N: half of each neighbour's crankpin load, throw weight and pull of the unbalance."""
    on, _ = case(load, rpm); off, _ = case(load, rpm, 'p_cut'); n = len(on['th']); f = phases(e('running.firing_order')); gap = e('geometry.gear_after_cyl'); w = rpm * np.pi / 30
    B = np.zeros((N + 2, n, 2)); t = np.radians(on['th']); mu, mt = mthrow
    for k in range(N):
        q = off if k + 1 in cut else on; sft = int(round(f[k] * n)); g = k + (1 if k >= gap else 0)
        h = np.roll(q['pin_h'] + mu * R * w * w * np.sin(t), sft); v = np.roll(q['pin_v'] - mu * R * w * w * np.cos(t), sft) + (mt + MROT) * G0
        for b in (g, g + 1): B[b, :, 0] += h / 2; B[b, :, 1] += v / 2
    m = np.hypot(B[..., 0], B[..., 1]); return m.max(1), B[..., 1].min(1)


def moments(rpm, load, order, cut=(), mu=None, H=12):
    """Free moments of orders 1 and 2 and guide-force moments per order, N m, about the middle of the engine."""
    w = rpm * np.pi / 30; f = phases(order); x, _ = stations(e); x = x - (x[0] + x[-1]) / 2; mrot = MROT + mu; ph = lambda n: np.exp(-2j * np.pi * n * f)
    on, off = case(load, rpm)[0], case(load, rpm, 'p_cut')[0]; q = {}
    q['F1V'], q['F1H'], q['F2V'] = abs((MREC + mrot) * R * w * w * ph(1).sum()), abs(mrot * R * w * w * ph(1).sum()), abs(MREC * R * w * w * R / L * ph(2).sum())
    q['M1V'], q['M1H'], q['M2V'] = abs((MREC + mrot) * R * w * w * (x * ph(1)).sum()), abs(mrot * R * w * w * (x * ph(1)).sum()), abs(MREC * R * w * w * R / L * (x * ph(2)).sum())
    Zon, Zoff = harmonics(on['side'], H), harmonics(off['side'], H); Ton, Toff = harmonics(on['torque'], H), harmonics(off['torque'], H); X, HH = [], []
    for n in range(1, H + 1):
        z = np.array([(Zoff if k + 1 in cut else Zon)[n] for k in range(N)]) * ph(n); t = np.array([(Toff if k + 1 in cut else Ton)[n] for k in range(N)]) * ph(n)
        X.append(abs((z * x).sum())); HH.append(abs(t.sum()))                  # X twists about the vertical: push times distance along the engine. H rocks: the torque's own reaction
    q['X'], q['H'] = X, HH; q['one_cylinder_side_force'] = np.abs(Zon[1:]); return q


K90 = {'src': 'K90ME9 project guide, external forces table at 84 rpm (PDF p290)', 'order': {6: '1-5-3-4-2-6', 7: '1-7-2-5-4-3-6', 9: '1-6-7-3-5-8-2-4-9', 12: '1-8-12-4-2-9-10-5-3-7-11-6'},
       'X_kNm': {3: {6: 1209, 7: 1322, 9: 2402, 12: 4269}, 4: {6: 1185, 7: 3368, 9: 1706, 12: 2370}, 5: {7: 301, 9: 1494}, 7: {9: 128}, 8: {6: 243, 9: 65, 12: 486}}}


def k90_check():
    """If our sums are right, the printed moment divided by the sum is one and the same force per cylinder for every engine length."""
    out = {}
    for n, row in K90['X_kNm'].items():
        got = {}
        for Nk, v in row.items():
            o = np.array([int(a) for a in K90['order'][Nk].split('-')]); x = np.arange(Nk, dtype=float); x -= x.mean()              # evenly spaced; the 12's chain bay moves only order 3
            s = abs((x[o - 1] * np.exp(-2j * np.pi * n * np.arange(Nk) / Nk)).sum())
            if s > 0.3: got[Nk] = v / s
        out[n] = {'kNm_per_unit_sum': got, 'spread_pct': 100 * (max(got.values()) - min(got.values())) / np.mean(list(got.values())) if len(got) > 1 else None}
    return out


if __name__ == '__main__':
    mu, mt = throw_unbalance(); out = {'throw_unbalance_kg_at_crank_radius': mu, 'throw_mass_kg': mt, 'projected_area_m2': AREA}
    q, c = case(1.0); pk = {k: {'MN': np.abs(q[k]).max() / 1e6, 'at_deg': q['th'][np.abs(q[k]).argmax()]} for k in ('gas', 'inertia', 'axial', 'crosshead', 'side', 'rod', 'pin')}
    out['one_cylinder_full_load'] = pk; out['cycle'] = c['source']; T = q['torque']; out['mean_torque_total_MNm'] = T.mean() * N / 1e6; out['power_from_torque_MW'] = T.mean() * N * RATED * np.pi / 30 / 1e6
    ph = phases(e('running.firing_order')); tot = sum(np.roll(T, int(round(f * len(T)))) for f in ph); out['torque_one_cylinder_MNm'] = [T.min() / 1e6, T.max() / 1e6]; out['torque_all_MNm'] = [tot.min() / 1e6, tot.max() / 1e6]
    flips = np.where(np.diff(np.sign(q['side'])) != 0)[0]; out['guide_side_changes_at_deg'] = q['th'][flips]
    mb, low = main_bearings(1.0, RATED, (mu, mt)); mbc = np.max([main_bearings(1.0, RATED, (mu, mt), (k,))[0] for k in sorted({k for k in (1, 4, 7, 10, 14, N) if k <= N})], 0)
    out['main_bearings_peak_MN'] = mb / 1e6; out['main_bearing_worst'] = {'no': int(mb.argmax()) + 1, 'MN': mb.max() / 1e6, 'one_cut_MN': mbc.max() / 1e6, 'least_vertical_MN': low.min() / 1e6}
    out['pressure_MPa'] = {'crosshead': pk['crosshead']['MN'] / AREA['crosshead'], 'crankpin': pk['pin']['MN'] / AREA['crankpin'], 'main': mb.max() / 1e6 / AREA['main'], 'shoe': pk['side']['MN'] / AREA['shoe']}
    # crosshead: how light does it get?
    rows = []
    for ld in (0.1, 0.25, 0.4, 0.5, 0.75, 1.0):
        for key in ('p', 'p_cut'):
            y, _ = case(ld, key=key); ax = y['crosshead']; need = ax.min() / AREA['crosshead'] / 1e6              # below zero the rod pulls the pin up
            rows.append({'load': ld, 'rpm': RATED * ld ** (1 / 3), 'cylinder': 'firing' if key == 'p' else 'cut', 'peak_MPa': np.abs(ax).max() / AREA['crosshead'] / 1e6, 'least_MPa': need, 'least_at_deg': y['th'][ax.argmin()], 'unloaded_from_to_deg': [float(y['th'][ax < 0].min()), float(y['th'][ax < 0].max())] if (ax < 0).any() else None, 'degrees_below_oil_1.1_MPa': 360 * float((ax < 1.1e6 * AREA['crosshead']).mean()), 'degrees_below_oil_0.54_MPa': 360 * float((ax < 0.54e6 * AREA['crosshead']).mean())})
    out['crosshead'] = {'swing_deg': 2 * np.degrees(np.arcsin(R / L)), 'by_load': rows}
    # top centre, pressure falling with load against pressure held up
    full = cycle(e, 1.0); tdc = []
    for rpm in [round(RATED * q / 102) for q in (102, 95, 80, 65, 50)]:
        ld = max(0.1, (rpm / RATED) ** 3); own, _ = case(ld, rpm); held = cylinder(full['p'], full['p_scav'], rpm); w = rpm * np.pi / 30
        tdc.append({'rpm': rpm, 'load': ld, 'relief_by_inertia_at_top_MN': (MREC - (1 - SH) * MROD) * R * w * w * (1 + R / L) / 1e6, 'own_pressure': {'at_top_MN': own['crosshead'][0] / 1e6, 'peak_MN': own['crosshead'].max() / 1e6}, 'full_pressure_held': {'at_top_MN': held['crosshead'][0] / 1e6, 'peak_MN': held['crosshead'].max() / 1e6}})
    out['crosshead_at_top_centre'] = tdc
    o = e('running.firing_order'); h = moments(RATED, 1.0, o, mu=mu); cuts = {k: moments(RATED, 1.0, o, (k,), mu) for k in range(1, N + 1)}
    out['moments_kNm'] = {'all_firing': {k: (np.array(v) / 1e3 if k in ('X', 'H') else v / 1e3) for k, v in h.items()}, 'one_cut_largest_of_14': {k: (np.max([np.array(c_[k]) for c_ in cuts.values()], 0) / 1e3) for k in ('M1V', 'M1H', 'M2V', 'X', 'H')},
                          'inertia_moments_change_when_cut_pct': float(max(abs(cuts[k][m] / h[m] - 1) for k in cuts for m in ('M1V', 'M1H', 'M2V')) * 100)}
    out['check_K90ME9'] = {'src': K90['src'], 'orders': k90_check()}
    write('forces.json', out); m = out['moments_kNm']; P = out['pressure_MPa']; W = out['main_bearing_worst']
    print(f"gas {pk['gas']['MN']:.2f} MN at {pk['gas']['at_deg']:.0f} deg, inertia {pk['inertia']['MN']:.2f}, crosshead shell {pk['crosshead']['MN']:.2f}, rod {pk['rod']['MN']:.2f}, guide {pk['side']['MN']:.2f} at {pk['side']['at_deg']:.0f}, crankpin {pk['pin']['MN']:.2f}, worst main bearing no. {W['no']} {W['MN']:.2f} (one cut {W['one_cut_MN']:.2f})")
    print(f"pressures N/mm2: crosshead {P['crosshead']:.1f}, crankpin {P['crankpin']:.1f}, main {P['main']:.1f}, shoe {P['shoe']:.2f}; torque all {out['torque_all_MNm'][0]:.1f} to {out['torque_all_MNm'][1]:.1f} MN m, mean {out['mean_torque_total_MNm']:.2f} = {out['power_from_torque_MW']:.1f} MW indicated; guide changes side at {np.round(out['guide_side_changes_at_deg'])}")
    for r_ in rows: print(f"  crosshead {r_['load']:.0%} {r_['cylinder']:6s} peak {r_['peak_MPa']:.1f}, least {r_['least_MPa']:.2f} N/mm2 at {r_['least_at_deg']:.0f} deg; under 11 bar oil {r_['degrees_below_oil_1.1_MPa']:.0f} deg, under 5.4 bar {r_['degrees_below_oil_0.54_MPa']:.0f} deg")
    for t in tdc: print(f"  {t['rpm']} rpm: at top own {t['own_pressure']['at_top_MN']:.2f} (peak {t['own_pressure']['peak_MN']:.2f}), held {t['full_pressure_held']['at_top_MN']:.2f} (peak {t['full_pressure_held']['peak_MN']:.2f}) MN")
    print('free moments kNm: ' + ', '.join(f'{k} {m["all_firing"][k]:.0f}' for k in ('M1V', 'M1H', 'M2V')) + f"; change when a cylinder is cut {m['inertia_moments_change_when_cut_pct']:.1e} %")
    print('X all', np.round(m['all_firing']['X']), '\nX one cut', np.round(m['one_cut_largest_of_14']['X']), '\nH all', np.round(m['all_firing']['H']), '\nH one cut', np.round(m['one_cut_largest_of_14']['H']))
    print('K90ME9, force per unit sum:', {n: ({a: round(b, 1) for a, b in v['kNm_per_unit_sum'].items()}, None if v['spread_pct'] is None else round(v['spread_pct'], 1)) for n, v in out['check_K90ME9']['orders'].items()})
    f = 'analysis/forces.py'
    for k, v, u in (('crosshead_pressure', P['crosshead'], 'MPa'), ('crankpin_pressure', P['crankpin'], 'MPa'), ('main_bearing_pressure', P['main'], 'MPa'), ('guide_force', pk['side']['MN'], 'MN'), ('moment_1st_vertical', m['all_firing']['M1V'], 'kNm'), ('moment_2nd_vertical', m['all_firing']['M2V'], 'kNm')): param('forces.' + k, r3(v), u, 'computed', f'{f}, full load')
