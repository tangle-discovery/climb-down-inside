#!/usr/bin/env python3
"""Rebuild the CAD from engine.json (or the file ENGINE_JSON names).

  python3 cad/build.py                 everything that changed: parts, STEP, GLB, STL, DXF, layout.json, masses.json
  python3 cad/build.py liner con_rod   only these parts and a preview cad/build/preview.glb
  python3 cad/build.py --glb           parts and the page model only
  python3 cad/build.py --force         ignore the cache
  CAD_FINE=1 python3 cad/build.py --hero FILE   the whole engine again with threads and fine curves, for renders"""
import argparse, importlib, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from cad.lib import *
from cad.layout import Layout
MODULES = ['piston', 'crosshead', 'liner', 'cover', 'shaft', 'frame', 'systems']
for m in MODULES:
    if (ROOT / f'cad/parts/{m}.py').exists(): importlib.import_module(f'cad.parts.{m}')

def preview(names, P, force, lin, ang):
    g = Glb(); tot = 0
    for n in names:
        q = make(n, P, Layout, force); ms = part_meshes(q, lin, ang); nd = g.node(n, t=q.origin, extras={'part': n, 'material': q.material})
        for s, m in ms.items(): g.node(f'{n}__{s}', nd, g.mesh(f'{n}__{s}', *m, s)); tot += len(m[2])
        print(f"  {n:22s} {sum(len(m[2]) for m in ms.values()):7d} triangles  {q.meta['volume_m3']*7850:8.0f} kg  {q.meta['solids']} solids  valid {q.meta['valid']}  {sorted(ms)}")
    print(tot, 'triangles', g.save(CACHE / 'preview.glb'))

if __name__ == '__main__':
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('parts', nargs='*'); a.add_argument('--force', action='store_true'); a.add_argument('--glb', action='store_true'); a.add_argument('--hero', metavar='FILE'); a.add_argument('--lin', type=float, default=2.0); a.add_argument('--ang', type=float, default=.25)
    a = a.parse_args(); P = Params()
    names = [n for n in REG if any(n == p or n.startswith(p.rstrip('*')) and p.endswith('*') for p in a.parts)]
    if a.hero:
        from cad import export; export.hero(P, a.hero); sys.exit()
    if a.parts:
        bad = [p for p in a.parts if not any(n == p or n.startswith(p.rstrip('*')) and p.endswith('*') for n in REG)]
        if bad: sys.exit(f"No part called {', '.join(bad)}. Known: {', '.join(REG)}")
        preview(names, P, a.force, a.lin, a.ang)
    else:
        from cad import export; export.everything(P, a.force, glb_only=a.glb)
