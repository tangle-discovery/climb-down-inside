#!/usr/bin/env python3
"""Turn the cycle into another two-stroke and hold it against that engine's own test sheet. analysis/README.md walks through one.

  ENGINE_JSON=my.json python3 analysis/other_engine.py sheet.csv              the model beside the sheet, percent off (exhaust: K off)
  ENGINE_JSON=my.json python3 analysis/other_engine.py sheet.csv --full       first set three numbers from the full load row: turbine area, compression ratio, start of injection
  ENGINE_JSON=my.json python3 analysis/other_engine.py sheet.csv --part       then two angles at every other load: valve closing from compression over scavenge pressure, injection from firing over compression pressure
  ENGINE_JSON=my.json python3 analysis/other_engine.py --rank                 which number moves the answer most on this engine (a minute)

my.json comes from tools/variant.py. sheet.csv needs load_pct and any of pscav_bar, pcomp_bar, pmax_bar (absolute), T_before_turbine_C, T_after_turbine_C, bsfc_g_kWh;
--full and --part need the first three. They write what they find into my.json. Fuel and exhaust temperature are never used to set anything, so they stay a test."""
import csv, json, os, subprocess, sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cycle

SHOW = {'pscav_bar': ('pscav', 'scavenge pressure, bar'), 'pcomp_bar': ('pcomp', 'compression pressure, bar'), 'pmax_bar': ('pmax', 'firing pressure, bar'), 'T_before_turbine_C': ('TexhBeforeTurbine', 'before turbine, C'), 'T_after_turbine_C': ('TexhAfterTurbine', 'after turbine, C'), 'bsfc_g_kWh': ('bsfc', 'fuel, g/kWh')}
SET = {'pscav_bar': 'turbo.turbine_area', 'pcomp_bar': 'gas_exchange.compression_ratio', 'pmax_bar': 'combustion.injection_start'}
# What a scaled guess can be off by, and what to read on the engine to replace it. Same ends as analysis/cycle_sensitivity.py where a number stands in both.
RANK = [('scavenge pressure at full load', 'turbo.turbine_area', lambda v: (.88 * v, 1.12 * v), 'turbine area 12 % off'),
        ('compression pressure at full load', 'gas_exchange.compression_ratio', lambda v: (v - 1.5, v + 1.5), 'compression ratio 1.5 off'),
        ('firing pressure at full load', 'combustion.injection_start', lambda v: (v - 1.5, v + 1.5), 'injection 1.5 degrees off'),
        ('closing angle of the exhaust valve, every load', 'gas_exchange.valve_close', lambda t: ([t[0], [x - 8 for x in t[1]]], [t[0], [x + 8 for x in t[1]]]), 'valve closing 8 degrees off'),
        ('opening angle of the exhaust valve', 'gas_exchange.valve_open', lambda v: (v - 4, v + 4), 'valve opening 4 degrees off'),
        ('injection timing at part load', 'combustion.timing_offset', lambda t: ([t[0], [0 if l == 1 else x - 1.5 for l, x in zip(*t)]], [t[0], [0 if l == 1 else x + 1.5 for l, x in zip(*t)]]), 'part-load injection 1.5 degrees off'),
        ('one pressure trace (indicator diagram)', 'combustion.mix_constant', lambda v: (1.1, 1.9), 'burning rate 25 to 30 % off'),
        ('nozzle holes, or the length of injection', 'combustion.injection_duration', lambda v: (v * .89, v * 1.11), 'injection 11 % shorter or longer'),
        ('turbocharger efficiency', 'turbo.efficiency_full', lambda v: (v - .03, v + .03), 'total efficiency 3 points off'),
        ('height of the scavenge ports', 'liner.port_height', lambda v: (.9 * v, 1.1 * v), 'ports 10 % off'),
        ('mechanical loss', 'friction.fmep', lambda v: (.7, 1.3), 'friction 0.3 bar off'),
        ('heat to the walls', 'heat.film_factor', lambda v: (.7 * v, 1.4 * v), 'film factor 0.4 to 0.8')]


def sheet(path): return [{k: float(v) for k, v in r.items() if v} for r in csv.DictReader(l for l in Path(path).open() if l[0] != '#')]


def newton(f, x, step, tol, most, where):
    """Newton with fresh slopes at every turn. f gives the misses, zero is wanted; most is the longest step. Takes the best point when it lands within ten times tol: the
    compression pressure moves in small jumps when the fire starts near top centre."""
    x = np.array(x, float); best = None
    for _ in range(12):
        r = f(x); big = float(np.max(abs(r) / tol))
        if best is None or big < best[0]: best = (big, x, r)
        if big < 1: break
        dx = np.linalg.solve(np.array([(f(x + np.eye(len(x))[j] * step[j]) - r) / step[j] for j in range(len(x))]).T, -r); x = x + dx * min(1, 1 / np.max(abs(dx) / most))
    if best[0] > 10: sys.exit(f'{where}: no setting meets the sheet; the best leaves {np.round(best[2], 3).tolist()}. Look at the row for a misprint, or for gauge against absolute pressure.')
    return best[1]


def keep(key, value, unit, why):
    print('  ', subprocess.run([sys.executable, str(cycle.ROOT / 'tools/param.py'), 'set', key, json.dumps(value), unit, 'computed', why], check=True, capture_output=True, text=True).stdout.strip())


def full(e, rows, name):
    row = max((r for r in rows if r['load_pct'] == 100), key=len); cols = list(SET); d = [cycle.get(e, SET[c]) for c in cols]; want = np.array([row[c] for c in cols])
    f = lambda x: np.array([cycle.solve(cycle.with_values(e, **{SET[c]: float(v) for c, v in zip(cols, x)}), 1.0, trace=False)[SHOW[c][0]] for c in cols]) - want
    x = newton(f, d, [.02 * d[0], .2, .3], np.array([.001, .05, .05]), [.1 * d[0], 1.0, 1.5], 'Full load')
    for c, v in zip(cols, x): keep(SET[c], float(f'{v:.5g}'), {'pscav_bar': 'm2'}.get(c, '-' if c == 'pcomp_bar' else 'deg'), f'analysis/other_engine.py: set from {SHOW[c][1].split(",")[0]} {row[c]:g} bar at full load, {name}')


def part(e, rows, name):
    vc, to = cycle.get(e, 'gas_exchange.valve_close'), cycle.get(e, 'combustion.timing_offset'); L = sorted({r['load_pct'] / 100 for r in rows if 'pcomp_bar' in r and 'pmax_bar' in r}); A, B = [], []
    for l in L:
        a0, b0 = float(cycle.table(vc, l)), float(cycle.table(to, l)); r = next(r for r in rows if r['load_pct'] / 100 == l)
        if l != 1:
            squeeze, rise = r['pcomp_bar'] / r['pscav_bar'], r['pmax_bar'] / r['pcomp_bar']                    # ratios, so that a scavenge pressure the model misses does not end up in the angles
            f = lambda x: (lambda q: np.array([q['pcomp'] / q['pscav'] / squeeze - 1, q['pmax'] / q['pcomp'] / rise - 1]))(cycle.solve(e, l, exhaustValveClose=float(x[0]), injectionOffset=float(x[1] - b0), trace=False))
            a0, b0 = newton(f, [a0, b0], [2, .3], np.array([1e-3, 1e-3]), [8, 2], f'{100 * l:.0f} % load')
        A.append(round(float(a0), 1)); B.append(round(float(b0), 2))
    keep('gas_exchange.valve_close', [L, A], 'deg', f'analysis/other_engine.py: set from compression over scavenge pressure at each load, {name}'); keep('combustion.timing_offset', [L, B], 'deg', f'analysis/other_engine.py: set from firing over compression pressure at each load, {name}')


def beside(e, rows):
    Q = [cycle.solve(e, r['load_pct'] / 100, trace=False) for r in rows]; print(f"{e.get('name', ''):26s}" + ''.join(f"{r['load_pct']:>18.0f} %" for r in rows)); print(f"{'':26s}" + '     model  sheet    ' * len(rows)); out = {}
    for c, (k, label) in SHOW.items():
        if not any(c in r for r in rows): continue
        t = c.startswith('T_'); line = f'{label:26s}'
        for r, q in zip(rows, Q):
            if c not in r: line += ' ' * 20; continue
            m = q[k] - 273.15 * t; miss = m - r[c] if t else 100 * (m / r[c] - 1); out.setdefault(c, []).append(miss); line += f"{m:8.{0 if m > 50 and not c.startswith('bsfc') else 1 if m > 50 else 2}f} {r[c]:6g} {miss:+5.{0 if t else 1}f}"
        print(line)
    print('typical miss (rms): ' + ', '.join(f"{SHOW[c][1].split(',')[0]} {np.sqrt(np.mean(np.square(v))):.{0 if c[0] == 'T' else 1}f} {'K' if c[0] == 'T' else '%'}" for c, v in out.items()))


def rank(e, loads=(1.0, .75, .5, .25)):
    look = ('bsfc', 'pmax', 'pcomp', 'pscav', 'TexhBeforeTurbine'); base = [cycle.solve(e, l, trace=False) for l in loads]; out = []
    for what, key, ends, why in RANK:
        v = cycle.get(e, key); v = cycle.DEFAULTS.get(key) if v is None else v; d = []
        for x in ends(v):
            q = [cycle.solve(cycle.with_values(e, **{key: x}), l, trace=False) for l in loads]
            d.append([[a[k] - b[k] if k[0] == 'T' else 100 * (a[k] / b[k] - 1) for k in look] for a, b in zip(q, base)])
        m = np.sqrt(np.mean(np.square(d), axis=(0, 1))); out.append((float(np.sqrt(np.mean(m[:4] ** 2))), what, key, why, m))
    print(f"{'measure this':48s} {'it sets':34s} {'all four':>8s} {'fuel':>6s} {'firing':>6s} {'compr.':>6s} {'scav.':>6s} {'exhaust':>8s}")
    for s, what, key, why, m in sorted(out, key=lambda o: -o[0]): print(f"{what:48s} {key:34s} {s:7.1f}% " + ' '.join(f'{x:5.1f}%' for x in m[:4]) + f' {m[4]:5.0f} K   {why}')
    return out


if __name__ == '__main__':
    a = [x for x in sys.argv[1:] if x[:2] != '--']; e = cycle.load_engine()
    if '--rank' in sys.argv: rank(e); sys.exit()
    if not a: sys.exit(__doc__)
    if ('--full' in sys.argv or '--part' in sys.argv) and not os.environ.get('ENGINE_JSON'): sys.exit('This would write into the repository\'s own engine.json. Name your engine: ENGINE_JSON=my.json python3 analysis/other_engine.py ...')
    rows, name = sheet(a[0]), Path(a[0]).name
    if '--full' in sys.argv: full(e, rows, name); e = cycle.load_engine()
    if '--part' in sys.argv: part(e, rows, name); e = cycle.load_engine()
    beside(e, rows)
