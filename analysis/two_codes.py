#!/usr/bin/env python3
"""Run analysis/cycle.py and page/src/physics/cycle.js on the same cases and write validation/two_codes.csv.

  python3 analysis/two_codes.py

Both hold the same physical model. They differ in gas data (NASA polynomials, NIST Shomate fits), integrator (fourth-order Runge-Kutta at
0.5 deg; Heun and Chebyshev at 1 deg, a quarter while the fuel catches) and in how the match with the turbochargers is found. So a small gap means both are programmed right.
It does not mean the model is right; that is what validation/results.csv is for."""
import csv, json, os, subprocess, sys, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import cycle

ROOT = cycle.ROOT
WHAT = [('firing pressure', 'pmax', 'bar'), ('compression pressure', 'pcomp', 'bar'), ('indicated pressure', 'imep', 'bar'), ('fuel rate', 'bsfc', 'g/kWh'), ('scavenge pressure', 'pscav', 'bar'), ('air flow', 'airFlow', 'kg/s'),
        ('exhaust before turbine', 'TexhBeforeTurbine', 'K'), ('exhaust after turbine', 'TexhAfterTurbine', 'K'), ('turbocharger speed', 'tcRpm', 'rpm'), ('trapped air ratio', 'lambdaTrapped', '-')]


def engines(tmp):
    """The engine of engine.json (or ENGINE_JSON) and, set up for its own rating, a half-metre one made from it."""
    base = cycle.load_engine(); n, ntc = cycle.get(base, 'geometry.cylinders'), cycle.get(base, 'turbo.count', 1)
    cases = [dict(load=l) for l in (.1, .25, .5, .75, .85, 1.0, 1.1)] + [dict(load=1.0, ambientT=318.15, coolerWaterT=309.15), dict(load=.75, exhaustValveClose=-100.0), dict(load=.75, blowby=.03)]
    if n > 3: cases.append(dict(load=.5, cylindersCut=1))
    if n > 6: cases.append(dict(load=1.0, cylindersCut=2, governor=True))        # with the search for the speed the governor allows, and its band
    if ntc > 1: cases.append(dict(load=.9 * (1 - 1 / ntc), turbosCutOut=1))
    yield base['name'], base, cases
    small = tmp / 'small.json'
    subprocess.run([sys.executable, str(ROOT / 'tools/variant.py'), '--bore', '0.5', '--stroke', '2.2', '--cylinders', '6', '--out', str(small)], check=True, capture_output=True)
    yield '6 x 500 x 2200 mm', cycle.rated(cycle.load_engine(small)), [dict(load=l) for l in (.1, .25, .5, .75, 1.0)]


if __name__ == '__main__':
    js = "import(process.argv[1]).then(m=>{const j=JSON.parse(require('fs').readFileSync(process.argv[2]));console.log(JSON.stringify(j.cases.map(c=>{const r=m.solve(j.engine,c);return r.ok?Object.fromEntries(j.keys.map(k=>[k,r[k]])):{reason:r.reason}})))})"
    rows, worst, tmp = [], {}, Path(tempfile.mkdtemp(prefix='two_codes_'))
    for name, e, cases in engines(tmp):
        f = tmp / 'case.json'; f.write_text(json.dumps(dict(engine=e, cases=cases, keys=[k for _, k, _ in WHAT] + ['settled', 'rpm', 'band'])))
        out = json.loads(subprocess.run(['node', '-e', js, str(ROOT / 'page/src/physics/cycle.js'), str(f)], check=True, capture_output=True, text=True).stdout)
        for c, b in zip(cases, out):
            if 'reason' in b: sys.exit(f'cycle.js refuses {name} {c}: {b["reason"]}')
            none = [k for k in b if b[k] is None and k != 'band']
            if none: sys.exit(f'cycle.js gives no number for {none} in {name} {c}')
            a = cycle.governed(e, trace=False, **{k: v for k, v in c.items() if k != 'governor'}) if 'governor' in c else cycle.solve(e, trace=False, **c)
            if 'governor' in c:
                for w, x, y in (('speed the governor allows', a['rpm'], b['rpm']), ('lowest', a['band']['rpm'][0], b['band']['rpm'][0]), ('highest', a['band']['rpm'][1], b['band']['rpm'][1])) if a['band'] and b['band'] else (('speed the governor allows', a['rpm'], b['rpm']),):
                    gap = 100 * (y / x - 1); rows.append([name, ' '.join(f'{k}={v:.4g}' for k, v in c.items()), w, f'{x:.5g}', f'{y:.5g}', 'rpm', f'{gap:+.2f}'])
                    if abs(gap) > abs(worst.get(w, (0,))[0]): worst[w] = (gap, name, 'two cylinders cut')
                continue
            if not (a['settled'] and b['settled']): sys.exit(f'No balance found for {name} {c} by {"cycle.js" if a["settled"] else "cycle.py"}.')
            tag = ' '.join(f'{k}={v:.4g}' for k, v in c.items())
            for w, k, u in WHAT:
                gap = 100 * (b[k] / a[k] - 1); rows.append([name, tag, w, f'{a[k]:.5g}', f'{b[k]:.5g}', u, f'{gap:+.2f}'])
                if abs(gap) > abs(worst.get(w, (0,))[0]): worst[w] = (gap, name, tag)
    other = os.environ.get('ENGINE_JSON')                                       # another engine's numbers go beside its own file, not into this repository's record
    with (Path(other).with_name('two_codes.csv') if other else ROOT / 'validation/two_codes.csv').open('w') as f:
        w = csv.writer(f); w.writerow(['engine', 'case', 'what', 'cycle_py', 'cycle_js', 'unit', 'gap_pct']); w.writerows(rows)
    print(f'{len(rows)} numbers compared. Largest gaps:')
    for w, (g, n, t) in worst.items(): print(f'  {w:26s} {g:+.2f} %   {n}, {t}')
    if max(abs(g) for g, _, _ in worst.values()) > 2: sys.exit('The two codes differ by more than 2 %.')
