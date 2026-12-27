#!/usr/bin/env python3
"""Tune the cycle on one column of one shop test: 11RT-flex96C, engine 3928, 100 % load (validation/shoptest_11RTflex96C.csv, run R100).

  python3 analysis/cycle_tune.py            solve and print
  python3 analysis/cycle_tune.py --write    also write the four numbers into engine.json

Four unknowns, four readings:
  compression ratio <- compression pressure       injection start <- firing pressure
  turbine area      <- scavenge pressure          factor on Hohenberg's film coefficient <- fuel consumption
Two more numbers come straight from the same column without the cycle (analysis/turbo.py): compressor efficiency and speed factor.
The burning rate comes from another engine's pressure trace (analysis/fit_trace.py). Nothing else in the model has seen the test, except the settings the crew chose (timing offset, rail pressure, water and air temperature)."""
import json, subprocess, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent)); sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'tools'))
import cycle, shoptest

KNOBS = ('gas_exchange.compression_ratio', 'combustion.injection_start', 'turbo.turbine_area', 'heat.film_factor')
STEP = (.2, .3, .004, .08)
NAMES = ('pcomp', 'pmax', 'pscav', 'bsfc')


def tune(base=None, verbose=True, **change):
    e = shoptest.engine11(base)
    if change: e = cycle.with_values(e, **change)
    run = shoptest.run('R100')
    want = np.array([shoptest.measured(run)[k] for k in NAMES])
    x = np.array([cycle.get(e, k) for k in KNOBS], float)
    f = lambda x: np.array([cycle.solve(cycle.with_values(e, **dict(zip(KNOBS, map(float, x)))), trace=False, **shoptest.settings(run))[k] for k in NAMES]) - want
    r = f(x)
    J = np.array([(f(x + np.eye(4)[j] * STEP[j]) - r) / STEP[j] for j in range(4)]).T
    for it in range(25):
        if verbose: print(it, np.round(x, 5), np.round(r, 3))
        if (np.abs(r) < (.02, .02, .0003, .01)).all(): break
        dx = np.linalg.solve(J, -r); dx *= min(1, 1 / np.max(np.abs(dx) / (1.0, 1.5, .03, .2)))
        r2 = f(x + dx); J += np.outer(r2 - r - J @ dx, dx) / (dx @ dx); x, r = x + dx, r2
    return dict(zip(KNOBS, map(float, x))), r


if __name__ == '__main__':
    k, r = tune()
    for a, b in k.items(): print(f'{a:34s} {b:.5g}')
    if '--write' in sys.argv:
        k['turbo.turbine_area'] *= 14 / 11
        why = {'gas_exchange.compression_ratio': ('-', 'compression pressure 133.7 bar gauge'), 'combustion.injection_start': ('deg', 'firing pressure 144.9 bar gauge'), 'turbo.turbine_area': ('m2', 'scavenge pressure 2.89 bar gauge; area for 14 cylinders is 14/11 of the test engine'),
               'heat.film_factor': ('-', 'fuel 173.3 g/kWh at 42.7 MJ/kg; 1.0 would be Hohenberg 1979 as printed')}
        for a, b in k.items():
            u, t = why[a]
            subprocess.run([sys.executable, 'tools/param.py', 'set', a, f'{b:.5g}', u, 'computed', f'analysis/cycle_tune.py: tuned on FD11 PDF 50, 100 % load, {t}'] + (['P'] if 'area' in a else ['none']), check=True, cwd=cycle.ROOT)
