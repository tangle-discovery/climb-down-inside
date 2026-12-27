#!/usr/bin/env python3
"""Sums that let the model speak to rows of frontier.jsonl. Reads engine.json and analysis/cycle.py, changes neither.

  python3 refs/notes/frontier_checks.py        writes refs/notes/frontier_checks.json, under a minute

1. ports     gas blown back into the scavenge space each stroke, by load, healthy and spoiled   (sparks-in-the-scavenge-belt)
2. surge     the compressor's margin with cylinders cut out                                     (cut-one-listen-to-the-turbo)
   cut_test  what the maker's own test with a cylinder cut says that cylinder costs in fuel      (the same row)
3. deadspot  how many cylinders must be dead before the engine can stop where air cannot start it (kick-her-the-wrong-way)
4. lobes     the deepest clover-leaf the top ring can still follow                              (clover-leaf-stops-itself)
5. runaway   what a fire must feed one turbocharger to take it to 125 % speed in seven seconds   (seven-seconds-of-whine)"""
import json, math, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'analysis'))
import cycle as C

E = C.load_engine(); v = lambda k: C.get(E, k)
r = lambda x, n=3: float(f'{float(x):.{n}g}')
LOADS = (0.25, 0.5, 0.75, 1.0)


def ports():
    """Healthy, then with each thing the two sides of the row blame: a throttled exhaust, and gas still too high when the piston uncovers the ports."""
    rows = {}
    for what, kw, ch in (('healthy', {}, {}), ('exhaust back pressure +5 kPa', {}, {'turbo.back_pressure': C.DEFAULTS['turbo.back_pressure'] + 5000}), ('exhaust valve opens 5 deg late', {'exhaustValveOpen': v('gas_exchange.valve_open') + 5}, {}),
                         ('exhaust valve opens 10 deg late', {'exhaustValveOpen': v('gas_exchange.valve_open') + 10}, {})):
        e = C.with_values(E, **ch) if ch else E
        for L in LOADS:
            q = C.solve(e, L, **kw)
            rows.setdefault(what, []).append({'load': L, 'blown_back_kg': r(q['blowback']), 'share_of_charge_pct': r(100 * q['blowback'] / q['trappedMass']), 'over_scavenge_bar': r(q['pAtPortOpening']), 'gas_C': r(q['TAtPortOpening'] - 273.15), 'warnings': q['warnings']})
    return rows


def surge():
    """Margin two ways: against the surge flow at the same turbocharger speed, and at the same pressure ratio, which is how makers quote it
    (FD11 PDF p. 65 prints 19.4 % at full load for the 11RT-flex96C). First with the engine speed held whatever that asks of the fuel, then
    with the governor and its limits, which are the test engine's."""
    row = lambda L, n, q: {'load': L, 'cut': n, 'margin_at_this_speed_pct': r(100 * q['surgeMargin']), 'margin_at_this_pressure_pct': r(100 * q['surgeMarginAtPressure']), 'rpm': r(q['rpm']),
                           'tc_rpm': r(q['tcRpm'], 4), 'scavenge_bar': r(q['pscav']), 'warnings': q['warnings']}
    return {'speed_held': [row(L, n, C.solve(E, L, cylindersCut=n, trace=False)) for L in (0.5, 0.75, 1.0) for n in (0, 1, 2, 3)],
            'governor_one_cut': [dict(row(L, 1, q), governor_at_its_limit=q['atStop']) for L in (0.5, 0.75, 0.85, 0.9, 0.92, 1.0) for q in [C.governed(E, L, cylindersCut=1, trace=False)]]}


def cut_test():
    """What the shop test says a dead cylinder costs. No fuel was measured with cylinder 7 cut, only the governor's fuel command, so the command
    is turned into fuel per cylinder with the six runs where both were printed (two engines, one line within 2 %)."""
    import csv, shoptest
    R = {q['run']: q for q in csv.DictReader((ROOT / 'validation/shoptest_11RTflex96C.csv').open())}; f = lambda q, k: float(q[k])
    pts = sorted((f(q, 'fuel_command_pct'), f(q, 'fuel_kg_h') * f(q, 'fuel_lcv_kJ_kg') / 42700 / f(q, 'speed_rpm') / 11) for q in R.values() if q['fuel_kg_h'] and q['condition'] == 'all firing')
    def fuel(c):
        (x0, y0), (x1, y1) = next(z for z in zip(pts, pts[1:]) if z[0][0] <= c <= z[1][0]); return y0 + (y1 - y0) * (c - x0) / (x1 - x0)
    a, b = R['R50'], R['R50C']; rise = fuel(f(b, 'fuel_command_pct')) / fuel(f(a, 'fuel_command_pct'))
    e = shoptest.engine11(); m0, m1 = (C.solve(e, 0.5, cylindersCut=n, trace=False) for n in (0, 1)); m = m1['fuelPerCycle'] / m0['fuelPerCycle']
    return {'about': '11RT-flex96C, half load, cylinder 7 cut (engine 3925, 2006) against all firing (engine 3928, 2007); the fuel rise is inferred from the fuel command',
            'fuel_command_pct': [f(a, 'fuel_command_pct'), f(b, 'fuel_command_pct')], 'smoke_limit_at_that_scavenge_pressure_pct': r(51 + f(b, 'pscav_MPa_g') / .29 * 44.5), 'smoke_limit_from': 'read off FD11 PDF 60: 51 at none, 95.5 at 0.29 MPa',
            'extra_fuel_in_each_live_cylinder_pct': {'test': r(100 * (rise - 1)), 'model': r(100 * (m - 1)), 'load shared out and nothing more': 10.0},
            'extra_fuel_in_all_pct': {'test': r(100 * (rise * 10 / 11 - 1)), 'model': r(100 * (m * 10 / 11 - 1))}}


def deadspot():
    """Even firing. The air drives a piston from a few degrees after top centre for `reach` degrees. A dead run of k cylinders one after
    another in the firing order leaves (k + 1) pitches between two live ones; when that passes the reach there is a gap."""
    out = {'reach_deg': 'assumed 90 to 115; the setting sits in the ship\'s control system and is printed nowhere we read', 'engines': {}}
    for n in (5, 6, 7, 8, 9, 10, 11, 12, 14):
        need = {str(reach): next(k for k in range(n) if (k + 1) * 360 / n > reach) for reach in (90, 100, 105, 110, 115)}
        out['engines'][str(n)] = {'firing_pitch_deg': r(360 / n), 'dead_in_a_row_before_a_gap': need}
    order = v('running.firing_order'); reach = 105; best = min(k for k in range(14) if (k + 1) * 360 / 14 > reach)
    gap = (best + 1) * 360 / 14 - reach
    out['this_engine'] = {'firing_order': order, 'reach_deg': reach, 'cut': best, 'for_example': order[:best], 'gap_deg': r(gap), 'chance_of_stopping_there_pct': r(100 * gap / 360)}
    return out


def lobes():
    """A ring as a beam bent in its own plane into n lobes of depth u needs a load per length E I (n^2-1)^2 u / R^4.
    The gas behind the ring has it: half the pressure drop across the ring if the film under it carries the other half, all of it at the most."""
    n, R, h, t = v('liner.oil_quills'), v('geometry.bore') / 2, v('piston.ring_height') / 1e3, v('piston.ring_width') / 1e3; q = C.solve(E, 1.0); out = {'lobes': n, 'ring_mm': [h * 1e3, t * 1e3], 'depth_mm': []}
    for name, p in (('firing peak, full load', q['pmax']), ('compression at half load', C.solve(E, .5)['pcomp'])):
        for Y in (110e9, 160e9):
            for share in (.5, 1.0): out['depth_mm'].append({'when': name, 'bar': r(p), 'E_GPa_assumed': Y / 1e9, 'share_of_pressure': share, 'depth': r(12 * share * p * 1e5 * R ** 4 / (Y * t ** 3 * (n * n - 1) ** 2) * 1e3)})
    out['measured_mm'] = {'Sulzer 9RD90 at 29,800 h': .18, 'B&W 984 at 22,000 h': .33, 'MAN K9Z70 at 16,000 h': .08, 'src': 'Baker and Casale 1976, other bores, rings and quill counts'}
    return out


def runaway(secs=7.0, over=1.25):
    """An energy sum, not a simulation. Before the fire turbine and compressor balance; the engine's own exhaust is held as it was.
    The compressor then asks for power as speed cubed. What is left of the fire's heat, through the turbine, spins up the rotor.
    A fire that burns at a steady rate, and one that starts from almost nothing and doubles again and again."""
    q = C.solve(E, .85); n = v('turbo.count'); Pc = q['airFlow'] / n * C.tc.CP_AIR * (q['TcompressorOut'] - 298.15); w0 = q['tcRpm'] * math.pi / 30
    x = 1 - ((1.0 + .0239) / q['pexh']) ** (.35 / 1.35); eta = .85; oil = 40e6; one = q['fuelPerCycle'] * q['rpm'] / 60
    def run(peak, J, tau, dt=.005):
        w, heat, path = w0, 0.0, []; N = int(secs / dt)
        for i in range(N + 1):
            t = i * dt; Q = peak * (math.exp((t - secs) / tau) if tau else 1.0)
            if i % int(1 / dt) == 0: path.append(r(100 * w / w0, 4))
            if i < N: w += dt * (Q * eta * x - Pc * ((w / w0) ** 3 - 1)) / (J * w); heat += Q * dt
        return w / w0, heat, path
    out = {'load': .85, 'rpm': r(q['tcRpm'], 4), 'compressor_MW': r(Pc / 1e6), 'share_of_fire_heat_the_turbine_turns_to_work_pct': r(100 * eta * x), 'assumed': 'rotor inertia 40 to 150 kg m2, not published for this rotor; turbine efficiency 0.85; oil 40 MJ/kg; runs to 125 % in seven seconds', 'one_cylinder_burns_kg_s': r(one), 'cases': []}
    for J in (40.0, 80.0, 150.0):
        for name, tau in (('steady fire', None), ('fire that doubles every second', 1 / math.log(2))):
            lo, hi = 0.0, 1e9
            for _ in range(60):
                mid = (lo + hi) / 2; lo, hi = (mid, hi) if run(mid, J, tau)[0] < over else (lo, mid)
            _s, heat, path = run(hi, J, tau)
            out['cases'].append({'inertia': J, 'fire': name, 'oil_burnt_kg': r(heat / oil), 'peak_MW': r(hi / 1e6), 'peak_in_cylinders_of_fuel': r(hi / oil / one), 'speed_pct_each_second': path})
    return out


if __name__ == '__main__':
    res = {'about': 'refs/notes/frontier_checks.py; everything here is computed unless it says assumed', 'ports': ports(), 'surge': surge(), 'cut_test': cut_test(), 'deadspot': deadspot(), 'lobes': lobes(), 'runaway': runaway()}
    (ROOT / 'refs/notes/frontier_checks.json').write_text(json.dumps(res, indent=1, ensure_ascii=False) + '\n')
    for w, rr in res['ports'].items(): print(w, '|', [(x['load'], x['blown_back_kg'], x['share_of_charge_pct'], x['over_scavenge_bar'], x['gas_C'], x['warnings']) for x in rr])
    for w, rr in res['surge'].items(): print(w, *rr, sep='\n  ')
    print(json.dumps(res['cut_test'])); print(json.dumps(res['deadspot'])); print(json.dumps(res['lobes'])); print(json.dumps(res['runaway']))
