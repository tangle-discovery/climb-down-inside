#!/usr/bin/env python3
"""The gauge between the crank webs: how far do the cheeks open and close over one turn when a main bearing has worn?

A dial gauge is clamped between the two webs of a throw and the shaft is turned, cold, by the turning gear. If the journals on both sides lie in
line the reading stands still. If one bearing sits low, the throw is bent one way with the crankpin up and the other way with the pin down.
1. By hand: one throw as a frame of five straight bars, and the shaft as an even beam on many bearings.
2. In code: every throw as a small solid (analysis/crank_throw_fe.json) turned to its own angle, plain shaft between, on bearings that can push
   but not pull, five springs along each shell, clearance all round. Weight of shaft and running gear, no gas. Turned through five positions.
3. Lower each of the bearings in turn by 0.1, 0.3 and 0.5 mm; then wear of other shapes: all alike, a slope, a smooth sag, two together, sideways.
4. Hold it against the maker's own limits for this engine (MM2014 3103-1, 2013) and his readings on an 11-cylinder sister (FD11 PDF 64).
DRAFT, stopped half way: the printed comparison with the hand sum clamps the journals (knife edges wanted), and the smooth hog row lets the journals touch the
covers, so its 13 should read about 6. WINGD_ALIGN (WinGD DAAD040460 rev C, 2025) is not yet in refs/sources.json. Not in checks.json. Takes minutes.
Words: a reading is opening with the pin at top minus opening with the pin at bottom, 1/100 mm, plus when the webs stand wider at top."""
import json, sys
import numpy as np
from common import Engine, stations, write, param, parent_only, r3, ROOT, G0

e = Engine(); N, gap, PITCH, R, L = e('geometry.cylinders'), e('geometry.gear_after_cyl'), e('geometry.pitch'), e('geometry.stroke') / 2, e('geometry.rod_length')
EY, NU, RHO, DJ = 206e9, 0.28, 7850.0, e('geometry.main_journal_diameter'); GY = EY / 2 / (1 + NU)
KB, SHELL, CLEAR = 8e9, e('geometry.main_bearing_shell_width'), (e('bearing.clearance_main_min') + e('bearing.clearance_main_max')) / 2                     # N/m: the maker's own figure for the X82 and X92 (WINGD_ALIGN table 2-1)
TOP, HALF = 0.0, 27.0                                             # first and last reading beside the connecting rod, degrees off bottom (read off the sketch on FD11 PDF 64)
LINE = [-14.0, -29.0]                                             # bearings of the shaft line: assumed, not published for this ship
LIMIT = {'cylinder 1': 76, 'inner cylinders': 54, 'last cylinder, with damper': [54, -76], 'sideways, all': 25}                  # 1/100 mm, MM2014 3103-1 p. 3
FD11 = {'after rubbing up, 15 C': {'T': [19, -11, -2, 9, 2, 5, 5, -8, -11, 3, 11], 'B': [0] * 11, 'E': [13, -3, -1, 0, -3, 2, 12, -4, -7, -2, 4], 'P': [4, -6, -1, 8, 4, 1, -6, -5, -5, 4, 7]},
        'before the shop test, coupled to the water brake, 27 C': {'T': [10, 2, 3, 4, -6, -5, -9, -6, -3, 16, 8], 'E': [9, 8, 5, 4, -6, 1, 6, 1, 3, 10, 7], 'P': [10, 4, 6, -3, 4, 3, 1, 3, 4, 13, 9], 'EB': [0, 0, 0, 0, 0, -1, 1, 0, 0, -1, 0]},
        'hot, 46 C': {'T': [19, -6, 9, 6, -4, 0, -3, -7, -1, 9, 1], 'E': [16, 5, 10, 2, -5, -5, 14, 2, 4, 8, 3], 'P': [18, 0, 12, 10, 7, 2, 4, 2, 3, 9, 5], 'EB': [0, 0, 0, 0, 0, 0, 3, 2, 2, 2, 2]}}   # plus is narrower than designed


def by_hand():
    """One throw in its own plane under an even bending moment M: angle between the journals and opening at the gauge, both times E / M."""
    t, b = e('crank.web_thickness'), (e('crank.web_width') + e('crank.web_width_at_pin')) / 2; Ip, Iw, Ij = np.pi / 64 * (e('geometry.crankpin_diameter') ** 4 - e('crank.pin_bore') ** 4), b * t ** 3 / 12, np.pi / 64 * DJ ** 4
    lp, lj = e('crank.pin_length'), PITCH - e('crank.pin_length') - 2 * t; angle = lp / Ip + 2 * R / Iw + lj / Ij; g = DJ / 2
    opening = lp / Ip * (R + g) + R * R / Iw + 2 * g * R / Iw; Ieq = PITCH / angle; q = {'angle_E_over_M_per_m3': angle, 'share_of_the_bend_in_the_webs': 2 * R / Iw / angle, 'opening_E_over_M_per_m2': opening, 'opening_mm_per_mm_per_m_of_bend': opening / angle, 'even_shaft_that_bends_as_much_mm': 1e3 * (64 * Ieq / np.pi) ** .25}
    # even beam on many stiff bearings, one lowered by d: three-moment equation, M falls off by -0.268 a bay. M at the low bearing 4.39, next -2.78, then 0.75 EI d / L^2, plus stretches the underside
    lam = np.sqrt(3) - 2; m = lambda k: 6 * ((k == 0) - np.sqrt(3) * lam ** k); d = 1e-4; EI = EY * Ieq; u = EI * d / PITCH ** 2
    q['per_0.1_mm'] = {'moments_at_bearings_kNm': [-m(k) * u / 1e3 for k in range(4)], 'reading_beside_1_100_mm': -1e5 * (m(0) + m(1)) * u / EY * opening, 'reading_one_further_1_100_mm': -1e5 * (m(1) + m(2)) * u / EY * opening, 'force_that_keeps_the_journal_down_kN': (2 * m(1) - 2 * m(0)) * u / PITCH / 1e3}
    w = (28.1e3 + e('masses.reciprocating') + e('masses.conrod_rotating_share') * e('masses.connecting_rod')) * G0; q['weight_on_one_bearing_kN'] = w / 1e3; q['lifts_clear_when_low_by_mm'] = 0.1 * w / 1e3 / q['per_0.1_mm']['force_that_keeps_the_journal_down_kN']; return q


FE = json.loads((ROOT / 'analysis/crank_throw_fe.json').read_text()); K12, F12, G12 = np.array(FE['stiffness_12x12']), np.array(FE['faces_from_weight_y_z_pin_y_z']), np.array(FE['opening_per_face_motion_then_loads'])
WHICH = 0                                                         # the gauge sits opposite the pin on the journal's own circle (WINGD_ALIGN figure 4-2); 1 is 18 mm from the edge of the flat, the other way to read MM2014 3103-1


def bar(l, d, di=0.0):
    """Timoshenko shaft, 12 x 12, same axes as the throw, and the end forces of its own weight per unit g along y and z."""
    A, I = np.pi / 4 * (d * d - di * di), np.pi / 64 * (d ** 4 - di ** 4); p = 12 * EY * I / (GY * 0.89 * A * l * l); K = np.zeros((12, 12)); c = EY * I / l ** 3 / (1 + p)
    for i, j, v in ((0, 6, EY * A / l), (3, 9, 2 * GY * I / l)): K[i, i] += v; K[j, j] += v; K[i, j] -= v; K[j, i] -= v
    for a, b, s in ((1, 5, 1), (2, 4, -1)):                       # y with rz, z with ry
        q = [a, b, a + 6, b + 6]; K[np.ix_(q, q)] += c * np.array([[12, 6 * l * s, -12, 6 * l * s], [6 * l * s, (4 + p) * l * l, -6 * l * s, (2 - p) * l * l], [-12, -6 * l * s, 12, -6 * l * s], [6 * l * s, (2 - p) * l * l, -6 * l * s, (4 + p) * l * l]])
    w = RHO * A * l; F = np.zeros((12, 2)); F[[1, 7], 0] = w / 2; F[5, 0], F[11, 0] = w * l / 12, -w * l / 12; F[[2, 8], 1] = w / 2; F[4, 1], F[10, 1] = -w * l / 12, w * l / 12; return K, F


class Shaft:
    """The whole shaft on its bearings. coupled=False leaves the propeller shaft off."""
    def __init__(s, n=N, gear_after=gap, angles=None, coupled=True, kb=KB, damper=True, order=None):
        s.n = n; X, _ = stations(e, n); X = X if n == N else np.array([i * PITCH + (2 * e('shaft_line.cyl_to_gear') - PITCH if i >= gear_after else 0) for i in range(n)]); order = order or e('running.firing_order')
        s.ang = np.zeros(n); s.ang[np.array(order) - 1] = -np.arange(n) * 360 / n                                    # where each pin stands when number 1 is at top, degrees
        x = [-e('shaft_line.flange_to_cyl1'), X[0] - PITCH / 2 - e('shaft_line.thrust_bearing_span')]; span, brg = [('bar', DJ, 0)], [1]
        x.append(X[0] - PITCH / 2); span.append(('bar', DJ, 0)); brg.append(2)
        for c in range(n):
            x.append(X[c] + PITCH / 2); span.append(('throw', c)); brg.append(len(x) - 1)
            if c + 1 == gear_after: mid = (X[c] + X[c + 1]) / 2; x += [mid - .18, mid + .18, X[c + 1] - PITCH / 2]; span += [('bar', DJ, 0), ('bar', 1.5, 0), ('bar', DJ, 0)]; s.gear = len(x) - 3; brg.append(len(x) - 1)
        x.append(X[-1] + e('shaft_line.last_cyl_to_damper')); span.append(('bar', DJ, 0)); s.free = len(x) - 1; s.fly = 0; s.mb = brg; s.line = []
        if coupled:
            pts = [x[0]] + LINE
            for a, b in zip(pts, pts[1:]): span.append(('line', x.index(a), len(x), abs(b - a), e('shaft.line_diameter'))); x.append(b); s.line.append(len(x) - 1)
        s.x = np.array(x); s.span = span; m = 6 * len(x); s.K0 = np.zeros((m, m)); s.W = np.zeros((m, 2)); s.throws = []; k = 0
        for q in span:
            if q[0] == 'line': i, j = q[2], q[1]; Kb, Fb = bar(q[3], q[4]); d = np.r_[6 * i:6 * i + 6, 6 * j:6 * j + 6]; s.K0[np.ix_(d, d)] += Kb; s.W[d] += Fb; continue
            d = np.arange(6 * k, 6 * k + 12); k += 1
            if q[0] == 'throw': s.throws.append(d)
            else: Kb, Fb = bar(x[k] - x[k - 1], q[1], q[2]); s.K0[np.ix_(d, d)] += Kb; s.W[d] += Fb
        for i, mass in ((s.fly, e('masses.flywheel')), (s.gear, 2315 + 1386), (s.free, 20981 if damper else 0)): s.W[[6 * i + 1], 0] += mass; s.W[[6 * i + 2], 1] += mass   # kg: flywheel published, gear wheel and damper from cad/masses.json
        s.W[7:9, [0, 1]] += np.eye(2) * RHO * np.pi / 4 * ((2 * e('crank.collar_radius')) ** 2 - DJ ** 2) * (e('crank.collar_x1') - e('crank.collar_x0')) / 2; s.W[13:15, [0, 1]] += np.eye(2) * RHO * np.pi / 4 * ((2 * e('crank.collar_radius')) ** 2 - DJ ** 2) * (e('crank.collar_x1') - e('crank.collar_x0')) / 2
        s.kb = kb; s.off = np.linspace(-.4, .4, 5) * SHELL; s.up = e('masses.reciprocating'); s.rot = e('masses.conrod_rotating_share') * e('masses.connecting_rod')
        s.own = np.array([6 * i + j for i in brg for j in (1, 2, 4, 5)]); s.rest_of = np.setdiff1d(np.arange(m), s.own); s.at = {}                   # what a bearing touches: a journal's y, z and its two slopes
        s.Y, s.Z = np.zeros((2, 5 * len(brg), len(s.own)))
        for b in range(len(brg)):
            for r, o in enumerate(s.off): s.Y[5 * b + r, 4 * b], s.Y[5 * b + r, 4 * b + 3], s.Z[5 * b + r, 4 * b + 1], s.Z[5 * b + r, 4 * b + 2] = 1, o, 1, -o

    def turned(s, th):
        """Number 1 th degrees after top: stiffness and loads as the main bearings see them, and the gauges (1/100 mm, plus is open) as G u + g0."""
        K = s.K0.copy(); F = -G0 * s.W[:, 1].copy(); G, g0 = [], []
        for d, a in zip(s.throws, np.radians(s.ang + th)):
            c, sn = np.cos(a), np.sin(a); Q = np.array([[1, 0, 0], [0, c, -sn], [0, sn, c]]); T = np.zeros((12, 12))                      # rows: throw's own x, y, z in ship's x, y (exhaust side), z (up)
            for i in range(4): T[3 * i:3 * i + 3, 3 * i:3 * i + 3] = Q
            K[np.ix_(d, d)] += T.T @ K12 @ T; lam = R / L * sn; tan = lam / np.sqrt(1 - lam * lam); push = np.array([0, s.up * G0 * tan, -(s.up + s.rot) * G0]); own = Q @ push; grav = Q @ np.array([0, 0, -G0])
            load = np.array([grav[1], grav[2], own[1], own[2]]); F[d] += T.T @ (F12 @ load); g = G12[WHICH]; row = np.zeros(len(F)); row[d] = g[:12] @ T; G.append(row); g0.append(g[12:] @ load)
        K[3, 3] += 1e12; K[6, 6] += 1e12                          # the turning gear holds the flywheel, the thrust bearing the first journal
        for i in s.line: K[6 * i + 1, 6 * i + 1] += 1e9; K[6 * i + 2, 6 * i + 2] += 1e9
        b, c, G = s.own, s.rest_of, np.array(G) * 1e5; X = np.linalg.solve(K[np.ix_(c, c)], np.c_[K[np.ix_(c, b)], F[c]])                      # everything but the journals in the bearings is eliminated: exact, and small
        return K[np.ix_(b, b)] - K[np.ix_(b, c)] @ X[:, :-1], F[b] - K[np.ix_(b, c)] @ X[:, -1], G[:, b] - G[:, c] @ X[:, :-1], np.array(g0) * 1e5 + G[:, c] @ X[:, -1]

    def rest(s, th, low, side=None, u0=None, cover=0.0):
        """Where the shaft comes to lie. low, side: how far each main bearing sits below and to the exhaust side of the line, m. cover 0: the lower shell is worn
        and the upper one stays where it was; 1: the whole bearing has sunk, cover and all."""
        if th not in s.at: s.at[th] = s.turned(th)
        K, F, G, g0 = s.at[th]; side = np.zeros(len(low)) if side is None else side
        c, k = CLEAR / 2, s.kb / len(s.off); Y, Z = np.vstack([s.Y, s.Y]), np.vstack([s.Z, s.Z]); low = np.repeat(np.asarray(low), len(s.off)); my, mz = np.tile(np.repeat(side, len(s.off)), 2), np.r_[c - low, c - cover * low]      # lower and upper shell, two half circles: their centres, seen from where the journal lies when all is in line
        half = np.r_[np.full(len(low), -1.0), np.ones(len(low))]
        def push(u): y, z = Y @ u - my, Z @ u - mz; q = np.hypot(y, z); return y, z, np.maximum(q, 1e-12), np.maximum(q - c, 0) * (z * half >= 0)
        def energy(u): return .5 * u @ (K @ u) - F @ u + .5 * k * (push(u)[3] ** 2).sum()
        u = np.linalg.solve(K + k * s.Z.T @ s.Z + 1e-3 * k * s.Y.T @ s.Y, F - k * s.Z.T @ low) if u0 is None else u0
        J = energy(u); i = np.arange(len(F))
        for it in range(80):                                      # Newton with a halved step where the energy would rise
            y, z, q, pen = push(u); ny, nz = y / q, z / q; An, At = ny[:, None] * Y + nz[:, None] * Z, -nz[:, None] * Y + ny[:, None] * Z; g = K @ u - F + k * An.T @ pen
            H = K + k * (An * (pen > 0)[:, None]).T @ An + k * (At * (pen / q)[:, None]).T @ At; H[i, i] += 1e3; du = -np.linalg.solve(H, g); a = 1.0
            while a > 1e-4 and energy(u + a * du) > J + 1e-12 * abs(J): a /= 2
            u = u + a * du; J = energy(u)
            if abs(g @ du) < 1e-9 * max(abs(J), 1): break
        y, z, q, pen = push(u); return u, (-k * pen * z / q).reshape(2, -1, len(s.off)).sum((0, 2)), G @ u + g0

    def readings(s, low, side=None, cover=0.0):
        """Every throw in its five positions; loads of the bearings, least and middle over the turn. Vertical = top minus bottom, sideways = exhaust side minus pump side."""
        low = np.asarray(low, float); P = np.zeros((s.n, 5)); loads, u, seen = [], None, {}
        want = [(c, i, (t - s.ang[c]) % 360) for c in range(s.n) for i, t in enumerate((180 + HALF, 270, 0, 90, 180 - HALF))]
        for c, i, th in sorted(want, key=lambda q: q[2]):
            th = round(th, 4)
            if th not in seen: u, f, seen[th] = s.rest(th, low, side, u, cover); loads.append(f)
            P[c, i] = seen[th][c]
        f = np.array(loads); return {'five': P - P[:, :1], 'vertical': P[:, 2] - (P[:, 0] + P[:, 4]) / 2, 'sideways': P[:, 3] - P[:, 1], 'load_mean_kN': f.mean(0) / 1e3, 'load_least_kN': f.min(0) / 1e3}


SEEN = 6.0                                                        # 1/100 mm: the manual sends you back to measure again when first and last reading differ by more, so less than this is not a finding
LEAST = 0.21                                                      # least standing load on a bearing in service over the weight of crank and running gear, the same in all sizes of WINGD_ALIGN tables 2-1 and 3-6 (X92 110 of 523 kN, X82 80 of 422, RT-flex58T-E 30 of 138)


def root(f, a, b, n=18):
    """Smallest drop, mm, at which f turns true; None when it never does."""
    if not f(b): return None
    for _ in range(n):
        m = (a + b) / 2; a, b = (a, m) if f(m) else (m, b)
    return b


if __name__ == '__main__':
    parent_only('This reads gauge limits and test sheets of the 960 x 2500 mm engine and a solid model of its throw.')
    h = by_hand(); p = h['per_0.1_mm']; Kr = np.linalg.inv(K12[6:, 6:]); u4, u5 = Kr[:, 4], Kr[:, 5]; dia = lambda c: 1e3 * (64 * PITCH / (EY * c) / np.pi) ** .25
    fe = {'angle_E_over_M_per_m3': EY * u4[4], 'opening_E_over_M_per_m2': abs(EY * G12[0, 6:12] @ u4), 'even_shaft_that_bends_as_much_mm': dia(u4[4]), 'the_same_across_the_throw_mm': dia(u5[5]), 'gauge_at_the_other_mark_reads_more_by_pct': 100 * (G12[1, 6:12] @ u4 / (G12[0, 6:12] @ u4) - 1)}
    print(f"one throw, bent in its own plane: by hand it gives like an even shaft of {h['even_shaft_that_bends_as_much_mm']:.0f} mm, {h['share_of_the_bend_in_the_webs'] * 100:.0f} % of it in the webs; as a solid {fe['even_shaft_that_bends_as_much_mm']:.0f}, and {fe['the_same_across_the_throw_mm']:.0f} across it. The maker's own equivalents, longer strokes: 0.53 to 0.57 of the journal; ours {fe['even_shaft_that_bends_as_much_mm'] / DJ / 1e3:.2f}")
    print(f"by hand, one bearing 0.1 mm low, all journals held down: {p['reading_beside_1_100_mm']:+.0f} beside it, {p['reading_one_further_1_100_mm']:+.0f} one further, 1/100 mm; that takes {p['force_that_keeps_the_journal_down_kN']:.0f} kN and only {h['weight_on_one_bearing_kN']:.0f} lies there, so the journal hangs clear from {h['lifts_clear_when_low_by_mm']:.2f} mm on")
    s = Shaft(); nb = len(s.mb); z = np.zeros(nb); base = s.readings(z); fc = (28.1e3 + e('masses.reciprocating') + e('masses.conrod_rotating_share') * e('masses.connecting_rod') - RHO * np.pi / 4 * .616 ** 2 * PITCH) * G0 / 1e3; least = LEAST * fc
    beside = lambda b: [c for c in ((b - 2, b - 1) if b > 1 else (0,)) if 0 <= c < N] if b - 2 < gap else [c for c in (b - 3, b - 2) if gap <= c < N]              # throws on both sides of bearing b (0 is the thrust bearing's far one)
    beside = lambda b: [c for c in range(N) if abs(s.x[s.mb[b]] - (stations(e, N)[0][c] - PITCH / 2)) < 1e-6 or abs(s.x[s.mb[b]] - (stations(e, N)[0][c] + PITCH / 2)) < 1e-6]
    def low(b, mm): q = z.copy(); q[b] = mm * 1e-3; return q
    one = []
    for b in range(nb):
        ch = {f'{mm}': s.readings(low(b, mm)) for mm in (.1, .3, .5)}; f = lambda mm: np.abs(s.readings(low(b, mm))['vertical'] - base['vertical']).max()
        one.append({'bearing': b + 1, 'x_m': s.x[s.mb[b]], 'throws_beside': [c + 1 for c in beside(b)], 'change_1_100_mm': {k: r['vertical'] - base['vertical'] for k, r in ch.items()}, 'largest_change': {k: float(np.abs(r['vertical'] - base['vertical']).max()) for k, r in ch.items()}, 'largest_reading': {k: float(np.abs(r['vertical']).max()) for k, r in ch.items()},
                    'neighbours_apart_most': {k: float(np.abs(np.diff(r['vertical'])).max()) for k, r in ch.items()}, 'load_kN': {'in line': base['load_mean_kN'][b], **{k: r['load_mean_kN'][b] for k, r in ch.items()}},
                    'gauge_shows_from_mm': root(lambda mm: f(mm) >= SEEN, 0, 1.0), 'below_the_least_load_from_mm': root(lambda mm: s.readings(low(b, mm))['load_least_kN'][b] < least, 0, 1.0), 'hangs_clear_all_round_from_mm': root(lambda mm: s.readings(low(b, mm))['load_mean_kN'][b] < 1e-6, 0, 1.0), 'largest_change_ever': f(1.0)})
    np.set_printoptions(linewidth=230, precision=1, suppress=True)
    print(f'14 throws on {nb} bearings, all in line, weight alone: top minus bottom', base['vertical'].round(1), 'sideways at most', np.abs(base['sideways']).max().round(1), '; loads', base['load_mean_kN'].round(), f'kN; least the maker would want {least:.0f}')
    for r in one: print(f"  bearing {r['bearing']:2d} (beside throws {r['throws_beside']}): " + '; '.join(f"{k} mm: " + ' '.join(f"{r['change_1_100_mm'][k][c - 1]:+.0f}" for c in r['throws_beside']) + f", most {r['largest_change'][k]:.0f}" for k in ('0.1', '0.3', '0.5')) + f" | seen from {r['gauge_shows_from_mm'] or np.nan:.2f}, too light from {r['below_the_least_load_from_mm'] or np.nan:.2f}, hangs from {r['hangs_clear_all_round_from_mm'] or np.nan:.2f}")
    r = Shaft(kb=1e12); q0, q1 = r.readings(z), r.readings(low(6, .01)); stiff = (q1['vertical'] - q0['vertical'])[[4, 5, 3, 6]] * 10; print(f"  the hand sum against the code, bearing 7, every bearing rigid and no journal lifting, per 0.1 mm: beside {stiff[0]:+.0f} {stiff[1]:+.0f} (hand {p['reading_beside_1_100_mm']:+.0f}), one further {stiff[2]:+.0f} {stiff[3]:+.0f} (hand {p['reading_one_further_1_100_mm']:+.0f})")
    few = []
    for grp in ((7,), (7, 8), (6, 7, 8), (5, 6, 7, 8), (9, 10)):
        for mm in (.1, .2, .3, .5, 1.0): r = s.readings(np.isin(np.arange(nb) + 1, grp) * mm * 1e-3); few.append({'bearings': list(grp), 'worn_mm': mm, 'largest_change': float(np.abs(r['vertical'] - base['vertical']).max()), 'largest_reading': float(np.abs(r['vertical']).max()), 'loads_kN': r['load_mean_kN'][np.array(grp) - 1]})
        print(f"  worn together, bearings {list(grp)}: " + ', '.join(f"{q['worn_mm']} mm change {q['largest_change']:.0f}" for q in few[-5:]))
    # other shapes of wear
    xb = s.x[s.mb]; xi = (xb - xb[0]) / (xb[-1] - xb[0]); crank = np.arange(nb) >= 1; shapes = {
        'every bearing worn by 0.3 mm, line shaft too': None, 'every main bearing worn by 0.3 mm, line shaft not': np.full(nb, .3), 'a slope, 0 at the driving end to 1 mm at the free end': xi, 'a smooth sag of 1 mm in the middle of the engine': 4 * xi * (1 - xi), 'a smooth hog of 1 mm': -4 * xi * (1 - xi),
        'bearings 7 and 8 both 0.3 mm low': np.isin(np.arange(nb), (6, 7)) * .3, 'every second bearing 0.1 mm low': (np.arange(nb) % 2) * .1, 'bearing 7 worn by 0.6 mm': np.isin(np.arange(nb), (6,)) * .6, 'bearing 7 sunk by 1.0 mm, cover and all': np.isin(np.arange(nb), (6,)) * 1.0}
    other = {}
    for k, q in shapes.items():
        r = base if q is None else s.readings(q * 1e-3, cover=float('cover' in k)); other[k] = {'change_1_100_mm': r['vertical'] - base['vertical'], 'largest_change': float(np.abs(r['vertical'] - base['vertical']).max()), 'largest_change_away_from_throw_1': float(np.abs(r['vertical'] - base['vertical'])[1:].max()), 'largest_reading': float(np.abs(r['vertical']).max()), 'least_load_kN': float(r['load_least_kN'].min())}
    for mm in (.1, .3): r = s.readings(z, low(6, mm)); other[f'bearing 7 set {mm} mm sideways'] = {'change_sideways_1_100_mm': r['sideways'] - base['sideways'], 'largest_change': float(np.abs(r['sideways'] - base['sideways']).max()), 'largest_change_vertical': float(np.abs(r['vertical'] - base['vertical']).max())}
    for k, q in other.items(): print(f"  {k}: change at most {q['largest_change']:.0f}" + (f" ({q['largest_change_away_from_throw_1']:.0f} away from throw 1), least load {q['least_load_kN']:.0f} kN" if 'least_load_kN' in q else f" sideways, {q['largest_change_vertical']:.0f} up and down"))
    sag = other['a smooth sag of 1 mm in the middle of the engine']['largest_change_away_from_throw_1']; print(f"  a smooth sag has to reach {(LIMIT['inner cylinders'] - np.abs(base['vertical'][1:-1]).max()) / sag:.1f} mm before an inner throw passes the limit of 54")
    # what the assumed numbers do: bearing 7, 0.3 mm
    sens = {}
    for k, kw, wh in (('as above', {}, 0), ('bearings half as stiff', dict(kb=4e9), 0), ('bearings twice as stiff', dict(kb=16e9), 0), ('gauge 18 mm from the edge', {}, 1), ('no propeller shaft', dict(coupled=False), 0), ('no damper at the free end', dict(damper=False), 0)):
        WHICH = wh; t = Shaft(**kw); b0 = t.readings(z); r = t.readings(low(6, .3)); r1 = t.readings(low(6, .1)); fn = lambda mm: t.readings(low(6, mm)); sens[k] = {'beside_0.1': (r1['vertical'] - b0['vertical'])[[4, 5]], 'beside_0.3': (r['vertical'] - b0['vertical'])[[4, 5]], 'hangs_from_mm': root(lambda mm: fn(mm)['load_mean_kN'][6] < 1e-6, 0, 1.0), 'in_line_first_and_last': b0['vertical'][[0, -1]]}
        print(f"  if {k}: bearing 7 low by 0.1 {sens[k]['beside_0.1'].round(1)}, by 0.3 {sens[k]['beside_0.3'].round(1)}, hangs from {sens[k]['hangs_from_mm']:.2f} mm; in line, first and last throw {sens[k]['in_line_first_and_last'].round(1)}")
    WHICH = 0
    # the sister on the test bed
    o11 = [1, 6, 11, 4, 3, 7, 10, 2, 5, 9, 8]; t = Shaft(n=11, gear_after=6, order=o11, coupled=False); n11 = len(t.mb); z11 = np.zeros(n11); b11 = t.readings(z11); A = np.array([(t.readings(np.eye(n11)[b] * 2e-5)['vertical'] - b11['vertical']) / .02 for b in range(n11)]).T      # 1/100 mm per mm
    test = {'ours_in_line': b11['vertical'], 'ours_in_line_sideways': b11['sideways'], 'sheets': {}}
    for k, q in FD11.items():
        last = np.array(q.get('EB', [0] * 11)) / 2 if 'EB' in q else 0; v = -(np.array(q['T']) - last); sd = -(np.array(q['E']) - np.array(q['P'])); H = np.linalg.pinv(A, rcond=.05) @ (v - b11['vertical'])                  # the sheet counts plus as narrower
        test['sheets'][k] = {'vertical_measured': v, 'sideways_measured': sd, 'rms_measured': float(np.sqrt((v ** 2).mean())), 'rms_left_after_ours': float(np.sqrt(((v - b11['vertical']) ** 2).mean())), 'correlation': float(np.corrcoef(v, b11['vertical'])[0, 1]), 'bearing_heights_that_would_explain_the_rest_mm': H, 'their_rms_mm': float(H.std()), 'rms_off_a_smooth_curve_mm': float((H - np.polyval(np.polyfit(np.arange(n11), H, 2), np.arange(n11))).std()), 'neighbours_apart_most': float(np.abs(np.diff(v)).max()), 'share_of_the_limit_most': float(np.abs(v).max() / 54)}
        print(f"  11-cylinder sister, {k}: measured", v.astype(int), f"rms {test['sheets'][k]['rms_measured']:.1f}; ours in line", b11['vertical'].round(0).astype(int), f"leaves {test['sheets'][k]['rms_left_after_ours']:.1f}, correlation {test['sheets'][k]['correlation']:.2f}; bearing heights {test['sheets'][k]['rms_off_a_smooth_curve_mm'] * 1e3:.0f} micrometres rms off a smooth curve would explain it")
    # what the limit means in the steel: web bent by the even moment that gives the limit
    Mlim = LIMIT['inner cylinders'] / 2 * 1e-5 * EY / fe['opening_E_over_M_per_m2']; b_, t_ = e('crank.web_width_at_pin'), e('crank.web_thickness'); steel = {'moment_kNm': Mlim / 1e3, 'web_bending_MPa': Mlim / (b_ * t_ ** 2 / 6) / 1e6, 'note': 'nominal, up and down once a turn; IACS UR M53 sets 30 N/mm2 aside in a crosshead engine for misalignment, bedplate and axial vibration together, at the fillet'}
    print(f"  at the limit of 54 an even bend puts {steel['web_bending_MPa']:.1f} N/mm2 into the web beside the pin, up and down once a turn")
    out = {'about': __doc__.split('\n')[0], 'reading': 'opening between the webs with the crankpin at top minus with it at bottom, 1/100 mm, plus is wider at top', 'by_hand': h, 'solid_throw': fe, 'bearing_stiffness_N_m': {'v': KB, 'kind': 'published', 'src': 'WINGD_ALIGN table 2-1, X82 and X92; not printed for the 96C'}, 'limits': LIMIT, 'limits_src': 'MM2014 3103-1 p. 3, normal ship service', 'not_a_finding_below': SEEN, 'least_load_kN': least,
           'in_line': {k: v for k, v in base.items()}, 'one_bearing_low': one, 'worn_together': few, 'other_wear': other, 'hand_against_code_per_0.1_mm': {'code, rigid bearings, nothing lifts: throws 5 6 4 7': stiff, 'hand beside, one further': [p['reading_beside_1_100_mm'], p['reading_one_further_1_100_mm']]}, 'if': sens, 'sister_on_the_test_bed': test, 'steel_at_the_limit': steel}
    m = [r for r in one if 3 <= r['bearing'] <= nb - 1]; g = lambda k: [min(r[k] for r in m), max(r[k] for r in m)]; out['headline'] = {'seen_from_mm': g('gauge_shows_from_mm'), 'too_light_from_mm': g('below_the_least_load_from_mm'), 'hangs_from_mm': g('hangs_clear_all_round_from_mm'), 'most_one_worn_inner_bearing_can_ever_change_1_100_mm': max(r['largest_change_ever'] for r in m), 'neighbouring_throws_apart_with_one_hanging': [min(r['neighbours_apart_most']['0.5'] for r in m), max(r['neighbours_apart_most']['0.5'] for r in m)], 'neighbours_flag_scaled': [54 * .47 / .76, 54 * .56 / .76], 'inner_limit_1_100_mm': 54, 'beside_bearing_7': {k: one[6]['change_1_100_mm'][k][[4, 5]] for k in ('0.1', '0.3', '0.5')}}
    write('deflection.json', out); q = out['headline']; print('headline:', q)
