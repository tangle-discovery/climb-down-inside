"""python3 page/pack.py [--from DIR] [--out FILE] [--only a,b] [--skip a,b]: every builder's file (NAME.npz from cad/dense/run.py) into one page/assets/machine.bin.
This half (numpy) reads, welds, finds solids that are the same up to size, and writes the places. page/src/machine/encode.mjs (Node) makes the levels of detail and codes everything with page/src/machine/codec.js, the same file the page reads with.
Without --from the files are taken from /tmp/ship-dense, or built first with python3 -m cad.dense.run. Needs numpy and `npm ci` in page (meshoptimizer)."""
import argparse, glob, hashlib, json, os, re, subprocess, sys, tempfile, time
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT))
from cad.dense import layout as L
ap = argparse.ArgumentParser(); ap.add_argument('--from', dest='src', default='/tmp/ship-dense'); ap.add_argument('--out', default=str(ROOT / 'page/assets/machine.bin')); ap.add_argument('--only', default=''); ap.add_argument('--skip', default='test_kit'); ap.add_argument('--light', default=str(ROOT / 'page/assets/light')); ap.add_argument('--k', type=float, default=1); A = ap.parse_args()
t0 = time.time(); say = lambda *a: print(f'{time.time() - t0:6.1f} s', *a, flush=True)
def materials():
    import ast; s = (ROOT / 'cad/dense/kit.py').read_text(); return ast.literal_eval(re.search(r'^MATERIALS = (\{.*?^ ?.*?\})\s*$', s, re.S | re.M).group(1))
MAT = materials(); PER = ['engine', 'cylinder', 'bearing', 'turbo']; names = [n for n in A.only.split(',') if n] or sorted(p.stem for p in Path(A.src).glob('*.npz')); skip = A.skip.split(',')
known = {p.stem for p in (ROOT / 'cad/dense').glob('*.py')}; names = [n for n in names if n not in skip and n in known]
def weld(V, N, T):
    """One corner per place and normal, no empty triangles."""
    q = np.c_[np.round(V * 256).astype('i8'), np.round(N * 20).astype('i8')]; _, first, inv = np.unique(q, axis=0, return_index=True, return_inverse=True); inv = inv.ravel(); o = np.argsort(np.argsort(first)); keep = np.sort(first); T = o[inv][T]
    p = np.round(V[keep] * 256).astype('i8'); _, w = np.unique(p, axis=0, return_inverse=True); w = w.ravel()[T]; ok = (w[:, 0] != w[:, 1]) & (w[:, 1] != w[:, 2]) & (w[:, 2] != w[:, 0]); return V[keep], N[keep], T[ok]
def quat(M):
    """(n, 3, 3) turns to quaternions x y z w, w >= 0."""
    from numpy import sqrt, maximum as mx; m = M; w = sqrt(mx(0, 1 + m[:, 0, 0] + m[:, 1, 1] + m[:, 2, 2])) / 2; x = sqrt(mx(0, 1 + m[:, 0, 0] - m[:, 1, 1] - m[:, 2, 2])) / 2; y = sqrt(mx(0, 1 - m[:, 0, 0] + m[:, 1, 1] - m[:, 2, 2])) / 2; z = sqrt(mx(0, 1 - m[:, 0, 0] - m[:, 1, 1] + m[:, 2, 2])) / 2
    q = np.c_[x, y, z, w]; b = q.argmax(1); s = np.ones_like(q); d = [m[:, 2, 1] - m[:, 1, 2], m[:, 0, 2] - m[:, 2, 0], m[:, 1, 0] - m[:, 0, 1], m[:, 1, 0] + m[:, 0, 1], m[:, 0, 2] + m[:, 2, 0], m[:, 2, 1] + m[:, 1, 2]]; sg = lambda a: np.where(a < 0, -1, 1)
    for i, (sx, sy, sz, sw) in enumerate([(None, d[3], d[4], d[0]), (d[3], None, d[5], d[1]), (d[4], d[5], None, d[2]), (d[0], d[1], d[2], None)]):
        k = b == i
        for c, v in enumerate((sx, sy, sz, sw)):
            if v is not None: s[k, c] = sg(v)[k]
    q = q * s; q /= np.linalg.norm(q, axis=1, keepdims=True); return q * np.where(q[:, 3:] < 0, -1, 1)
meshes, rows, places, ident, family = [], [], [], {}, {}; tri_all = piece_all = 0; COUNT = dict(engine=1, cylinder=L.N, bearing=len(L.BEARING_X), turbo=len(L.TURBO_X)); per_file = {}
for f, name in enumerate(names):
    try: d = np.load(f'{A.src}/{name}.npz')
    except Exception as e: say('cannot read', name, e); continue
    V0, T0, N0, vo, to, at = d['V'], d['T'], d['N'], d['vo'], d['to'], d['at']; local = {}; R = json.loads(str(d['rows'])); used = {r['mesh'] for r in R}
    for i in sorted(used):
        V, N, T = V0[vo[i]:vo[i + 1]].astype('f8'), N0[vo[i]:vo[i + 1]].astype('f8'), T0[to[i]:to[i + 1]]
        if not len(T): continue
        V, N, T = weld(V, N, T); lo, hi = V.min(0), V.max(0); size = np.maximum(hi - lo, 1e-3); u = (V - lo) / size
        if not len(T): continue
        key = hashlib.sha1(T.astype('i4').tobytes()).hexdigest(); got = None
        for j in family.get(key, []):                                             # the same solid in another size? then it is stored once and stretched
            m = meshes[j]; r = size / m['size']
            if m['V'].shape == V.shape and np.abs((m['u'] - u) * size).max() < max(.02, min(.35, size.max() * .0012)) and r.max() <= 1.35 and r.min() >= .4: got = (j, r); break
        if got is None: got = (len(meshes), np.ones(3)); family.setdefault(key, []).append(len(meshes)); meshes.append(dict(V=V, N=N, T=T, u=u, lo=lo, size=size, use=0, big=1.0))
        local[i] = (*got, lo, size)
    pf = per_file[name] = dict(pieces=0, tris=0, kinds=len(R))
    for r in R:
        if r['mesh'] not in local: continue
        j, s, lo, size = local[r['mesh']]; m = meshes[j]; M = at[r['at'][0]:r['at'][0] + r['at'][1]]; rot = M[:, :, :3]; det = np.linalg.det(rot); s = s.copy(); shift = lo - m['lo'] * s
        if (det < 0).any(): say('mirrored places in', name, r['name'])
        w = COUNT[r['per']] * len(M); m['use'] += w; m['big'] = max(m['big'], float(s.max())); pf['pieces'] += w; pf['tris'] += w * len(m['T'])
        rows.append(dict(f=f, n=r['name'], m=j, t=r['mat'], p=PER.index(r['per']), v=r['move'], fast=int(bool(r['fast'])), s=None if np.abs(s - 1).max() < 1e-4 else [round(float(q), 4) for q in s], c=len(M))); places.append(np.c_[M[:, :, 3] + np.einsum('nij,j->ni', rot, shift), quat(rot)])
    say(name, pf)
pieces = sum(q['pieces'] for q in per_file.values()); say(len(rows), 'kinds,', pieces, 'pieces,', len(meshes), 'solids stored of', sum(len(v) for v in family.values()), ',', sum(len(m['T']) for m in meshes), 'triangles stored,', round(sum(q['tris'] for q in per_file.values()) / 1e6, 1), 'million placed')
g = L.E['gas_exchange']; K = dict(X=L.CYL_X, B=L.BEARING_X, T=L.TURBO_X, angle=[L.ANGLE[c] for c in range(1, L.N + 1)], R=L.R, rod=L.ROD, cross=L.Z['crosshead_tdc'], turbo=[L.PORTS['turbo_axis']['y'], L.PORTS['turbo_axis']['z']], valve=[L.v('gas_exchange.valve_open'), 360 + L.v('gas_exchange.valve_close')[1][-1], L.v('gas_exchange.valve_open_time') * 612, L.v('gas_exchange.valve_close_time') * 612, L.v('gas_exchange.valve_lift')], knee=L.KNEE)
check = []                                                                        # the page's motion is held against these: [move, c, th, cos, sin, y, z]
for mv in sorted({r['v'] for r in rows} | {'crank', 'piston', 'con_rod', 'valve', 'rotor', 'shaft', 'lever_low', 'lever_up'}):
    for c in (1, 5, 14):
        for th in (0, 27, 133, 200.5, 301): M = L.motion(mv, c if mv != 'rotor' else 1, th); check.append([mv, c, th, *[round(float(q), 5) for q in (M[1, 1], M[2, 1], M[1, 3], M[2, 3])]])
order = ROOT / 'cad/dense/order.json'; head = dict(files=names, mats=MAT, per=PER, K=K, pieces=pieces, order=json.loads(order.read_text()) if order.exists() else None, boxes=None)
light = []
if os.path.isdir(A.light): light = sorted(glob.glob(A.light + '/*'))
tmp = tempfile.mkdtemp(); raw = f'{tmp}/raw.bin'; info = dict(head=head, rows=rows, k=A.k, light=light, meshes=[dict(nv=len(m['V']), nt=len(m['T']), use=m['use'], big=m['big']) for m in meshes], np=int(sum(len(p) for p in places)))
with open(raw, 'wb') as o:
    j = json.dumps(info).encode(); j += b' ' * (-len(j) % 8); o.write(np.array([len(j), 0], '<u4').tobytes()); o.write(j)
    for p in places: o.write(p.astype('<f8').tobytes())
    for m in meshes: o.write(m['V'].astype('<f4').tobytes()); o.write(m['N'].astype('<f4').tobytes()); o.write(m['T'].astype('<u4').tobytes())
json.dump(check, open(f'{tmp}/check.json', 'w')); say('raw', round(os.path.getsize(raw) / 1e6), 'MB'); Path(A.out).parent.mkdir(parents=True, exist_ok=True)
r = subprocess.run(['node', '--max-old-space-size=12000', str(ROOT / 'page/src/machine/encode.mjs'), raw, A.out, f'{tmp}/check.json']); say('done'); sys.exit(r.returncode)
