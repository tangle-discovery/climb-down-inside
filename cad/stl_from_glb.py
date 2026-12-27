#!/usr/bin/env python3
"""The meshes in cad/stl/, taken out of cad/engine.glb: python3 cad/stl_from_glb.py [part ...]   (no names: the 24 parts whose exact file is older than the model)

One closed mesh a part, about the part's own origin, in millimetres, Z up as in the STEP files. Needs numpy only.
cad/export.py draws every white metal face 1.2 mm back, so that it does not flicker against its journal in a viewer; here that step is taken back, or the mesh would be open and the bore 2.4 mm too wide.
Prints, for each part: triangles, volume against cad/masses.json, and edges that find no partner. Exit 1 when a mesh is not closed."""
import json, struct, sys
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[1]; OUT = ROOT / 'cad/stl'; BACK = 1.2 * json.loads((ROOT / 'engine.json').read_text())['geometry']['bore']['v'] / .96
f = (ROOT / 'cad/engine.glb').read_bytes(); n = struct.unpack('<I', f[12:16])[0]; J = json.loads(f[20:20 + n]); B = f[28 + n:]; M = json.loads((ROOT / 'cad/masses.json').read_text())


def read(i):
    a = J['accessors'][i]; v = J['bufferViews'][a['bufferView']]; k = {'SCALAR': 1, 'VEC3': 3}[a['type']]
    return np.frombuffer(B, {5126: '<f4', 5125: '<u4', 5123: '<u2'}[a['componentType']], a['count'] * k, v.get('byteOffset', 0) + a.get('byteOffset', 0)).reshape(-1, k)


def corners(part):
    node = next(q for q in J['nodes'] if (q.get('extras') or {}).get('part') == part and q.get('children')); out = []
    for c in node['children']:
        q = J['nodes'][c]
        for p in J['meshes'][q['mesh']]['primitives'] if 'mesh' in q else []:
            v, t = read(p['attributes']['POSITION']).astype(float) * 1000, read(p['indices']).reshape(-1, 3)
            if q['extras'].get('finish') == 'white_metal': d = read(p['attributes']['NORMAL']).astype(float); v = v + BACK * d / np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-9)
            out.append(v[t])
    a = np.concatenate(out); return np.stack([a[..., 0], -a[..., 2], a[..., 1]], -1)


def weld(a, tol=.01):
    """Corners closer than tol become one, so that neighbours share them to the last digit."""
    p = a.reshape(-1, 3); order = np.lexsort(np.round(p / tol).T); s = p[order]; new = np.empty(len(p), int); reps = []; near = {}
    for i, q in zip(order, s):
        c = tuple(np.round(q / tol).astype(int)); hit = next((k for x in (0, -1, 1) for y in (0, -1, 1) for z in (0, -1, 1) if (k := near.get((c[0] + x, c[1] + y, c[2] + z))) is not None and np.abs(reps[k] - q).max() <= tol), None)
        if hit is None: hit = len(reps); reps.append(q); near[c] = hit
        new[i] = hit
    t = new.reshape(-1, 3); t = t[(t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 2] != t[:, 0])]
    return np.array(reps), t


bad = 0
for part in sys.argv[1:] or sorted(q.stem for q in OUT.glob('*.stl')):
    P, t = weld(corners(part)); a = P[t]; b = a - P.mean(0); vol = np.einsum('ij,ij->i', b[:, 0], np.cross(b[:, 1], b[:, 2])).sum() / 6e9
    e = np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]]).astype(np.int64); k = lambda q: np.sort(q[:, 0] * len(P) + q[:, 1]); alone = int((k(e) != k(e[:, ::-1])).sum()); bad += alone > 0
    n = np.cross(a[:, 1] - a[:, 0], a[:, 2] - a[:, 0]); n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    r = np.zeros(len(t), [('n', '<3f4'), ('v', '<9f4'), ('a', '<u2')]); r['n'] = n; r['v'] = a.reshape(-1, 9)
    (OUT / f'{part}.stl').write_bytes((part + ', millimetres, from cad/engine.glb').encode().ljust(80) + struct.pack('<I', len(t)) + r.tobytes())
    print(f"{part:20s} {len(t):6d} triangles  {vol:.6f} m3, {100 * (vol / M[part]['volume_m3'] - 1):+.2f} % of the solid's  edges without a partner: {alone}")
sys.exit(bad > 0)
