"""Reads cad/engine.glb without any importer: the kit (each part once, in its own frame) and where every copy stands.

  kit, places = read('cad/engine.glb')
  kit[part]    = {'origin', 'ride', 'extras', 'meshes': {finish: (P, N, I)}}     corners about the part's own origin, metres
  places[part] = [(name, 4x4 matrix)]                                            from the scene called engine
axes='blender' gives CAD axes (x along the shaft, y exhaust side, z up); axes='page' leaves the file as it is (y up, z = -exhaust side).
"""
import json, struct
from pathlib import Path
import numpy as np

TO_CAD = np.array([[1, 0, 0, 0], [0, 0, -1, 0], [0, 1, 0, 0], [0, 0, 0, 1.0]])
def read(path, axes='blender'):
    b = Path(path).read_bytes(); n = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20 + n]); off = 28 + n; N = j['nodes']
    dt = {5126: '<f4', 5123: '<u2', 5125: '<u4', 5121: 'u1'}; nc = {'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'SCALAR': 1}
    C = TO_CAD if axes == 'blender' else np.eye(4); Ci = np.linalg.inv(C)
    def acc(i):
        a = j['accessors'][i]; v = j['bufferViews'][a['bufferView']]; k = nc[a['type']]
        return np.frombuffer(b, dt[a['componentType']], a['count'] * k, off + v.get('byteOffset', 0) + a.get('byteOffset', 0)).reshape(-1, k)
    def local(i):
        q = N[i]; m = np.eye(4)
        if 'matrix' in q: return np.array(q['matrix'], float).reshape(4, 4).T
        if 'rotation' in q:
            x, y, z, w = q['rotation']; m[:3, :3] = [[1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)], [2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w)], [2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y)]]
        if 'scale' in q: m[:3, :3] = m[:3, :3] * q['scale']
        m[:3, 3] = q.get('translation', [0, 0, 0]); return m
    R = C[:3, :3]
    def meshes(i):
        out = {}
        for c in N[i].get('children', []) + [i]:
            if 'mesh' not in N[c]: continue
            fin = (N[c].get('extras') or {}).get('finish') or N[c]['name'].split('__')[-1]
            for p in j['meshes'][N[c]['mesh']]['primitives']:
                m = local(c) if c != i else np.eye(4); P = acc(p['attributes']['POSITION']) @ m[:3, :3].T + m[:3, 3]; Q = acc(p['attributes']['NORMAL']) @ m[:3, :3].T
                out[fin] = (P @ R.T, Q @ R.T, acc(p['indices']).reshape(-1, 3).astype(np.int64))
        return out
    def walk(i, M, scene):
        M = M @ local(i); e = N[i].get('extras') or {}
        if 'part' in e:
            if scene == 'kit': kit[e['part']] = {'origin': (C @ M @ Ci), 'ride': e.get('ride', 'fixed'), 'extras': e, 'meshes': meshes(i), 'name': N[i]['name']}
            places.setdefault(e['part'], []).append((N[i]['name'], C @ M @ Ci)) if scene == 'engine' else None
            return
        for c in N[i].get('children', []): walk(c, M, scene)
    kit, places = {}, {}
    for s in j['scenes']:
        for i in s['nodes']: walk(i, np.eye(4), s.get('name', 'engine'))
    return kit, places
if __name__ == '__main__':
    import sys
    k, p = read(sys.argv[1])
    for n, q in k.items(): print(f"{n:22s} {q['ride']:8s} {len(p.get(n, [])):3d}  {sum(len(m[2]) for m in q['meshes'].values()):7d}  {np.round(q['origin'][:3, 3], 3)}  {list(q['meshes'])}")
