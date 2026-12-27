#!/usr/bin/env python3
"""Writes build.json for the engine in hand from cad/build_order.json, then checks it against the parts: every part is mounted, no step waits for one that comes later, and the longest chain in hours.
In cad/build_order.json a {name} is filled in here, [25] is a length on the 960 bore and M64x6 a thread of it (cad/labels.py)."""
import json, re, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent; sys.path.insert(0, str(ROOT))
from cad.labels import AS_BUILT, E, N, stretch, text
M = json.loads((ROOT / 'cad/masses.json').read_text()); L = json.loads((ROOT / 'cad/layout.json').read_text()); C = json.loads((ROOT / 'tolerances/stacks.json').read_text())['compression_space']
v = lambda k: E[k.split('.')[0]][k.split('.')[1]]['v']
nb, gear, dj, sh = len(L['main_bearing_x_m']), L['gear_after_cyl'], v('geometry.main_journal_diameter'), v('crank.shrink_ratio'); h = L['heights_m']; dj = dj / 1000 if dj > 10 else dj
nuts = (h['jacket_top'] - h['bedplate_foot']) * 1000 + .09 * v('geometry.bore') * 1000 / .96           # length of a tie rod between its nut faces
mid = (nb + 1) / 2; pairs = sorted(range(1, nb + 1), key=lambda i: (abs(i - mid), i))
fill = {'{n}': f'{N}', '{two_halves}': f' Two half shafts, because of the drive between cylinders {gear} and {gear + 1}.' if gear else ' One shaft: the drive sits at its end.', '{shrink}': f'{sh:g}',
        '{shrink_feel}': f'{dj:.2f} m bores opened by about {sh * dj:.0f} mm. To slide freely they need about 250 K more than the journal.' if sh * dj >= 1.5 else f'{dj:.2f} m bores opened by about {sh * dj:.1f} mm. To slide freely they need about 250 K more than the journal.',
        '{lower_shaft}': 'Lower the crankshaft halves into the shells, join them at the drive flange with the gear wheel. Fit the thrust pads.' if gear else 'Lower the crankshaft into the shells in one piece. Fit the gear wheel and the thrust pads.',
        '{rod_m}': f'{nuts / 1000:.1f}', '{stretch}': stretch(nuts), '{bore}': f"{v('geometry.bore') * 1000:.0f}", '{shim}': f"{C['shim_mm']:.2g}", '{shim_bar}': f"{C['one_shim_bar']:.1f}", '{hook}': f"{v('geometry.piston_draw_height'):.2f}", '{dry}': f"{v('geometry.mass_dry'):,.0f}",
        '{order_note}': (f'The manual draws the order for {N} cylinders on sheet 1903-1: follow the drawing. This list goes from the middle outward.' if N in (6, 8) else f'The manual draws the order for 6 and 8 cylinders only. For {nb} bearings we go from the middle outward, the usual way to clamp a long body flat.'),
        '{hours_note}': '' if N == 14 else f' The hours were set for 14 cylinders and are cut to {N}/14 here.', '"{pairs}"': json.dumps(pairs), '"{cylinders}"': f'{N}'}
s = (ROOT / 'cad/build_order.json').read_text()
for a, b in fill.items(): s = s.replace(a, b)
b = json.loads(s)
for t in b['steps']:
    for k in ('do', 'feel', 'check'):
        if k in t: t[k] = text(t[k])
    if N != 14 and t['hours']: t['hours'] = max(1, round(t['hours'] * N / 14))
if re.search(r'\{[a-z_]+\}', s): sys.exit('cad/build_order.json has a place nobody filled')
if not AS_BUILT: b['engine'] = E['name']; b['sources'] = 'who_says names the sheets of the 960 x 2500 engine this one is scaled from.'
import cad.build; from cad.lib import Params; from cad.layout import Layout; from cad import way_in          # cad.build fills the register of parts
P = Params(); WAYS = '--ways' in sys.argv; blocked = way_in.check(b['steps'], P, Layout(P)) if WAYS else []          # --ways moves the solids along their way in; it takes minutes and has not yet run to its end on the present solids
if not WAYS:
    for t in b['steps']: first, bench = t.pop('first', 0), t.pop('bench', 0); t.pop('ways', 0); t['way_in'] = 'not checked'
one = lambda t: json.dumps(t, ensure_ascii=False)
head = {k: x for k, x in b.items() if k != 'steps'}; (ROOT / 'build.json').write_text('{\n' + ''.join(f' {one(k)}: {one(x)},\n' for k, x in head.items()) + ' "steps": [\n' + ',\n'.join('  ' + one(t) for t in b['steps']) + '\n ]\n}\n')

done, end, bad = set(), {}, []; b = b['steps']
for s in b:
    late = [w for w in s['waits_for'] if w not in done]
    if late: bad.append(f"{s['id']} waits for {', '.join(late)}, which has not happened yet")
    end[s['id']] = s['hours'] + max([end.get(w, 0) for w in s['waits_for']] or [0]); done.add(s['id'])
used = {p for s in b for p in s['parts']}
if set(M) - used: bad.append('never mounted: ' + ', '.join(sorted(set(M) - used)))
if used - set(M): bad.append('no such part: ' + ', '.join(sorted(used - set(M))))
bad += blocked
if bad: sys.exit('build.json: ' + '; '.join(bad))
print(f"build.json: {len(b)} steps mount all {len(M)} parts, {sum(s['hours'] for s in b):,} crew hours, longest chain {max(end.values()):,}. All hours are assumed.")
W = [(w['tightest_mm'], s['id'], w) for s in b for w in s['way_in'] if isinstance(w, dict) and isinstance(w['tightest_mm'], (int, float))]; t = min(W, key=lambda q: q[0], default=None); m = sum(isinstance(s['way_in'], list) for s in b)
print("Ways in: not checked in this run, python3 cad/check_build.py --ways does it." if t is None else f"Ways in: {sum(len(s['way_in']) for s in b if isinstance(s['way_in'], list))} lifts in {m} steps moved past everything already standing. The tightest passage is {t[0]:.0f} mm, in step {t[1]}: {t[2]['between'][0].replace('_', ' ')} past {t[2]['between'][1].replace('_', ' ')}. Not checked: {', '.join(s['id'] for s in b if s['way_in'] == 'not checked' and s['parts'])}.")
