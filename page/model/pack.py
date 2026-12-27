#!/usr/bin/env python3
"""cad/engine.glb to page/assets/model.bin: groups the parts by how they move, gives each face a material, thins them, and packs them small.
  python3 page/model/pack.py && node page/model/shade.mjs
Needs numpy, scipy and fast-simplification (pip install fast-simplification). Without the last one the page still builds, from the full mesh, and is heavy.
One draw call per group. Page axes: x along the shaft, y up, z toward the fuel side, metres."""
import json, struct, sys
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree

ROOT = Path(__file__).resolve().parents[2]
MATS = ['cream', 'green', 'castskin', 'turned', 'ground', 'bore', 'crown', 'bronze', 'whitemetal', 'lagging', 'grating', 'guide',
        'chrome', 'plate', 'hotvalve', 'web', 'overall', 'skin', 'helmet', 'bulb', 'brass', 'enamel', 'boot', 'rubber', 'yellow', 'redlead', 'rod', 'shoe', 'crownwall', 'vest', 'band']   # same order as page/src/mats.js
M = {n: i for i, n in enumerate(MATS)}

FRAME = {'column_frame', 'bedplate_girder', 'bedplate_side', 'bedplate_pan', 'column_door_side', 'main_bearing_cap'}
FORGED = {'con_rod', 'crosshead_cover', 'crankpin_cover', 'crank_throw', 'locking_segment'}
BOLT = {'piston_rod_stud', 'con_rod_stud', 'cover_stud', 'main_bearing_stud', 'valve_cage_stud', 'crosshead_retainer', 'tie_rod'}
def material(p, fin):
    if fin == 'guide': return 'guide'
    if fin in ('white_metal', 'bearing'): return 'whitemetal'
    if fin == 'bronze' or fin == 'band': return 'bronze'
    if fin in ('journal', 'pin', 'ground', 'chrome'): return 'ground'
    if p in FRAME: return 'green' if p in ('column_door_side', 'bedplate_side') and fin == 'painted' else {'machined': 'turned', 'saddle': 'turned', 'pipe': 'plate', 'rung': 'plate', 'weld': 'plate'}.get(fin, 'cream')
    if p == 'liner': return {'bore': 'bore', 'port': 'bore', 'outside': 'castskin'}.get(fin, 'turned')
    if p == 'anti_polishing_ring': return 'hotvalve' if fin == 'hot' else 'turned'
    if p == 'piston_crown': return {'hot': 'crown', 'wall': 'crownwall'}.get(fin, 'turned')
    if p == 'piston_ring': return 'chrome' if fin == 'face' else 'turned'
    if p == 'guide_shoe': return 'shoe' if fin == 'cast' else 'turned'
    if p in ('con_rod', 'crosshead_cover', 'crankpin_cover', 'crosshead_pin'): return 'rod'
    if p == 'exhaust_valve': return 'hotvalve' if fin == 'hot' else 'ground'
    if p == 'cylinder_cover': return {'hot': 'hotvalve', 'painted': 'green'}.get(fin, 'turned')
    if p in BOLT: return 'plate'
    if p in FORGED or p in ('crankshaft_journal', 'thrust_shaft', 'free_end_shaft', 'flywheel'): return 'web'
    if p in ('exhaust_pipe', 'exhaust_manifold'): return 'lagging'
    if p == 'torsional_damper': return 'green'
    if p in ('oil_pipes', 'injection_pipe', 'actuator_pipe'): return 'turned' if p == 'injection_pipe' else 'plate'
    if p.startswith('gear_drive'): return 'web'
    if fin in ('cast', 'inside', 'seat', 'water', 'spring', 'edge', 'groove', 'cooled'): return 'castskin'
    if fin in ('painted', 'plate'): return 'green'
    if fin == 'pipe': return 'plate'
    return 'turned'

# group: part -> (error near, error far) in millimetres, 0 leaves it out. Far copies are for the whole engine at once and for the bays beside yours on a slow machine.
GROUPS = {
    'recip': {'piston_crown': (.4, 13), 'piston_ring_1': (1, 12), 'piston_ring_2': (1, 12), 'piston_ring_3': (1, 12), 'piston_ring_4': (1, 12), 'piston_skirt': (.5, 18), 'piston_rod': (.7, 12), 'crosshead_pin': (.7, 14), 'guide_shoe': (1.5, 45), 'crosshead_retainer': (1, 0), 'piston_rod_stud': (2, 0)},
    'rod': {'con_rod': (.5, 5), 'crosshead_cover': (.6, 8), 'crankpin_cover': (1, 8), 'con_rod_stud': (.8, 0), 'crosshead_shell': (2, 0), 'crankpin_shell': (2, 0), 'locking_segment': (2, 0)},
    'throw': {'crank_throw': (.7, 6)},
    'journal': {'crankshaft_journal': (1, 4)},
    'valve': {'exhaust_valve': (1, 6), 'air_spring_piston': (2, 8)},
    'top': {'liner': (.5, 14), 'anti_polishing_ring': (2, 0), 'support_ring': (.5, 16), 'water_guide': (.5, 16), 'cylinder_jacket': (2, 20), 'gland_box': (2, 45), 'cylinder_cover': (.5, 14), 'cover_stud': (2, 16), 'valve_seat': (2, 0), 'valve_cage': (.5, 15), 'valve_cage_stud': (2, 0), 'valve_actuator': (2, 18), 'starting_valve': (2, 0), 'exhaust_pipe': (3, 18), 'actuator_pipe': (3, 0)},
    'rail_inject': {'injector_1': (.5, 0), 'injector_2': (.5, 0), 'injector_3': (.5, 0)},                             # bolts, spindles and fuel valves stay whole in a section. Their pipes are drawn in props.js, from the rail that is left standing
    'frame': {'column_frame': (2, 12), 'bedplate_girder': (2, 14), 'main_bearing_cap': (2, 12), 'main_bearing_shell': (2, 0), 'main_bearing_stud': (3, 0), 'tie_rod': (3, 14)},
    'side': {'column_door_side': (3, 14), 'column_door': (3, 26), 'bedplate_side': (3, 14), 'bedplate_pan': (3, 14), 'oil_pipes': (3, 12)},
    'whole': {'thrust_bearing': (3, 0), 'axial_detuner': (3, 0), 'exhaust_manifold': (3, 0), 'scavenge_receiver': (6, 0), 'top_bracing': (4, 0), 'platform': (4, 0), 'grating': (2, 0)},
    'blower': {'turbocharger': (6, 0), 'air_cooler': (6, 0), 'water_separator': (6, 0), 'aux_blower': (6, 0)},
    'turn': {'thrust_shaft': (2, 0), 'flywheel': (2, 0), 'free_end_shaft': (2, 0), 'torsional_damper': (3, 0), 'gear_drive_1': (.8, 0)},
    'gear2': {'gear_drive_2': (.8, 0)}, 'gear3': {'gear_drive_3': (.8, 0)}, 'gear4': {'gear_drive_4': (.8, 0)},
    'leverlow': {'oil_lever_lower': (.8, 0)}, 'leverup': {'oil_lever_upper': (.8, 0)},
}
CUT = {'top', 'frame', 'side'}                             # far copies are only ever seen cut at the centre plane: what stands in front of it is left out
DROP = {('piston_crown', 'cooled'), ('piston_crown', 'groove')}      # inside the closed piston or behind its rings
SMALL = .20                                                # metres: loose bodies smaller than this are left out of far copies
FINE = {'gear_drive_1', 'gear_drive_2', 'gear_drive_3', 'gear_drive_4', 'crosshead_pin', 'crosshead_retainer', 'con_rod', 'crosshead_cover', 'con_rod_stud', 'crank_throw', 'piston_rod', 'piston_crown', 'piston_skirt'}      # round things beside the ladder: taken from the finer model
base = lambda n: n if n.startswith('gear_drive') else n.rstrip('_0123456789')

def read_glb(path):
    """name -> [(finish, points, normals, triangles)] and name -> node extras, first copy of each part only"""
    b = Path(path).read_bytes(); l = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20 + l]); off = 20 + l + 8
    dt = {5126: '<f4', 5123: '<u2', 5125: '<u4'}; nc = {'VEC3': 3, 'SCALAR': 1}
    def acc(i):
        a = j['accessors'][i]; v = j['bufferViews'][a['bufferView']]
        return np.frombuffer(b, dt[a['componentType']], a['count'] * nc[a['type']], off + v.get('byteOffset', 0) + a.get('byteOffset', 0)).reshape(-1, nc[a['type']])
    parts, info = {}, {}
    def walk(i, T, part):
        n = j['nodes'][i]; t = np.array(n.get('translation', [0, 0, 0])); R = np.eye(3)
        if 'rotation' in n:
            x, y, z, w = n['rotation']; R = np.array([[1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)], [2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w)], [2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y)]])
        T2 = (T[0] @ R, T[0] @ t + T[1]); ex = n.get('extras') or {}
        if 'part' in ex: part = n['name']; parts.setdefault(part, []); info[part] = dict(ex, at=T2[1].tolist())
        if 'mesh' in n:
            for p in j['meshes'][n['mesh']]['primitives']:
                P, N, I = acc(p['attributes']['POSITION']), acc(p['attributes']['NORMAL']), acc(p['indices']).reshape(-1, 3)
                parts.setdefault(part or n['name'], []).append((ex.get('finish', j['materials'][p['material']]['name']), P @ T2[0].T + T2[1], N @ T2[0].T, I.astype(int)))
        for c in n.get('children', []): walk(c, T2, part)
    for r in j['scenes'][0]['nodes']: walk(r, (np.eye(3), np.zeros(3)), None)
    info['blowers'] = [n['children'] and j['nodes'][n['children'][0]].get('translation', [0, 0, 0])[0] for n in j['nodes'] if n.get('name', '').startswith('blower_')]
    return parts, info

def octa(n):
    n = n / np.maximum(np.abs(n).sum(1, keepdims=True), 1e-9); xy = n[:, :2].copy(); neg = n[:, 2] < 0
    xy[neg] = (1 - np.abs(n[neg][:, [1, 0]])) * np.where(n[neg][:, :2] >= 0, 1, -1)
    return np.clip(np.round(xy * 127), -127, 127).astype(np.int8)

class Pack:
    def __init__(s): s.b = bytearray(); s.h = {'mats': MATS, 'parts': [], 'groups': {}}; s.total = 0
    def put(s, a):
        while len(s.b) % 4: s.b.append(0)
        o = len(s.b); s.b += a.tobytes(); return o
    def group(s, name, P, N, mat, I, part=None, touch=None):
        # corners that share place, direction, material and part become one
        part = np.zeros(len(P), int) if part is None else part; touch = np.zeros(len(P), int) if touch is None else touch.astype(int); o = octa(N); lo, hi = P.min(0), P.max(0); q = np.round((P - lo) / np.maximum(hi - lo, 1e-9) * 65535).astype(int)
        key = np.concatenate([q, o, mat[:, None], part[:, None], touch[:, None]], 1); U, inv = np.unique(key, axis=0, return_inverse=True); I = inv.reshape(-1)[I]; I = I[(I[:, 0] != I[:, 1]) & (I[:, 1] != I[:, 2]) & (I[:, 0] != I[:, 2])]
        order = np.full(len(U), -1); used = I.ravel(); _, first = np.unique(used, return_index=True); seq = used[np.sort(first)]; order[seq] = np.arange(len(seq)); I = order[I]; U = U[seq]      # corners in the order they are used: packs smaller, draws faster
        a = np.concatenate([U[:, :3], U[:, 5:6]], 1).astype('<u2'); nor = np.concatenate([U[:, 3:5], U[:, 6:7], U[:, 7:8] * 127], 1).astype(np.int8); lit = np.full((len(U), 4), 255, np.uint8)
        s.h['groups'][name] = {'n': len(U), 't': len(I), 'lo': lo.tolist(), 'size': (hi - lo).tolist(), 'pos': s.put(a), 'nor': s.put(nor), 'lit': s.put(lit), 'idx': s.put(I.astype('<u2' if len(U) < 65536 else '<u4').ravel()), 'i32': len(U) >= 65536}
        print(f'{name:14s} {len(U):7d} corners {len(I):7d} triangles')
    def save(s, path):
        h = json.dumps(s.h, separators=(',', ':')).encode(); h += b' ' * (-len(h) % 4)
        Path(path).write_bytes(struct.pack('<I', len(h)) + h + bytes(s.b)); print(path, round(Path(path).stat().st_size / 1e6, 2), 'MB')

def weld(prims):
    Ps, Fs, Fn, Ns, k = [], [], [], [], 0
    for fin, P, N, I in prims: Ps.append(P); Ns.append(N); Fs.append(I + k); Fn += [fin] * len(I); k += len(P)
    P, N, F, Fn = np.vstack(Ps), np.vstack(Ns), np.vstack(Fs), np.array(Fn); U, inv = np.unique(np.round(P, 4), axis=0, return_inverse=True); W = inv.reshape(-1)[F]; ok = (W[:, 0] != W[:, 1]) & (W[:, 1] != W[:, 2]) & (W[:, 0] != W[:, 2])
    return U, W[ok], Fn[ok], P, N, F[ok]
def face(V, F):
    n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); a = np.linalg.norm(n, axis=1, keepdims=True); return n / np.maximum(a, 1e-12), a[:, 0] / 2
def split(V, F, tag, L):
    """Halve every edge longer than L, the same way on both sides of it."""
    for _ in range(9):
        E = np.sort(np.stack([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]], 1), 2); D = np.linalg.norm(V[E[:, :, 0]] - V[E[:, :, 1]], axis=2); long = (D > L) & (D >= D.max(1, keepdims=True) - 1e-9) & (face(V, F)[1][:, None] * 2 / np.maximum(D, 1e-9) > .09)
        if not long.any(): break
        keys = np.unique(E[long], axis=0); V0 = len(V); V = np.vstack([V, (V[keys[:, 0]] + V[keys[:, 1]]) / 2]); code = keys[:, 0] * (V0 + 1) + keys[:, 1]; ec = E[:, :, 0] * (V0 + 1) + E[:, :, 1]; at = np.searchsorted(code, ec); at = np.minimum(at, len(code) - 1); mid = np.where(code[at] == ec, V0 + at, -1)
        out, ot = [], []
        for f, m, g in zip(F.tolist(), mid.tolist(), tag.tolist()):
            a, b, c = f; ab, bc, ca = m; k = (ab >= 0) + (bc >= 0) + (ca >= 0)
            if k == 0: t = [f]
            elif k == 3: t = [[a, ab, ca], [ab, b, bc], [ca, bc, c], [ab, bc, ca]]
            else:
                while not (ab >= 0 and (k == 1 or bc >= 0)): a, b, c, ab, bc, ca = b, c, a, bc, ca, ab
                t = [[a, ab, c], [ab, b, c]] if k == 1 else [[a, ab, c], [ab, b, bc], [ab, bc, c]]
            out += t; ot += [g] * len(t)
        F, tag = np.array(out), np.array(ot)
    return V, F, tag
def big(U, W, tag, least):
    """Leave out loose bodies smaller than this: bolts and beads nobody sees from across the hall."""
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
    n, lab = connected_components(coo_matrix((np.ones(len(W) * 2), (np.r_[W[:, 0], W[:, 1]], np.r_[W[:, 1], W[:, 2]])), shape=(len(U),) * 2), directed=False); lo = np.full((n, 3), 9e9); hi = -lo; np.minimum.at(lo, lab, U); np.maximum.at(hi, lab, U); ok = (np.linalg.norm(hi - lo, axis=1) > least)[lab[W[:, 0]]]
    return (W[ok], tag[ok]) if ok.any() else (W, tag)
class Thin:
    """Every part of every group goes through thin.mjs in one run."""
    def __init__(s): s.j, s.b, s.k = [], bytearray(), []
    def add(s, key, prims, err, far, cut):
        P, N, T, F, k = [], [], [], [], 0
        for i, (fin, p, n, t) in enumerate(prims): P.append(p); N.append(n); T.append(np.full((len(p), 1), i)); F.append(t + k); k += len(p)
        P, N, T, F = np.vstack(P), np.vstack(N), np.vstack(T), np.vstack(F); q = np.concatenate([np.round(P * 5e4), np.round(N * 60), T], 1).astype(np.int64); _, first, inv = np.unique(q, axis=0, return_index=True, return_inverse=True); F = inv.reshape(-1)[F]; P, N, T = P[first], N[first], T[first]
        if cut: F = F[(P[F][:, :, 2] < 2e-3).any(1)]
        if far:
            U, w = np.unique(np.round(P, 4), axis=0, return_inverse=True); w = w.reshape(-1)[F]; _, keep = big(U, w, np.arange(len(F)), SMALL); F = F[keep]
        if not len(F): return
        fn, ar = face(P, F); F = F[ar > 1e-10]
        o = lambda a: (len(s.b), s.b.extend(a.tobytes()))[0]
        s.j.append(dict(n=len(P), t=len(F), p=o(P.astype('<f4')), a=o(np.concatenate([N, T], 1).astype('<f4')), i=o(F.astype('<u4')), want=1, err=err / 1000, w=.02 if far else .01)); s.k.append((key, [p[0] for p in prims], P, N, T[:, 0]))
    def run(s):
        import subprocess, tempfile
        with tempfile.TemporaryDirectory() as d:
            h = json.dumps(s.j).encode(); Path(d, 'i').write_bytes(struct.pack('<I', len(h)) + h + bytes(s.b)); subprocess.run(['node', str(ROOT / 'page/model/thin.mjs'), d + '/i', d + '/o'], check=True); b = Path(d, 'o').read_bytes()
        l = struct.unpack('<I', b[:4])[0]; out = {}
        for (key, fins, P, N, T), (o, t, e), j in zip(s.k, json.loads(b[4:4 + l]), s.j):
            F = np.frombuffer(b, '<u4', t * 3, 4 + l + o).reshape(-1, 3).astype(int); tag = T[F[:, 0]]; out.setdefault(key[0], []).append((key, [(fins[i], P, N, F[tag == i]) for i in range(len(fins)) if (tag == i).any()])); print(f'  {key[0]:12s} {key[1]:20s} {j["t"]:6d} -> {t:6d}')
        return out
def touching(parts, names, gap=.003):
    """Where two solids lie against each other, cut open, the pair would flicker. Returns a test: which of these corners of part n lie on a neighbour. The shader moves such faces a little along the line of sight."""
    from scipy.spatial import cKDTree; rng = np.random.default_rng(1); cloud = {}
    for n in names:
        Q, M = [], []
        for fin, P, N, F in parts[n]:
            fn, ar = face(P, F); k = rng.poisson(ar / 9e-6) if ar.sum() < 60 else (ar > 0).astype(int); i = np.repeat(np.arange(len(F)), k); a, b = rng.random(len(i)), rng.random(len(i)); f = a + b > 1; a[f], b[f] = 1 - a[f], 1 - b[f]; T = P[F[i]]; Q.append(T[:, 0] + a[:, None] * (T[:, 1] - T[:, 0]) + b[:, None] * (T[:, 2] - T[:, 0])); M.append(fn[i])
        Q, M = np.vstack(Q), np.vstack(M); cloud[n] = (cKDTree(Q), M, Q.min(0) - .01, Q.max(0) + .01)
    def met(n, X, D):
        hit = np.zeros(len(X), bool)
        for o in names:
            t, M, lo, hi = cloud[o]; i = np.flatnonzero(~hit & ((X > lo) & (X < hi)).all(1)) if o != n else []
            if not len(i): continue
            d, j = t.query(X[i], k=6, distance_upper_bound=.009); ok = np.isfinite(d); j = np.where(ok, j, 0); v = t.data[j] - X[i][:, None]; h = np.abs((v * D[i][:, None]).sum(2)); hit[i] |= (ok & (h < gap) & ((M[j] * D[i][:, None]).sum(2) < -.93)).any(1)
        return hit
    return met
if __name__ == '__main__':
    parts, info = read_glb(ROOT / 'cad/engine_light.glb'); light = dict(parts); good, _ = read_glb(ROOT / 'cad/engine.glb'); parts.update({n: v for n, v in good.items() if base(n) in FINE or n in FINE}); pk = Pack(); parts.update({base(n): v for n, v in list(parts.items()) if base(n) not in parts}); info.update({base(n): v for n, v in list(info.items()) if base(n) not in info}); names = sorted({base(n) for g in GROUPS.values() for n in g}); pk.h['parts'] = names
    if 'piston_crown' in parts:      # the face to the fire is where the machined top looks up at the cover
        out = []
        for fin, P, N, I in parts['piston_crown']:
            if fin == 'machined': fn, _ = face(P, I); hot = (P[I].mean(1)[:, 1] > P[:, 1].max() - .10) & (fn[:, 1] > .25); out += [('hot', P, N, I[hot]), (fin, P, N, I[~hot])]
            else: out.append((fin, P, N, I))
        parts['piston_crown'] = out
    meets = {g: touching(parts, [n for n in GROUPS[g] if n in parts and len(parts[n])]) for g in ('top', 'frame', 'side')}
    th = Thin()
    for g, want in GROUPS.items():
        for far in (0, 1):
            for n, t in want.items():
                if n not in parts: print('missing', n) if not far else None; continue
                prims = [p for p in (light.get(n) or parts[n] if far else parts[n]) if (base(n), p[0]) not in DROP and len(p[3])]
                if t[far] and prims: th.add((g + ('_far' if far else ''), n), prims, t[far], far, far and g in CUT)
    for g, got in th.run().items():
        Ps, Ns, Ms, Qs, Is, Ts, k = [], [], [], [], [], [], 0; g0 = g.replace('_far', '')
        for (_, n), prims in got:
            b = base(n)
            for fin, P, N, I in prims: Ps.append(P); Ns.append(N); Ms.append(np.full(len(P), M[material(b, fin)])); Qs.append(np.full(len(P), names.index(b))); Ts.append(meets[g](n, P, N) if g in meets else np.zeros(len(P), bool)); Is.append(I + k); k += len(P)
        x = {'frame': 'column_frame', 'journal': 'crankshaft_journal'}.get(g0); x = info[x]['at'][0] if x else info['blowers'][0] if g0 == 'blower' else 0
        pk.group(g, np.vstack(Ps) - [x, 0, 0], np.vstack(Ns), np.concatenate(Ms), np.vstack(Is), np.concatenate(Qs), np.concatenate(Ts))
        if g in meets: print(f'  {g}: {np.concatenate(Ts).mean():.2f} of the corners lie on a neighbour')
    pk.h['blower_x'] = info['blowers']; at = lambda n: info[n]['at']
    pk.h['lever'] = {'low': at('oil_lever_lower'), 'up': at('oil_lever_upper'), 'l1': info['oil_lever_lower']['length_m'], 'l2': info['oil_lever_upper']['length_m']} if 'oil_lever_lower' in info else None
    pk.h['gears'] = {str(i): {'at': at(f'gear_drive_{i}'), 'ratio': info[f'gear_drive_{i}'].get('ratio', 1)} for i in (2, 3, 4) if f'gear_drive_{i}' in info}
    f = ROOT / 'page/assets/person.glb'
    if f.exists():
        people, _ = read_glb(f); who = {'vest': 'vest', 'band': 'band', 'boot': 'boot', 'eye': 'enamel', 'helmet': 'helmet', 'skin': 'skin', 'suit': 'overall', 'lamp': 'rubber', 'glass': 'bulb'}
        for pose in ('person', 'person_lamp'):
            Ps, Ns, Ms, Is, k = [], [], [], [], 0
            for n, prims in people.items():
                if n.split('__')[0] != pose or '__' not in n: continue
                for fin, P, N, I in prims: Ps.append(P); Ns.append(N); Ms.append(np.full(len(P), M[who.get(fin, who[n.split('__')[1]])])); Is.append(I + k); k += len(P)
            Ps, Ns = np.vstack(Ps), np.vstack(Ns)
            if pose == 'person_lamp': a = np.radians(100); T = np.array([[np.cos(a), 0, np.sin(a)], [0, 1, 0], [-np.sin(a), 0, np.cos(a)]]); Ps, Ns = Ps @ T.T, Ns @ T.T   # facing the driving end
            pk.group(pose, Ps, Ns, np.concatenate(Ms), np.vstack(Is))
    pk.save(ROOT / 'page/assets/model.bin')
