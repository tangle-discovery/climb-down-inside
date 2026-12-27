"""python3 -m cad.dense.run NAME OUT: build one builder's file, mesh every solid once, write OUT/NAME.npz and a report (pieces, kinds, triangles, open solids, floating pieces)."""
import sys, json, time, importlib, math
import numpy as np
from OCP.BRepMesh import BRepMesh_IncrementalMesh
from OCP.BRep import BRep_Tool
from OCP.BRepLib import BRepLib_ToolTriangulatedShape
from OCP.TopLoc import TopLoc_Location
from OCP.TopAbs import TopAbs_Orientation
from cad.dense import layout as L
from cad.dense.kit import Kit

def mesh(shape, fine=None):
    bb = shape.bounding_box(); size = bb.diagonal; lin = fine or max(.12, min(2.5, size * .0022)); ang = .28 if size > 300 else .42 if size > 60 else .6
    BRepMesh_IncrementalMesh(shape.wrapped, lin, False, ang, True); V, T, NN = [], [], []; n0 = 0
    for f in shape.faces():
        loc = TopLoc_Location(); t = BRep_Tool.Triangulation_s(f.wrapped, loc)
        if t is None: continue
        BRepLib_ToolTriangulatedShape.ComputeNormals_s(f.wrapped, t); tr = loc.Transformation(); M = np.array([[tr.Value(i, j) for j in range(1, 5)] for i in range(1, 4)]); k = t.NbNodes()
        P = np.array([(p.X(), p.Y(), p.Z()) for p in (t.Node(i) for i in range(1, k + 1))]); N = np.array([(d.X(), d.Y(), d.Z()) for d in (t.Normal(i) for i in range(1, k + 1))])
        P = P @ M[:, :3].T + M[:, 3]; N = N @ M[:, :3].T; I = np.array([t.Triangle(i).Get() for i in range(1, t.NbTriangles() + 1)]) - 1
        if f.wrapped.Orientation() == TopAbs_Orientation.TopAbs_REVERSED: I = I[:, ::-1]; N = -N
        V.append(P); T.append(I + n0); NN.append(N); n0 += k
    return np.concatenate(V).astype('f4'), np.concatenate(T).astype('i4'), np.concatenate(NN).astype('f4')
def mat34(loc): t = loc.wrapped.Transformation(); return [[t.Value(i, j) for j in range(1, 5)] for i in range(1, 4)]
COUNT = {'cylinder': L.N, 'bearing': len(L.BEARING_X), 'turbo': len(L.TURBO_X), 'engine': 1}
def boxes(V, at): c = np.concatenate([V[None], ]) ; p = np.einsum('kij,nj->kni', at[:, :, :3], V) + at[:, None, :, 3]; return p.min(1), p.max(1)

def build(name):
    t0 = time.time(); K = Kit(name); m = importlib.import_module('cad.dense.' + name); m.build(K); t1 = time.time(); meshes, rows, seen, open_ = [], [], {}, []
    for r in K.rows.values():
        k = (id(r['solid']), r['fine'])
        if k not in seen:
            s = r['solid']; seen[k] = len(meshes); V, T, N = mesh(s, r['fine']); vol = float(s.volume); meshes.append((V, T, N, vol))
            if vol <= 0 or not all(q.is_valid for q in s.solids()): open_.append(r['name'])
        rows.append(dict(name=r['name'], mat=r['mat'], per=r['per'], move=r['move'], fast=r['fast'], mesh=seen[k], at=np.array([mat34(a) for a in r['at']], 'f8')))
    return K, m, meshes, rows, open_, t1 - t0, time.time() - t1

def save(path, m, meshes, rows):
    """Plain arrays only: V, N, T of all solids end to end, `vo` and `to` where each begins, `at` all places, `rows` as text with [first, count] into `at`."""
    vo = np.cumsum([0] + [len(q[0]) for q in meshes]); to = np.cumsum([0] + [len(q[1]) for q in meshes]); at, o = [], 0; rr = []
    for r in rows: n = len(r['at']); rr.append({**{k: v for k, v in r.items() if k != 'at'}, 'at': [o, n]}); at.append(r['at']); o += n
    np.savez(path, V=np.concatenate([q[0] for q in meshes]), T=np.concatenate([q[1] for q in meshes]), N=np.concatenate([q[2] for q in meshes]), vol=np.array([q[3] for q in meshes]), vo=vo, to=to, at=np.concatenate(at), rows=json.dumps(rr), shots=json.dumps(getattr(m, 'SHOTS', {})), cut=json.dumps(getattr(m, 'CUT', None)), cuttable=json.dumps(getattr(m, 'CUTTABLE', [])))

if __name__ == '__main__':
    name, out = sys.argv[1], sys.argv[2]; K, m, meshes, rows, open_, tb, tm = build(name)
    save(f'{out}/{name}.npz', m, meshes, rows)
    kinds = {}; per_unit = 0; pieces = 0; tris = 0
    for r in rows: c = len(r['at']); w = c * COUNT[r['per']]; pieces += w; per_unit += c; kinds[r['name']] = kinds.get(r['name'], 0) + w; tris += w * len(meshes[r['mesh']][1])
    # floating: grown by 1.5 mm a piece's box must meet another piece's box (coarse; what it finds is certainly loose)
    lo, hi, nm = [], [], []
    for r in rows:
        if len(r['at']) > 4000: continue
        a, b = boxes(meshes[r['mesh']][0], r['at']); lo.append(a); hi.append(b); nm += [r['name']] * len(a)
    lo, hi = np.concatenate(lo) - 1.5, np.concatenate(hi) + 1.5; loose = []
    if len(lo) < 30000:
        order = np.argsort(lo[:, 0]); L0, H0 = lo[order], hi[order]
        for i in range(len(order)):
            j = np.searchsorted(L0[:, 0], H0[i, 0], 'right'); q = (H0[:j, 0] >= L0[i, 0]) & (H0[:j, 1] >= L0[i, 1]) & (L0[:j, 1] <= H0[i, 1]) & (H0[:j, 2] >= L0[i, 2]) & (L0[:j, 2] <= H0[i, 2])
            if q.sum() < 2: loose.append(nm[order[i]])
    env = L.ENV.get(name, {}); rep = dict(name=name, pieces=pieces, drawn_once=per_unit, kinds=len(kinds), solids=len(meshes), triangles_million=round(tris / 1e6, 2), not_closed=sorted(set(open_)), loose=sorted(set(loose))[:30], build_s=round(tb), mesh_s=round(tm), box=[np.round(lo.min(0)).tolist(), np.round(hi.max(0)).tolist()], kinds_list=dict(sorted(kinds.items(), key=lambda q: -q[1])))
    json.dump(rep, open(f'{out}/{name}.json', 'w'), indent=1); q = dict(rep); q.pop('kinds_list'); print(json.dumps(q)); print(f'{pieces} pieces in the engine, {len(kinds)} kinds')
