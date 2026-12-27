#!/usr/bin/env python3
"""How stiff does the engine stand? The frame's own sideways frequency, taken from a measurement instead of a guess.

The maker put pick-ups at cylinder-top level on the first 11RTA96C on the test bed, 53,300 kW at 94 rpm (WNSD1997, figure 65,
p. 46). Read off the printed chart, peak velocity: sideways 6.9 mm/s in the third order and 13.1 in the fifth.
1. The push behind each order is computable: guide force harmonics, firing order 1-6-11-4-3-7-10-2-5-9-8, 11 cylinders.
2. The third order pushes four times harder than the fifth and yet moves the top less. One spring and one mass explain that only
   if the frame rings close to the fifth order. Two measured numbers, two unknowns: frequency and modal mass.
3. Check, not used in 2: figure 66 gives total movement and rms velocity at both ends, all orders together.
4. What that says for a platform on ours, with a cylinder cut: a band, because a ship is not a test bed.
Hand check: v = (2 pi f) F / k / |1 - (f/f0)^2|; the ratio of the two orders contains no mass and no stiffness."""
import json
import numpy as np
from scipy.optimize import brentq
from common import Engine, cycle, kin, harmonics, stations, write, agree, parent_only, r3, G0, ROOT

e = Engine(); R, L, A = e('geometry.stroke') / 2, e('geometry.rod_length'), np.pi / 4 * e('geometry.bore') ** 2
MREC, SH, MROD = e('masses.reciprocating'), e('masses.conrod_rotating_share'), e('masses.connecting_rod')
ORDER11 = [1, 6, 11, 4, 3, 7, 10, 2, 5, 9, 8]; V3, V5, F3, F5 = 6.86, 13.1, 3 * 94 / 60, 5 * 94 / 60
ZETA = e('frame.damping'); H = 12; LEVER = e('heights.crosshead_to_crown') + 4.13 + e('heights.bedplate_foot')                  # cylinder-top level above the foot: where the pick-ups sat


def pushes(N, order, rpm, load, cut=(), rated=None):
    """Guide force harmonics summed over the engine: rocking H (torque reaction) and twisting X (about the middle), N m, complex."""
    c = cycle(e, load); w = rpm * np.pi / 30; th = np.arange(len(c['p'])) * 2 * np.pi / len(c['p']); x, dx, d2x, tan, _ = kin(R, L, th)
    one = lambda p: harmonics(((p - c['p_scav']) * 1e5 * A + MREC * (G0 - w * w * d2x)) * dx, H)
    on, off = one(c['p']), one(c['p_cut']); f = np.empty(N); f[np.array(order) - 1] = np.arange(N) / N; s, _ = stations(e, N); s = s - s.mean(); half = s.max()
    T = np.array([[(off if k + 1 in cut else on)[n] * np.exp(-2j * np.pi * n * f[k]) for k in range(N)] for n in range(H + 1)])
    return T.sum(1), (T * s / half).sum(1), half                                                                        # X as an equal push at the two ends


def with_twist(N, order, rpm, load):
    """The same pushes when the shaft on the test bed is allowed to twist: a throw that swings drags its piston along, and the guide feels it.
    The brake's inertia is not published; it is set so that the shaft has the measured critical, 580 a minute (6th order at 96.7 rpm)."""
    import torsion as t
    J = json.loads((ROOT / 'analysis/torsion.json').read_text()); Jc, k = J['fit_on_12_cylinders']['throw_inertia_kgm2'], J['fit_on_12_cylinders']['throw_stiffness_Nm_rad']; zc = J['ninth_order_12']['internal_damping_ratio_fitted']
    sy = lambda Jb: t.chain(N, 6, Jc, k, 3 * k, prop=Jb, fly=t.SHIP12['fly'], gear=t.SHIP12['gear'], free=1500.0)
    Jb = brentq(lambda j: t.modes(*sy(j)[:2])[0][1] * t.CPM - 580, 1e4, 1e8); q = sy(Jb); amp = t.respond(q, order, rpm, 100, zc)[1]; w = rpm * np.pi / 30
    s, _ = stations(e, N); s = s - s.mean(); n = np.arange(H + 1)
    return Jb, 0.5 * MREC * R * R * ((n * w) ** 2)[:, None] * amp[:H + 1, q[3]] @ (s / s.max())


def daf(f, f0, z=ZETA): return 1 / np.abs(1 - (f / f0) ** 2 + 2j * z * f / f0)


if __name__ == '__main__':
    parent_only('This reads a frame frequency out of vibration measured on the 11RTA96C, 960 x 2500 mm. tools/variant.py scales it by one over the bore.')
    pme = 53300e3 / 11 / (A * 2 * R * 94 / 60) / 1e5; load = (pme / (e('rating.power_per_cylinder') / (A * 2 * R * e('rating.speed') / 60) / 1e5)) ** 1.5
    Hm, X, half = pushes(11, ORDER11, 94, load); stiff = X.copy(); Jb, extra = with_twist(11, ORDER11, 94, load); X = X + extra
    print('  push at the ends, kN: rigid shaft', {n: round(abs(stiff[n]) / LEVER / 1e3) for n in range(3, 9)}, 'with the shaft twisting', {n: round(abs(X[n]) / LEVER / 1e3) for n in range(3, 9)}, f'brake {Jb:.2e} kg m2')
    x3, x5 = abs(X[3]), abs(X[5])
    ratio = lambda f0, z=ZETA: (x5 * F5 * daf(F5, f0, z)) / (x3 * F3 * daf(F3, f0, z)) - V5 / V3
    grid = np.arange(3.0, 25, 0.05)
    def where(fn): v = [fn(f) for f in grid]; return [float(brentq(fn, a, b)) for a, b, p, q in zip(grid, grid[1:], v, v[1:]) if p * q < 0]
    roots = where(ratio)
    out = {'measured': {'engine': '11RTA96C, test bed, 53,300 kW, 94 rpm', 'src': 'WNSD1997 fig. 65 p. 46 (read on the printed chart, +/-3 %) and fig. 66 p. 47', 'lateral_peak_mm_s': {'3': V3, '5': V5}, 'longitudinal_peak_mm_s': {'5': 9.6, '6': 5.9},
                        'fig66_lateral': [{'mm': 0.67, 'rms_mm_s': 13.6}, {'mm': 0.46, 'rms_mm_s': 10.9}], 'fig66_longitudinal': {'mm': 0.57, 'rms_mm_s': 10.7}},
           'load_used': load, 'mean_pressure_bar': pme, 'X_push_ratio_3_to_5': x3 / x5, 'frame_frequency_Hz': roots}
    print(f"11 cylinders, 94 rpm, {pme:.1f} bar: third order twists {x3 / x5:.2f} times harder than the fifth, yet moves the top {V5 / V3:.2f} times less")
    k = lambda f0, n, f, v: abs(X[n]) / LEVER * 2 * np.pi * f * daf(f, f0) / (v * 1e-3)                                   # stiffness that gives the measured velocity
    out['fits'] = []
    for f0 in roots:
        kk = k(f0, 3, F3, V3); m = kk / (2 * np.pi * f0) ** 2; dry = 11 / 14 * e('geometry.mass_dry')
        rows = {n: abs(X[n]) / LEVER * 2 * np.pi * n * 94 / 60 * daf(n * 94 / 60, f0) / kk * 1e3 for n in range(1, H + 1)}
        rms = np.sqrt(sum(v * v for v in rows.values()) / 2); s = sum(v / (2 * np.pi * n * 94 / 60) for n, v in rows.items())
        out['fits'].append({'f0_Hz': f0, 'modal_mass_t': m / 1e3, 'share_of_dry_mass': m / dry, 'peak_mm_s_by_order': rows, 'rms_all_orders_mm_s': rms, 'largest_possible_mm': s})
        print(f"  frame at {f0:.2f} Hz: moving mass {m / 1e3:.0f} t = {m / dry:.2f} of the dry engine; all orders {rms:.1f} mm/s rms (measured 10.9 and 13.6 at the two ends), at most {s:.2f} mm (measured 0.46 and 0.67)")
        print('    by order, mm/s peak:', {n: round(float(v), 1) for n, v in rows.items() if v > .3})
    x3r, x5r = abs(stiff[3]), abs(stiff[5]); rr = lambda f0: ratio(f0) + V5 / V3; got = [(rr(f) + 0) * (x5r / x3r) / (x5 / x3) - V5 / V3 for f in grid]
    out['if_the_shaft_were_rigid'] = [float((a + b) / 2) for a, b, p, q in zip(grid, grid[1:], got, got[1:]) if p * q < 0]; print('  with a rigid shaft the frame would come out at', np.round(out['if_the_shaft_were_rigid'], 2))
    out['if'] = {f'damping {z}': where(lambda f: ratio(f, z)) for z in (0.02, 0.05, 0.08)}
    out['if'] |= {f'chart misread by {p:+d} %': where(lambda f: (ratio(f) + V5 / V3) / (V5 / V3 * (1 + p / 100)) - 1) for p in (-15, 15)}
    print('  sensitivity:', {q: np.round(v, 2).tolist() for q, v in out['if'].items()})
    write('frame.json', out)
    f0, b = out['fits'][0], [v for q in out['if'].values() for v in q if v < F5] + [v for v in out['if_the_shaft_were_rigid'] if v < F5]
    src = 'analysis/frame.py: from the third and fifth order sideways motion measured on the 11RTA96C test bed (WNSD1997 fig. 65, p. 46)'
    agree('analysis/frame.py', {'frame.h_mode_freq': (r3(f0['f0_Hz'], 2), 'Hz', f"{src}; {min(b):.1f} to {max(b):.1f} there. In a ship the bottom is softer and stays are fitted: 5 to 9 Hz is the band to quote"),
                                'frame.x_mode_freq': (r3(f0['f0_Hz'], 2), 'Hz', f'{src}; taken the same for rocking and twisting, as for slices that each stand on their own piece of foundation'),
                                'frame.moving_share': (r3(3 * f0['share_of_dry_mass'], 2), '-', f'{src}: mass that seems to move with the top when the whole length rocks, share of dry mass, foundation included')})
