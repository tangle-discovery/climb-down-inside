"""Shared by the scripts for shaft, bearings and rods: the engine file, one cylinder's kinematics, the pressure trace, and writing results."""
import json, math, os, re, subprocess, sys
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
ENGINE = Path(os.environ.get('ENGINE_JSON', ROOT / 'engine.json'))
PARENT = '14RT-flex96C'; HOME = json.loads(ENGINE.read_text())['name'] == PARENT          # False for any engine made with tools/variant.py
sys.path.insert(0, str(ROOT / 'analysis'))
G0, PATM = 9.80665, 1.01325e5


class Engine:
    """engine.json by dotted path, always in SI: e('geometry.bore') -> 0.96; mm, kN, t, bar are converted."""
    SI = {'mm': 1e-3, 't': 1e3, 'bar': 1e5, 'kN': 1e3, 'MN': 1e6, 'MPa': 1e6, 'GPa': 1e9, 'kW': 1e3, 'um': 1e-6}

    def __init__(self, path=ENGINE): self.d = json.loads(Path(path).read_text())

    def __call__(self, path, default=None):
        o = self.d
        for k in path.split('.'):
            o = o.get(k) if isinstance(o, dict) else None
        if o is None:
            if default is None: raise SystemExit(f'{path} is not in the engine file')
            return default
        v = o['v']
        return v * self.SI.get(o.get('u', '-'), 1) if isinstance(v, (int, float)) and not isinstance(v, bool) else v


def kin(r, l, th):
    """Slider-crank, th in rad after top dead centre. x down from TDC, dx/dth, d2x/dth2, tan and cos of the rod angle."""
    s, c, lam = np.sin(th), np.cos(th), r / l
    q = np.sqrt(1 - (lam * s) ** 2)
    return r * (1 - c) + l * (1 - q), r * s + r * lam * s * c / q, r * c + r * lam * ((c * c - s * s) / q + lam ** 2 * s * s * c * c / q ** 3), lam * s / q, q


def stations(e, N=None):
    """x of every cylinder, metres from cylinder 1, with the gear bay in the middle."""
    N = N or e('geometry.cylinders')
    gap = e('geometry.gear_after_cyl') if N == e('geometry.cylinders') else N - N // 2      # 6 of 11, 6 of 12, 7 of 14
    return np.array([i * e('geometry.pitch') + (e('geometry.gear_bay') if i >= gap and N >= 8 else 0) for i in range(N)]), gap


def seiliger(e, load=1.0, fuel=True, n=720):
    """Stand-in pressure trace, bar abs, tied to the maker's published Pmax curve. Used only with ALLOW_STANDIN=1."""
    r, l = e('geometry.stroke') / 2, e('geometry.rod_length')
    clr, ps, evc, evo = 2 * r * 0.0525, (1.05 + 2.75 * load ** 1.1), 265, 115
    pmax = e('rating.pmax_full') / 1e5 * min(1, 0.31 + 0.755 * load - 0.065 * load ** 2)
    d = np.arange(n) * 360 / n
    V = lambda a: kin(r, l, np.radians(a))[0] + clr
    comp = lambda a: ps * (V(evc) / V(a)) ** 1.36
    cut = 24 * load ** 0.6
    pk = max(pmax, comp(0.)) if fuel else comp(0.)
    pe0, V0 = (pk * 0.86, V(cut)) if fuel else (pk, V(0.))
    ne = 1.30 if fuel else 1.35
    p = np.where(d >= evc, comp(d), 0.)
    ex = pe0 * (V0 / V(d)) ** ne
    p = np.where((d < evo), ex, p)
    if fuel:
        p = np.where(d < 12, comp(0.) + (pk - comp(0.)) * np.sin(d / 12 * np.pi / 2), p)
        p = np.where((d >= 12) & (d < cut), pk + (pe0 - pk) * (d - 12) / (cut - 12), p)
    pb = ps + (pe0 * (V0 / V(evo)) ** ne - ps) * np.exp(-(d - evo) / 9)
    return d, np.where((d >= evo) & (d < evc), pb, p), ps


_cache = {}
def cycle(e, load=1.0, **inputs):
    """The computed cycle (analysis/cycle.py) on the propeller curve, theta 0..360 deg after top dead centre.
    Returns arrays theta, p, T, p_cut (a cylinder with no fuel) in bar and K, then p_scav, scalars, source.
    A cycle that fails stops the script. ALLOW_STANDIN=1 lets the Seiliger trace stand in, and every result then says so."""
    import cycle as C
    key = (str(ENGINE), load, tuple(sorted(inputs.items())))
    if key in _cache: return _cache[key]
    roll = lambda v, deg: np.roll(np.array(v[:-1], float), -int(np.argmin(np.abs(np.array(deg[:-1])))))   # -180..180 becomes 0..360
    try:
        r = C.solve(e.d, load=load, **inputs)
        if not r['ok']: raise C.BadInput(r['reason'] or 'the match did not settle')
        two = e.d if e('geometry.cylinders') > 1 else {**e.d, 'geometry': {**e.d['geometry'], 'cylinders': {**e.d['geometry']['cylinders'], 'v': 2}}}      # a lone cylinder cannot be cut: its dead trace comes from a pair
        k = r if 'cut' in r else C.solve(two, load=load, cylindersCut=1, **inputs)
        d = r['theta']
        out = {'theta': np.arange(len(d) - 1) * 360 / (len(d) - 1), 'p': roll(r['p'], d), 'T': roll(r['T'], d), 'p_cut': roll(k['cut']['p'], d), 'p_scav': float(r['pscav']),
               'scalars': {q: float(v) for q, v in r.items() if isinstance(v, (int, float)) and not isinstance(v, bool)}, 'source': 'analysis/cycle.py'}
    except C.BadInput as err:
        if not os.environ.get('ALLOW_STANDIN'): raise SystemExit(f'cycle.py gave no cycle at {load:.0%} load: {err}')
        d, p, ps = seiliger(e, load); _, pm, _ = seiliger(e, load, False)
        out = {'theta': d, 'p': p, 'T': None, 'p_cut': pm, 'p_scav': ps, 'scalars': {}, 'source': f'STAND-IN Seiliger trace ({err})'}
    _cache[key] = out
    return out


def harmonics(y, H):
    """Complex Z[n] so that y = Z[0] + sum Re(Z[n] exp(i n theta)); y covers one turn evenly."""
    Y = np.fft.rfft(y) / len(y); Z = 2 * Y[:H + 1]; Z[0] = Y[0]; return Z


def swap(p, text):
    """Write beside and rename, so that a script running at the same time never reads half a file."""
    q = p.with_name(f'.{p.name}.{os.getpid()}'); q.write_text(text); os.replace(q, p); return p


def write(name, obj):
    p = ROOT / 'analysis' / name
    if ENGINE != ROOT / 'engine.json': p = ENGINE.with_name(name)                  # an engine kept elsewhere never overwrites the results here
    t = json.dumps(obj, indent=1, default=lambda x: x.tolist() if hasattr(x, 'tolist') else float(x))
    return swap(p, re.sub(r'\[\s+([-\d.eE,\s]+?)\s+\]', lambda m: '[' + re.sub(r'\s+', ' ', m[1]) + ']', t) + '\n')              # rows of numbers on one line


def from_parent(name, *keys):
    """What was worked out on the parent engine alone, a fit to its sister's measurements for example, stays as it is on file when the engine is another one."""
    d = json.loads((ROOT / 'analysis' / name).read_text()); return {k: d[k] for k in keys if k in d}


def parent_only(what):
    """Leave with 0: the file on disk stays the parent engine's."""
    if not HOME: print(f"{what} It says nothing about {Engine().d['name']}, so nothing is computed and no file is touched."); raise SystemExit(0)


def two_or_more(what):
    if Engine()('geometry.cylinders') < 2: print(f'{what} needs two cylinders or more; with one there is nothing to cut and no throw beside it. Nothing computed, no file touched.'); raise SystemExit(0)


def param(key, value, unit, kind, src, scale=None):
    """A headline number for analysis/results.json. engine.json is only ever read here: see agree()."""
    if ENGINE != ROOT / 'engine.json': return
    subprocess.run(['python3', str(ROOT / 'tools/param.py'), '--results', 'set', key, json.dumps(value), unit, kind, src] + ([scale] if scale else []), check=True, stdout=subprocess.DEVNULL)


def agree(script, numbers, tol=2e-3):
    """Some numbers in engine.json come out of a model. No script writes them there: tools/variant.py does it once for a new engine, a person does it
    with tools/param.py for the parent. This stops the run when the file and the model have drifted apart. numbers: key -> (value, unit, src)."""
    e, off = Engine(), []
    for k, (v, u, src) in numbers.items():
        g, n = k.split('.'); have = e.d[g][n]['v']
        if (have != v) if not isinstance(v, (int, float)) else abs(have - v) > tol * abs(v): off.append(f"  {k}: the file says {have}, {script} gives {v} {u}. If the new one is right:\n    python3 tools/param.py set {k} '{json.dumps(v)}' '{u}' computed \"{src}\"")
    if off: raise SystemExit('engine.json is behind the model:\n' + '\n'.join(off))


def r3(x, n=3): return float(f'{x:.{n}g}')
