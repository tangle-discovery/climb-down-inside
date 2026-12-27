#!/usr/bin/env python3
"""Is the crankshaft strong enough, and will the journal slip in the web?  IACS UR M53 Rev.6 (2025), semi-built, no overlap.

1. Bending of one throw between its two main bearings from the connecting-rod force over a turn.
2. Torsion: all orders added in time in the worst section, from analysis/torsion.py.
3. Stress concentration in the crankpin fillet, fatigue strength of the steel, acceptability factor Q (the rule wants 1.15).
4. The shrink fit: least and greatest oversize, pressure, and the torque it holds against the greatest torque it sees.
The same sum is done for the 12-cylinder engine at its own rating, because that one is known to run.

Steel, fillet radius and shrink length are not on file: they are assumed, and the script shows what each one does to Q.
Hand check: a pressed ring at first yield holds p = s_y (1 - q^2) / 2, and torque = mu p pi D^2 L / 2."""
import json
import numpy as np
import torsion as t
from common import Engine, cycle, kin, write, param, two_or_more, r3, ROOT, HOME

e = Engine()
r, l, A = e('geometry.stroke') / 2, e('geometry.rod_length'), np.pi / 4 * e('geometry.bore') ** 2
D, DG, W, B, dH = (1e3 * e(k) for k in ('geometry.crankpin_diameter', 'geometry.main_journal_diameter', 'crank.web_thickness', 'crank.web_width_at_pin', 'crank.pin_bore'))
E_ = 2 * r * 1e3 / 2
STEEL, YIELD, FILLET, RECESS, K, MU, EM = 600.0, 320.0, 50.0, 0.0, 1.05, 0.2, 2.06e5      # assumed: N/mm2, N/mm2, mm, mm; the rule's K for continuous grain flow and its largest friction


def scf(R=FILLET, TH=RECESS):
    """UR M53.3.2: bending and torsion concentration at the crankpin fillet."""
    s = max(((D + DG) / 2 - E_) / D, -0.5); w = min(W, W - (TH - R) if TH > R else W) / D; b, q, dh, th = B / D, R / D, dH / D, TH / D
    fsw = (-4.1883 + 29.2004 * w - 77.5925 * w ** 2 + 91.9454 * w ** 3 - 40.0416 * w ** 4 + (1 - s) * (9.5440 - 58.3480 * w + 159.3415 * w ** 2 - 192.5846 * w ** 3 + 85.2916 * w ** 4)
           + (1 - s) ** 2 * (-3.8399 + 25.0444 * w - 70.5571 * w ** 2 + 87.0328 * w ** 3 - 39.1832 * w ** 4))
    rec = max(1.0, 1 + th * (1.8 + 3.2 * s)) if th else 1.0
    aB = 2.6914 * fsw * 2.1790 * w ** 0.7171 * (0.6840 - 0.0077 * b + 0.1473 * b * b) * 0.2081 * q ** -0.5231 * 0.9993 * (0.9978 + 0.3145 * dh - 1.5241 * dh ** 2 + 2.4147 * dh ** 3) * rec
    aT = 0.8 * q ** (-0.322 + 0.1015 * (1 - s)) * (7.8955 - 10.654 * b + 5.3482 * b * b - 0.857 * b ** 3) * w ** -0.145
    return aB, aT, {'s': s, 'w': w, 'b': b, 'r': q, 'dH': dh}


def bending(load, rpm, firing=True):
    """Nominal alternating bending stress in the web, N/mm2."""
    c = cycle(e, load); th = np.arange(len(c['p'])) * 2 * np.pi / len(c['p']); w = rpm * np.pi / 30
    x, dx, d2x, tan, q = kin(r, l, th); F = (c['p' if firing else 'p_cut'] - c['p_scav']) * 1e5 * A + e('masses.reciprocating') * (9.80665 - w * w * d2x)
    FR = F * np.cos(th) - F * tan * np.sin(th); N = (FR.max() - FR.min()) / 2
    L1 = (e('geometry.pitch') - e('crank.pin_length') - W / 1e3) / 2
    return 0.8 * (N / 2 * L1) * 1e3 / (B * W * W / 6), {'rod force radial max kN': FR.max() / 1e3, 'min kN': FR.min() / 1e3, 'web arm m': L1}


def fatigue(sB=STEEL, R=FILLET, k=K): return k * (0.42 * sB + 39.3) * (0.264 + 1.073 * D ** -0.2 + (785 - sB) / 4900 + 196 / sB * np.sqrt(1 / R))


def acceptability(sb, tau_journal, sB=STEEL, R=FILLET, TH=RECESS, k=K, add=30.0):
    aB, aT, _ = scf(R, TH); tau = tau_journal * DG ** 3 / D ** 3 / (1 - (dH / D) ** 4)
    v = np.sqrt((aB * sb + add) ** 2 + 3 * (aT * tau) ** 2); return fatigue(sB, R, k) / v, v


def section_torque(sys, order, rpm, zc, cut=()):
    """Mean plus alternating torque in every crank section, N m, and the alternating part."""
    Q = t.respond(sys, order, rpm, e('rating.speed'), zc, cut)[0]; load = t.load_of(rpm, e('rating.speed'), len(sys[3]), cut)
    on, off = (t.torque_harmonics(load, rpm, f)[0].real for f in (True, False)); T = np.zeros(len(sys[0]))
    for c, i in enumerate(sys[3]): T[i] = off if c + 1 in cut else on
    mean = T[::-1].cumsum()[::-1][1:]; nk = len(sys[1]) - 1; nl = sys[5]
    return mean[nl:nk] + Q[nl:nk], Q[nl:nk]


if __name__ == '__main__':
    two_or_more('The crankshaft sum with a cylinder cut')
    J = json.loads((ROOT / 'analysis/torsion.json').read_text()); f = J['fit_on_12_cylinders']; zc = J['ninth_order_12']['internal_damping_ratio_fitted'] if HOME else e('shaft.internal_loss')
    N, gap = e('geometry.cylinders'), e('geometry.gear_after_cyl'); rated = e('rating.speed')
    base = dict(prop=e('shaft.propeller_inertia_wet'), fly=e('shaft.flywheel_inertia'), gear=e('shaft.gear_inertia'), free=e('shaft.free_flange_inertia'), Jl=e('shaft.line_inertia'), nl=8)
    dm = dict(Ji=e('shaft.free_end_inertia') - e('shaft.free_flange_inertia'), Jo=e('shaft.damper_inertia'), k=e('shaft.damper_stiffness'), c=e('shaft.damper_damping'))
    ours = (t.chain(N, gap, e('shaft.throw_inertia'), e('shaft.throw_stiffness'), e('shaft.line_stiffness'), damper=dm, **base), e('running.firing_order'))
    twelve = (t.chain(12, 6, f['throw_inertia_kgm2'], f['throw_stiffness_Nm_rad'], f['line_stiffness_Nm_rad'], damper=t.DAMP12, **t.SHIP12), t.ORDER[12]) if HOME else None      # the sister is a sister of the parent engine only
    aB, aT, dims = scf(); sb, info = bending(1.0, rated); WP = np.pi / 16 * (DG / 1e3) ** 3
    speeds = np.arange(50, 1.03 * rated + .1, 2.0)
    reach = speeds[speeds <= rated * np.sqrt((N - 1) / N) + .5]                  # the rest cannot turn the propeller faster with one cut
    def worst(sys, order, cut=()): return max((section_torque(sys, order, n, zc, cut)[1].max(), n) for n in (reach if cut else speeds))
    rows = {}
    for name, (sy, od), cuts in (('all cylinders firing', ours, [()]), ('one cylinder cut, worst of all', ours, [(k,) for k in range(1, N + 1)]), ('12-cylinder engine (LEE2009), all firing', twelve, [()]))[:3 if HOME else 2]:
        q, n, c = max((*worst(sy, od, c), c) for c in cuts); tau = q / WP / 1e6; Q, v = acceptability(sb, tau)
        rows[name] = {'nominal_torsion_MPa': tau, 'at_rpm': n, 'cut': list(c), 'equivalent_stress_MPa': v, 'Q': Q}
    # what the assumed numbers do
    tau = rows['all cylinders firing']['nominal_torsion_MPa']
    sens = {f'{k}': acceptability(sb, tau, **kw)[0] for k, kw in {'steel 560': dict(sB=560.), 'steel 700': dict(sB=700.), 'fillet 35 mm': dict(R=35.), 'fillet 70 mm': dict(R=70.), 'free-form forging, K = 1.0': dict(k=1.0), 'recess 30 mm': dict(TH=30.), 'no allowance for axial vibration (10 instead of 30)': dict(add=10.)}.items()}
    # shrink fit
    DS, LS, DA = DG, W, 2e3 * e('crank.web_radius'); qa = DS / DA; Mmax = max(section_torque(*ours, n, zc)[0].max() for n in speeds); Mcut = max(section_torque(*ours, n, zc, (k,))[0].max() for n in reach for k in range(1, N + 1))
    zmin_y = YIELD * DS / EM; zmin_t = 4000 / (MU * np.pi) * 2 * Mmax / (EM * DS * LS) / (1 - qa * qa); zmax = DS * (YIELD / EM + 0.8e-3)
    slip = lambda p: MU * p * 1e6 * np.pi * (DS / 1e3) ** 2 * (LS / 1e3) / 2
    # ring part yielded to radius c (Tresca, no hardening): oversize and pressure move together
    c = np.linspace(DS / 2, DA / 2, 4000); p = YIELD * (np.log(2 * c / DS) + (1 - (2 * c / DA) ** 2) / 2); z = YIELD / EM * 4 * c ** 2 / DS
    zz = (max(zmin_y, zmin_t), zmax); pp = np.interp(zz, z, p); first = YIELD * (1 - qa * qa) / 2
    fit = {'greatest_torque_all_firing_MNm': Mmax / 1e6, 'greatest_torque_one_cut_MNm': Mcut / 1e6, 'least_oversize_mm': zz[0], 'set_by': 'torque' if zmin_t > zmin_y else 'web yield', 'least_above_greatest': bool(zz[0] > zmax), 'note': 'where the least the torque asks for passes the most the web may bear, the assumed yield, friction or shrink length must be better in the real shaft', 'greatest_oversize_mm': zmax,
           'pressure_MPa': pp, 'pressure_at_first_yield_MPa': first, 'slip_torque_MNm': [slip(q) / 1e6 for q in pp], 'margin_against_slip': [slip(q) / Mmax for q in pp], 'margin_one_cut': [slip(q) / Mcut for q in pp],
           'rule_wants': 2.0, 'why_less_than_2': 'UR M53 sizes the oversize for twice the torque in a web that stays elastic; here the inner part of the web yields, so the same oversize grips a little less',
           'hand_first_yield_slip_MNm': slip(first) / 1e6, 'heat_the_web_by_K': zmax / (12e-6 * DS)}
    z600 = DS / 600; p600 = float(np.interp(z600, z, p)) if z600 > z[0] else first * z600 / z[0]
    fit['if_oversize_is_1_600_of_diameter'] = {'oversize_mm': z600, 'pressure_MPa': p600, 'margin_against_slip': slip(p600) / Mmax, 'margin_one_cut': slip(p600) / Mcut, 'src': 'HUDSON2007: about 1/600 on modern semi-built shafts, one man\'s round number; a sensitivity, not a correction'}
    out = {'rule': 'IACS UR M53 Rev.6', 'dimensions': dims, 'concentration': {'bending': aB, 'torsion': aT}, 'nominal_bending_MPa': sb, 'bending': info, 'fatigue_strength_MPa': fatigue(), 'cases': rows, 'required_Q': 1.15,
           'assumed': {'tensile strength': STEEL, 'web yield': YIELD, 'fillet radius mm': FILLET, 'K': K, 'friction': MU, 'shrink diameter mm': DS, 'shrink length mm': LS}, 'Q_if': sens, 'shrink_fit': fit}
    write('crankshaft.json', out)
    print(f'concentration: bending {aB:.2f}, torsion {aT:.2f}; nominal web bending {sb:.1f} N/mm2; fatigue strength {fatigue():.0f} N/mm2')
    for k, v in rows.items(): print(f"  {k}: torsion {v['nominal_torsion_MPa']:.1f} N/mm2 at {v['at_rpm']:.0f} rpm, equivalent {v['equivalent_stress_MPa']:.0f}, Q = {v['Q']:.2f} (rule wants 1.15)")
    print('  Q if:', {k: round(float(v), 2) for k, v in sens.items()})
    print(f"shrink fit: oversize {zz[0]:.2f} to {zmax:.2f} mm (set by {fit['set_by']}), holds {fit['slip_torque_MNm'][0]:.1f} to {fit['slip_torque_MNm'][1]:.1f} MN m against {Mmax / 1e6:.1f} (one cut {Mcut / 1e6:.1f}): margin {fit['margin_against_slip'][0]:.2f} to {fit['margin_against_slip'][1]:.2f}; the rule aims at 2, the web yields; at 1/600 of the diameter {fit['if_oversize_is_1_600_of_diameter']['margin_against_slip']:.2f}; heat the web {fit['heat_the_web_by_K']:.0f} K to assemble")
    F = 'analysis/crankshaft.py'
    param('crankshaft.acceptability', r3(rows['all cylinders firing']['Q']), '-', 'computed', f'{F}: IACS UR M53, rule wants 1.15; steel 600 N/mm2 and 50 mm fillet assumed')
    param('crankshaft.slip_margin', r3(fit['margin_against_slip'][0]), '-', 'computed', f'{F}: at the least oversize UR M53 allows, friction 0.2 assumed; the rule aims at 2 with an elastic web, and here the bore of the web yields')
