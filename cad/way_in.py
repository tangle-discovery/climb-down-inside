"""Can it be put together? Every way in cad/build_order.json is walked backwards, from the seat outward, against all that already stands at that step: python3 cad/check_build.py.
One cylinder with its two neighbours and the bearings between them, on meshes of the real solids. A pair that slides or seats by design is named under "fits" and only has to stay free of overlap.
The number kept is the tightest passage: the least gap a part leaves beside it on its way. Closing down on its own seat does not count.
A way is a list of legs in mm on the 960 bore (they scale with it), or "up": lifted until it is clear of everything."""
import math, re
import numpy as np
from cad.assembly import places, motion
from cad.clear import solid
from cad.lib import Pos, REG, make
from cad.export import rotx

WATCH, STEP = 60.0, 40.0           # mm on the 960: gaps above WATCH are not told apart; a sample at least every STEP


class Piece:
    def __init__(s, part, name, only, u):
        """The solids of one part that `only` picks: a test on x, y, z (centre) and dx, dy, dz (size), all in mm on the 960."""
        s.name = name; keep = []
        for q in part.shape.solids():
            b = q.bounding_box(); a, c = np.array(tuple(b.min)) / u, np.array(tuple(b.max)) / u; m, d = (a + c) / 2, c - a
            if only is None or eval(only, {'__builtins__': {'abs': abs}}, dict(x=m[0], y=m[1], z=m[2], dx=d[0], dy=d[1], dz=d[2])): keep.append(q)
        s.keep = keep


class Shapes:
    """Meshes of parts, one manifold for each selection of solids."""
    def __init__(s, P, G): s.P, s.G, s.parts, s.m = P, G, {}, {}
    def part(s, n):
        if n not in s.parts: s.parts[n] = make(n, s.P, type(s.G), log=lambda *a: None)
        return s.parts[n]
    def get(s, n, only=None):
        if (n, only) not in s.m:
            q = s.part(n); w = Piece(q, n, only, s.G.u).keep
            if not w: raise SystemExit(f'cad/build_order.json: "{only}" picks no solid of {n}')
            class W: name = n; shape = type('S', (), {'solids': staticmethod(lambda: w)})
            s.m[n, only] = solid(W, s.G.u)
        return s.m[n, only]


def placed(m, loc):
    t, rx = rotx(loc); return m.rotate((math.degrees(rx), 0, 0)).translate(tuple(t))
def gap_boxes(a, b): return max(max(a[i] - b[i + 3], b[i] - a[i + 3]) for i in range(3))
def shift(b, d): return [b[i] + d[i % 3] for i in range(6)]


def check(steps, P, G, log=print):
    """Adds "way_in" to every step and returns the sentences of what cannot go in."""
    u = G.u; S = Shapes(P, G); c0 = 2 if G.n > 1 else 1; a0 = G.crank_angles(); G.crank_angles = lambda: {c: a - a0[c0] for c, a in a0.items()}     # the cylinder looked at stands at top dead centre
    xc = G.x(c0); stand, bad = [], []                                                                                                                   # stand: (name, manifold, box)
    def copies(n, only):
        q, m = S.part(n), S.get(n, only); out = []
        for _, loc in places(n, q, P, G):
            k = placed(m, loc); b = k.bounding_box()
            if b[0] < xc + 1.02 * G.p and b[3] > xc - 1.02 * G.p: out.append((n, k, b))
        return out
    def mine(n, only): return min(copies(n, only), key=lambda k: abs((k[2][0] + k[2][3]) / 2 - xc) if n not in ('main_bearing_cap',) else k[2][0])
    for st in steps:
        ways, seen = st.pop('ways', []), []; got = []
        if st.pop('bench', False): st['way_in'] = 'made on the floor, nothing in the way'; continue
        first = st.pop('first', False)
        for w in ways:
            only = w.get('only'); fits = {tuple(f) for f in w.get('fits', [])}; movers = []
            for n in w['parts']:
                m = [mine(n, only)]
                if w.get('sides'):                                                      # the two sides come in from their own side
                    for sg, t in ((1, 'y > 0'), (-1, 'y < 0')): k = mine(n, t); movers.append((*k, sg))
                else: movers += [(*k, 1) for k in m]
            # copies of the same parts beside this one stand already, unless they move with it
            near = [] if w.get('together') else [k for n in w['parts'] for k in copies(n, only) if abs((k[2][0] + k[2][3]) / 2 - (mine(n, only)[2][0] + mine(n, only)[2][3]) / 2) > 1]
            fixed = stand + near; turns = np.arange(0, 360, w['turn_every']) if 'turn_every' in w else [0]; best, lift = {}, 0
            for turn in turns:
                mv = [(n, k.rotate((float(turn), 0, 0)), sg) for n, k, b, sg in movers] if turn else [(n, k, sg) for n, k, b, sg in movers]
                for n, k, sg in mv:
                    b = k.bounding_box(); legs = []
                    for leg in w['out']:
                        if leg == 'up':
                            lo = min(q.bounding_box()[2] for _, q, _ in mv); tops = [f[2][5] for f in fixed if any(all(q.bounding_box()[i] < f[2][i + 3] + 50 * u and f[2][i] < q.bounding_box()[i + 3] + 50 * u for i in (0, 1)) for _, q, _ in mv)]
                            legs.append(np.array([0, 0, max(max(tops, default=lo) - lo, 0) + 50 * u])); lift = max(lift, legs[-1][2])
                        else: legs.append(np.array([leg[0], leg[1] * sg, leg[2]], float) * u)
                    pts, at = [], 0.0; pos = np.zeros(3)
                    for d in legs:
                        L = np.linalg.norm(d); f = np.unique(np.r_[np.array([3, 10, 20]) * u if at == 0 else [], np.arange(STEP * u, L, STEP * u), L]); pts += [(at + x, pos + d * x / L) for x in f if x <= L]; at += L; pos = pos + d
                    for fn, fk, fb in fixed:
                        fit = (n, fn) in fits; wait = 0
                        for s, d in pts:
                            if s < wait: continue
                            low = gap_boxes(shift(b, d), fb)
                            if low > WATCH * u: wait = s + low - WATCH * u; continue
                            kd = k.translate(tuple(d)); g = kd.min_gap(fk, WATCH * u)
                            if g <= 1e-6:
                                v = (kd ^ fk).volume() / 1e3
                                if v > (400 if fit else 1) * u ** 3: bad.append(f"step {st['id']}: {n} cannot go in, it runs into {fn} {s:.0f} mm from its seat ({v:.0f} cm3)"); best[n, fn] = (0.0, s); break
                            if not fit and g < .9 * s and g < best.get((n, fn), (WATCH * u, 0))[0]: best[n, fn] = (g, s)
                            wait = s + g - WATCH * u
            seen += [n for n in w['parts'] if n not in seen]; t = min(best.items(), key=lambda q: q[1][0], default=None)
            r = {'parts': w['parts'], 'way': w['say'], 'tightest_mm': round(t[1][0], 1) if t else None, 'between': [t[0][0], t[0][1]] if t else None, 'mm_before_the_seat': round(t[1][1]) if t else None}
            if t is None: r['tightest_mm'] = f'more than {WATCH * u:.0f}'; del r['between'], r['mm_before_the_seat']
            if lift: r['lift_m'] = round(lift / 1000, 2)
            if fits: r['slides_by_design'] = sorted({f'{a} in {b}' for a, b in fits})
            got.append(r); log(f"  {st['id']}: {', '.join(w['parts'][:3])}{' and more' if len(w['parts']) > 3 else ''}: " + (f'{t[1][0]:.1f} mm, {t[0][0]} past {t[0][1]}, {t[1][1]:.0f} mm before its seat' if t else r['tightest_mm'] + ' mm'))
            for n in w['parts']: stand += copies(n, only)
        for n in st['parts']:
            if n not in seen: stand += copies(n, None)
        st['way_in'] = got or ('built where it stands' if first else 'not checked'); left = [n for n in st['parts'] if n not in seen]
        if got and left: st['way_in_not_checked'] = left
    return bad
