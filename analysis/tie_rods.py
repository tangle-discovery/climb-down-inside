#!/usr/bin/env python3
"""The tie rods: how hard they pull, what the gas takes away, and what a slack or broken one does.

The rod's force is printed nowhere we found. The maintenance manual gives its thread (M140x6), its weight (1335 kg with nuts and
rings) and its stretch (15.5 to 17.5 mm between 100 and 1000 bar in the jack, MM2014 1903-1). Stretch gives the force.
1. Rod, frame and joint as springs in series; frame stiffness from analysis/tie_rods_fe.py if it has run, else from plate areas.
2. The most any bearing girder has to hold back in a turn, from the computed pressure and the firing order.
3. Every girder as a pair of rods, jackets tied together as a beam along the engine: all tight, one slack, one broken.
Hand check: stress = E * stretch / length, 206 GPa * 16.5 mm / 8.9 m * (1000/900) * 0.9 = 382 N/mm2.
Test on a sister engine: the RTA58T manual prints the seals of its jack, so its force is known two ways: jack area times pressure,
and stretch. Only the first run was blind. With the frame stiffness estimated from plate areas (10.4 times the rod) it gave
8.89 mm against 9.60, 7 % low. The solid model then replaced that estimate for the 96C (5.2 times the rod). That was planned
before the test, but the miss was known when it was done; with it the same sum gives 9.66 mm."""
import json
import numpy as np
from common import Engine, cycle, stations, write, param, r3, ROOT, HOME

e = Engine(); E, RHO, LOSS = 206e9, 7850.0, 0.95        # LOSS assumed: what stays when the jack lets go and the nut takes over


def rods():
    d, L = e('tie_rod.diameter'), e('heights.bedplate_foot') + e('heights.bedplate_top') + 4.4 + e('heights.jacket_height') + 0.09      # underside of the girder to the jacket top (FD11 PDF 6), two rings
    A = np.pi / 4 * d * d; return d, A, L, E * A / L


def frame_by_hand():
    """Compressed stack behind one rod, N/m: half of girder, column and jacket. Plates from engine.json, spread guessed."""
    tw, gx, tg = e('column.wall_thickness'), e('column.guide_plate_x'), e('column.guide_plate_thickness')
    col = 2 * tw * 1.1 + 2 * gx * tg                       # two walls 1.1 m wide on average, and the guide plate
    parts = {'girder': (0.405 * 0.9, 2.2, 200e9), 'column': (col, 4.4, 206e9), 'jacket': (0.30, 2.2, 110e9)}      # m2, m, Pa
    return 1 / sum(L / (A * m) for A, L, m in parts.values()), {k: A * m / L for k, (A, L, m) in parts.items()}


def girder_loads(load=1.0, over=1.0):
    """Upward gas force each girder must hold back over a turn, N: half from the cylinder on either side."""
    c = cycle(e, load); n = len(c['p']); A = np.pi / 4 * e('geometry.bore') ** 2; N = e('geometry.cylinders'); order = e('running.firing_order'); gap = e('geometry.gear_after_cyl')
    F = np.array([np.roll((c['p'] - 1.013) * over * 1e5 * A, int(round(order.index(k + 1) * n / N))) for k in range(N)])
    G = np.zeros((N + 2, n)); x, _ = stations(e); half = e('geometry.pitch') / 2; pos = []
    for k in range(N):
        g = k + (1 if k >= gap else 0); G[g] += F[k] / 2; G[g + 1] += F[k] / 2
    for k in range(N): pos += [x[k] - half] if k in (0,) else []
    pos = [x[k] - half for k in range(gap)] + [x[gap - 1] + half] + [x[k] - half for k in range(gap, N)] + [x[-1] + half]
    return np.array(pos), F, G


def row(pos, up, clamp, k_open, k_shut, EI):
    """Jackets as one beam on girders. Each girder side pushes back with the frame while clamped and with the rods alone once open.
    up: gas force on this side at each girder; clamp: preload there. Returns what is left in each joint, N (0 = open)."""
    n = len(pos); B = np.zeros((n - 2, n))
    for i in range(n - 2):
        a, b = pos[i + 1] - pos[i], pos[i + 2] - pos[i + 1]; B[i, i], B[i, i + 1], B[i, i + 2] = 1 / a, -1 / a - 1 / b, 1 / b
    W = np.diag([(pos[i + 2] - pos[i]) / 2 for i in range(n - 2)]); K0 = EI * B.T @ W @ B; open_ = np.zeros(n, bool)
    for _ in range(40):                                   # joint shut: stack and rod share; joint open: rod alone
        k = np.where(open_, k_open, k_shut); u = np.linalg.solve(K0 + np.diag(k), up - np.where(open_, clamp, 0.0)); left = np.where(open_, 0.0, clamp - (k_shut - k_open) * u)
        new = np.where(open_, u > 0, left < 0)
        if (new == open_).all(): break
        open_ = new
    return left, u, clamp + k_open * u


if __name__ == '__main__':
    d, A, L, kr = rods(); kh, parts = frame_by_hand(); fe = ROOT / 'analysis/tie_rods_fe.json'; src = 'plate areas'; kf = kh; phi = None
    if fe.exists() and HOME: q = json.loads(fe.read_text()); kf, phi, src = q['frame_stiffness_per_rod_N_m'], q['rod_share_of_gas_load'], 'analysis/tie_rods_fe.json'
    phi = kr / (kr + kf) if phi is None else phi
    out = {'rod': {'diameter_m': d, 'clamped_length_m': L, 'stiffness_N_m': kr}, 'frame_stiffness_per_rod_N_m': {'used': kf, 'from': src, 'plate areas': kh, 'parts': parts}, 'share_of_gas_load_the_rod_feels': phi}
    s = {}
    for dl in (15.5, 16.5, 17.5):
        F = dl * 1e-3 / (1 / kr + 1 / kf) * 1000 / 900; s[dl] = {'force_in_jack_MN': F / 1e6, 'force_left_MN': F * LOSS / 1e6, 'stress_MPa': F * LOSS / A / 1e6, 'rod_stretch_mm': F * LOSS / kr * 1e3, 'frame_squeeze_mm': F * LOSS / kf * 1e3}
    out['tension'] = s; F0 = s[16.5]['force_left_MN'] * 1e6; Flow = s[15.5]['force_left_MN'] * 1e6
    pos, F, G = girder_loads(); gmax = G.max(1); g = int(gmax.argmax()); gas = F.max()
    out['gas'] = {'peak_on_cover_MN': gas / 1e6, 'most_on_one_girder_MN': gmax.max() / 1e6, 'girder': g, 'from_one_cylinder_alone_MN': gas / 2e6}
    left = lambda n, f0, fg: n * f0 - (1 - phi) * fg
    bore = np.pi / 4 * e('geometry.bore') ** 2; pk = e('rating.pmax_full'); g145 = gmax.max() + 0.5 * (pk * bore - gas); m = lambda f0: 2 * f0 / ((1 - phi) * g145); p145 = pk * bore      # worst girder with the published firing pressure in one of its two cylinders
    out['joint'] = {'margin': m(F0), 'margin_least_stretch': m(Flow), 'gas_on_that_girder_at_145_bar_MN': g145 / 1e6, 'clamp_left_at_peak_MN': left(2, F0, g145) / 1e6, 'preload_that_may_be_lost_pct': 100 * (1 - 1 / m(F0)), 'margin_with_one_cylinder_at_its_relief_valve_203_bar': 2 * F0 / ((1 - phi) * (g145 + 0.5 * (203e5 - pk) * bore)),
                    'hand': {'one_cylinder_145_bar_MN': p145 / 1e6, 'two_rods_MN': 2 * F0 / 1e6, 'ratio': 2 * F0 / (p145 / 2)}}
    if fe.exists() and HOME: out['joint']['first_strip_opens_at_times_peak_gas'] = {k: v['gas_over_pull_at_opening'] * 2 * F0 / g145 for k, v in q['first_strip_to_open'].items()}; out['joint']['strip_at_y_mm'] = {k: v['y_mm'] for k, v in q['first_strip_to_open'].items()}
    out['rod_fatigue'] = {'alternating_stress_MPa': phi * gmax.max() / 2 / A / 1e6 / 2, 'mean_stress_MPa': F0 / A / 1e6}
    # one side of the engine: rods at every girder on that side carry half the girder's gas load
    EI = 110e9 * (0.12 * 2.2 ** 3 / 12 + 2 * 0.10 * 0.6 * 1.05 ** 2); k_open, k_shut = kr, kr + kf; out['jacket_bending_stiffness_assumed_Nm2'] = EI
    def case(cl):
        best = None
        for j in range(0, G.shape[1], 4):
            l, u, t = row(pos, G[:, j] / 2, cl, k_open, k_shut, EI)
            if best is None: best = [l.copy(), u.max(), np.max(t, 0) * 0 + t]
            best[0] = np.minimum(best[0], l); best[1] = max(best[1], u.max()); best[2] = np.maximum(best[2], t)
        return best
    b = g if 0 < g < len(pos) - 1 else 3; cl = np.full(len(pos), F0); cases = {'all tight': cl, 'one broken': cl.copy(), 'one half slack': cl.copy()}; cases['one broken'][b] = 0; cases['one half slack'][b] = F0 / 2; out['cases'] = {}
    for nm, c in cases.items():
        k = k_open; l, u, t = case(c)
        out['cases'][nm] = {'at_girder': b, 'least_clamp_there_MN': l[b] / 1e6, 'least_clamp_at_neighbours_MN': [l[b - 1] / 1e6, l[b + 1] / 1e6], 'jacket_lifts_mm': u * 1e3, 'joint_opens': bool(l[b] <= 0)}
    # a rod is a heavy string: its note tells its pull
    mu = RHO * A; EIr = E * np.pi / 64 * d ** 4; Ls = L - e('heights.jacket_height') - 0.1
    note = lambda f: np.pi / (2 * Ls ** 2) * np.sqrt(EIr / mu) * np.sqrt(1 + f * Ls ** 2 / (EIr * np.pi ** 2))
    out['note_of_the_long_part_Hz'] = {'tight': note(F0), 'half slack': note(F0 / 2), 'loose': note(0.0)}
    # weight as a check on the diameter; then the sister engine, where the jack gives the force and the stretch gives it again
    Lall = L + 0.69; rod_kg = e('masses.tie_rod') - 2 * 49 - 2 * 33; out['weight_check'] = {'diameter_from_weight_m': np.sqrt(4 * rod_kg / (np.pi * RHO * Lall)), 'thread_m': 0.140}
    d58, A58 = 0.110, np.pi / 4 * 0.110 ** 2; L58 = (634 - 2 * 11 - 2 * 10) / (RHO * A58) - 0.69 * 110 / 140; Fj = np.pi / 4 * (0.240 ** 2 - 0.165 ** 2) * 900e5; Fs = 9.60e-3 * E * A58 / L58 / (1 + kr / kf)
    say = lambda k_: Fj * L58 / (E * A58) * (1 + kr / k_) * 1e3
    out['test_RTA58T'] = {'thread': 'M110x6', 'clamped_length_from_weight_m': L58, 'force_100_to_1000_bar_from_jack_seals_MN': Fj / 1e6, 'force_from_stretch_9.60_mm_MN': Fs / 1e6, 'our_method_reads_high_by_pct': (Fs / Fj - 1) * 100, 'stretch_published_mm': 9.60, 'first_run_blind': {'stretch_mm': say(kh), 'error_pct': (say(kh) / 9.60 - 1) * 100, 'frame': 'stiffness from plate areas'},
                           'second_run_not_blind': {'stretch_mm': say(kf), 'error_pct': (say(kf) / 9.60 - 1) * 100, 'frame': src}, 'what_changed': 'the hand estimate of the frame stiffness gave way to the solid model of the 96C girder, column and jacket; planned beforehand, but done after the first miss was seen. Both runs take the RTA58T frame to be as stiff against its rods as ours.',
                           'mm_per_bar_100_to_600': 5.30 / 500, 'mm_per_bar_600_to_1000': 4.30 / 400, 'src': 'RTA58T maintenance manual 1998: 0352-1, 0360-1, 1903-1, jack 94180 seals 240 outside and 165 inside'}
    write('tie_rods.json', out); j = out['joint']; q = s[16.5]; st = j.get('first_strip_opens_at_times_peak_gas')
    print(f"rod {d * 1e3:.0f} mm, {L:.2f} m between nuts; frame {kf / kr:.1f} times as stiff ({src}); pull {q['force_left_MN']:.2f} MN, {q['stress_MPa']:.0f} N/mm2, stretch {q['rod_stretch_mm']:.1f} mm, frame squeezed {q['frame_squeeze_mm']:.1f} mm")
    print(f"gas {gas / 1e6:.2f} MN on a cover, {g145 / 1e6:.2f} MN on girder {g} with 145 bar in it; two rods hold {2 * F0 / 1e6:.1f} MN: joint opens at {j['margin']:.2f} times that ({j['margin_least_stretch']:.2f} at the least stretch); {j['preload_that_may_be_lost_pct']:.0f} % of the pull may go before it opens" + (f"; the inner edge of the column foot parts first, at {st['bedplate to column']:.2f}" if st else ''))
    print(f"rod sees +/-{out['rod_fatigue']['alternating_stress_MPa']:.0f} N/mm2; note of the long part {note(F0):.0f} Hz tight, {note(F0 / 2):.0f} half slack")
    for nm, c in out['cases'].items(): print(f"  {nm}: least clamp {c['least_clamp_there_MN']:.2f} MN, neighbours {c['least_clamp_at_neighbours_MN'][0]:.2f} and {c['least_clamp_at_neighbours_MN'][1]:.2f}, jacket lifts {c['jacket_lifts_mm']:.2f} mm, opens: {c['joint_opens']}")
    t8 = out['test_RTA58T']; print(f"weight gives a {out['weight_check']['diameter_from_weight_m'] * 1e3:.0f} mm rod, the thread is 140; RTA58T stretch, book 9.60 mm: first run, blind, {t8['first_run_blind']['stretch_mm']:.2f} ({t8['first_run_blind']['error_pct']:+.0f} %); with the solid model's frame, no longer blind, {t8['second_run_not_blind']['stretch_mm']:.2f} ({t8['second_run_not_blind']['error_pct']:+.0f} %)")
    f = 'analysis/tie_rods.py'
    param('tie_rod.preload', r3(F0), 'N', 'computed', f'{f}: from the published stretch 15.5 to 17.5 mm (MM2014 1903-1) and the M140 thread; 5 % lost at the nut assumed')
    param('tie_rod.joint_margin', r3(j['margin']), '-', 'computed', f'{f}: times the peak gas load on the worst girder before column and jacket part')
