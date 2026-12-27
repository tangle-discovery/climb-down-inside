"""Does the machine fit together? python -m cad.dense.clash OUT.json [--focus a,b] [--cyl 3] [--th 27] [--dir /tmp/ship-dense]
Takes a slice of the whole engine round one cylinder (its girders, its share of the mains, the nearest turbocharger set), cuts every pair of pieces that could meet against each other and lists:
overlap: two solids in the same place (volume in cm3, where). Screws and pressed or welded joints named in FITS are allowed a little.
floating: groups of pieces that touch nothing that leads to the bedplate."""
import sys, json, argparse, os, glob, time
import numpy as np, manifold3d as m3
from concurrent.futures import ProcessPoolExecutor
from cad.dense import layout as L
from cad.dense.cut import solid, units
from cad.dense.layout import motion
FITS = ('weld', 'bead', 'white metal', 'O ring', 'gasket', 'joint ring', 'seal', 'cable', 'clip', 'rivet', 'lettering', 'number', 'union', 'gland', 'pin', 'key', 'plug')
import re
FIT = re.compile(r'\b(' + '|'.join(FITS) + r')s?\b')                                   # whole words only: 'pin' is not 'crankpin'. A piece over 5 litres never counts as one
S, P = [], []       # solids (vertices, triangles) and placed pieces, shared with the workers by fork
def big(i):
    p = P[i]
    if p.get('m') is None:
        V, T = S[p['s']]; q = solid(V.astype('f8'), T); p['m'] = [z.transform(p['T'][:3].tolist()) for z in q] if q else []
    return p['m']
def pair(ij):
    i, j = ij; out = (i, j, 0.0, False, None)
    try:
        A, B = big(i), big(j); vol = 0; touch = False; at = None
        for a in A:
            for b in B:
                x = a ^ b; v = x.volume() if x.num_tri() else 0
                if v > vol: vol = v; bb = x.bounding_box(); at = [round((bb[k] + bb[k + 3]) / 2) for k in range(3)]
                if v > 0: touch = True
        if not touch: touch = any(a.min_gap(b, 1.6) < 1.5 for a in A for b in B)
        out = (i, j, vol, touch, at)
    except Exception as e: out = (i, j, 0.0, True, None)
    return out
def load(dirs, only, x0, x1, th):
    for f in sorted(glob.glob(dirs + '/*.npz')):
        nm = os.path.basename(f)[:-4]
        if nm not in L.ENV: continue
        d = np.load(f); rows = json.loads(str(d['rows'])); vo, to = d['vo'], d['to']; V, T, AT = d['V'], d['T'], d['at']; base = len(S); S.extend((V[vo[i]:vo[i + 1]], T[to[i]:to[i + 1]]) for i in range(len(vo) - 1))
        for r in rows:
            v = S[base + r['mesh']][0]; a, b = v.min(0), v.max(0); C = np.array([[x, y, z] for x in (a[0], b[0]) for y in (a[1], b[1]) for z in (a[2], b[2])])
            for x, c in units(r['per'], only):
                mv = motion(r['move'], c, th)
                for k in range(r['at'][0], r['at'][0] + r['at'][1]):
                    m = np.eye(4); m[:3] = AT[k]; m = mv @ m; m[0, 3] += x; q = C @ m[:3, :3].T + m[:3, 3]; lo, hi = q.min(0), q.max(0)
                    if hi[0] < x0 or lo[0] > x1: continue
                    P.append(dict(f=nm, n=r['name'], fast=r['fast'], s=base + r['mesh'], T=m, lo=lo, hi=hi, m=None))
if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('out'); ap.add_argument('--focus', default=''); ap.add_argument('--cyl', type=int, default=3); ap.add_argument('--th', type=float, default=27); ap.add_argument('--dir', default='/tmp/ship-dense'); ap.add_argument('--jobs', type=int, default=6); ap.add_argument('--small', type=float, default=.5); A = ap.parse_args(); t0 = time.time(); c = A.cyl
    t = int(np.argmin([abs(x - L.X(c)) for x in L.TURBO_X])) + 1; x0, x1 = L.X(c) - 840, L.X(c) + 840; load(A.dir, {'cylinder': [c], 'bearing': [c, c + 1] if c <= 7 else [c + 1, c + 2], 'turbo': [t]}, x0, x1, A.th)
    lo, hi = np.array([p['lo'] for p in P]), np.array([p['hi'] for p in P]); order = np.argsort(lo[:, 1]); focus = set(filter(None, A.focus.split(','))); pairs = []
    L1, H1 = lo[order] - 1.5, hi[order] + 1.5
    for a in range(len(order)):
        b = np.searchsorted(L1[:, 1], H1[a, 1], 'right'); k = np.arange(a + 1, b); k = k[(H1[k, 0] >= L1[a, 0]) & (L1[k, 0] <= H1[a, 0]) & (H1[k, 2] >= L1[a, 2]) & (L1[k, 2] <= H1[a, 2])]
        for q in k:
            i, j = order[a], order[q]
            if focus and P[i]['f'] not in focus and P[j]['f'] not in focus: continue
            pairs.append((int(i), int(j)))
    pairs.sort(); print(len(P), 'pieces in the slice,', len(pairs), 'pairs to try', flush=True); par = list(range(len(P)))
    def root(i):
        while par[i] != i: par[i] = par[par[i]]; i = par[i]
        return i
    bad = {}
    with ProcessPoolExecutor(A.jobs) as ex:
        for i, j, v, touch, at in ex.map(pair, pairs, chunksize=60):
            if touch: par[root(i)] = root(j)
            p, q = P[i], P[j]; vmin = min(np.prod(p['hi'] - p['lo']), np.prod(q['hi'] - q['lo'])) / 1000; soft = vmin < 5000 and (p['fast'] or q['fast'] or bool(FIT.search(p['n']) or FIT.search(q['n'])))
            if v / 1000 > (max(20, .35 * vmin) if soft else A.small):
                k = tuple(sorted((p['f'] + '/' + p['n'], q['f'] + '/' + q['n']))); o = bad.setdefault(k, dict(a=k[0], b=k[1], n=0, cm3=0, at=at)); o['n'] += 1
                if v / 1000 > o['cm3']: o['cm3'] = round(v / 1000, 1); o['at'] = at
    groups = {}
    for i in range(len(P)): groups.setdefault(root(i), []).append(i)
    main = max(groups.values(), key=len); fl = [g for g in groups.values() if g is not main and (not focus or any(P[i]['f'] in focus for i in g))]
    rep = dict(slice=[x0, x1], cylinder=c, files=sorted({p['f'] for p in P}), pieces=len(P), overlaps=sorted(bad.values(), key=lambda o: -o['cm3']), floating=sorted([dict(n=len(g), what=sorted({P[i]['f'] + '/' + P[i]['n'] for i in g})[:6], at=[round(float(z)) for z in (np.min([P[i]['lo'] for i in g], 0) + np.max([P[i]['hi'] for i in g], 0)) / 2]) for g in fl], key=lambda o: -o['n']), seconds=round(time.time() - t0))
    json.dump(rep, open(A.out, 'w'), indent=1); print(f"{len(rep['overlaps'])} kinds of overlap, {len(rep['floating'])} groups that float, {rep['seconds']} s")
    for o in rep['overlaps'][:25]: print(f"  {o['cm3']:9.1f} cm3 x{o['n']:<3} {o['a']}  |  {o['b']}  at {o['at']}")
    for o in rep['floating'][:20]: print(f"  floats: {o['n']} pieces {', '.join(o['what'][:4])} at {o['at']}")
