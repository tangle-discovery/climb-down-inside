#!/usr/bin/env python3
"""Does the same source make a different engine that can turn? python3 cad/check_variants.py
Three example engines come from tools/variant.py. For each, every part of the register is built and must be a closed solid with as many bodies as on the engine as built. The parts round the crank and the crosshead are turned through a revolution and checked against their neighbours; piston, liner, guides and valve are checked on their sizes at every degree.
Any contact or missing clearance stops it with a sentence and exit code 1. When engine.json is already somebody's own engine, that engine alone is checked."""
import argparse, json, math, os, subprocess, sys, tempfile, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent; sys.path.insert(0, str(ROOT))
VARIANTS = [('as built', []), ('6 cylinders', ['--cylinders', '6']), ('bore 0.5 m', ['--bore', '0.5', '--cylinders', '6']), ('stroke 3.2 m', ['--stroke', '3.2'])]
COUNT_VARIES = ('gear_drive', 'column_frame', 'scavenge_receiver', 'exhaust_manifold', 'fuel_rail', 'servo_rail', 'platform', 'ladder', 'top_bracing')     # rungs, sections and brackets follow the length and height of the engine

def sizes(P, G):
    """Checks that need no solid: [(what, value mm, least mm, sentence)]"""
    B, u, out = G.B, G.u, []; t = lambda what, v, need, say: out.append((what, v, need, say))
    t('band in liner, cold, on the diameter', B - P('piston.band_diameter'), .5*u, 'the piston does not fit the liner')
    t('ring lands in liner', B - P('piston.crown_diameter'), 2*u, 'the piston crown does not fit the liner')
    t('crown inside the anti-polishing ring, on the diameter', B - 2 * P('liner.apr_step') - P('piston.top_land_diameter'), 2*u, 'the top land rubs on the anti-polishing ring')
    t('top ring below the anti-polishing ring at top centre', (G.z_joint - P('liner.apr_height')) - (G.z_crown - P('piston.top_land')), 5*u, 'the top piston ring runs into the anti-polishing ring')
    t('shoe in guides', P('crosshead.guide_clearance'), .2*u, 'the crosshead shoes jam in the guides')
    dz = -G.S; t('rod bearing above the web circle at bottom centre', G.L - G.R - P('crank.web_radius'), P('con_rod.small_end_radius') * .3, 'the connecting rod is too short: the web meets the crosshead at bottom centre')
    # rod shank against the liner skirt: widest swing of the rod at the height of the liner's lower end
    worst = 1e9
    for th in range(0, 360):
        r = math.radians(th); s = G.R * math.sin(r) / G.L; zx = G.R * math.cos(r) + G.L * math.sqrt(1 - s * s)
        if G.z_liner0 < zx: y = abs(s) * (zx - G.z_liner0) + P('con_rod.shank_diameter') / 2; worst = min(worst, B / 2 - y)
    top = G.z_xh + P('con_rod.small_end_radius'); t('crosshead bearing below the liner at top centre' if worst > 1e8 else 'rod in the liner skirt', G.z_liner0 - top if worst > 1e8 else worst, 20*u, 'the connecting rod strikes the lower end of the liner')
    t('piston skirt above the gland at bottom centre', G.z_crown - G.S - P('piston.height') - (G.z_col + P('gland.top')), 25*u, 'the piston lands on the gland box at bottom centre')
    t('crown below the closed valve and cover', G.z_valve - G.z_crown, 20*u, 'the crown strikes the exhaust valve at top centre')
    lift, op, dur = P('gas_exchange.valve_lift') , P('gas_exchange.valve_open'), P('gas_exchange.valve_close_time'); gap = 1e9
    for th in range(int(op), 360):
        r = math.radians(th); s = G.R * math.sin(r) / G.L; drop = G.R + G.L - G.R * math.cos(r) - G.L * math.sqrt(1 - s * s); gap = min(gap, G.z_valve + drop - G.z_crown - lift) if th < 330 else gap
    t('crown below the open valve until 30 degrees before top centre', gap, 60*u, 'the crown strikes the open exhaust valve')
    ang = P('rod_length') / G.R; t('rod swing against the guide, ratio of rod to crank', (ang - 1.9) * 100, 0, 'the rod is too short for the stroke: it swings more than 32 degrees and pushes the shoe harder than white metal carries')
    t('port edge below the crown at bottom centre', P('liner.port_height') - P('liner.port_drop'), 60*u, 'the ports hardly open')
    t('hook height above the engine', P('piston_draw_height') - (G.z_joint + P('piston.height')), 1000*u, 'there is no room to draw the piston')
    return out

def one(name, path):
    """Runs in its own process, because the engine file is chosen by the environment."""
    import cad.build; from cad.lib import Params, make; from cad.layout import Layout; from cad.clear import sweep, NEEDS
    P = Params(path); G = Layout(P); t0 = time.time(); bad = []; rows = []
    for what, v, need, say in sizes(P, G):
        rows.append(dict(check=what, value_mm=round(v, 2), least_mm=round(need, 2), ok=v >= need))
        if v < need: bad.append(f'{say} ({what}: {v:.1f} mm, needs {need:.1f})')
    parts, bodies = {}, {}
    for n in cad.build.REG:
        try: q = make(n, P, Layout, log=lambda *a: None)
        except Exception as e: bad.append(f'{n} cannot be built at this size: {type(e).__name__}: {str(e)[:160]}'); continue
        bodies[n] = q.meta['solids']
        if not q.meta['valid'] or q.meta['volume_m3'] <= 0: bad.append(f'{n} is not a closed solid')
        if n in NEEDS: parts[n] = q
    if set(NEEDS) - set(parts): print(json.dumps(dict(engine=name, bore_mm=round(G.B), stroke_mm=round(G.S), cylinders=G.n, seconds=round(time.time() - t0), parts=len(bodies), bodies=bodies, checks=rows, bad=bad))); return
    for a, b, need, g, th, why in sweep(P, G, parts, 10):
        rows.append(dict(check=f'{a} to {b}', value_mm=round(g, 1) if g >= 0 else None, overlap_cm3=round(-g, 1) if g < 0 else 0, least_mm=round(need, 1), at_deg=th, ok=g >= need))
        if g < need: bad.append(f"{why} at {th} degrees ({'overlap ' + format(-g, '.0f') + ' cm3' if g < 0 else format(g, '.1f') + ' mm left, needs ' + format(need, '.1f')})")
    print(json.dumps(dict(engine=name, bore_mm=round(G.B), stroke_mm=round(G.S), cylinders=G.n, seconds=round(time.time() - t0), parts=len(bodies), bodies=bodies, checks=rows, bad=bad)))

if __name__ == '__main__':
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); a.add_argument('--one', nargs=2); a.add_argument('--engine', help='check this engine file instead'); a = a.parse_args()
    if a.one: one(*a.one); sys.exit()
    out, fail = [], []; tmp = Path(tempfile.mkdtemp()); base = Path(os.environ.get('ENGINE_JSON') or ROOT / 'engine.json'); ref = json.loads(base.read_text()); own = ref['name'] != '14RT-flex96C'
    if own and not a.engine: print(f"{base.name} is your own engine, {ref['name']}: it alone is checked, not the three made from the 14RT-flex96C.")
    todo = [(Path(a.engine).stem, None)] if a.engine else [(ref['name'], [])] if own else VARIANTS

    def run(i, name, dial):
        f = Path(a.engine) if a.engine else tmp / f'v{i}.json'
        if dial:
            r = subprocess.run([sys.executable, str(ROOT / 'tools/variant.py'), '--base', str(base), *dial, '--out', str(f)], capture_output=True, text=True)
            if r.returncode or not f.exists(): return None, f'tools/variant.py refused: {(r.stderr or r.stdout).strip()[-400:]}'
        elif dial is not None: f.write_text(base.read_text())
        r = subprocess.run([sys.executable, __file__, '--one', name, str(f)], capture_output=True, text=True, env={**os.environ, 'ENGINE_JSON': str(f)})
        if r.returncode: return None, ((r.stderr or r.stdout).strip().splitlines() or [f'the solid modeller stopped with code {r.returncode}'])[-1]
        return json.loads(r.stdout.strip().splitlines()[-1]), None

    pool = ThreadPoolExecutor(2); jobs = [(name, pool.submit(run, i, name, dial)) for i, (name, dial) in enumerate(todo)]
    for name, j in jobs:
        d, err = j.result()
        if err: fail.append(f'{name}: {err}'); print(f'FAIL  {fail[-1]}', flush=True); continue
        if out:                                                     # the first one is the engine as built
            for n, k in d['bodies'].items():
                if k != out[0]['bodies'].get(n, k) and not n.startswith(COUNT_VARIES): d['bad'].append(f"{n} comes out in {k} bodies, {out[0]['bodies'][n]} on the {out[0]['engine']} engine: something fell off or grew together")
        out.append(d); swept = [c for c in d['checks'] if ' to ' in c['check'] and c.get('at_deg') is not None and c['value_mm'] is not None and c['least_mm'] > 2]; t = min(swept, key=lambda c: c['value_mm'] - c['least_mm']) if swept else None
        print(f"{'FAIL' if d['bad'] else 'ok  '}  {name}: {d['cylinders']} cylinders, {d['bore_mm']} x {d['stroke_mm']} mm, {d['parts']} parts built and {len(d['checks'])} checks in {d['seconds']} s." + (f" Tightest in motion: {t['check'].replace('_', ' ')}, {t['value_mm']} mm at {t['at_deg']} degrees." if t else ''), flush=True); fail += [f'{name}: {b}' for b in d['bad']]
    for d in out: d.pop('bodies')
    if not a.engine: (ROOT / 'cad/variants.json').write_text(json.dumps(out, indent=1) + '\n')
    mine = todo[0][0]; hurt = [f for f in fail if f.startswith(mine + ':')]
    if hurt: sys.exit(('Your engine' if own or a.engine else 'The engine as built') + ' cannot be built or cannot turn:\n  ' + '\n  '.join(fail))
    if fail: sys.exit(f'{len({f.split(":")[0] for f in fail})} of our {len(todo) - 1} example engines cannot be built or cannot turn. The engine in engine.json is sound: only the examples made from it are not.\n  ' + '\n  '.join(fail))
