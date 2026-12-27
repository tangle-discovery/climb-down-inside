#!/usr/bin/env python3
"""Torsional vibration of the whole shaft: propeller, line, flywheel, crank throws, gear wheel, free-end damper.

1. Fit three numbers (throw inertia, throw stiffness, line stiffness) to three published numbers of the 12RT-flex96C-B:
   196.81 cpm for its whole shaft WITH damper, and 74.73 rad/s and 283,708 kg m2 for the two-node mode without (LEE2009, all calculated there).
2. Test, nothing left to tune: the other two calculated modes and all three MEASURED modes, then ninth-order stress against the
   paper's calculation and its one measured stress.
3. Check the fitted inertia and stiffness against the geometry of the throw.
4. Carry the throw to our engine and give it the shaft line of the ship it went into (shaft.line_length, scaled from the accident
   board's drawing of the Emma Maersk), not the short line of the 12-cylinder ship: natural frequencies by eigenvalue solve and by a Holzer table, critical speeds by order,
   stress over the speed range with all cylinders firing and with each cylinder cut in turn, against class limits.

Steps 1 and 2 are about the parent engine and its measured sister. For an engine made with tools/variant.py they stay on file as they were,
and the throw is the parent's, scaled. --hand-over prints the shaft's numbers for the engine at hand as JSON and changes no file: tools/variant.py
reads them once and writes them into its engine.json.

Hand check: a uniform chain of N equal throws, free at both ends, has a first mode at w = 2 sqrt(k/J) sin(pi/2N)."""
import json, sys
import numpy as np
from scipy.linalg import eigh
from scipy.optimize import brentq, least_squares
from common import Engine, stations, cycle, kin, harmonics, write, param, agree, from_parent, two_or_more, r3, HOME, G0

e = Engine()
r, l, d = e('geometry.stroke') / 2, e('geometry.rod_length'), e('geometry.main_journal_diameter')
WP = np.pi / 16 * d ** 3; CPM = 30 / np.pi; H = 24
P, BAY = e('geometry.pitch'), e('geometry.gear_bay')
ORDER = {11: [1, 6, 11, 4, 3, 7, 10, 2, 5, 9, 8], 12: [1, 9, 11, 4, 3, 8, 10, 6, 2, 7, 12, 5]}
SHIP12 = dict(prop=0.422e6, fly=e('shaft.flywheel_inertia'), gear=e('shaft.gear_inertia'), free=1500.0)      # LEE2009; the last three assumed
DAMP12 = dict(Ji=540.0, Jo=9760.0, k=57e6, c=240e3)                                                        # LEE2009 Table 3


def chain(N, gap, Jc, k, kl, prop, fly, gear, free, damper=None, Jl=0.0, nl=1):
    """Masses from the propeller forward; the shaft line has stiffness kl, inertia Jl and is cut into nl pieces.
    Returns J, K (between i and i+1), C in the damper, where the cylinders sit, names, nl."""
    kg = k * 2 * P / (P + BAY)
    J = [prop + Jl / 2 / nl] + [Jl / nl] * (nl - 1) + [fly + Jl / 2 / nl]; K = [kl * nl] * nl + [1.2 * k]; C = [0] * (nl + 1)
    cyl, name = [], ['propeller'] + ['line'] * (nl - 1) + ['flywheel']
    for c in range(1, N + 1):
        cyl.append(len(J)); name.append(f'cyl {c}'); J.append(Jc); K.append(kg if c == gap else 1.6 * k if c == N else k); C.append(0)
        if c == gap and c < N: name.append('gear wheel'); J.append(gear); K.append(kg); C.append(0)
    name.append('free end'); J.append(free + (damper['Ji'] if damper else 0))
    if damper: K.append(damper['k']); C.append(damper['c']); J.append(damper['Jo']); name.append('damper ring')
    n = len(J) - 1
    return np.array(J, float), np.array(K[:n], float), np.array(C[:n], float), np.array(cyl), name, nl


def lap(k):
    n = len(k) + 1; S = np.zeros((n, n), complex if np.iscomplexobj(k) else float)
    for i, q in enumerate(k): S[i, i] += q; S[i + 1, i + 1] += q; S[i, i + 1] -= q; S[i + 1, i] -= q
    return S


def modes(J, K):
    w2, V = eigh(lap(K), np.diag(J)); return np.sqrt(np.abs(w2)), V


def holzer(J, K, w):
    """The old way: twist the propeller by one radian, walk forward, see what torque is left over at the free end."""
    th, T = 1.0, 0.0
    for i in range(len(J)):
        T += J[i] * w * w * th
        if i < len(K): th -= T / K[i]
    return T


def holzer_roots(J, K, hi, n=4000):
    ws = np.linspace(0.5, hi, n); f = [holzer(J, K, w) for w in ws]
    return [brentq(lambda w: holzer(J, K, w), a, b, xtol=1e-10) for a, b, fa, fb in zip(ws, ws[1:], f, f[1:]) if fa * fb < 0]


# ---------- excitation ----------
LOADS = [0.1, 0.25, 0.35, 0.5, 0.75, 1.0]; _T = {}
def torque_harmonics(load, rpm, firing=True):
    """Complex harmonics of one cylinder's torque, N m, its own TDC at angle zero: gas, inertia, and the weight of the running gear."""
    if not _T:
        for q in list(LOADS):
            try: c = cycle(e, q)
            except SystemExit as no:
                if q >= 0.5: raise
                print('  no cycle:', no, '; torque below the next load up is held at that load'); LOADS.remove(q); continue
            n = len(c['p']); th = np.arange(n) * 2 * np.pi / n; dx = kin(r, l, th)[1]; A = np.pi / 4 * e('geometry.bore') ** 2
            _T[q] = [harmonics((np.asarray(p) - c['p_scav']) * 1e5 * A * dx, H) for p in (c['p'], c['p_cut'])]
            _T['source'] = c['source']
    i = 0 if firing else 1
    g = np.array([np.interp(load, LOADS, [_T[q][i][n].real for q in LOADS]) + 1j * np.interp(load, LOADS, [_T[q][i][n].imag for q in LOADS]) for n in range(H + 1)])
    w = rpm * np.pi / 30
    if 'inertia' not in _T: th = np.arange(720) * np.pi / 360; _, dx, d2x, _, _ = kin(r, l, th); _T['inertia'] = harmonics(-e('masses.reciprocating') * d2x * dx, H); hang = e('masses.crank_unbalance') + e('masses.conrod_rotating_share') * e('masses.connecting_rod'); _T['weight'] = harmonics(G0 * (e('masses.reciprocating') * dx + hang * r * np.sin(th)), H)
    return g + _T['inertia'] * w * w + _T['weight']


def load_of(rpm, rated, N, cut=()):
    """Load whose pressures each firing cylinder has when the propeller asks for torque as speed squared and the firing ones share what
    the cut ones leave. Torque counts, not power: thirteen cylinders at full pressure turn the propeller at 98.3 rpm."""
    return min(1.0 if cut else 1.05, ((rpm / rated) ** 2 * N / (N - len(cut))) ** 1.5)


def respond(sys, order, rpm, rated, zc, cut=(), H=H, prop_damp=2.2, line_loss=1.0):
    """Alternating torque in every shaft section, N m (half of max minus min over a turn), all orders added in time; then the
    motion of every mass, the torque of each order alone, and the torque of each order in a shaft too stiff to vibrate.
    With cylinders cut the others carry the propeller between them, up to full load each."""
    J, K, C, cyl, _, nl = sys; N = len(cyl); w = rpm * np.pi / 30; load = load_of(rpm, rated, N, cut)
    on, off = torque_harmonics(load, rpm), torque_harmonics(load, rpm, False)
    fire = np.empty(N); fire[np.array(order) - 1] = np.arange(N) * 2 * np.pi / N
    mean = sum((off if k + 1 in cut else on)[0].real for k in range(N))
    cprop = prop_damp * mean / w                                                    # slope of propeller torque with speed, square law plus a little
    n = np.arange(1, H + 1); q = n * w; i = np.arange(len(J)); a = np.arange(0, 360, 1.5) * np.pi / 180
    k = K * (1 + 2j * zc * np.where(np.arange(len(K)) < nl, line_loss, 1.0)) + 1j * q[:, None] * C                             # stiffness of every section at every order
    D = np.zeros((H, len(J), len(J)), complex); D[:, i, i] = -J * (q * q)[:, None]
    D[:, i[:-1], i[:-1]] += k; D[:, i[1:], i[1:]] += k; D[:, i[:-1], i[1:]] -= k; D[:, i[1:], i[:-1]] -= k; D[:, 0, 0] += 1j * q * cprop
    T = np.zeros((H, len(J)), complex)
    for c in range(N): T[:, cyl[c]] = (off if c + 1 in cut else on)[1:H + 1] * np.exp(-1j * n * fire[c])
    x = np.linalg.solve(D, T[..., None])[..., 0]; s = k * np.diff(x); Q = np.real(s.T @ np.exp(1j * np.outer(n, a)))
    pad = lambda y: np.vstack([np.zeros((1, y.shape[1]), y.dtype), y])                                                          # row n is order n
    rigid = np.abs(np.cumsum(T - J * T.sum(1, keepdims=True) / J.sum(), 1)[:, :-1])
    return (Q.max(1) - Q.min(1)) / 2, pad(x), pad(np.abs(s)), pad(rigid)


def limit_crank(lam, Ts=600.0, Y=350.0):
    """ClassNK Part D 8.2.1, two-stroke crankshaft, N/mm2: tau1 above 80% speed, tau2 = 2 tau1 below, material factors for the steel.
    Rule 8.1.2 asks for the stress "at each resonant critical", so it judges one order at a time. The sum of all orders is
    mostly gas torque that a rigid shaft would carry too; that belongs in the fatigue sum of UR M53 (analysis/crankshaft.py)."""
    f1, f2 = 1 + 2 / 3 * (Ts / 440 - 1), Y / 225; t1 = 45 - 29 * lam ** 2
    return f1 * t1, (f2 * 2 * t1 if lam <= 0.8 else f1 * t1)


def limit_line(lam, do, Ts=600.0, cK=1.0):
    """IACS UR M68.5: continuous and transient limits for an intermediate shaft, N/mm2, do in m."""
    c = (Ts + 160) / 18 * cK * (0.35 + 0.93 * (do * 1e3) ** -0.2) * np.where(lam < 0.9, 3 - 2 * lam ** 2, 1.38)
    return c, 1.7 * c / np.sqrt(cK)


def class_diameter(kW, rpm, Ts=600.0, k=1.0): return 100 * k * (kW / rpm * 560 / (Ts + 160)) ** (1 / 3) / 1e3


def throw_from_geometry():
    """Inertia of one throw about the shaft from the drawing, and stiffness from a textbook equivalent length."""
    rho, G = 7850.0, 81e9
    B, Rw, t = e('crank.web_width'), e('crank.web_radius'), e('crank.web_thickness'); dp, Lp = e('geometry.crankpin_diameter'), e('crank.pin_length')
    top_y, wp, yb = r + e('crank.web_top_above_pin'), e('crank.web_width_at_pin'), e('crank.relief_bottom')
    y = np.linspace(-Rw, top_y, 6001); up = np.clip((y - r) / (top_y - r), 0, 1)
    wd = np.where(y < 0, 2 * np.sqrt(np.clip(Rw ** 2 - y ** 2, 0, None)), np.where(y < r, B + (wp - B) * y / r, wp * np.sqrt(np.clip(1 - up ** 2, 0, None))))
    th = np.where(y < yb, t, t * np.clip(1 - 0.93 * (y - yb) / (top_y - yb), 0, 1))                            # outer face bevelled away above the relief, FD11 PDF 6 and 7
    dy = y[1] - y[0]; m = rho * (wd * th).sum() * dy; Jw = rho * ((wd * y * y + wd ** 3 / 12) * th).sum() * dy; mr = rho * (wd * th * y).sum() * dy
    db = e('crank.pin_bore'); pin = rho * np.pi / 4 * (dp ** 2 - db ** 2) * Lp; jr = rho * np.pi / 4 * d ** 2 * (P - 2 * t - Lp)
    mrod = e('masses.conrod_rotating_share') * e('masses.connecting_rod'); mrec = e('masses.reciprocating')
    parts = {'two webs': 2 * Jw, 'crankpin': pin * (r * r + (dp ** 2 + db ** 2) / 8), 'journal': jr * d * d / 8, 'rod, rotating part': mrod * r * r, 'half the reciprocating mass': 0.5 * mrec * r * r * (1 + (r / l) ** 2 / 4)}
    Ip = np.pi / 32 * d ** 4; Ipin = np.pi / 32 * (dp ** 4 - db ** 4); Iw = t * B ** 3 / 12                                # Carter's formula for a solid throw
    Le = (P - 2 * t - Lp + 0.8 * t) + 0.75 * Lp * Ip / Ipin + 1.5 * r * Ip / (t * B ** 3)
    return {'inertia': sum(parts.values()), 'parts': parts, 'mass_throw': 2 * m + pin + jr, 'unbalance_at_crank_radius': (2 * mr + pin * r) / r, 'carter_stiffness': G * Ip / Le, 'carter_length': Le}

NL, TAIL = 8, 10.0                                                                                          # the line is cut into eight pieces; the last ten metres are thicker
def line(L, do):
    """Stiffness and inertia of the shaft line: a 10 m propeller shaft 1.22 times thicker (UR M68.4), the rest at diameter do."""
    G, RHO, I, It = 81e9, 7850.0, np.pi / 32 * do ** 4, np.pi / 32 * (1.22 * do) ** 4; return G / ((L - TAIL) / I + TAIL / It), RHO * (I * (L - TAIL) + It * TAIL)


def our_shaft(Jc, kt):
    """Line, propeller and damper for the engine at hand: class diameter for its torque, propeller scaled with torque to the 5/3 from LEE2009,
    the maker's 12-cylinder damper resized to the same share of the crank's own first mode, the same tuning and the same loss."""
    N, rated = e('geometry.cylinders'), e('rating.speed'); kW = e('rating.power_per_cylinder') / 1e3 * N; dl = class_diameter(kW, rated); kl, Jl = line(e('shaft.line_length'), dl)
    base = dict(prop=0.422e6 * (kW / 68640 * 102 / rated) ** (5 / 3), fly=e('shaft.flywheel_inertia'), gear=e('shaft.gear_inertia'), free=e('shaft.free_flange_inertia'), Jl=Jl, nl=NL)
    s0 = chain(N, e('geometry.gear_after_cyl'), Jc, kt, kl, **base); w0, V0 = modes(s0[0], s0[1]); u = s0[1][:, None] * np.diff(V0, axis=0) ** 2; share = u[NL:].sum(0) / np.maximum(u.sum(0), 1e-300)
    j = next((i for i in range(1, len(w0)) if share[i] > .5), int(share[1:].argmax()) + 1); v = V0[:, j] / V0[-1, j]; Ieq = (s0[0] * v * v).sum()   # the lowest mode that twists the crank more than the line: the two-node one on the parent
    Jd = 9760 * Ieq / 283708; wd = w0[j] * np.sqrt(57e6 / 9760) / 74.73; return dl, kl, Jl, base, s0, w0, j, Ieq, dict(Ji=540.0 * Jd / 9760, Jo=Jd, k=Jd * wd ** 2, c=240e3 / (9760 * 76.42) * Jd * wd)


def hand_over(Jc, kt):
    """engine.json's share of the shaft: key -> (value, unit, src). Whoever writes the file is not this script."""
    dl, kl, Jl, base, _, _, _, _, dm = our_shaft(Jc, kt); F = 'analysis/torsion.py'
    return {'shaft.line_diameter': (r3(dl, 3), 'm', f'{F}: IACS UR M68.4 with 600 N/mm2 steel'),
            'shaft.line_stiffness': (r3(kl, 4), 'N m/rad', f"{F}: {e('shaft.line_length'):g} m of class minimum shaft, {dl * 1e3:.0f} mm, the last 10 m 1.22 times thicker"),
            'shaft.line_inertia': (r3(Jl, 4), 'kg m2', f'{F}: the same shaft as shaft.line_stiffness'),
            'shaft.propeller_inertia_wet': (r3(base['prop'], 4), 'kg m2', f'{F}: LEE2009 propeller scaled with torque to the 5/3'),
            'shaft.free_end_inertia': (r3(base['free'] + dm['Ji'], 4), 'kg m2', f'{F}: damper inner part {dm["Ji"]:.0f} kg m2 (540 on the 12-cylinder sister, LEE2009, resized with the ring) plus the free-end flange'),
            'shaft.damper_inertia': (r3(dm['Jo'], 4), 'kg m2', f"{F}: the maker's 12-cylinder damper (LEE2009) resized by the same mass, tuning and loss ratios"),
            'shaft.damper_stiffness': (r3(dm['k'], 4), 'N m/rad', f'{F}: as shaft.damper_inertia'), 'shaft.damper_damping': (r3(dm['c'], 4), 'N m s/rad', f'{F}: as shaft.damper_inertia'),
            'masses.crank_unbalance': (r3(throw_from_geometry()['unbalance_at_crank_radius'], 4), 'kg', 'analysis/torsion.py: two webs and crankpin at crank radius, from the web outline measured on FD11 PDF 6 and 7')}


def page_twist(s, zc, dl, kl):
    """The shaft seen from outside: a chalk line along it, over one turn, at five loads, all firing, the last cylinder cut, the middle one cut."""
    N, gap, order, rated, G = e('geometry.cylinders'), e('geometry.gear_after_cyl'), e('running.firing_order'), e('rating.speed'), 81e9; cuts_ = ((), (N,), ((N + 1) // 2,)) if N > 1 else ((),)
    names = s[4][::-1][1:]; X, _ = stations(e); flange = -e('shaft_line.flange_to_cyl1'); pos = {f'cyl {i + 1}': X[i] for i in range(N)} | {'free end': X[-1] + e('shaft_line.last_cyl_to_damper'), 'gear wheel': (X[gap - 1] + X[min(gap, N - 1)]) / 2 if gap else None, 'flywheel': flange, 'propeller': flange - e('shaft.line_length')}
    xs = [pos.get(nm, None) for nm in names]; ln = [i for i, v_ in enumerate(xs) if v_ is None]
    for q_, i in enumerate(ln): xs[i] = flange - e('shaft.line_length') * (q_ + 1) / NL
    deg = np.arange(0, 360, 10); page = {'what': 'angle of the shaft along its length, degrees, plus is ahead in the direction of rotation; osc_deg is the swing about even running, one row per mass, one column per crank angle; mean_deg is the steady wind-up under the brake torque (friction taken off at the cylinders), free end taken as zero',
        'crank_angle_deg_cylinder_1_after_top': deg, 'masses': names, 'x_m': xs, 'x_axis': 'cylinder 1 at zero, plus toward the free end (cylinder ' + str(N) + '). Cylinder 1 stands at the driving end (OPS11 0080-1), so the shaft tunnel begins past cylinder 1',
        'shaft_diameter_m': {'intermediate': dl, 'last 10 m, to the propeller': 1.22 * dl, 'kind': 'computed: the least IACS UR M68 allows; the ship\'s own is not published'}, 'line_length_m': {'v': e('shaft.line_length'), 'kind': 'measured on the profile in EMMA2013 figure 30'},
        'bearings': 'positions are not in the report. Its figure 16, p. 18, is a photograph of the tunnel of a sister ship: pedestal bearings, the nearest numbered 5, and sheet-metal hoods over the couplings', 'cases': []}
    for ld in (0.25, 0.5, 0.75, 0.9, 1.0):
        for cut in cuts_:
            n = min(rated * ld ** (1 / 3), rated * np.sqrt((N - len(cut)) / N)) if cut else rated * ld ** (1 / 3); q = respond(s, order, n, rated, zc, cut); th = np.radians(deg)
            osc = sum(np.real(np.outer(q[1][k], np.exp(1j * k * th))) for k in range(1, H + 1)); fine = np.radians(np.arange(0, 360, 2)); spd = sum(np.real(np.outer(1j * k * q[1][k], np.exp(1j * k * fine))) for k in range(1, H + 1)) * n
            lo = load_of(n, rated, N, cut); T0 = np.zeros(len(s[0])); T0[s[3]] = [torque_harmonics(lo, n, c + 1 not in cut)[0].real for c in range(N)]; T0[s[3]] -= e('friction.fmep') * np.pi / 4 * e('geometry.bore') ** 2 * 2 * r / (2 * np.pi); T0[0] = -T0.sum(); wind = np.concatenate([[0], np.cumsum(-np.cumsum(T0)[:-1] / s[1])]); wind -= wind[-2]
            half = lambda i: float(np.ptp(spd[i]) / 2); c1 = s[3][N - 1]
            page['cases'].append({'load': ld, 'cut': list(cut), 'rpm': n, 'osc_deg': np.round(np.degrees(osc)[::-1][1:], 3), 'line_swing_deg': float(np.ptp(np.degrees(osc[0] - osc[NL])) / 2), 'line_mean_deg': float(np.degrees(wind[NL] - wind[0])),
                                  'speed_swing_rpm': {f'cylinder {N}': half(c1), 'propeller': half(0), f'once a turn, cylinder {N}': float(abs(q[1][1, c1]) * n), 'once a turn, propeller': float(abs(q[1][1, 0]) * n)}, 'line_stress_MPa': q[0][:NL].max() / (np.pi / 16 * dl ** 3) / 1e6})
            page['cases'][-1]['mean_deg'] = np.round(np.degrees(wind[::-1][1:]), 3)
    f_ = page['cases'][-len(cuts_) + 1 if N > 1 else -1]; tau = f_['line_stress_MPa'] * 1e6; page['hand_check_deg'] = {'tau_L_over_G_r': float(np.degrees(tau * e('shaft.line_length') / (G * dl / 2))), 'computed': f_['line_swing_deg'], 'note': 'the last 10 m are thicker and twist less'}
    return page


def on_the_twelve(out):
    """Steps 1 to 3, the parent engine only."""
    # 1. fit on the 12
    def fitted(x):
        a = (12, 6, x[0] * 1e4, x[1] * 1e9, x[2] * 1e8); s = chain(*a, **SHIP12); w, V = modes(s[0], s[1]); v = V[:, 2] / V[-1, 2]
        return modes(*chain(*a, damper=DAMP12, **SHIP12)[:2])[0][1] * CPM, w[2], (s[0] * v * v).sum()
    f = least_squares(lambda x: [a / b - 1 for a, b in zip(fitted(x), (196.81, 74.73, 283708))], [4, 3.8, 1.1]).x
    Jc, kt, kl12 = f[0] * 1e4, f[1] * 1e9, f[2] * 1e8
    # 2. the first calculated mode was fitted; the other two, and all the measured ones, were not
    s12 = chain(12, 6, Jc, kt, kl12, damper=DAMP12, **SHIP12); w12 = modes(s12[0], s12[1])[0] * CPM
    test = [{'mode': m, 'ours_cpm': a, 'paper_calculated': b, 'paper_measured': c, 'error_vs_calculated_pct': (a / b - 1) * 100, 'error_vs_measured_pct': (a / c - 1) * 100}
            for m, a, b, c in zip(('one node', 'two node', 'three node'), w12[1:4], (196.81, 652.94, 790.84), (196., 684., 780.))]
    geo = throw_from_geometry()
    test[0]['note'] = 'calculated value fitted, measured value not'
    chainw = 2 * np.sqrt(kt / Jc) * np.sin(np.pi / 24)
    out['fit_on_12_cylinders'] = {'throw_inertia_kgm2': Jc, 'throw_stiffness_Nm_rad': kt, 'line_stiffness_Nm_rad': kl12, 'hand_uniform_chain_rad_s': chainw, 'published_rad_s': 74.73}
    out['test_12_with_damper'] = test; out['geometry'] = geo
    print('fit: throw %.0f kg m2, %.3g N m/rad; geometry gives %.0f kg m2 (%.0f%% off)' % (Jc, kt, geo['inertia'], (geo['inertia'] / Jc - 1) * 100))
    for t in test: print(f"  {t['mode']:10s} {t['ours_cpm']:.1f} cpm, paper calculated {t['paper_calculated']} ({t['error_vs_calculated_pct']:+.1f}%), measured {t['paper_measured']:.0f} ({t['error_vs_measured_pct']:+.1f}%)")

    # ninth order on the 12: internal loss is set so that the undamped shaft shows the paper's 35 N/mm2, then the damped one is a test
    rp = np.arange(68, 84.1, 0.5)
    def ninth(sys, zc, sec=slice(1, None)):
        out9 = []
        for n in rp:
            q = respond(sys, ORDER[12], n, 102, zc)[2][9]; out9.append((q[sec].max() / WP / 1e6, q[0]))
        return np.array(out9)
    s12u = chain(12, 6, Jc, kt, kl12, **SHIP12); crank = slice(1, 15)
    zc = brentq(lambda z: ninth(s12u, z, crank)[:, 0].max() - 35.0, 0.0005, 0.08, xtol=1e-4)
    u, dd = ninth(s12u, zc, crank), ninth(s12, zc, crank); dl12 = class_diameter(68640, 102)
    out['ninth_order_12'] = {'internal_damping_ratio_fitted': zc, 'undamped_peak_MPa': u[:, 0].max(), 'undamped_peak_rpm': rp[u[:, 0].argmax()], 'paper_undamped_calculated': [35.0, 78],
                             'damped_peak_MPa': dd[:, 0].max(), 'damped_peak_rpm': rp[dd[:, 0].argmax()], 'paper_damped_calculated': [7.8, 73], 'paper_note': 'both stresses are calculated in the paper, not measured; its own figure 14 reads about 9.5 where the text says 7.8',
                             'intermediate_shaft_MPa': dd[:, 1].max() / (np.pi / 16 * dl12 ** 3) / 1e6, 'intermediate_shaft_diameter_assumed_m': dl12, 'paper_measured_intermediate': [1.8, 75]}
    q = out['ninth_order_12']
    print(f"  ninth order: without damper {q['undamped_peak_MPa']:.0f} N/mm2 at {q['undamped_peak_rpm']} rpm (loss {zc:.4f} set to match 35 at 78); with damper {q['damped_peak_MPa']:.1f} at {q['damped_peak_rpm']} (paper calculates 7.8 at 73, its figure reads 9.5); line {q['intermediate_shaft_MPa']:.1f} (measured 1.8)")

    # 3. the 11-cylinder engine on the same line: a prediction for whoever has the ship's calculation sheet
    s11 = chain(11, 6, Jc, kt, kl12, **SHIP12); w11 = modes(s11[0], s11[1])[0] * CPM
    out['prediction_11_cylinders_no_damper_cpm'] = w11[1:4]
    return Jc, kt, kl12, zc, s12, dl12


if __name__ == '__main__':
    if '--hand-over' in sys.argv: print(json.dumps(hand_over(e('shaft.throw_inertia'), e('shaft.throw_stiffness')))); raise SystemExit(0)
    two_or_more('This comparison of every cylinder cut in turn'); out = {}
    if HOME: Jc, kt, kl12, zc, s12, dl12 = on_the_twelve(out)
    else:
        out |= from_parent('torsion.json', 'fit_on_12_cylinders', 'test_12_with_damper', 'ninth_order_12', 'prediction_11_cylinders_no_damper_cpm'); Jc, kt, zc = e('shaft.throw_inertia'), e('shaft.throw_stiffness'), e('shaft.internal_loss'); out['geometry'] = throw_from_geometry()
        print(f"The fit to the 12-cylinder sister belongs to the parent engine and stays as it is on file. Throw scaled from it: {Jc:.0f} kg m2, {kt:.3g} N m/rad; this engine's own drawing gives {out['geometry']['inertia']:.0f} kg m2")

    # 4. our engine
    N = e('geometry.cylinders'); gap = e('geometry.gear_after_cyl'); order = e('running.firing_order'); rated = e('rating.speed'); G = 81e9
    dl, kl, Jl, base, s0, w0, jd, Ieq, damper = our_shaft(Jc, kt); prop, Jd = base['prop'], damper['Jo']
    s = chain(N, gap, Jc, kt, kl, damper=damper, **base); w, V = modes(s[0], s[1]); hz = holzer_roots(s[0], s[1], w[6] * 1.02)
    out['engine'] = {'cylinders': N, 'line_length_m': e('shaft.line_length'), 'line_diameter_class_m': dl, 'line_stiffness': kl, 'line_inertia': Jl, 'propeller_inertia_wet': prop, 'damper': damper, 'natural_cpm_without_damper': w0[1:5] * CPM, 'natural_cpm': w[1:7] * CPM,
                     'holzer_cpm': np.array(hz[:6]) * CPM, 'holzer_vs_eigen_max_pct': float(np.max(np.abs(np.array(hz[:5]) / w[1:6] - 1)) * 100),
                     'mode_shapes': {'names': s[4], 'one node': V[:, 1] / np.abs(V[:, 1]).max(), 'two node': V[:, 2] / np.abs(V[:, 2]).max(), 'three node': V[:, 3] / np.abs(V[:, 3]).max()}}
    fire = np.empty(N); fire[np.array(order) - 1] = np.arange(N) * 2 * np.pi / N
    crit = [{'mode': m, 'order': n, 'rpm': w[j] * CPM / n, 'vector_sum': float(abs((V[s[3], j] / np.abs(V[s[3], j]).max() * np.exp(-1j * n * fire)).sum()))}
            for j, m in ((1, 'one node'), (2, 'two node'), (3, 'three node')) for n in range(1, 17) if 20 <= w[j] * CPM / n <= 1.2 * rated]
    out['critical_speeds'] = crit

    speeds = np.arange(24, 1.06 * rated + .1, 1.0); lam = speeds / rated; ok = speeds >= 30; reach = rated * np.sqrt((N - 1) / N); can = ok & (speeds <= reach + .5)     # the most N-1 cylinders at full load can turn the propeller
    def sweep(sys, order, zc=zc, cut=(), line=None):
        """Over the speed range, N/mm2: crank all orders together, crank worst single order from the 2nd up and which, line all orders."""
        nl = sys[5]; nk = len(sys[1]) - (1 if sys[4][-1] == 'damper ring' else 0); q = [respond(sys, order, n, rated, zc, cut) for n in speeds]; Wl = np.pi / 16 * (line or dl) ** 3
        single = np.array([x[2][2:, nl:nk].max(1) for x in q]) / WP / 1e6
        return dict(total=np.array([x[0][nl:nk].max() for x in q]) / WP / 1e6, single=single.max(1), which=single.argmax(1) + 2, line=np.array([x[0][:nl].max() for x in q]) / Wl / 1e6, line_order=np.array([1 + x[2][1:, :nl].max(1).argmax() for x in q]))
    def bar(sig, lim, m=ok):
        over = speeds[(sig > lim) & m]; return [float(over.min()), float(over.max())] if len(over) else None
    t1 = np.array([limit_crank(x)[0] for x in lam]); lc, lt = limit_line(lam, dl)
    al = sweep(s, order); cuts = {k: sweep(s, order, cut=(k,)) for k in range(1, N + 1)}
    worst_c = max(cuts, key=lambda k: (cuts[k]['single'] / t1)[can].max()); worst_l = max(cuts, key=lambda k: (cuts[k]['line'] / lc)[can].max())
    peak = lambda y, m=ok: {'MPa': y[m].max(), 'rpm': speeds[m][y[m].argmax()]}
    lpeak = lambda q, m=ok: {**peak(q['line'], m), 'order': int(q['line_order'][m][q['line'][m].argmax()])}
    out['stress'] = {'rpm': speeds, 'crank_total_all_firing_MPa': al['total'], 'crank_worst_order_all_firing_MPa': al['single'], 'crank_worst_order_is': al['which'], 'line_all_firing_MPa': al['line'],
                     'crank_worst_order_one_cut_MPa': cuts[worst_c]['single'], 'crank_total_one_cut_MPa': np.max([c['total'] for c in cuts.values()], 0), 'line_one_cut_MPa': cuts[worst_l]['line'], 'worst_cut_for_crank': worst_c, 'worst_cut_for_line': worst_l,
                     'crank_limit_per_order_MPa': t1, 'line_limit_MPa': lc, 'line_transient_limit_MPa': lt,
                     'crank_barred_all_firing': bar(al['single'], t1), 'crank_barred_one_cut': bar(cuts[worst_c]['single'], t1, can), 'line_barred_all_firing': bar(al['line'], lc), 'line_barred_one_cut': bar(cuts[worst_l]['line'], lc, can),
                     'peak_crank_order_all': peak(al['single']), 'peak_crank_order_one_cut': peak(cuts[worst_c]['single'], can), 'peak_crank_total_all': peak(al['total']), 'peak_line_all': lpeak(al), 'peak_line_one_cut': lpeak(cuts[worst_l], can), 'fastest_with_one_cut_rpm': reach}

    # 5. what is in the stress at rated speed, and is the measured 12-cylinder engine judged the same way?
    def by_order(sys, order):
        q = respond(sys, order, rated, rated, zc); nl = sys[5]; nk = len(sys[1]) - 1; rows = []
        for n in range(1, 13):
            i = nl + int(q[2][n, nl:nk].argmax()); rows.append({'order': n, 'MPa': q[2][n, i] / WP / 1e6, 'rigid_shaft_MPa': q[3][n, nl:nk].max() / WP / 1e6, 'between': [sys[4][i], sys[4][i + 1]]})
        return {'all_orders_together_MPa': q[0][nl:nk].max() / WP / 1e6, 'orders': rows}
    a12 = sweep(s12, ORDER[12], line=dl12) if HOME else None
    out['at_rated_speed'] = {'14 cylinders' if N == 14 else f'{N} cylinders': by_order(s, order), 'crank_limit_per_order_MPa': limit_crank(1.0)[0]}
    if HOME: out['at_rated_speed'] |= {'12 cylinders (LEE2009)': by_order(s12, ORDER[12]), '12_cylinder_peak_single_order': peak(a12['single']), '12_cylinder_barred': bar(a12['single'], t1),
                                       'old_mistake': {'what': 'all orders added together held against a limit written for one resonant order', 'ours_barred': bar(al['total'], t1), 'measured_12_cylinder_engine_barred': bar(a12['total'], t1)}}

    # 6. the damper: resized by the maker's ratios, by Den Hartog's rule, and by search
    mu = Jd / Ieq
    def hang(ratio, loss): wdx = w0[jd] * ratio; return dict(Ji=damper['Ji'], Jo=Jd, k=Jd * wdx ** 2, c=loss * Jd * wdx)
    def worst(dmp):
        sy = chain(N, gap, Jc, kt, kl, damper=dmp, **base) if dmp else s0; y = sweep(sy, order); return peak(y['single'])
    loss0 = 240e3 / (9760 * 76.42); grid = [(a, b, worst(hang(a, b))) for a in (0.90, 0.95, 1.0, 1.05, 1.10) for b in (0.2, 0.32, 0.5)]
    best = min(grid, key=lambda g: g[2]['MPa'])
    out['damper_sizing'] = {'inertia_ratio': mu, 'worst_single_order_MPa': {'no damper': worst(None), "maker's ratios from the 12-cylinder engine (tuned at 1.02 of the two-node mode)": worst(damper),
                            f"Den Hartog's rule (tuned at {1 / (1 + mu):.3f})": worst(hang(1 / (1 + mu), 2 * np.sqrt(3 * mu / (8 * (1 + mu) ** 3)))), f'best of 15 tried (tuned at {best[0]}, loss {best[1]})': best[2]}}
    out['excitation'] = {'source': _T['source'], 'loads': LOADS}
    # 7. which ship? the same engine on every line it could have, the worst cylinder cut
    def ship(k, J, do, nl=NL, damper=damper, pd=2.2, ll=1.0, prop=prop, fly=base['fly']):
        sy = chain(N, gap, Jc, kt, k, damper=damper, **{**base, 'Jl': J, 'nl': nl, 'prop': prop, 'fly': fly}); W = np.pi / 16 * do ** 3 * 1e6; best, allf = None, 0.0
        for cut in [()] + [(c,) for c in range(1, N + 1)]:
            for n in speeds[can if cut else ok]:
                q = respond(sy, order, n, rated, zc, cut, H=9, prop_damp=pd, line_loss=ll); v = q[0][:nl].max() / W
                if not cut: allf = max(allf, v)
                elif best is None or v > best[0]: best = (v, n, 1 + int(q[2][1:, :nl].max(1).argmax()), cut[0], q[2][1:, :nl].max(1).max() / W)
        return {'one_node_cpm': modes(sy[0], sy[1])[0][1] * CPM, 'all_firing_MPa': allf, 'one_cut_MPa': best[0], 'one_cut_rpm': best[1], 'one_cut_order': best[2], 'that_order_alone_MPa': best[4], 'cylinder': best[3],
                'limit_MPa': float(limit_line(best[1] / rated, do)[0])}
    L0 = e('shaft.line_length'); rows = {'the 12-cylinder ship\'s short line (our old answer)': ship(kl12 * (dl / dl12) ** 4, 0.0, dl, 1)} if HOME else {}
    for L in (100, L0, 150): rows[f'{L:g} m of {dl * 1e3:.0f} mm'] = ship(*line(L, dl), dl)
    for do in (0.9, 0.99) if HOME else (1.08 * dl, 1.19 * dl): rows[f'{L0:g} m of {do * 1e3:.0f} mm'] = ship(*line(L0, do), do)
    rows['propeller damping down by a third'] = ship(kl, Jl, dl, pd=1.47); rows['propeller damping up by half'] = ship(kl, Jl, dl, pd=3.3)
    rows['a quarter of the loss in the line'] = ship(kl, Jl, dl, ll=0.25); rows['propeller 25 % heavier'] = ship(kl, Jl, dl, prop=prop * 1.25)
    rows['flywheel twice as heavy'] = ship(kl, Jl, dl, fly=base['fly'] * 2)
    out['which_ship'] = {'note': 'largest alternating stress in the shaft line with the worst one cylinder cut, N/mm2, no faster than the other cylinders can turn the propeller', 'cases': rows}
    out['page_twist'] = page_twist(s, zc, dl, kl)                                                        # 7b. the shaft seen from outside
    # 8. how much oil friction in the damper: the maker's value times 0.01 to 100
    out['damper_oil'] = {'note': 'worst single order in the crankshaft from the second up, N/mm2, damping times the factor', 'cases': {}}
    for x in (0.01, 0.1, 1, 10, 100):
        sy = chain(N, gap, Jc, kt, kl, damper={**damper, 'c': damper['c'] * x}, **base)
        out['damper_oil']['cases'][f'{x:g}'] = {'all_firing': peak(sweep(sy, order)['single']), 'one_cut': max((peak(sweep(sy, order, cut=(c,))['single'], can) for c in sorted({c for c in (1, 4, 7, 10, 14, N) if c <= N})), key=lambda q: q['MPa'])}
    write('torsion.json', out)
    o, z = out['engine'], out['stress']
    print(f"{N} cylinders: {o['natural_cpm'][:4].round(1)} cpm, Holzer agrees to {o['holzer_vs_eigen_max_pct']:.1e}%; without damper {o['natural_cpm_without_damper'][:3].round(1)}")
    for c in crit:
        if c['vector_sum'] > 2 or c['mode'] == 'one node': print(f"  {c['mode']}, order {c['order']}: {c['rpm']:.1f} rpm, vector sum {c['vector_sum']:.2f}")
    top = sorted(out['at_rated_speed'][f'{N} cylinders']['orders'], key=lambda q: -q['MPa'])[:3]
    print('  at rated speed: ' + '; '.join(f"order {q['order']} {q['MPa']:.1f} N/mm2 (rigid shaft {q['rigid_shaft_MPa']:.1f})" for q in top) + f"; all orders together {out['at_rated_speed'][f'{N} cylinders']['all_orders_together_MPa']:.1f}" + (f", the 12-cylinder engine {out['at_rated_speed']['12 cylinders (LEE2009)']['all_orders_together_MPa']:.1f}" if HOME else ''))
    print(f"  worst single order, all firing: {z['peak_crank_order_all']['MPa']:.1f} at {z['peak_crank_order_all']['rpm']:.0f} rpm; one cut {z['peak_crank_order_one_cut']['MPa']:.1f} at {z['peak_crank_order_one_cut']['rpm']:.0f}; barred: {z['crank_barred_all_firing']} {z['crank_barred_one_cut']}")
    print(f"  line: all firing {z['peak_line_all']['MPa']:.1f} at {z['peak_line_all']['rpm']:.0f} rpm; one cut (no. {worst_l}) {z['peak_line_one_cut']['MPa']:.1f} at {z['peak_line_one_cut']['rpm']:.0f}, order {z['peak_line_one_cut']['order']}; barred: {z['line_barred_all_firing']} {z['line_barred_one_cut']}")
    print('  old mistake:', out['at_rated_speed'].get('old_mistake', 'not asked again')); print('  damper:', {k: (round(float(v['MPa']), 1), float(v['rpm'])) for k, v in out['damper_sizing']['worst_single_order_MPa'].items()})
    print('  the line with one cylinder cut, by ship:')
    for k, v in rows.items(): print(f"    {k:52s} rings at {v['one_node_cpm']:.0f}/min; {v['one_cut_MPa']:.1f} N/mm2 at {v['one_cut_rpm']:.0f} rpm, order {v['one_cut_order']} ({v['that_order_alone_MPa']:.1f} of it), cyl {v['cylinder']}, limit {v['limit_MPa']:.0f}; all firing {v['all_firing_MPa']:.1f}")
    for c in out['page_twist']['cases']: print(f"  twist: load {c['load']:.0%} {c['rpm']:.1f} rpm cut {c['cut']}: line swings +/-{c['line_swing_deg']:.2f} deg about {c['line_mean_deg']:.1f} of steady wind-up; speed swing +/-{c['speed_swing_rpm'][f'cylinder {N}']:.2f} rpm at cyl {N}, {c['speed_swing_rpm']['propeller']:.2f} at the propeller")
    print('  hand check of the twist:', out['page_twist']['hand_check_deg'])
    print('  damper oil x:', {k: (round(float(v['all_firing']['MPa']), 1), round(float(v['one_cut']['MPa']), 1)) for k, v in out['damper_oil']['cases'].items()})
    F = 'analysis/torsion.py'; fitsrc = 'fit to LEE2009 (12RT-flex96C-B, calculated there: 196.81 cpm with damper; 74.73 rad/s and 283,708 kg m2 without); analysis/torsion.py'
    for nm, i in (('one_node', 1), ('two_node', 2), ('three_node', 3)): param(f'torsion.{nm}', r3(w[i] * CPM, 4), 'cycles/min', 'computed', F)
    param('torsion.peak_line_one_cut', r3(z['peak_line_one_cut']['MPa']), 'MPa', 'computed', f"{F}, at {z['peak_line_one_cut']['rpm']:.0f} rpm, order {z['peak_line_one_cut']['order']}, on the {L0:g} m line of the Emma Maersk class; class limit {np.interp(z['peak_line_one_cut']['rpm'], speeds, lc):.0f}")
    fit = {'shaft.throw_inertia': (r3(Jc, 4), 'kg m2', fitsrc), 'shaft.throw_stiffness': (r3(kt, 4), 'N m/rad', fitsrc), 'shaft.internal_loss': (r3(zc, 3), '-', f'{F}: ratio of critical, set so the 12-cylinder shaft without damper shows the 35 N/mm2 LEE2009 calculates in the ninth order')} if HOME else {}
    agree(F, fit | hand_over(Jc, kt))
