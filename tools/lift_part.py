#!/usr/bin/env python3
"""Lift one part out of the engine, with everything a stranger needs to make it or use it elsewhere.

  python3 tools/lift_part.py                       list the parts
  python3 tools/lift_part.py piston_crown          lifted/piston_crown/: STEP, STL, drawing (PDF, SVG), numbers.json, README.md
  python3 tools/lift_part.py con_rod --set con_rod.shank_diameter=500      the same with one number changed (engine.json keeps its own)
  python3 tools/lift_part.py liner --out ~/mine/liner
A number is named as in engine.json, group.name, in the unit written there. For a whole engine of another size use tools/variant.py."""
import argparse, copy, csv, difflib, json, math, os, sys, tempfile
from pathlib import Path
root = Path(__file__).resolve().parent.parent; sys.path.insert(0, str(root))
a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
a.add_argument('part', nargs='?'); a.add_argument('--set', action='append', default=[], metavar='GROUP.NAME=VALUE'); a.add_argument('--out', type=Path); a = a.parse_args()
rows = {r['id']: r for r in csv.DictReader(open(root / 'parts.csv'))}
if not a.part or a.part not in rows:
    if a.part: print(f'No part called {a.part}.' + (f' Did you mean {", ".join(difflib.get_close_matches(a.part, rows, 4, .3))}?' if difflib.get_close_matches(a.part, rows, 4, .3) else ''))
    for k, r in rows.items(): print(f"{k:24s}{float(r['mass_kg_per_copy'] or 0):10,.1f} kg  x{r['copies']:4s} {r['material'][:70]}")
    sys.exit(1 if a.part else 0)
src = Path(os.environ.get('ENGINE_JSON') or root / 'engine.json'); eng = json.loads(src.read_text()); changed = {}
for s in a.set:
    k, _, v = s.partition('='); g, _, n = k.partition('.')
    if n not in eng.get(g, {}): sys.exit(f"engine.json has no {k}." + (f" In {g}: {', '.join(x for x in eng[g] if not x.startswith('_'))}" if g in eng else f" Groups: {', '.join(x for x in eng if isinstance(eng[x], dict))}"))
    try: v = json.loads(v)
    except ValueError: sys.exit(f'{v} is not a number')
    changed[k] = (eng[g][n]['v'], v); eng[g][n] = {**eng[g][n], 'v': v, 'kind': 'assumed', 'src': f"set by hand with tools/lift_part.py, was {eng[g][n]['v']}"}
if changed: f = Path(tempfile.mkdtemp()) / 'engine.json'; f.write_text(json.dumps(eng)); os.environ['ENGINE_JSON'] = str(f)
from cad.build import *                                                                                     # the registry of parts
from cad import export, sheet
from cad.sheet import Sheet, View, SIZE
P = Params(); n, r = a.part, rows[a.part]; q = make(n, P, Layout); G = Layout(P)
if not q.meta['valid']: sys.exit(f'{n} is not a closed solid with these numbers. ' + '; '.join(f'{k} {o} to {v}' for k, (o, v) in changed.items()))
out = (a.out or root / 'lifted' / n).expanduser(); out.mkdir(parents=True, exist_ok=True)
read = next(x['read'] for f in CACHE.glob(f'{n}.*.json') for x in json.loads(f.read_text()) if x['key'] == q.key)
unused = [k for k in changed if k not in read]
if unused: sys.exit(f"{n} does not use {', '.join(unused)}. It is built from: {', '.join(sorted(read))}")
def num(k): g, m = k.split('.'); return eng[g][m]
numbers = {k: {x: num(k).get(x) for x in ('v', 'u', 'kind', 'src')} for k in sorted(read)}
(out / 'numbers.json').write_text(json.dumps(numbers, indent=1, ensure_ascii=False) + '\n')
local = Pos(*[-x for x in q.origin]) * q.shape
export_step(local, str(out / f'{n}.step')); export_stl(local, str(out / f'{n}.stl'), tolerance=.4, angular_tolerance=.25)

def look(v, shape, frm, up, uv):
    """Edges seen from a direction. Works on the triangles, so a crown with 85 bores takes seconds, not minutes."""
    from OCP.HLRBRep import HLRBRep_PolyAlgo, HLRBRep_PolyHLRToShape
    from OCP.HLRAlgo import HLRAlgo_Projector
    from OCP.gp import gp_Ax2, gp_Dir
    from OCP.TopExp import TopExp_Explorer
    from OCP.TopAbs import TopAbs_EDGE
    from OCP.BRepAdaptor import BRepAdaptor_Curve
    from matplotlib.collections import LineCollection
    c, f = Vector(*centre), Vector(*frm); X = Vector(*up).cross(f).normalized(); Y = f.cross(X).normalized(); shape = Pos(*[-x for x in centre]) * shape; mesh_shape(shape, max(L) / 900, .2)
    h = HLRBRep_PolyAlgo(); h.Load(shape.wrapped); h.Projector(HLRAlgo_Projector(gp_Ax2(gp_Pnt(0, 0, 0), gp_Dir(*f), gp_Dir(*X)))); h.Update(); t = HLRBRep_PolyHLRToShape(); t.Update(h)
    for got in (t.VCompound(), t.OutLineVCompound()):
        if got is None or got.IsNull(): continue
        e = TopExp_Explorer(got, TopAbs_EDGE); segs = []
        while e.More():
            k = BRepAdaptor_Curve(Edge(e.Current()).wrapped); segs.append([v.p(*uv(c + X * q.X() + Y * q.Y())) for q in (k.Value(k.FirstParameter()), k.Value(k.LastParameter()))]); e.Next()
        v.sh.ax.add_collection(LineCollection(segs, colors='#111', linewidths=.7, capstyle='round', zorder=3))

# three views in first angle and a true section, sized to an A3 sheet
b = local.bounding_box(); L = [b.size.X, b.size.Y, b.size.Z]; W, H = SIZE['A3']; k = next(s for s in (1, 2, 5, 10, 20, 25, 50, 100, 200) if (2 * L[0] + L[1]) / s < W - 95 and (L[2] + L[1]) / s < H - 85)
mass = q.meta['volume_m3'] * (float(r['mass_kg_per_copy'] or 0) / json.loads((root / 'cad/masses.json').read_text())[n]['volume_m3'] if n in json.loads((root / 'cad/masses.json').read_text()) else 7850)
sh = Sheet(f'LIFT-{n}', r['name'], r['material'].split(' (')[0].split(';')[0][:80], f'1:{k}', 'A3', part=n, notes=('overall sizes only; numbers.json holds every size', 'made by tools/lift_part.py from the solid'), mass=f'{mass:,.1f} kg')
centre = cx, cy, cz = tuple(b.center()); gap = 24; x0 = 30 + L[0] / 2 / k; y0 = H - 32 - L[2] / 2 / k; xs = x0 + L[0] / 2 / k + gap + L[1] / 2 / k; xc = xs + L[1] / 2 / k + gap + L[0] / 2 / k; yp = y0 - L[2] / 2 / k - gap - L[1] / 2 / k
front, side, plan, cutv = View(sh, x0, y0, k, cx, cz), View(sh, xs, y0, k, -cy, cz), View(sh, x0, yp, k, cx, cy), View(sh, xc, y0, k, cx, cz)
look(front, local, (0, -1, 0), (0, 0, 1), lambda p: (p.X, p.Z)); look(side, local, (-1, 0, 0), (0, 0, 1), lambda p: (-p.Y, p.Z)); look(plan, local, (0, 0, 1), (0, 1, 0), lambda p: (p.X, p.Y))
cutv.section(solids(local), Plane(origin=(cx, cy, cz), z_dir=(0, -1, 0)), lambda p: (p.X, p.Z), hatch='////', lw=.8)
front.title(cx, b.max.Z + 9 * k, 'FRONT'); side.title(-cy, b.max.Z + 9 * k, 'FROM THE LEFT'); cutv.title(cx, b.max.Z + 9 * k, 'SECTION', 'through the middle'); plan.title(b.min.X - 0 * k + L[0] / 2, b.min.Y - 7 * k, 'FROM ABOVE')
f1 = lambda v: f'{v:,.0f}' if v >= 100 else f'{v:.1f}'
front.dim((b.min.X, b.min.Z), (b.max.X, b.min.Z), y0 - L[2] / 2 / k - 8, f1(L[0])); front.dim((b.min.X, b.min.Z), (b.min.X, b.max.Z), x0 - L[0] / 2 / k - 9, f1(L[2]), axis='v'); side.dim((-b.max.Y, b.min.Z), (-b.min.Y, b.min.Z), y0 - L[2] / 2 / k - 8, f1(L[1]))
sh.save(out / 'drawing')

def rowsof(p, f): return [x for x in (json.loads(l) for l in open(root / p) if l.strip()) if f(x)]
base = n.rstrip('0123456789').rstrip('_'); say = base.replace('_', ' '); word = [w for w in {say, say.split()[-1]} if len(w) > 3]
steps = json.loads((root / 'build.json').read_text())['steps']; step = next((s for s in steps if n in s.get('parts', [])), None); stacks = json.loads((root / 'tolerances/stacks.json').read_text())
know = rowsof('frontier.jsonl', lambda x: say in json.dumps(x, ensure_ascii=False).lower())
line = lambda s: ' '.join(str(s).split())
def cite(s):
    if not isinstance(s, dict): return line(s)[:200]
    return ', '.join(line(s[k]) for k in ('title', 'page', 'url') if s.get(k)) or line(s)[:200]
md = [f"# {r['name'][0].upper() + r['name'][1:]}", '', f"Lifted out of the {eng['name']}. One of {r['pieces_in_engine']} in the engine.", '']
if changed: md += ['**Changed here:** ' + ', '.join(f'{k} from {o} to {v}' for k, (o, v) in changed.items()) + '. Fits, masses of the neighbours and the strength checks were not run again.', '']
md += ['| | |', '|---|---|', f"| Overall | {' x '.join(f1(v) for v in L)} mm |", f"| Mass | {mass:,.1f} kg computed; published: {r['published_kg']}{' kg' if r['published_kg'][:1].isdigit() else ''} |", f"| Material | {r['material']} |", f"| Made by | {r['process']} |", f"| What locates it | {r['located_by']} |", f"| What holds it | {r['held_by']} |", f"| Room for the tool | {r['room_for_the_tool']} |", f"| Where the sizes come from | {r['provenance']} |"]
if r.get('note'): md += [f"| Note | {r['note']} |"]
if step: i = steps.index(step); md += ['', '## When it goes in', '', f"Step {i + 1} of {len(steps)}: {step['do']} Waits for: {', '.join(step['waits_for']) or 'nothing'}. {step['hours']} hours ({step['who_says']})."]
import ast, inspect, textwrap
typed = sum(isinstance(x, ast.Constant) and isinstance(x.value, (int, float)) and abs(x.value) > 2 for x in ast.walk(ast.parse(textwrap.dedent(inspect.getsource(REG[n]['fn'])))))
near = {s: v for s, v in stacks.items() if say in json.dumps(v).lower().replace('_', ' ')}
if near: md += ['', '## Fits it takes part in', ''] + [f"- **{s.replace('_', ' ')}**: {line(v.get('feel') or v.get('says') or v.get('sentence') or '')}" for s, v in near.items()]
if know: md += ['', '## What people know about it', ''] + [f"- *{x['kind']}*: {line(x['claim'])} ({cite(x['source'])})" for x in know[:8]]
md += ['', '## The numbers it is built from', '', 'Change one with `--set` and lift the part again. The first groups place the part in the engine, the rest shape it. ' + f'Another {typed} sizes (fillets, ribs, nuts and the like) are typed into the shape by eye and carry no source.', '', '| Number | Value | Kind | Source |', '|---|---|---|---|'] + [f"| {k} | {v['v']} {v['u']} | {v['kind']} | {line(v['src'])[:110]} |" for k, v in numbers.items()]
md += ['', f"Source of the shape: `{Path(REG[n]['src']).relative_to(root)}`, function `{REG[n]['fn'].__name__}`. STEP and STL are in millimetres about the part's own origin."]
better = next((f'drawings/{d}.pdf' for d in (n, base) if (root / f'drawings/{d}.pdf').exists()), None)
if better and not changed: md += [f'A full working drawing with tolerances: `{better}`.']
(out / 'README.md').write_text('\n'.join(md) + '\n')
print(f"{out}: {', '.join(sorted(x.name for x in out.iterdir()))}\n{r['name']}, {' x '.join(f1(v) for v in L)} mm, {mass:,.1f} kg, built from {len(numbers)} marked numbers and {typed} drawn by eye")
