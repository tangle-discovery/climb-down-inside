#!/usr/bin/env python3
"""Which part of the model carries the fuel error? Writes validation/sensitivity.json.

  python3 analysis/cycle_sensitivity.py            both tests, some minutes
  python3 analysis/cycle_sensitivity.py --quick    the first test only

The registered prediction says: scavenging and turbocharger match cause most of the error. Two tests, on every fuel reading the model was
not tuned on.

1. Put the measurement in place of the model's own answer. First the scavenge pressure is made right (turbocharger efficiency is moved
   until it is), then the compression pressure too (valve closing), then the firing pressure too (injection timing). If a part carries the
   fuel error, the error goes when that part is made right.
2. Move one uncertain number at a time to each end of what is defensible, tune the four numbers again on the same column, and see how far
   the fuel readings move. This finds what could carry the error, also where nothing was measured to put in its place."""
import json, sys
from multiprocessing import Pool
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
import cycle, cycle_tune, cycle_validate as cv, shoptest

OUT = cycle.ROOT / 'validation/sensitivity.json'
RUNS = ('R25', 'R50', 'R70', 'R85', 'R110')
# key: (submodel, low, high, why this far)
RANGE = {
    'gas_exchange.valve_cd': ('scavenging', .60, .80, 'poppet valves at high lift'),
    'gas_exchange.port_cd': ('scavenging', .60, .80, 'inclined ports'),
    'gas_exchange.mix_fraction': ('scavenging', .10, .35, 'from near plug flow to a third mixed'),
    'gas_exchange.short_exponent': ('scavenging', 2, 5, 'how early fresh air reaches the valve'),
    'gas_exchange.valve_close': ('valve timing', [[.25, 1], [-84, -84]], [[.25, .5, .75, 1], [-125, -102, -92, -84]], 'no advance at part load, or 8 deg more than the smaller sister has'),
    'gas_exchange.valve_close_time': ('valve timing', .055, .085, 'a heavier valve than on the 580 mm engine'),
    'gas_exchange.valve_open': ('valve timing', 117.5, 125.5, 'hydraulic delay of the larger valve'),
    'turbo.efficiency_full': ('turbocharger', .65, .71, 'total efficiency of the makers at the time'),
    'turbo.blower_head': ('turbocharger', 3500, 6000, 'auxiliary blowers'),
    'turbo.cooler_effectiveness': ('turbocharger', .93, .99, 'fouled or clean cooler'),
    'combustion.mix_constant': ('burning rate', 1.1, 1.9, 'fitted on another engine'),
    'combustion.cloud_exponent': ('burning rate', .333, .667, 'surface of the flame as it burns out'),
    'combustion.spray_delay': ('burning rate', .0035, .0060, 'fitted on another engine'),
    'combustion.dissipation': ('burning rate', .2, .55, 'decay of the spray turbulence'),
    'combustion.injection_duration': ('burning rate', 16.5, 20.5, 'flow coefficient of the nozzle 0.66 to 0.82'),
    'heat.crown_temperature': ('wall heat', 600, 720, 'read from a figure without a load'),
    'heat.liner_temperature': ('wall heat', 440, 520, 'read from a figure without a load'),
    'friction.fmep': ('friction', .7, 1.3, 'MAN706 says about 1.0; LEE2009 implies 1.30')}


def places(base=None, tuned=None):
    """Every fuel reading not tuned on: (engine name, load, engine, settings, measured)."""
    base = base or cycle.load_engine()
    if tuned: base = cycle.with_values(base, **tuned)
    e = shoptest.engine11(base); out = []
    for n in RUNS:
        r = shoptest.run(n); m = shoptest.measured(r); out.append(('11RT-flex96C', float(r['load_pct']), e, shoptest.settings(r), m))
    for name in cv.BRANDS:
        b = cv.brand_engine(name, base)
        out += [(name, l, b, dict(load=l / 100), m) for l, m in cv.brand_rows(name)]
    return out


def misses(ps):
    out = []
    for name, l, e, s, m in ps:
        try: out.append(100 * (cycle.solve(e, trace=False, step=1.0, **s)['bsfc'] / m['bsfc'] - 1))
        except cycle.BadInput: out.append(float('nan'))
    return np.array(out)


def rms(x): return float(np.sqrt(np.nanmean(np.square(x))))


def put_right(e, s, m, what):
    """Move one setting per quantity in `what` until the model gives the measured value of it."""
    knob = {'pscav': ('turboEfficiency', 1.0, .02, .15), 'pcomp': ('exhaustValveClose', None, 1.0, 45), 'pmax': ('injectionOffset', s.get('injectionOffset', 0.0), .3, 12)}
    ks = [knob[w] for w in what]; mid = np.array([k[1] if k[1] is not None else float(cycle.table(cycle.get(e, 'gas_exchange.valve_close'), s['load'])) for k in ks])
    f = lambda x: cycle.solve(e, trace=False, step=1.0, **{**s, **{k[0]: float(v) for k, v in zip(ks, x)}})
    lim = np.array([k[3] for k in ks]); want = np.array([m[w] for w in what]); g = lambda q: np.array([q[w] for w in what]) / want - 1
    x = mid.copy(); q = f(x); r = g(q); J = None
    for _ in range(25):
        if np.abs(r).max() < 5e-4: break
        if J is None: J = np.array([(g(f(x + np.eye(len(x))[j] * ks[j][2])) - r) / ks[j][2] for j in range(len(x))]).T
        dx = np.linalg.solve(J, -r); dx *= min(1, .35 / np.max(np.abs(dx) / lim)); new = np.clip(x + dx, mid - lim, mid + lim); dx = new - x
        if np.abs(dx).max() < 1e-6: break
        q = f(new); r2 = g(q); J += np.outer(r2 - r - J @ dx, dx) / (dx @ dx); x, r = new, r2
    return q, np.abs(r).max() < 3e-3, {k[0]: round(float(v), 3) for k, v in zip(ks, x)}


def first():
    ps, rows = places(), []
    for name, l, e, s, m in ps:
        row = dict(engine=name, load=l, as_predicted=round(100 * (cycle.solve(e, trace=False, step=1.0, **s)['bsfc'] / m['bsfc'] - 1), 2)); what = []
        for w, label in (('pscav', 'scavenge_pressure_right'), ('pcomp', 'compression_pressure_too'), ('pmax', 'firing_pressure_too')):
            if w not in m: break
            what.append(w); q, ok, x = put_right(e, s, m, what)
            row[label] = round(100 * (q['bsfc'] / m['bsfc'] - 1), 2) if ok else None
            row.setdefault('needs', {})[label] = x if ok else 'cannot be reached'
        rows.append(row); print(row, flush=True)
    cols = ('as_predicted', 'scavenge_pressure_right', 'compression_pressure_too', 'firing_pressure_too')
    tot = {}
    for c in cols[1:]:
        both = [(r['as_predicted'], r[c]) for r in rows if r.get(c) is not None]
        tot[c] = dict(readings=len(both), rms_before=round(rms(np.array([a for a, _ in both])), 2), rms_after=round(rms(np.array([b for _, b in both])), 2))
    print(tot); return dict(rows=rows, rms_percent=tot)


def wall_share(e):
    """Heat into cover, liner and piston, percent of the fuel, 14 cylinders at full load."""
    h = cycle.solve(e, 1.0, trace=False, step=1.0)['heat']; return 100 * (h['cover'] + h['liner'] + h['crown']) / h['fuel']


def one(job):
    key, part, end, v, why, base, lab = job; o = dict(key=key, part=part, end=end, value=v, why=why)
    try:
        k, res = cycle_tune.tune(verbose=False, **{key: v}); k['turbo.turbine_area'] *= 14 / 11; new = {**k, key: v}; d = misses(places(tuned=new)); m = d - np.array(base); i = int(np.nanargmax(np.abs(m)))
        o.update(rms_percent=round(rms(d), 2), moves_fuel_rms=round(rms(m), 2), moves_fuel_most=round(float(m[i]), 2), where=f'{lab[i][0]}, {lab[i][1]:.0f} %', film_factor=round(k['heat.film_factor'], 3), compression_ratio=round(k['gas_exchange.compression_ratio'], 2),
                 wall_percent_of_fuel=round(wall_share(cycle.with_values(cycle.load_engine(), **new)), 2), tuned_exactly=bool(np.abs(res[3]) < .1), misses=[round(float(x), 2) for x in d])
        print(f"{key:32s} {end:4s} rms {o['rms_percent']:.2f}  moves {o['moves_fuel_rms']:.2f}, most {o['moves_fuel_most']:+.2f} at {o['where']}, film {o['film_factor']}, wall {o['wall_percent_of_fuel']} %", flush=True)
    except Exception as x: o['failed'] = str(x); print(key, end, 'failed:', x, flush=True)
    return o


def second():
    ps = places(); base = misses(ps); lab = [(p[0], p[1]) for p in ps]
    print('as predicted', np.round(base, 1), 'rms', round(rms(base), 2), flush=True)
    jobs = [(key, part, end, v, why, base.tolist(), lab) for key, (part, lo, hi, why) in RANGE.items() for end, v in (('low', lo), ('high', hi))]
    with Pool(2) as pool: out = pool.map(one, jobs, chunksize=1)
    by = {}
    for o in out:
        if 'failed' not in o and o['tuned_exactly']: by.setdefault(o['part'], {}).setdefault(o['key'], []).append(o['moves_fuel_rms'])
    parts = {p: round(float(np.sqrt(sum(max(v) ** 2 for v in ks.values()))), 2) for p, ks in by.items()}
    parts = dict(sorted(parts.items(), key=lambda x: -x[1])); print(parts)
    w = sorted((o['wall_percent_of_fuel'], o['key'], o['end']) for o in out if 'failed' not in o and o['tuned_exactly'])
    names = list(dict.fromkeys(n for n, _ in lab)); mean = {n: float(np.mean([b for b, (m, _) in zip(base, lab) if m == n])) for n in names}; rest = np.array([b - mean[n] for b, (n, _) in zip(base, lab)])
    level = dict(what='Take one constant per engine out of the fuel error. What is left is the error in how fuel changes with load.', mean_miss_percent={n: round(v, 2) for n, v in mean.items()}, rms_left_percent=round(rms(rest), 2), share_of_squared_error_in_the_level=round(1 - rms(rest) ** 2 / rms(base) ** 2, 2))
    return dict(readings=[f'{n}, {l:.0f} %' for n, l in lab], level_and_shape=level, as_predicted=[round(float(x), 2) for x in base], rms_percent=round(rms(base), 2), moves_fuel_rms_by_part=parts,
                wall_percent_of_fuel=dict(used=round(wall_share(cycle.load_engine()), 2), lowest=w[0], highest=w[-1]), runs=out)


if __name__ == '__main__':
    old = json.loads(OUT.read_text()) if OUT.exists() else {}
    old['measured_put_in_place'] = first(); OUT.write_text(json.dumps(old, indent=1) + '\n')
    if '--quick' not in sys.argv: old['one_at_a_time'] = second(); OUT.write_text(json.dumps(old, indent=1) + '\n')
