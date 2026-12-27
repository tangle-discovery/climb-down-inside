"""Take a box out of the machine. python -m cad.dense.cut '{"paths": [...npz], "box": [x0, x1, y0, y1, z0, z1], "th": 27, "only": {...} or null, "whole": [names left whole]}' OUT.npz
Every piece that crosses the box is cut with manifold3d on its mesh; the new faces are marked, so the picture can paint them. Screws and pieces named in "whole" are kept or dropped as one."""
import sys, json, math
import numpy as np, manifold3d as m3
from cad.dense import layout as L

from cad.dense.layout import motion
def units(per, only):
    xs = {'cylinder': L.CYL_X, 'bearing': L.BEARING_X, 'turbo': L.TURBO_X, 'engine': [0]}[per]; return [(x, i + 1) for i, x in enumerate(xs) if not only or per not in only or i + 1 in only[per]]
def solid(V, T):
    """The closed solids of a piece as a list of manifolds, or None when one of them has a hole in its skin."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    for dec in (3, 2, 1):
        q = np.round(V, dec); u, inv = np.unique(q, axis=0, return_inverse=True); t = inv.reshape(-1)[T]; t = t[(t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 0] != t[:, 2])]
        if not len(t): return None
        n = len(u); lab = connected_components(coo_matrix((np.ones(len(t) * 2), (t[:, [0, 1]].ravel(), t[:, [1, 2]].ravel())), shape=(n, n)), directed=False)[1]; out = []
        for c in np.unique(lab[t[:, 0]]):
            k = t[lab[t[:, 0]] == c]; w, j = np.unique(k, return_inverse=True)
            try:
                me = m3.Mesh(u[w].astype('f4'), j.reshape(-1, 3).astype('u4')); me.merge(); s = m3.Manifold(me)
                if s.status() != m3.Error.NoError or not s.num_tri(): raise ValueError
                out.append(s)
            except Exception: out = None; break
        if out: return out
    return None
def main(q, out):
    B = np.array(q['box'], float).reshape(3, 2); lo, hi = B[:, 0], B[:, 1]; box = m3.Manifold.cube([float(a) for a in hi - lo]).translate([float(a) for a in lo]); only = q.get('only')
    Vs, Ts, Ns, F, rows, ats = [], [], [], [], [], []; meshes = {}; bad = set(); n_cut = 0
    def put(V, T, N, f): Vs.append(V); Ts.append(T); Ns.append(N); F.append(f); return len(Vs) - 1
    for path in q['paths']:
        d = np.load(path); R = json.loads(str(d['rows'])); vo, to = d['vo'], d['to']; DV, DT, DN, AT = d['V'], d['T'], d['N'], d['at']; keep, solids = {}, {}
        for r in R:
            i = r['mesh']; V, T, N = DV[vo[i]:vo[i + 1]], DT[to[i]:to[i + 1]], DN[vo[i]:vo[i + 1]]; a = V.min(0); b = V.max(0); C = np.array([[x, y, z] for x in (a[0], b[0]) for y in (a[1], b[1]) for z in (a[2], b[2])]); left = []
            for x, c in units(r['per'], only):
                mv = motion(r['move'], c, q['th'])
                for k in range(r['at'][0], r['at'][0] + r['at'][1]):
                    m = np.eye(4); m[:3] = AT[k]; m = mv @ m; m[0, 3] += x; p = C @ m[:3, :3].T + m[:3, 3]; pa, pb = p.min(0), p.max(0)
                    if (pb <= lo).any() or (pa >= hi).any(): left.append(m[:3]); continue
                    mid = (pa + pb) / 2
                    if r['fast'] or any(w in r['name'] for w in q.get('whole', [])):
                        if (mid < lo).any() or (mid > hi).any(): left.append(m[:3])
                        continue
                    W = V @ m[:3, :3].T + m[:3, 3]
                    if (W > lo).all() and (W < hi).all(): continue
                    if i not in solids: solids[i] = solid(V.astype('f8'), T)
                    s = solids[i]
                    if s is None: bad.add(r['name']); left.append(m[:3]); continue
                    P, I, nv = [], [], 0
                    for z in s:
                        g = (z.transform(m[:3].tolist()) - box).to_mesh(); pv = np.asarray(g.vert_properties)[:, :3].astype('f8'); P.append(pv); I.append(np.asarray(g.tri_verts).astype('i8').reshape(-1, 3) + nv); nv += len(pv)
                    P, I = np.concatenate(P), np.concatenate(I)
                    if not len(I): continue
                    tri = P[I]; nn = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]); ln = np.linalg.norm(nn, axis=1); nn /= np.maximum(ln, 1e-12)[:, None]; e = .02; f = np.zeros(len(I), int)
                    for ax in range(3):
                        for w in (lo[ax], hi[ax]): f |= (np.abs(tri[:, :, ax] - w) < e).all(1) & (np.abs(nn[:, ax]) > .999)
                    U = tri.reshape(-1, 3); fl = np.repeat(nn, 3, 0)          # smooth normals: average over touching faces within 30 degrees, never across a cut face
                    key = np.unique(np.round(U, 2), axis=0, return_inverse=True)[1].reshape(-1); own = np.repeat(f, 3); order = np.argsort(key, kind='stable'); acc = np.zeros((key.max() + 1, 3)); np.add.at(acc, key[own == 0], (fl * np.repeat(ln, 3)[:, None])[own == 0]); av = acc[key]; av /= np.maximum(np.linalg.norm(av, axis=1), 1e-12)[:, None]
                    SN = np.where(((av * fl).sum(1) > .87)[:, None] & (own == 0)[:, None], av, fl); j = put(U.astype('f4'), np.arange(len(U)).reshape(-1, 3).astype('i4'), SN.astype('f4'), f.astype('i1')); n_cut += 1
                    rows.append(dict(name=r['name'], mat=r['mat'], per='engine', move='fixed', fast=r['fast'], mesh=j, at=[sum(len(z) for z in ats), 1])); ats.append(np.eye(4)[None, :3])
            if left:
                if (path, i) not in meshes: meshes[(path, i)] = put(V, T, N, np.zeros(len(T), 'i1'))
                rows.append(dict(name=r['name'], mat=r['mat'], per='engine', move='fixed', fast=r['fast'], mesh=meshes[(path, i)], at=[sum(len(z) for z in ats), len(left)])); ats.append(np.array(left))
    np.savez(out, V=np.concatenate(Vs), T=np.concatenate(Ts), N=np.concatenate(Ns), cutface=np.concatenate(F), vo=np.cumsum([0] + [len(z) for z in Vs]), to=np.cumsum([0] + [len(z) for z in Ts]), at=np.concatenate(ats), rows=json.dumps(rows), shots='{}', cut='null', cuttable='[]')
    print('cut', n_cut, 'pieces;', 'could not cut: ' + ', '.join(sorted(bad)) if bad else 'all closed')
if __name__ == '__main__': main(json.loads(sys.argv[1]), sys.argv[2])
