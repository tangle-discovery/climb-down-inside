#!/usr/bin/env python3
"""Make a different engine: move the main dials and every dependent number follows by a stated rule.

  python3 tools/variant.py --bore 0.5 --stroke 2.2 --cylinders 6              rewrite engine.json in place (git keeps the old one)
  python3 tools/variant.py --bore 0.5 --cylinders 6 --out /tmp/small.json     write somewhere else; scripts read it when ENGINE_JSON names it
  python3 tools/variant.py --rules                                            show the rule each number follows

Dials (metres, rpm, bar): --bore --stroke --cylinders --speed --bmep --pmax --compression --name
Left out, the speed keeps the mean piston speed and the power keeps the brake mean effective pressure.
The start of injection then moves until the firing pressure at full load lands on the rating (tools/set_timing.mjs), and the tool says what that costs in
fuel. If timing cannot hold the pressure, nothing is written and the tool names the dial that helps.
The numbers that come out of a model of the whole shaft (line, propeller, damper, crank unbalance) and the firing order are then worked out once for the scaled engine by
analysis/torsion.py and analysis/firing_order.py --hand-over, and written here. No script under analysis/ writes engine.json, so a second build changes nothing.
Rules: B = bore ratio, S = stroke ratio, P = total power ratio, D = displacement x speed per cylinder. B2S means B*B*S. none = does not change.
A number can carry its own rule in engine.json ("scale": "B2S"); otherwise its unit decides. A number no rule covers stops the tool."""
import argparse, json, math, os, re, subprocess, sys
from pathlib import Path
root = Path(__file__).resolve().parent.parent
UNIT = {'m': 'B', 'mm': 'B', 'um': 'none', 'cm': 'B', 'm2': 'B2', 'mm2': 'B2', 'm3': 'B2S', 'mm3': 'B3', 'kg': 'B3', 'kg/cyl': 'B2S', 't': 'B2S', 'kg m2': 'B3S2', 'kg m^2': 'B3S2', 'kgm2': 'B3S2',
        'N m/rad': 'B3', 'Nm/rad': 'B3', 'N m s/rad': 'B3S', 'Nms/rad': 'B3S', 'N': 'B2', 'kN': 'B2', 'MN': 'B2', 'N/m': 'B', 'N m': 'B2S', 'kN m': 'B2S', 'Nm': 'B2S', 'kNm': 'B2S', 'Hz': '1/B'}
FIXED = {'-', '', 'deg', 'bar', 'MPa', 'GPa', 'Pa', 'K', 'C', 'degC', 'kg/m3', 'J/kgK', 'kJ/kg', 'MJ/kg', 'W/mK', 'W/m2K', 'g/kWh', 'percent', '%', '1/K', 'cSt', 'Pa s', 'BN', 'mg KOH/g', 'ppm', 'h', 's', 'ms', 'min', 'USD/t', 'USD/kg', 'm/s', 'mm/1000h', 'mm/1000 h', 'mm/m'}
KEY = {'geometry.rod_length': 'S', 'geometry.gear_after_cyl': 'own', 'geometry.gear_bay': 'own', 'geometry.length': 'own', 'geometry.height_above_shaft': 'own', 'geometry.piston_draw_height': 'own', 'geometry.mass_dry': 'own',
       'heights.crosshead_to_crown': 'own', 'rating.power_per_cylinder': 'own', 'rating.speed': 'own', 'masses.piston_rod': 'B2S', 'masses.connecting_rod': 'B2S', 'masses.tie_rod': 'B2S', 'masses.cylinder_liner': 'B2S', 'masses.piston_with_rod': 'B2S', 'masses.crank_unbalance': 'B2S',
       'running.firing_order': 'own', 'turbo.turbine_area': 'P', 'hull.thrust': 'P'}
SAME_SHIP = ('hull.',)

def walk(d, p=''):
    for k, v in d.items():
        if isinstance(v, dict) and 'v' in v: yield p + k, v
        elif isinstance(v, dict): yield from walk(v, p + k + '.')

def rule(key, e):
    if key in KEY: return KEY[key]
    if e.get('scale'): return e['scale']
    if key.startswith(SAME_SHIP): return 'none'
    u = e.get('u', '-')
    if isinstance(e['v'], (str, bool)) or e['v'] is None: return 'none'
    if u in UNIT: return UNIT[u]
    if u in FIXED: return 'none'
    return None

def factor(r, f):
    if r == 'none': return 1.0
    inv = r.startswith('1/'); r = r[2:] if inv else r
    if not re.fullmatch(r'([BSPD]\d*)+', r): raise SystemExit(f'{r!r} is not a rule. Use letters B, S, P, D with powers, for example B2S, or none.')
    x = 1.0
    for a, n in re.findall(r'([BSPD])(\d*)', r): x *= f[a] ** (int(n) if n else 1)
    return 1 / x if inv else x

def best_order(n):
    """Firing order that keeps the first two orders of moment small. analysis/ owns the full search; this is the quick rule for a new cylinder count."""
    import itertools, random
    if n <= 2: return list(range(1, n + 1))
    def cost(o):
        c = 0
        for h, w in ((1, 1.0), (2, 1.0), (3, .3), (4, .3)):
            a = {cyl: 2 * math.pi * i / n * h for i, cyl in enumerate(o)}
            c += w * math.hypot(sum((y - (n + 1) / 2) * math.cos(a[y]) for y in o), sum((y - (n + 1) / 2) * math.sin(a[y]) for y in o))
        return c
    if n <= 8: return [1] + list(min(itertools.permutations(range(2, n + 1)), key=lambda p: cost((1,) + p)))
    rng = random.Random(n); best = None
    for _ in range(12):
        o = list(range(2, n + 1)); rng.shuffle(o); c = cost([1] + o); moved = True
        while moved:
            moved = False
            for i in range(n - 1):
                for j in range(i + 1, n - 1):
                    o[i], o[j] = o[j], o[i]; d = cost([1] + o)
                    if d < c - 1e-9: c, moved = d, True
                    else: o[i], o[j] = o[j], o[i]
        if best is None or c < best[0]: best = (c, [1] + o)
    return best[1]

def make(base, bore=None, stroke=None, cylinders=None, speed=None, bmep=None, pmax=None, name=None, compression=None):
    e = json.loads(json.dumps(base)); n0 = dict(walk(base)); g = lambda k: n0[k]['v']
    B0, S0, N0, w0, P0 = g('geometry.bore'), g('geometry.stroke'), int(g('geometry.cylinders')), g('rating.speed'), g('rating.power_per_cylinder')
    B, S, N = bore or B0, stroke or S0, int(cylinders or N0)
    if not .15 <= B <= 1.3: raise SystemExit(f'Bore {B} m is outside 0.15 to 1.3 m, the range of crosshead engines. Bore is in metres.')
    if not 1.0 <= S / B <= 5.5: raise SystemExit(f'Stroke to bore {S / B:.2f} is outside 1.0 to 5.5. Built crosshead engines run from about 2 to 5.')
    if not 1 <= N <= 18: raise SystemExit('Cylinders must be 1 to 18.')
    w = speed or w0 * S0 / S; ups = 2 * S * w / 60
    if ups > 10.5: raise SystemExit(f'Mean piston speed would be {ups:.1f} m/s. Two-stroke crosshead engines stop near 9: lower --speed or --stroke.')
    area = lambda b: math.pi / 4 * b * b
    bm0 = P0 * 1e3 / (area(B0) * S0 * w0 / 60) / 1e5; bm = bmep or bm0; P = bm * 1e5 * area(B) * S * w / 60 / 1e3
    f = {'B': B / B0, 'S': S / S0, 'P': P * N / (P0 * N0), 'D': P / P0}; b, s = f['B'], f['S']
    set_ = {'geometry.bore': B, 'geometry.stroke': S, 'geometry.cylinders': N, 'rating.speed': round(w, 2), 'rating.power_per_cylinder': round(P, 1)}
    pitch = g('geometry.pitch') * b; gear0 = g('geometry.gear_bay') or 0; gear = (gear0 or 0.54 * pitch / b) * b if N >= 8 else 0.0
    ends = g('geometry.length') - (N0 - 1) * g('geometry.pitch') - gear0
    set_['geometry.gear_bay'] = round(gear, 4); set_['geometry.gear_after_cyl'] = (g('geometry.gear_after_cyl') if N == N0 else N // 2) if N >= 8 else 0
    set_['geometry.length'] = round((N - 1) * pitch + gear + ends * b, 3)
    stack0 = S0 / 2 + g('geometry.rod_length') + S0; stack = (S / 2 + g('geometry.rod_length') * s + S)      # the part of the height that follows the stroke
    for k in ('geometry.height_above_shaft', 'geometry.piston_draw_height'):
        if k in n0: set_[k] = round(stack + (g(k) - stack0) * b, 3)
    if 'heights.crosshead_to_crown' in n0: set_['heights.crosshead_to_crown'] = round(S * 1000 + (g('heights.crosshead_to_crown') - S0 * 1000) * b, 1)
    if 'geometry.mass_dry' in n0: set_['geometry.mass_dry'] = round(g('geometry.mass_dry') * b * b * s * N / N0, 1)
    if pmax: set_['rating.pmax_full'] = pmax
    if compression: set_['gas_exchange.compression_ratio'] = compression
    if 'running.firing_order' in n0 and N != N0: set_['running.firing_order'] = best_order(N)
    missing = []
    for k, node in walk(e):
        r = rule(k, node)
        if r is None: missing.append(f"{k} (unit {node.get('u')!r})"); continue
        old = node['v']
        if k in set_: new = set_[k]
        elif r in ('none', 'own') or not isinstance(old, (int, float)): continue
        else: new = float(f'{old * factor(r, f):.6g}')
        if new != old:
            node['v'] = new
            dial = k in ('geometry.bore', 'geometry.stroke', 'geometry.cylinders') or (k == 'rating.speed' and speed) or (k == 'rating.pmax_full' and pmax) or (k == 'gas_exchange.compression_ratio' and compression)
            node['kind'] = 'assumed' if dial else 'computed'
            node['src'] = 'chosen with tools/variant.py' if dial else f"scaled by {r} from {old} on the {base.get('name', 'base engine')} ({n0[k]['kind']})"
    if missing: raise SystemExit('No scaling rule for: ' + ', '.join(missing) + '. Give each a "scale" in engine.json, or its unit a rule in tools/variant.py.')
    e['name'] = name or f"{N}X{round(B * 100)}-{S:.2f}m"; e['_ref'] = {'bore': B, 'stroke': S, 'cylinders': N}
    return e

def dump(o, ind=0):
    if isinstance(o, dict) and 'v' in o: return json.dumps(o, ensure_ascii=False)
    if isinstance(o, dict) and o:
        pad = ' ' * (ind + 2); return '{\n' + ',\n'.join(f'{pad}{json.dumps(k)}: {dump(v, ind + 2)}' for k, v in o.items()) + '\n' + ' ' * ind + '}'
    return json.dumps(o, ensure_ascii=False)

def set_timing(e):
    """Start of injection so that full load fires at rating.pmax_full. Changes e, returns a sentence for the reader. Needs node; without it the timing stays."""
    import shutil, tempfile
    if not shutil.which('node'): return 'node is not installed, so the start of injection stays where it was.'
    with tempfile.TemporaryDirectory() as t:
        f = Path(t) / 'engine.json'; f.write_text(json.dumps(e)); r = subprocess.run(['node', str(root / 'tools/set_timing.mjs'), str(f)], capture_output=True, text=True)
    if r.returncode: raise SystemExit('tools/set_timing.mjs failed: ' + r.stderr.strip()[-400:])
    o = json.loads(r.stdout)
    if not o['ok']: raise SystemExit(o['why'] + ' Nothing written.')
    a, b = o['before'], o['after']; want = e['rating']['pmax_full']['v']
    if not o['moved']: return f"Injection starts at {a['x']:+.2f} degrees, unchanged: full load fires at {a['pmax']:.0f} bar, rating {want:g}."
    b['x'] = round(b['x'], 2); d = b['x'] - a['x']; how = f"{abs(d):.2f} degrees {'later' if d > 0 else 'earlier'}"; fuel = b['bsfc'] - a['bsfc']
    e['combustion']['injection_start'].update(v=b['x'], kind='computed', src=f"tools/variant.py: {how} than the base engine's {a['x']:g}, so that full load fires at {want:g} bar instead of {a['pmax']:.0f}. Fuel {fuel:+.1f} g/kWh")
    return f"Injection starts at {b['x']:+.2f} degrees, {how}: full load fires at {b['pmax']:.0f} bar instead of {a['pmax']:.0f}, rating {want:g}. Fuel {fuel:+.1f} g/kWh."

def from_models(e):
    """Numbers that a rule cannot give: they depend on the whole shaft. The scripts print them for this engine and change no file. Changes e, returns a sentence for the reader."""
    import tempfile
    n = dict(walk(e)); done = 0
    for script in ('torsion.py', 'firing_order.py'):               # in this order: the firing order wants the crank's unbalance
        with tempfile.TemporaryDirectory() as t:
            f = Path(t) / 'engine.json'; f.write_text(json.dumps(e)); r = subprocess.run([sys.executable, str(root / 'analysis' / script), '--hand-over'], capture_output=True, text=True, env={**os.environ, 'ENGINE_JSON': str(f)})
        if r.returncode:
            if 'No module named' in r.stderr: return 'WARNING: numpy or scipy is missing, so the shaft line, the damper and the firing order only follow the rough rules, and ./check.sh will say they are behind the model. Install them (pip install -r requirements.txt) and make the engine again.'
            raise SystemExit(f'analysis/{script} --hand-over failed: ' + r.stderr.strip()[-400:])
        for k, (v, u, src) in json.loads(r.stdout.strip().splitlines()[-1]).items():
            if n[k]['v'] != v: n[k].update(v=v, u=u, kind='computed', src=src + ', for this engine'); done += 1
    return f'{done} numbers of the shaft and the firing order worked out for this engine.'

if __name__ == '__main__':
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for k in ('bore', 'stroke', 'speed', 'bmep', 'pmax', 'compression'): a.add_argument('--' + k, type=float)
    a.add_argument('--cylinders', type=int); a.add_argument('--name'); a.add_argument('--out'); a.add_argument('--base', default=str(root / 'engine.json')); a.add_argument('--rules', action='store_true')
    a = a.parse_args(); base = json.loads(Path(a.base).read_text())
    if a.rules:
        for k, v in walk(base): print(f"{k:42s} {rule(k, v) or 'NO RULE':8s} {v['v']} {v['u']}")
        sys.exit(0)
    e = make(base, a.bore, a.stroke, a.cylinders, a.speed, a.bmep, a.pmax, a.name, a.compression); timing = set_timing(e); shaft = from_models(e)
    out = Path(a.out) if a.out else root / 'engine.json'; out.write_text(dump(e) + '\n')
    g = {k: v['v'] for k, v in walk(e)}
    print(f"{e['name']}: {int(g['geometry.cylinders'])} cylinders, {g['geometry.bore'] * 1000:.0f} x {g['geometry.stroke'] * 1000:.0f} mm, {g['rating.speed']:.0f} rpm, {g['rating.power_per_cylinder'] * g['geometry.cylinders']:,.0f} kW, about {g.get('geometry.mass_dry', 0):,.0f} t and {g['geometry.length']:.1f} m long. Wrote {out}"); print(timing); print(shaft)
    js = root / 'page/src/physics/cycle.js'
    if js.exists():
        code = "import(process.argv[1]).then(m=>{const e=JSON.parse(require('fs').readFileSync(process.argv[2]));for(const load of [1,.5]){const r=m.solve(e,{load});if(!r.ok){console.log('The cycle does not run at load '+load+': '+r.reason);process.exit(2)}console.log(`load ${load}: ${r.power.toFixed(0)} kW, firing pressure ${r.pmax.toFixed(0)} bar, compression ${r.pcomp.toFixed(0)} bar, ${r.bsfc.toFixed(1)} g/kWh`)}})"
        r = subprocess.run(['node', '-e', code, str(js), str(out.resolve())], capture_output=True, text=True); print((r.stdout + r.stderr).strip()[-600:]); 
        if r.returncode: sys.exit(1)
    print('Next: ./build.sh rebuilds CAD, drawings and page from it.' if not a.out else f'Next: ENGINE_JSON={out} ./build.sh')
