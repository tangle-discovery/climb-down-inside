#!/usr/bin/env python3
"""Where the heat into the walls goes, set from the maker's own metal temperatures instead of the fuel. Writes validation/heat_split.json (half a minute).

  python3 analysis/cycle_heat_split.py

The cycle's film factor is tuned on fuel, so it cannot say how much heat piston, cover and liner take. Four things here never touch the fuel:
  crown   isotherms and measured temperatures of the 11RTA96C piston (WNSD1997 figs 60 and 62, PDF 44 and 45), read off by scale: steel conducts what the gas gives
  liner   six measured wall temperatures (fig 62) against the liner section of analysis/liner.py, one factor on its gas film
  cage    heat the leaving gas gives to the water-cooled valve cage: pipe flow, crank angle by crank angle
  cover   no cooling bore depth is printed for it, so it is what two makers' jacket water leaves over: the weakest of the four
Last, the cycle runs with that heat and nothing tuned on fuel, to see where the fuel lands."""
import json, math, sys, tempfile
from pathlib import Path

import numpy as np
from scipy.optimize import brentq
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import spsolve

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cycle, cycle_tune, cycle_validate, liner, shoptest

ROOT = Path(__file__).resolve().parent.parent
K_STEEL = (36., 39., 42.)          # W/mK, chromium molybdenum steel near 300 C; no grade is printed for the crown
# Fig 60, calculated by the maker "at MCR output assuming the same heat input as an RTA84C": mean spacing of the 20 K isotherms under the face, as K/mm, by radius in mm.
ISOTHERMS = [(0, 50, 3.64), (50, 100, 4.55), (100, 200, 6.26), (200, 300, 7.38), (300, 400, 7.01), (400, 440, 5.91), (440, 480, 3.37)]
SLOPE = [(0, 200, 1.0), (200, 300, 1.012), (300, 400, 1.04), (400, 480, 1.05)]            # face area over its plan area, from the outline
# The five rings of cooling bores: radius mm, steel over the bore mm, face C, end of the bore C. First as calculated (fig 60), then as measured (fig 62, 54,340 kW at 90 rpm).
CALCULATED = [(95, 32.1, 394, 220), (167, 22.7, 400, 241), (245, 17.7, 384, 240), (316, 16.7, 384, 262), (398, 18.5, 400, 262)]
MEASURED = [(95, 33.0, 365, 151), (167, 23.5, 364, 172), (245, 16.7, 364, 175), (316, 17.2, 370, 179), (398, 19.4, 376, 183)]
BORE_R, CELL_R, BORE_LENGTH = .0235, (.038, .042, .046), .12                              # bore radius, half the distance between bores as a round cell, m, fig 62
OIL = (50., 65.)                                                                           # C, piston oil 43 in, 64 out on the shop test, FD11 PDF 50
# Fig 62, liner: depth below the joint mm, lowest and highest C round the bore.
WALL = [(45, 254, 292), (157, 208, 258), (207.6, 221, 269), (272, 208, 255), (378, 180, 193), (479, 176, 193)]
MAKERS = {'Sulzer 12RTA96C, 68,640 kW (WHR2004)': dict(shaft=49.3, exhaust=25.4, cooler=14.1, jacket=6.3, oil=4.3, radiation=.6),
          'MAN 12S90ME-C9.2, 69,720 kW (MANWHRS2014 PDF 5)': dict(shaft=49.3, exhaust=25.5, cooler=16.5, jacket=5.2, oil=2.9, radiation=.6)}
RUB = dict(rings=59, guide_shoes=23, bearings=12, skirt=4, rod_seal=2)                      # share of the friction, percent, OVERGAARD thesis fig 5a, PDF 30, calculated at full load


def cell(t, a, h, k, d=.00125):
    """One cooling bore in its round share of the crown, 1 W/m2 into the face, film h on bore and underside. K above the oil at the face over the bore and at the bore's end."""
    nr, nz = round(a / d), round((t + BORE_LENGTH) / d); r, z = (np.arange(nr) + .5) * d, (np.arange(nz) + .5) * d; y = z - t; rc = .7 * BORE_R
    hole = np.where(y < 0, -1, np.where(y < rc, BORE_R - rc + np.sqrt(np.maximum(0, rc ** 2 - (rc - y) ** 2)), BORE_R)); on = r[None, :] >= hole[:, None]
    n = on.sum(); idx = -np.ones(on.shape, int); idx[on] = np.arange(n); I, J, V, D, q = [], [], [], np.zeros(n), np.zeros(n)
    ring = np.broadcast_to(2 * math.pi * r * d, on.shape); side = np.broadcast_to(2 * math.pi * (r[:-1] + d / 2) * d, (nz, nr - 1)); film = 1 / (1 / h + d / 2 / k)
    def link(a_, b_, g): I.extend([a_, b_]); J.extend([b_, a_]); V.extend([-g, -g]); np.add.at(D, a_, g); np.add.at(D, b_, g)
    m = on[:, :-1] & on[:, 1:]; link(idx[:, :-1][m], idx[:, 1:][m], k * side[m] / d)
    m = on[:-1] & on[1:]; link(idx[:-1][m], idx[1:][m], k * ring[:-1][m] / d)
    m = on[:, 1:] & ~on[:, :-1]; np.add.at(D, idx[:, 1:][m], film * side[m]); m = on[:-1] & ~on[1:]; np.add.at(D, idx[:-1][m], film * ring[:-1][m]); np.add.at(D, idx[-1][on[-1]], film * ring[-1][on[-1]])
    q[idx[0]] = ring[0]; I, J, V = np.concatenate(I + [np.arange(n)]), np.concatenate(J + [np.arange(n)]), np.concatenate(V + [D]); T = spsolve(coo_matrix((V, (I, J)), shape=(n, n)).tocsc(), q)
    return T[idx[0, 0]] + d / 2 / k, T[idx[round(t / d) - 1, 0]] * film / h


def crown():
    """Heat flux into the piston crown, kW/m2 of plan area, three ways: isotherms, bore cells on the calculated temperatures (a check of the method), bore cells on the measured ones."""
    edge = np.arange(480) + .5; at = lambda T: np.select([(edge >= a) & (edge < b) for a, b, _ in T], [v for *_, v in T])
    iso = float((at(ISOTHERMS) * at(SLOPE) * edge).sum() / edge.sum())                      # K/mm times W/mK is kW/m2
    def rings(points, k, a, oil):
        out = []
        for _, t, face, end in points:
            f = lambda lh: (lambda c: c[1] / c[0])(cell(t / 1000, a, math.exp(lh), k)) - (end - oil) / (face - oil)
            out.append((face - oil) / cell(t / 1000, a, math.exp(brentq(f, math.log(200), math.log(1e5), xtol=1e-3)), k)[0] / 1e3)
        return out
    rad = [p[0] for p in MEASURED]; use = lambda q: float(sum(v * r for v, r in zip(q, rad)) / sum(rad))
    mid = dict(k=K_STEEL[1], a=CELL_R[1], oil=57.5); calc, meas = rings(CALCULATED, **mid), rings(MEASURED, **mid)
    ratio = use(meas) / use(calc); band = [use(rings(MEASURED, **{**mid, **c})) / use(rings(CALCULATED, **{**mid, **c})) for c in ({'a': CELL_R[0]}, {'a': CELL_R[2]}, {'oil': OIL[0]}, {'oil': OIL[1]})]
    return dict(isotherms_kW_m2=[round(iso * k) for k in K_STEEL], by_ring_radius_mm=rad, by_ring_isotherms=[round(39 * float(np.interp(r, [(a + b) / 2 for a, b, _ in ISOTHERMS], [g for *_, g in ISOTHERMS]))) for r in rad], by_ring_cell_on_calculated=[round(v) for v in calc], by_ring_cell_on_measured=[round(v) for v in meas],
                measured_over_calculated=round(ratio, 2), measured_over_calculated_band=[round(min(band), 2), round(max(band), 2)], measured_kW_m2=[round(iso * k * ratio) for k in K_STEEL])


def liner_fit(e, c):
    """Factor on the gas film of analysis/liner.py that brings its wall nearest to the six measured depths."""
    z, T = np.array([w[0] for w in WALL]) / 1000, np.array([(w[1] + w[2]) / 2 for w in WALL]); F = np.arange(.4, 1.61, .1); out = {}
    for name, (k, water) in {'used': (45, 1), 'conductivity 40': (40, 1), 'conductivity 50': (50, 1), 'water film x0.7': (45, .7), 'water film x1.4': (45, 1.4)}.items():
        L = liner.Liner(cycle.with_values(e, **{'liner.conductivity': k})); w = L.water(1.0); w['h_bore'] *= water; sec = liner.Section(L, w, c['Tscav'], .005, .010); runs = [liner.wall(L, c, f, sec=sec, water=w) for f in F]
        P = np.array([np.interp(z, r['z'], r['Tw']) - 273.15 for r in runs]); fine = np.linspace(F[0], F[-1], 241); rms = lambda pick: ((np.array([np.interp(fine, F, P[:, i]) for i in pick]).T - T[pick]) ** 2).mean(1) ** .5; r = rms([0, 1, 2, 3, 4, 5]); j = int(r.argmin())
        out[name] = dict(factor=round(float(fine[j]), 2), rms_K=round(float(r[j]), 1), gas_kW=round(float(np.interp(fine[j], F, [x['gas_heat'] for x in runs])) / 1e3), rubbing_kW=round(runs[0]['friction_heat'] / 1e3), upper_four_depths=round(float(fine[int(rms([0, 1, 2, 3]).argmin())]), 2),
                         each_depth=[round(float(np.interp(T[i], P[:, i], F)), 2) for i in range(6)], wall_C=[round(float(np.interp(fine[j], F, P[:, i]))) for i in range(6)])
    return dict(depth_mm=[w[0] for w in WALL], measured_C=[round(float(t)) for t in T], runs=out)


def cage(e, load=1.0, D=.46, L=1.05):
    """kW a cylinder from the leaving gas into the water-cooled duct of the valve cage (FD11 PDF 15): smooth pipe, pipe with entrance effect, and Nu = 0.07 Re^0.75 (DEPCIK2002)."""
    q = cycle.solve(e, load); m, T = np.maximum(np.nan_to_num(q['mdotOut']), 0), np.array(q['Tmixed']); T = T * q['TexhBeforeTurbine'] * m.sum() / (m * T).sum()      # what leaves is the mixed upper zone, scaled to the temperature before the turbine
    mu = 1.716e-5 * (T / 273.15) ** 1.5 * 383.55 / (T + 110.4); Re = 4 * m / (math.pi * D * mu); pipe = .023 * Re ** .8 * .72 ** .3; out = []
    for Nu in (pipe, pipe * (1 + (D / L) ** .7), .07 * Re ** .75):
        h, Tw = Nu * mu * 1100 / .72 / D, 400.
        for _ in range(30): Q = float(np.mean((h * (T - Tw))[:-1])); Tw = 355 + Q * (.03 / 45 + 1 / 3000)                                                            # 30 mm of iron and the water film behind it
        out.append(round(Q * math.pi * D * L / 1e3))
    return out


def without_fuel(film, ratio):
    """The shop test at full load with this wall heat and compression ratio, timing and turbine set as before. The fuel is left to come out as it likes."""
    names, knobs = cycle_tune.NAMES[:3], cycle_tune.KNOBS[:3]; e = cycle.with_values(shoptest.engine11(), **{'heat.film_factor': film, 'heat.hot_face_ratio': ratio}); run = shoptest.run('R100'); want = shoptest.measured(run); w = np.array([want[k] for k in names]); x = np.array([cycle.get(e, k) for k in knobs], float)
    sol = lambda x: cycle.solve(cycle.with_values(e, **dict(zip(knobs, map(float, x)))), trace=False, **shoptest.settings(run)); f = lambda q: np.array([q[k] for k in names]) - w
    q = sol(x); r = f(q); J = np.array([(f(sol(x + np.eye(3)[j] * cycle_tune.STEP[j])) - r) / cycle_tune.STEP[j] for j in range(3)]).T
    for _ in range(20):
        if (abs(r) < (.03, .03, .0005)).all(): break
        dx = np.linalg.solve(J, -r); q = sol(x + dx); s = f(q); J += np.outer(s - r - J @ dx, dx) / (dx @ dx); x, r = x + dx, s
    base = cycle.with_values(cycle.load_engine(), **{'heat.film_factor': film, 'heat.hot_face_ratio': ratio, knobs[0]: float(x[0]), knobs[1]: float(x[1]), knobs[2]: float(x[2]) * 14 / 11}); rows = []
    s = shoptest.engine11(base)
    for r in shoptest.rows():
        if r['run'] not in ('R25', 'R50', 'R70', 'R85', 'R100', 'R110', 'R50C') or not shoptest.measured(r).get('bsfc') or r['run'] == 'R50C': continue
        rows.append(('11RT-flex96C', r['load_pct'], 100 * (cycle.solve(s, trace=False, **shoptest.settings(r))['bsfc'] / shoptest.measured(r)['bsfc'] - 1)))
    for name in cycle_validate.BRANDS:
        b = cycle_validate.brand_engine(name, base)
        for l, m in cycle_validate.brand_rows(name):
            if 'bsfc' in m: rows.append((name, l, 100 * (cycle.solve(b, l / 100, trace=False)['bsfc'] / m['bsfc'] - 1)))
    rms = lambda v: round(float(np.mean(np.square(v)) ** .5), 2); by = {}
    for n, l, d in rows: by.setdefault(n, []).append(d)
    return dict(full_load_fuel=round(float(q['bsfc']), 1), measured=round(want['bsfc'], 1), readings=len(rows), rms_percent=rms([d for *_, d in rows]), worst=max(([n, l, round(float(d), 1)] for n, l, d in rows), key=lambda r: abs(r[2])), mean_miss_percent={n: round(float(np.mean(v)), 1) for n, v in by.items()})


def peak(film, ratio):
    """Highest heat flux in a turn, MW/m2, on the 560 x 1400 mm Sulzer whose cover rim was measured: 125 bar, 15.5 bar mean effective, 150 rpm; about 1.2 MW/m2 (Boulouchos in JENSEN2012, PDF 41)."""
    b, s = .56, 1.4; kw = 15.5e5 * math.pi / 4 * b * b * s * 150 / 60 / 1e3; e = cycle.with_values(cycle.load_engine(), **{'geometry.bore': b, 'geometry.stroke': s, 'geometry.rod_length': s / 2 / .434, 'geometry.cylinders': 6, 'turbo.count': 1, 'rating.power_per_cylinder': kw, 'rating.speed': 150, 'rating.pmax_full': 125,
        'liner.port_height': 57.6 * s, 'liner.port_drop': 0, 'valve.disc_diameter': 515 * b / .96, 'gas_exchange.valve_lift': .118 * b / .96, 'heat.film_factor': film, 'heat.hot_face_ratio': ratio})
    return round(max(cycle.solve(cycle.rated(e), 1.0)['heatFlux']) / 1e6, 2)


if __name__ == '__main__':
    name = 'Sulzer 11RTA96C, 1997'; e = cycle_validate.brand_engine(name); n = 11; plan = math.pi / 4 * .96 ** 2
    with tempfile.TemporaryDirectory() as t: c = liner.Gas(e, 'trial', file=Path(t) / 'c.json')(1.0)
    h = {k: v / n for k, v in c['heat'].items()}; pc = lambda kW: round(100 * kW / h['fuel'], 2); model = {k: round(h[k]) for k in ('crown', 'cover', 'liner', 'friction', 'fuel')}
    cr, li, ca = crown(), liner_fit(e, c), cage(e); print('crown', cr); print('liner', li['runs']); print('cage kW', ca)
    crown_kW = [cr['isotherms_kW_m2'][1] * plan, cr['measured_kW_m2'][1] * plan, cr['measured_kW_m2'][2] * plan]
    g = [r['gas_kW'] for r in li['runs'].values()]; liner_kW = [min(g), li['runs']['used']['gas_kW'], max(g)]; rub = li['runs']['used']['rubbing_kW']
    jacket = {m: v['jacket'] for m, v in MAKERS.items()}; left = [round(j / 100 * h['fuel'] - liner_kW[1] - rub - ca[1]) for j in jacket.values()]; cover_kW = [min(left), round(h['cover'] * crown_kW[1] / h['crown']), max(left)]
    parts = {k: dict(kW=[round(v) for v in x], percent_of_fuel=[pc(v) for v in x], model_kW=model[k], over_the_model=[round(v / h[k], 2) for v in x]) for k, x in (('crown', crown_kW), ('cover', cover_kW), ('liner', liner_kW))}
    wall = [round(sum(p['percent_of_fuel'][i] for p in parts.values()), 1) for i in range(3)]
    film = round(li['runs']['used']['factor'] * cycle.get(e, 'heat.film_factor'), 2); ratio = round(crown_kW[1] / h['crown'] * cycle.get(e, 'heat.film_factor') / film, 2)
    rise = cycle.get(e, 'liner.water_rise'); home = cycle.load_engine(); q = {l: cycle.solve(home, l, trace=False)['heat'] for l in rise[0]}; hot = {l: q[l]['cover'] + q[l]['liner'] for l in q}
    shape = [dict(load_pct=100 * l, model=round(float(hot[l] / hot[1.0]), 3), measured_water_rise=round(r / rise[1][-1], 3), man_formula=round(.742 * l + .258, 3)) for l, r in zip(*rise)]
    fuel = without_fuel(film, ratio); print('fuel', fuel)
    tuned = cycle.get(home, 'heat.film_factor'); top = dict(measured=1.2, cycle_as_tuned=peak(tuned, 1.0), with_the_metal_heat=peak(film, ratio), what='highest flux in a turn at the cover rim of a 560 mm Sulzer, MW/m2 (Boulouchos in JENSEN2012, PDF 41). It speaks against the metal heat, unless the heat lasts longer rather than peaks higher'); print('peak', top)
    rest = pc(h['friction']) + pc(ca[1]); out = dict(
        what='Heat from the gas into piston crown, cover and liner of the 11RTA96C at 54,340 kW and 90 rpm, from the metal and the jacket water, not from the fuel. Low, middle, high.', parts=parts, wall_percent_of_fuel=wall, model_wall_percent_of_fuel=round(sum(pc(h[k]) for k in ('crown', 'cover', 'liner')), 1),
        valve_cage=dict(kW=ca, percent_of_fuel=[pc(v) for v in ca], what='smooth pipe, with entrance effect, Nu = 0.07 Re^0.75. This heat reaches the jacket water after the gas has left the cylinder; the cycle counts it as exhaust'),
        water_oil_radiation=dict(from_the_metal=[round(w + rest, 1) for w in wall], cycle_as_tuned=round(sum(pc(h[k]) for k in ('crown', 'cover', 'liner', 'friction')), 1), makers={m: round(v['jacket'] + v['oil'] + v['radiation'], 1) for m, v in MAKERS.items()}),
        same_as=dict(film_factor=film, hot_face_ratio=ratio, what='what heat.film_factor and heat.hot_face_ratio would be in engine.json'), fuel_if_used=fuel, peak_flux_MW_m2=top, load_shape_of_jacket_heat=shape, friction_shares_percent=RUB, makers_percent_of_fuel=MAKERS, crown=cr, liner=li,
        weakest='The cover: its cooling bores are not drawn anywhere we have, so its heat is what is left of the jacket water. Next the crown: the oil end of the bores was measured by thermocouples whose depth is not printed.')
    (ROOT / 'validation/heat_split.json').write_text(json.dumps(out, indent=1, ensure_ascii=False) + '\n')
    for k, p in parts.items(): print(f"{k:6s} {p['kW']} kW, model {p['model_kW']}, times the model {p['over_the_model']}, % of fuel {p['percent_of_fuel']}")
    print('walls', wall, '% of fuel, model', out['model_wall_percent_of_fuel'], '| water, oil and radiation', out['water_oil_radiation']); print('same as', out['same_as']); print('load shape', shape)
