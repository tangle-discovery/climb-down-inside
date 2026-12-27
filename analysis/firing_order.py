#!/usr/bin/env python3
"""Which cylinder fires after which? The maker's order for the 14-cylinder engine is not on file, so this finds one.

Rule: with even firing, make the vector sums of position along the engine small in orders 1, 2, 4, 5, 6 and 7, each weighted
by what one cylinder really delivers in that order (inertia for 1 and 2, guide-force torque above). Order 3 is left to take
what must go somewhere. One number is fitted: second order counts double, because a hull answers it most; of the
weights 1 to 5 that value brings the maker's 11-cylinder order nearest the optimum. The 12-cylinder order is the test:
the rule returns the maker's own sequence at every weight tried.

Hand check: the sum over all orders n = 0..N-1 of M_n^2 is N times the sum of x^2 (Parseval), so a small moment in one order
is always paid for in another. That is why somebody has to choose."""
import json, sys
import numpy as np
from common import Engine, stations, cycle, kin, harmonics, write, agree, from_parent, HOME

e = Engine()
r, l, P = e('geometry.stroke') / 2, e('geometry.rod_length'), e('geometry.pitch')
KNOWN = {11: ([1, 6, 11, 4, 3, 7, 10, 2, 5, 9, 8], 'FD11 PDF 10 crank star, 11RT-flex96C'),
         12: ([1, 9, 11, 4, 3, 8, 10, 6, 2, 7, 12, 5], 'LEE2009 Table 3, 12RT-flex96C-B')}
MAN14 = [1, 8, 14, 9, 2, 4, 11, 12, 7, 3, 5, 13, 10, 6]                      # EP1496217 no. 53, tightest class
ORD = np.array([1, 2, 4, 5, 6, 7]); W2 = 2.0


def one_cylinder():
    """N m per unit of (position / pitch), orders 0..7."""
    w = e('rating.speed') * 2 * np.pi / 60
    c = cycle(e, 1.0); n = len(c['p']); th = np.arange(n) * 2 * np.pi / n
    x, dx, d2x, tan, _ = kin(r, l, th)
    m = e('masses.reciprocating'); mrot = e('masses.crank_unbalance') + e('masses.conrod_rotating_share') * e('masses.connecting_rod')
    F = (c['p'] - c['p_scav']) * 1e5 * np.pi / 4 * e('geometry.bore') ** 2 - m * w * w * d2x
    T = np.abs(harmonics(F * dx, 7))
    h = T.copy(); h[1] = (m + mrot) * r * w * w * P; h[2] = m * r * w * w * (r / l) * P
    return h, c['source']


def weighted(h, w2=W2): g = h.copy(); g[2] *= w2; return g


def sums(o, N, orders):
    x, _ = stations(e, N); x = (x - x.mean()) / P
    j = np.arange(N)
    return np.stack([np.abs((x[o] * np.exp(-2j * np.pi * n * j / N)).sum(-1)) for n in orders], -1)


def search(N, h, starts=6000, seed=3):
    """Pairwise swaps from many random starts, all starts at once."""
    rng = np.random.default_rng(seed); x, _ = stations(e, N); x = (x - x.mean()) / P
    o = np.concatenate([np.zeros((starts, 1), int), np.argsort(rng.random((starts, N - 1)), 1) + 1], 1)
    E = np.exp(-2j * np.pi * np.outer(ORD, np.arange(N)) / N) * (h[ORD] / h[1])[:, None]
    S = x[o] @ E.T; cost = (np.abs(S) ** 2).sum(1); pairs = [(a, b) for a in range(1, N) for b in range(a + 1, N)]
    for _ in range(60):
        best = cost.copy(); pick = np.full(starts, -1); rows = np.arange(starts)
        for k, (a, b) in enumerate(pairs):
            d = (x[o[rows, b]] - x[o[rows, a]])[:, None] * (E[:, a] - E[:, b])[None, :]
            c = (np.abs(S + d) ** 2).sum(1); q = c < best - 1e-12; best[q] = c[q]; pick[q] = k
        go = pick >= 0
        if not go.any(): break
        for k in np.unique(pick[go]):
            a, b = pairs[k]; i = np.where(pick == k)[0]
            S[i] += (x[o[i, b]] - x[o[i, a]])[:, None] * (E[:, a] - E[:, b])[None, :]
            o[i, a], o[i, b] = o[i, b].copy(), o[i, a].copy()
        cost = best
    k = np.argsort(cost); seen, out = set(), []
    for i in k:
        t = tuple(o[i] + 1)
        if t not in seen: seen.add(t); out.append((float(cost[i]), list(map(int, t))))
        if len(out) >= 40: break
    return out


def cost_of(order, N, h): return float(((sums(np.array(order) - 1, N, ORD) * h[ORD] / h[1]) ** 2).sum())


adj = lambda o: sum(abs(o[i] - o[i - 1]) == 1 for i in range(len(o)))
def pick(N, h):
    """The order for N cylinders: among the near-best, the one with fewest neighbours firing in succession (main bearing between them loaded twice running)."""
    if N < 4: o = list(range(1, N + 1)); c = cost_of(o, N, h); return (c, o), [(c, o)], o, False                      # three cylinders or fewer: every order is the first one or its mirror image
    found = search(N, h, 20000); near = [f for f in found if f[0] <= found[0][0] * 1.05 + 1e-9]
    best = min(near, key=lambda f: (adj(f[1]), f[0])); own = best[1]; is53 = N == 14 and mirror(own, N) == MAN14
    return ((best[0], MAN14) if is53 else best), near, own, is53


def mirror(o, N): q = [N + 1 - c for c in o][::-1]; return q[q.index(1):] + q[:q.index(1)]      # same engine seen from the other end, turning the other way


SRC = 'analysis/firing_order.py: least moment in orders 1, 2, 4 to 7'
if __name__ == '__main__':
    raw, src = one_cylinder(); h = weighted(raw)
    if '--hand-over' in sys.argv: print(json.dumps({'running.firing_order': (pick(e('geometry.cylinders'), h)[0][1], '-', SRC)})); raise SystemExit(0)              # for tools/variant.py; changes no file
    res = {'cycle': src, 'one_cylinder_Nm_per_unit': dict(zip(map(str, range(1, 8)), raw[1:])), 'test': {}}
    rng = np.random.default_rng(1)
    if not HOME: res |= from_parent('firing_order.json', 'test', 'weight_scan_11'); print("The test on the maker's own orders for 11 and 12 cylinders belongs to the parent engine and stays as it is on file")
    for N, (mk, where) in KNOWN.items() if HOME else ():
        found = search(N, h); cm = cost_of(mk, N, h)
        R = np.concatenate([np.zeros((300000, 1), int), np.argsort(rng.random((300000, N - 1)), 1) + 1], 1)
        cr = ((sums(R, N, ORD) * h[ORD] / h[1]) ** 2).sum(1)
        m = sums(np.array(mk) - 1, N, range(1, 8))
        same = tuple(mk) in {tuple(f[1]) for f in found if f[0] <= found[0][0] + 1e-9}
        res['test'][str(N)] = {'maker_is_among_our_optima': same, 'maker': mk, 'src': where, 'maker_cost': cm, 'best_cost': found[0][0], 'best': found[0][1], 'random_orders_better_pct': float((cr < cm).mean() * 100),
                               'maker_vector_sums_1_to_7': m.round(3), 'order3_share_of_max': float(m[2] / sums(R, N, [3]).max())}
        print(f"{N} cyl: maker's order {'IS our optimum' if same else 'is not our optimum'}; it costs {cm:.3f}, our best {found[0][0]:.3f}; {(cr < cm).mean() * 100:.4f}% of random orders beat the maker. Maker's sums, orders 1-7: {m.round(2)}")
    if HOME: res['weight_scan_11'] = {str(w): cost_of(KNOWN[11][0], 11, weighted(raw, w)) / search(11, weighted(raw, w), 3000)[0][0] for w in (1, 1.5, 2, 2.5, 3, 5)}
    N = e('geometry.cylinders'); best, near, own, is53 = pick(N, h)
    if N == 14: res['our_optimum'], res['is_mirror_of_patent_53'] = own, is53
    m = sums(np.array(best[1]) - 1, N, range(1, 15)).round(3)
    res |= {'cylinders': N, 'order': best[1], 'cost': best[0], 'neighbours_in_succession': adj(best[1]), 'vector_sums_1_to_14': m,
            'M1_kNm_at_rated': raw[1] * m[0] / 1e3, 'M2_kNm_at_rated': raw[2] * m[1] / 1e3, 'near_best': near[:10]}
    if N == 14: res |= {'patent_53': MAN14, 'patent_53_cost': cost_of(MAN14, 14, h), 'patent_53_sums': sums(np.array(MAN14) - 1, 14, range(1, 8)).round(3)}
    # rectangle check: Parseval
    x, _ = stations(e, N); x = (x - x.mean()) / P
    res['parseval_error'] = float(abs((sums(np.array(best[1]) - 1, N, range(N)) ** 2).sum() / (N * (x ** 2).sum()) - 1))
    write('firing_order.json', res)
    print(f"{N} cyl: {'-'.join(map(str, best[1]))}, cost {best[0]:.4f}" + (f", patent sequence 53 costs {res['patent_53_cost']:.4f}" if N == 14 else ''))
    print('vector sums, orders 1-7:', m[:7], f"M1 {res['M1_kNm_at_rated']:.0f} kNm, M2 {res['M2_kNm_at_rated']:.0f} kNm, Parseval error {res['parseval_error']:.1e}")
    held = e('running.firing_order'); c = cost_of(held, N, h) if N > 3 else 0                                 # another order in engine.json is allowed as long as it is as good
    if c > best[0] * 1.05 + 1e-9: agree('analysis/firing_order.py', {'running.firing_order': (best[1], '-', SRC)})
