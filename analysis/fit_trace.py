#!/usr/bin/env python3
"""Burning rate from a measured pressure trace: 6RT-flex58T-B, figure 5 of DU2004 (validation/trace_RTflex58T.csv).

  python3 analysis/fit_trace.py          fit and print; the fitted numbers live in engine.json under combustion

Fitted: mixing constant and spray delay (they go into engine.json), plus compression ratio, turbine area and load of that engine
(they stay here, because the figure prints none of them). Needle opening is read from the figure: 2.3 deg after top.
The 58T has 58 % of the 96C's bore; nothing in crank degrees is carried over, only the mixing law."""
import sys
from pathlib import Path
import numpy as np
from scipy.optimize import least_squares
sys.path.insert(0, str(Path(__file__).resolve().parent))
import cycle

FILE = cycle.ROOT / 'validation/trace_RTflex58T.csv'
KNOBS = ('gas_exchange.compression_ratio', 'turbo.turbine_area', 'combustion.mix_constant', 'combustion.spray_delay')


def engine58(base=None):
    """Bore 580, stroke 2416 mm, 2125 kW a cylinder at 105 rpm, 150 bar (the rating of the RT-flex58T-B); ports and valve in proportion."""
    k = .58 / .96
    return cycle.with_values(base or cycle.load_engine(), **{'geometry.bore': .58, 'geometry.stroke': 2.416, 'geometry.rod_length': 2.416 / 2 / .42, 'geometry.cylinders': 6, 'rating.power_per_cylinder': 2125, 'rating.speed': 105, 'rating.pmax_full': 150,
                             'liner.port_height': 144 * 2.416 / 2.5, 'liner.port_drop': 0, 'valve.disc_diameter': 515 * k, 'gas_exchange.valve_lift': .118 * k, 'turbo.count': 2, 'combustion.injection_start': 2.3})


def trace():
    d = np.array([list(map(float, l.split(','))) for l in FILE.read_text().splitlines() if l[0] in '-0123456789'])
    return d[:, 0], d[:, 1]


def fit(base=None, **change):
    e = engine58(base); T, P = trace()
    at = np.r_[np.arange(-57, -38, 1.5), (-12, -9, -6, -3), np.arange(0, 60.1, 1)]; want = np.interp(at, T, P)
    run = lambda q: cycle.solve(cycle.with_values(e, **change, **dict(zip(KNOBS, map(float, q[:4])))), float(q[4]), rpm=105)

    def miss(q):
        try: r = run(q)
        except cycle.BadInput: return np.full(len(at), 30.0)
        return np.interp(at, r['theta'], r['p']) - want
    s = least_squares(miss, [20, .046, 1.7, .005, .82], x_scale=[1, .004, .2, .001, .1], diff_step=[.01, .02, .05, .1, .02], max_nfev=15, bounds=([12, .03, .02, 1e-4, .5], [30, .1, 5, .01, 1.14]))
    return s.x, float(np.sqrt(np.mean(s.fun ** 2))), at, s.fun, run(s.x)


if __name__ == '__main__':
    q, rms, at, miss, r = fit()
    xb, th = np.array(r['xb']), np.array(r['theta'])
    print(f'compression ratio {q[0]:.2f}, turbine area {q[1]:.4f} m2, mixing constant {q[2]:.2f}, spray delay {q[3] * 1e3:.1f} ms, load {q[4]:.2f}')
    print(f'pressure misses by {rms:.1f} bar rms, worst {max(miss, key=abs):+.1f}; half the fuel is burned at {th[np.argmax(xb > .5)]:.1f} deg, 90 % at {th[np.argmax(xb > .9)]:.1f}')
