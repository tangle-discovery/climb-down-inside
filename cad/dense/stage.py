"""Blender side: bring crew files (.npz from run.py) onto the stage. Metres; 1000 mm = 1. Used by shoot.py and by the picture-maker's scenes."""
import bpy, json, math, sys, os
import numpy as np
from mathutils import Matrix
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))
from cad.dense import layout as L
S = .001
from cad.dense.layout import motion
def units(per, only=None):
    """[(x, cylinder number)] of the copies of a row. only: {'cylinder': [1, 2], ...} keeps some."""
    xs = {'cylinder': L.CYL_X, 'bearing': L.BEARING_X, 'turbo': L.TURBO_X, 'engine': [0]}[per]; return [(x, i + 1) for i, x in enumerate(xs) if not only or per not in only or i + 1 in only[per]]
def read(path):
    q = np.load(path); d = {k: q[k] for k in q.files}; d['rows'] = json.loads(str(d['rows']))
    for r in d['rows']: o, n = r['at']; r['at'] = d['at'][o:o + n]
    return d
def piece(d, i): a, b, c, e = d['vo'][i], d['vo'][i + 1], d['to'][i], d['to'][i + 1]; return d['V'][a:b], d['T'][c:e], d['N'][a:b]
def window(d, only):
    """When only some cylinders are drawn: the stretch of x where the file's one-off pieces are drawn too (None: all). Files that are mostly one-offs are always drawn whole."""
    if not only or not only.get('cylinder') or sum(len(r['at']) for r in d['rows'] if r['per'] != 'engine') < sum(len(r['at']) for r in d['rows'] if r['per'] == 'engine') / 14: return None
    xs = [L.X(i) for i in only['cylinder']]; return min(xs) - 1250, max(xs) + 1250
def load(path, material, th=27.0, only=None, shift=(0, 0, 0), skip=(), parent=None, keep=None, colname=None):
    """Place one crew file. material(word) gives a Blender material. Returns [(object name, piece name)] count and the objects."""
    d = read(path); name = os.path.basename(path)[:-4]; cache = {}; ex = {}; obs = []; near = window(d, only); col = bpy.data.collections.new(colname or name); bpy.context.scene.collection.children.link(col)
    for r in d['rows']:
        if any(s in r['name'] for s in skip) or (keep and not any(s in r['name'] for s in keep)): continue
        key = (r['mesh'], r['mat'])
        if key not in cache:
            V, T, N = piece(d, r['mesh']); me = bpy.data.meshes.new(f"{name}:{r['name']}"); me.vertices.add(len(V)); me.vertices.foreach_set('co', (V * S).astype('f4').ravel()); me.loops.add(len(T) * 3); me.loops.foreach_set('vertex_index', T.astype('i4').ravel())
            me.polygons.add(len(T)); me.polygons.foreach_set('loop_start', np.arange(0, len(T) * 3, 3, dtype='i4')); me.update(calc_edges=True); me.polygons.foreach_set('use_smooth', np.ones(len(T), bool)); me.normals_split_custom_set_from_vertices(N.astype('f4')); me.materials.append(material(r['mat'])); fc = d.get('cutface')
            if fc is not None: k = fc[d['to'][r['mesh']]:d['to'][r['mesh'] + 1]]; me.materials.append(material('cut_face')); me.polygons.foreach_set('material_index', k.astype('i4'))
            cache[key] = me; ex[key] = ((V.max(0) - V.min(0)) / 2, (V.max(0) + V.min(0)) / 2)
        for x, c in units(r['per'], only):
            mv = motion(r['move'], c, th)
            for a in r['at']:
                if near and r['per'] == 'engine' and not (near[0] < a[0][3] + ex[key][0].dot(np.abs(a[0][:3])) + ex[key][1].dot(a[0][:3]) and near[1] > a[0][3] - ex[key][0].dot(np.abs(a[0][:3])) + ex[key][1].dot(a[0][:3])): continue
                m = np.eye(4); m[:3] = a; m = mv @ m; m[0, 3] += x; m[:3, 3] = (m[:3, 3] + np.array(shift)) * S; o = bpy.data.objects.new(r['name'], cache[key]); o.matrix_world = Matrix(m.tolist()); col.objects.link(o); obs.append(o)
    return obs, json.loads(str(d['shots']))
def load_cut(paths, box, material, th, only, tmp, name, whole=()):
    """Everything in `paths` with the box (x0, x1, y0, y1, z0, z1) taken away and the cut faces in the material 'cut_face'. The cutting is done by cad/dense/cut.py in the CAD environment."""
    import subprocess
    q = json.dumps(dict(paths=paths, box=box, th=th, only=only, whole=list(whole))); r = subprocess.run([os.environ.get('CAD_PYTHON', 'python3'), '-m', 'cad.dense.cut', q, tmp + '.npz'], cwd=os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'), capture_output=True, text=True); print((r.stdout + r.stderr)[-600:])
    return load(tmp + '.npz', material, th, None, colname=name)[0]
def bounds(obs, limit=6000):
    lo, hi = np.full(3, 1e9), np.full(3, -1e9); short = [o for o in obs if max(o.dimensions) < 6]; obs = short if len(short) > len(obs) * .5 else obs
    for o in obs[::max(1, len(obs) // limit)]:
        b = np.array(o.bound_box) @ np.array(o.matrix_world)[:3, :3].T + np.array(o.matrix_world)[:3, 3]; lo = np.minimum(lo, b.min(0)); hi = np.maximum(hi, b.max(0))
    return lo, hi
