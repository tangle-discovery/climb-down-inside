"""The person: 1.78 m, boiler suit, helmet, boots. Two poses, for scale in the still and in the live page.

  blender -b -P page/still/person.py -- --mh DIR --out page/assets/person.glb [--tris 6000]

DIR holds base.obj, default.mhskel, default_weights.mhw, shoes03.obj, shoes03.mhclo and the target
caucasian-male-young.target from the MakeHuman project; all released CC0 in September 2020.
The boiler suit is the body's own cloth layer let out by a few centimetres and creased; the helmet and lamp are modelled here.
Out: nodes `person` (one hand on a rung) and `person_lamp` (lamp raised), feet at y = 0, facing -z, metres.
"""
import argparse, json, math, sys
from pathlib import Path
import bpy, bmesh
import numpy as np
from mathutils import Matrix, Quaternion, Vector, noise

ap = argparse.ArgumentParser(); ap.add_argument('--mh', required=True); ap.add_argument('--out', required=True)
ap.add_argument('--tris', type=int, default=6000); ap.add_argument('--fine', default='')
A = ap.parse_args(sys.argv[sys.argv.index('--') + 1:]); D = Path(A.mh)
HEIGHT = 1.78

def load_obj(p):
    v, f, g, cur = [], [], [], ''
    for l in open(p):
        if l.startswith('v '): v.append([float(q) for q in l.split()[1:4]])
        elif l.startswith('g '): cur = l.split()[1]
        elif l.startswith('f '): f.append([int(q.split('/')[0]) - 1 for q in l.split()[1:]]); g.append(cur)
    return np.array(v), f, g
V, F, G = load_obj(D / 'base.obj')
tg = D / 'caucasian-male-young.target'
if tg.exists():
    for l in open(tg):
        q = l.split()
        if len(q) == 4 and q[0].isdigit(): V[int(q[0])] += [float(a) for a in q[1:]]
SK = json.load(open(D / 'default.mhskel')); W = json.load(open(D / 'default_weights.mhw'))['weights']
bones = SK['bones']; joints = {k: V[v].mean(0) for k, v in SK['joints'].items()}
head = {b: joints[q['head']] for b, q in bones.items()}; tail = {b: joints[q['tail']] for b, q in bones.items()}
order = []
def visit(b):
    if b in order: return
    if bones[b]['parent']: visit(bones[b]['parent'])
    order.append(b)
for b in bones: visit(b)
bi = {b: i for i, b in enumerate(order)}
WM = np.zeros((len(V), len(order)))
for b, l in W.items():
    for i, w in l: WM[int(i), bi[b]] += w
WM /= np.maximum(WM.sum(1, keepdims=True), 1e-9)

# clothes that ship as .mhclo hang on three body vertices each
def fit(obj, clo):
    v, f, _ = load_obj(obj); rows, sc, on = [], {}, False
    for l in open(clo):
        q = l.split()
        if not q: continue
        if q[0] in ('x_scale', 'y_scale', 'z_scale'): sc[q[0][0]] = abs(V[int(q[1])]['xyz'.index(q[0][0])] - V[int(q[2])]['xyz'.index(q[0][0])]) / float(q[3])
        elif q[0] == 'verts': on = True
        elif on and q[0].lstrip('-').isdigit(): rows.append([float(a) for a in q])
        elif on and len(rows) >= len(v): break
    P, w = np.zeros_like(v), np.zeros((len(v), len(order))); s = np.array([sc.get(a, 1) for a in 'xyz'])
    for k, r in enumerate(rows[:len(v)]):
        if len(r) == 1: P[k] = V[int(r[0])]; w[k] = WM[int(r[0])]
        else:
            i = [int(a) for a in r[:3]]; b = np.array(r[3:6]); P[k] = b @ V[i] + np.array(r[6:9]) * s; w[k] = np.clip(b, 0, 1) @ WM[i]
    w /= np.maximum(w.sum(1, keepdims=True), 1e-9); return P, f, w

# ---- posing: linear blend skinning, limbs aimed by two-bone reach (MakeHuman axes: x to the figure's left, y up, z forward, decimetres)
def rot(axis, deg): return np.array(Matrix.Rotation(math.radians(deg), 3, Vector(axis)))
def swing(a, b): return np.array(Vector(a).rotation_difference(Vector(b)).to_matrix())
class Pose:
    def __init__(s): s.R = {b: np.eye(3) for b in order}; s.root = np.eye(3); s.solve()
    def solve(s):
        s.GR, s.GT = {}, {}
        for b in order:
            p = bones[b]['parent']; r0, t0 = (s.GR[p], s.GT[p]) if p else (s.root, np.zeros(3))
            s.GR[b] = r0 @ s.R[b]; s.GT[b] = r0 @ (head[b] - s.R[b] @ head[b]) + t0      # rotate about the bone's own head
    def at(s, b, x): return s.GR[b] @ x + s.GT[b]
    def turn(s, b, axis, deg):      # in world axes
        p = bones[b]['parent']; r = s.GR[p] if p else s.root
        s.R[b] = r.T @ rot(axis, deg) @ r @ s.R[b]; s.solve()
    def aim(s, b, point, end):      # swing bone b so that rest point `end` heads for `point`
        h = s.at(b, head[b]); cur = s.at(b, end) - h; q = swing(cur, point - h)
        p = bones[b]['parent']; r = s.GR[p] if p else s.root; s.R[b] = r.T @ q @ r @ s.R[b]; s.solve()
    def reach(s, up, low, end, target, hint):
        S = s.at(up, head[up]); a = np.linalg.norm(head[low] - head[up]); b = np.linalg.norm(end - head[low]); d = target - S; n = np.linalg.norm(d)
        n1 = min(n, (a + b) * 0.995); d = d / n; k = (a * a - b * b + n1 * n1) / (2 * n1); h = math.sqrt(max(a * a - k * k, 0)); hint = np.array(hint, float); hint -= hint @ d * d; hint /= np.linalg.norm(hint)
        s.aim(up, S + d * k + hint * h, head[low]); s.aim(low, S + d * n1, end)
    def skin(s, P, w):
        out = np.zeros_like(P)
        for b, i in bi.items():
            m = w[:, i] > 1e-5
            if m.any(): out[m] += w[m, i:i + 1] * (P[m] @ s.GR[b].T + s.GT[b])
        return out
def grip(p, side, deg, thumb=35):
    for f in range(2, 6):
        for j in range(1, 4):
            b = f'finger{f}-{j}.{side}'
            ax = np.cross(tail[b] - head[b], head[f'finger5-1.{side}'] - head[f'finger2-1.{side}']); hinge = np.cross(ax, tail[b] - head[b]); hinge /= np.linalg.norm(hinge)
            p.R[b] = rot(hinge, deg * (0.8 if j == 1 else 1) * CURL[side])
    p.solve()
CURL = {'L': 1, 'R': -1}
floor_y = V[[i for f, g in zip(F, G) if g == 'body' for i in f]][:, 1].min()

def lean(p, side, foot_l, foot_r, hips=(0, 0, 0)):
    """Feet planted where given, hips moved, knees slightly bent."""
    s = np.array(hips, float)
    for sd, ft in (('L', foot_l), ('R', foot_r)):
        ank = f'foot.{sd}'; tgt = np.array([head[ank][0] + ft[0], head[ank][1], head[ank][2] + ft[1]]) - s
        p.reach(f'upperleg01.{sd}', f'lowerleg01.{sd}', head[ank], tgt, (0.15 if sd == 'L' else -0.15, 0, 1))
        r = p.GR[f'lowerleg02.{sd}']; toe = rot((0, 1, 0), ft[2]); p.R[ank] = r.T @ toe; p.solve()
    return s
def pose_lamp():
    p = Pose(); off = lean(p, 'L', (0.55, 1.2, 14), (-0.45, -1.1, -20), (0.22, -0.14, 0))
    p.turn('spine04', (0, 0, 1), -2.5); p.turn('spine02', (1, 0, 0), -4); p.turn('spine02', (0, 1, 0), -10); p.turn('spine01', (0, 0, 1), 4)
    p.turn('neck02', (1, 0, 0), -12); p.turn('head', (1, 0, 0), -16); p.turn('head', (0, 1, 0), -14)
    p.turn('clavicle.R', (0, 0, 1), -12)
    S = p.at('upperarm01.R', head['upperarm01.R']); p.reach('upperarm01.R', 'lowerarm01.R', head['wrist.R'], S + np.array([-1.15, 1.9, 4.1]), (-0.7, -1, 0.1)); p.turn('wrist.R', (1, 0, 0), -8)
    S = p.at('upperarm01.L', head['upperarm01.L']); p.reach('upperarm01.L', 'lowerarm01.L', head['wrist.L'], S + np.array([1.55, -4.85, 0.35]), (0.6, 0, -1))
    grip(p, 'R', 62); grip(p, 'L', 24); return p, off
def pose_rung():
    p = Pose(); off = lean(p, 'L', (0.2, 0.9, 6), (-0.35, -0.6, -16), (-0.18, -0.10, 0.05))
    p.turn('spine04', (0, 0, 1), 2.5); p.turn('spine02', (0, 1, 0), 8); p.turn('neck02', (1, 0, 0), -8); p.turn('head', (1, 0, 0), -12); p.turn('head', (0, 1, 0), 18)
    S = p.at('upperarm01.R', head['upperarm01.R']); p.reach('upperarm01.R', 'lowerarm01.R', head['wrist.R'], S + np.array([0.2, 1.3, 4.6]), (-1, -0.8, 0))
    S = p.at('upperarm01.L', head['upperarm01.L']); p.reach('upperarm01.L', 'lowerarm01.L', head['wrist.L'], S + np.array([1.3, -5.0, 0.5]), (0.6, 0, -1))
    grip(p, 'R', 66); grip(p, 'L', 20); return p, off

# ---- garments on the rest body
def groups(names, keep=lambda c, f: True):
    fs = [f for f, g in zip(F, G) if g in names and keep(V[f].mean(0), f)]; ids = sorted({i for f in fs for i in f}); m = {i: k for k, i in enumerate(ids)}
    return ids, [[m[i] for i in f] for f in fs]
def normals(P, fs):
    n = np.zeros_like(P)
    for f in fs:
        a = np.cross(P[f[1]] - P[f[0]], P[f[2]] - P[f[0]])
        for i in f: n[i] += a
    return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
wr = {s: head[f'wrist.{s}'] for s in 'LR'}; el = {s: head[f'lowerarm01.{s}'] for s in 'LR'}
def past(c, s, k):      # further along the forearm than k, and near its axis
    d = wr[s] - el[s]; t = (c - el[s]) @ d / (d @ d); return t > k and np.linalg.norm(c - el[s] - t * d) < 1.6
neck_y = head['neck01'][1]; ank_y = head['foot.L'][1]
def is_suit(c, f): return c[1] < neck_y + 0.25 and c[1] > ank_y - 0.05 and not (past(c, 'L', 0.97) or past(c, 'R', 0.97))
def is_skin(c, f): return c[1] > neck_y - 0.35 and abs(c[0]) < 1.6 or past(c, 'L', 0.90) or past(c, 'R', 0.90)
crotch = head['upperleg01.L'][1]
WAIST = head['spine05'][1] - 0.15; SHO = abs(head['upperarm01.L'][0])
MESH = {}
def fine(P, fs, w):
    """One Catmull-Clark step on the garment, weights carried along, so creases have somewhere to live."""
    P, w = list(P), list(w); fp = []
    for f in fs: fp.append(len(P)); P.append(np.mean([P[i] for i in f], 0)); w.append(np.mean([w[i] for i in f], 0))
    em, out = {}, []
    def mid(a, b):
        k = (min(a, b), max(a, b))
        if k not in em: em[k] = len(P); P.append((P[a] + P[b]) / 2); w.append((w[a] + w[b]) / 2)
        return em[k]
    for f, c in zip(fs, fp):
        n = len(f)
        for i in range(n): out.append([f[i], mid(f[i], f[(i + 1) % n]), c, mid(f[i - 1], f[i])])
    return np.array(P), out, np.array(w)
def suit():
    ids, fs = groups({'helper-tights'}, is_suit); P = V[ids].copy(); n = normals(P, fs)
    for k in range(len(P)):
        x, y, z = P[k]; t = 0.16
        if y < crotch: t = 0.26 + 0.26 * min(1, (crotch - y) / (crotch - ank_y))      # loose legs, wider at the boot
        if past(P[k], 'L', -1.0) or past(P[k], 'R', -1.0): t = 0.27                       # loose sleeves
        if abs(y - head['spine05'][1]) < 0.5 and abs(x) < 2: t = 0.10                     # belted
        P[k] += n[k] * t
    return fine(P, fs, WM[ids])
skin_ids, skin_f = groups({'body'}, is_skin)
MESH['suit'] = suit(); MESH['skin'] = (V[skin_ids], skin_f, WM[skin_ids])
MESH['boot'] = fit(D / 'shoes03.obj', D / 'shoes03.mhclo')
eyes, ef = groups({'helper-l-eye', 'helper-r-eye'}); MESH['eye'] = (V[eyes], ef, WM[eyes])
hy = V[skin_ids][:, 1].max(); hd = V[skin_ids][V[skin_ids][:, 1] > hy - 1.2]; hc = np.array([0, hy - 0.95, (hd[:, 2].max() + hd[:, 2].min()) / 2 - 0.02]); hr = np.array([(hd[:, 0].max() - hd[:, 0].min()) / 2 + 0.17, 1.22, (hd[:, 2].max() - hd[:, 2].min()) / 2 + 0.17])
def helmet():
    P, fs = [], []; U, Q = 24, 7
    for j in range(Q + 1):
        th = math.pi / 2 * j / Q
        for i in range(U):
            a = 2 * math.pi * i / U; r = math.sin(th); rr = 1 + 0.035 * max(0, math.cos(4 * a)) * (j < Q)
            P.append(hc + hr * [r * math.sin(a) * rr, math.cos(th), r * math.cos(a) * rr])
    for j in range(1, 3):       # brim, longer over the eyes
        for i in range(U):
            a = 2 * math.pi * i / U; b = 0.10 + 0.32 * max(0, math.cos(a)) ** 2
            P.append(hc + hr * [math.sin(a), 0, math.cos(a)] + np.array([math.sin(a), 0, math.cos(a)]) * b * (j == 1) + [0, -0.10 * (j == 1) - 0.13 * (j == 2), 0])
    for j in range(Q + 2):
        for i in range(U): k = (i + 1) % U; fs.append([j * U + i, (j + 1) * U + i, (j + 1) * U + k, j * U + k])
    P = np.array(P); w = np.zeros((len(P), len(order))); w[:, bi['head']] = 1; return P, fs, w
MESH['helmet'] = helmet()

COLOR = dict(vest=((0.95, 0.20, 0.01), 0.7), band=((0.85, 0.87, 0.88), 0.3), suit=((0.50, 0.47, 0.40), 0.85), skin=((0.42, 0.24, 0.165), 0.55), boot=((0.018, 0.016, 0.014), 0.45), eye=((0.6, 0.6, 0.58), 0.2), helmet=((0.80, 0.79, 0.74), 0.32), lamp=((0.05, 0.05, 0.045), 0.5), glass=((1, 0.97, 0.9), 0.3))
def mat(k):
    m = bpy.data.materials.get(k)
    if not m:
        m = bpy.data.materials.new(k); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*COLOR[k][0], 1); b.inputs['Roughness'].default_value = COLOR[k][1]
        if k == 'glass': b.inputs['Emission Color'].default_value = (0.8, 0.92, 1, 1); b.inputs['Emission Strength'].default_value = 8
    return m
bpy.ops.wm.read_factory_settings(use_empty=True); COL = bpy.context.scene.collection
hgt = (hy - floor_y); K = 0.1 * 1.0; K = HEIGHT / (hgt + 0.25)      # helmet and soles add a little
def build(name, pose, lamp):
    p, off = pose; root = bpy.data.objects.new(name, None); COL.objects.link(root)
    for k, (P, fs, w) in MESH.items():
        Q = p.skin(P, w) + off
        if k == 'suit':     # creases gather at elbows, knees, belt and boot
            n = normals(Q, fs)
            for i in range(len(Q)):
                c = P[i]; near = max(math.exp(-(np.linalg.norm(c - joints[j]) / 1.1) ** 2) for j in ('l-knee', 'r-knee', 'l-elbow', 'r-elbow') if j in joints) if 'l-knee' in joints else 0.3
                v = Vector(c * np.array([1.2, 2.6, 1.2])); v += noise.noise_vector(v * 0.7) * 0.8
                r = 1 - abs(noise.noise(v)) * 2; Q[i] += n[i] * (r ** 3 * (0.012 + 0.09 * near) + 0.05 * noise.noise(v * 0.35))
        Q = (Q - [0, floor_y, 0]) * K; Q[:, 1] += 0.02
        me = bpy.data.meshes.new(f'{name}__{k}'); me.from_pydata([(-a[0], a[2] * 1.0, a[1]) for a in Q], [], fs); me.materials.append(mat(k)); me.validate()
        bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
        for q in me.polygons: q.use_smooth = True
        if k == 'suit':      # an orange vest over the suit, two grey bands: same mesh, more material slots. Chosen on the rest body, so it follows the pose
            me.materials.append(mat('vest')); me.materials.append(mat('band'))
            for q, f in zip(me.polygons, fs):
                c = P[f].mean(0); u = (c[1] - WAIST) / (head['neck01'][1] - WAIST)
                if 0 < u and abs(c[0]) < SHO * 0.98: q.material_index = 2 if 0.16 < u < 0.27 or 0.48 < u < 0.59 else 1
        o = bpy.data.objects.new(f'{name}__{k}', me); COL.objects.link(o); o.parent = root
        if k in ('suit', 'helmet'):
            m = o.modifiers.new('t', 'SOLIDIFY'); m.thickness = 0.004; m.offset = -1
    if lamp:        # an inspection lamp in a wire cage, held by its handle
        q = (p.at('wrist.R', (head['finger3-1.R'] * 0.75 + head['wrist.R'] * 0.25)) + off - [0, floor_y, 0]) * K; q[1] += 0.02
        h = Vector((-q[0], q[2], q[1])) + Vector((0, 0.03, -0.015)); up = Vector((0, 0.35, 1)).normalized()
        segs = [(h - up * 0.07, h + up * 0.07, 0.017), (h + up * 0.07, h + up * 0.09, 0.034)]; top = h + up * 0.09; qx = up.to_track_quat('Z', 'Y')
        for a in range(5):
            f = lambda r, z: top + qx @ Vector((r * math.cos(a * 2 * math.pi / 5), r * math.sin(a * 2 * math.pi / 5), z)); pts = [f(.03, 0), f(.045, .05), f(.045, .11), f(.0, .16)]
            segs += [(x, y, 0.0022) for x, y in zip(pts, pts[1:])]
        cable = [h - up * 0.07 + Vector((0.03 * math.sin(3 * t), 0.10 * t - 0.25 * t * t, -t * h.z * 0.93 + 0.0)) for t in np.linspace(0, 1, 9)]; segs += [(x, y, 0.005) for x, y in zip(cable, cable[1:])]
        vs, fs = [], []
        for a, b, r in segs:
            d = (b - a).to_track_quat('Z', 'Y'); k0 = len(vs); s = 8 if r > .01 else 4
            for e in (a, b): vs += [e + d @ Vector((r * math.cos(2 * math.pi * i / s), r * math.sin(2 * math.pi * i / s), 0)) for i in range(s)]
            fs += [(k0 + i, k0 + (i + 1) % s, k0 + s + (i + 1) % s, k0 + s + i) for i in range(s)] + [tuple(range(k0 + s - 1, k0 - 1, -1)), tuple(range(k0 + s, k0 + 2 * s))]
        me = bpy.data.meshes.new(name + '__lamp'); me.from_pydata(vs, [], fs); me.materials.append(mat('lamp')); o = bpy.data.objects.new(name + '__lamp', me); COL.objects.link(o); o.parent = root
        bpy.ops.mesh.primitive_uv_sphere_add(segments=10, ring_count=6, radius=0.026, location=top + up * 0.07); o = bpy.context.object; o.name = name + '__glass'; o.scale.z = 1.6; o.data.materials.append(mat('glass')); o.parent = root
        e = bpy.data.objects.new('lamp_at', None); e.location = top + up * 0.07; COL.objects.link(e); e.parent = root
    return root
# in Blender the figure faces -y after this flip, which the exporter writes as +z; turn it so the page sees it facing -z
a = build('person', pose_rung(), False); b = build('person_lamp', pose_lamp(), True)
def export(path, budget):
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); n = {}
    for o in [o for o in bpy.data.objects if o.type == 'MESH']:
        me = o.evaluated_get(dg).to_mesh(); n[o] = sum(len(p.vertices) - 2 for p in me.polygons)
    for r in (a, b):
        tot = sum(v for o, v in n.items() if o.parent is r); print(r.name, 'triangles', tot)
        if budget and tot > budget:
            small = sum(v for o, v in n.items() if o.parent is r and v < 900)
            for o in r.children:
                if o.type == 'MESH' and n[o] >= 900: m = o.modifiers.new('d', 'DECIMATE'); m.ratio = max(0.05, (budget - small) / (tot - small))
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', export_apply=True, export_yup=True, export_animations=False, export_texcoords=False)
if A.fine: export(A.fine, 0)
export(A.out, A.tris)
