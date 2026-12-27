"""Does anything touch? The running gear is turned through one revolution against everything that stands still, on meshes of the real solids (chord error 1 mm on the 960 engine)."""
import math
import numpy as np
import manifold3d as m3
from OCP.BRepTools import BRepTools
from cad.assembly import slider, BEARING
from cad.lib import face_mesh, mesh_shape

# mover, neighbour, least gap on the 960 engine (mm), what a contact means
PAIRS = [('crank_throw', 'column_frame', 8, 'the crank web strikes the column'), ('crank_throw', 'bedplate_girder', 10, 'the crank web strikes the bearing girder'), ('crank_throw', 'bedplate_side', 15, 'the crank web strikes the side of the bedplate'), ('crank_throw', 'main_bearing_cap', 10, 'the crank web strikes the main bearing cap'),
         ('crank_throw', 'main_bearing_stud', 10, 'the crank web strikes the main bearing studs'), ('crank_throw', 'bedplate_pan', 40, 'the crank web dips into the oil pan'), ('crankpin_cover', 'bedplate_side', 15, 'the bottom end bearing strikes the side of the bedplate'), ('crankpin_cover', 'bedplate_pan', 30, 'the bottom end bearing strikes the oil pan'),
         ('con_rod', 'bedplate_side', 15, 'the connecting rod strikes the side of the bedplate'), ('con_rod', 'column_frame', 12, 'the connecting rod strikes the column'), ('con_rod', 'tie_rod', 12, 'the connecting rod strikes a tie rod'), ('crank_throw', 'tie_rod', 12, 'the crank web strikes a tie rod'), ('crank_throw', 'guide_shoe', 15, 'the crank web strikes the guide shoe near bottom centre'),
         ('crosshead_cover', 'column_frame', 15, 'the crosshead bearing strikes the guides'), ('guide_shoe', 'column_frame', .2, 'the crosshead shoe jams in the guides or its rail on their edge'), ('crank_throw', 'crosshead_middle', 15, 'the crank web strikes the middle part of the crosshead near bottom centre'),
         ('con_rod', 'guide_shoe', 5, 'the small end of the rod swings into the guide rail on the shoe'), ('crosshead_cover', 'guide_shoe', 5, 'the crosshead bearing swings into the guide rail on the shoe'), ('con_rod', 'crosshead_middle', 5, 'the small end of the rod swings into the middle part of the crosshead'), ('locking_segment', 'crosshead_middle', 5, 'the locking segments on the rod swing into the middle part of the crosshead'), ('crosshead_cover', 'cylinder_jacket', 20, 'the crosshead bearing strikes the floor of the jacket at top centre'), ('piston_rod', 'cylinder_jacket', 20, 'the piston rod foot strikes the floor of the jacket at top centre'), ('guide_shoe', 'cylinder_jacket', 10, 'the guide shoe strikes the floor of the jacket at top centre'), ('piston_skirt', 'cylinder_jacket', 30, 'the piston skirt lands on the floor of the jacket at bottom centre')]
NEEDS = sorted({x for p in PAIRS for x in p[:2]})
SEARCH = 60.0

def solid(q, u, lin=1.0):
    """One manifold of a part, about the engine axes."""
    tot = m3.Manifold()
    for s in q.shape.solids():
        BRepTools.Clean_s(s.wrapped); mesh_shape(s, lin * u, .25); V, T0, k = [], [], 0
        for f in s.faces():
            w = face_mesh(f)
            if w is None or not len(w[2]): continue                    # a sliver without area
            V.append(w[0]); T0.append(np.asarray(w[2]) + k); k += len(w[0])
        V = np.vstack(V); t = np.vstack(T0); U, inv = np.unique(np.round(V, 4), axis=0, return_inverse=True); T = inv.reshape(-1)[np.array(t)]; T = T[(T[:, 0] != T[:, 1]) & (T[:, 1] != T[:, 2]) & (T[:, 0] != T[:, 2])]
        m = m3.Manifold(m3.Mesh(U.astype(np.float32), T.astype(np.uint32)))
        if m.volume() <= 0: raise SystemExit(f'{q.name}: a solid does not mesh to a closed body')
        tot += m
    return tot

def moved(m, ride, P, G, th):
    if ride == 'crank': return m.rotate((th, 0, 0))
    dz, sw = slider(P, G, th)
    if ride == 'piston': return m.translate((0, 0, dz))
    if ride == 'con_rod': return m.translate((0, 0, -G.z_xh)).rotate((sw, 0, 0)).translate((0, 0, G.z_xh + dz))
    return m

def sweep(P, G, parts, step=10):
    """[(mover, neighbour, least gap wanted, gap found or minus the overlap in cm3, angle, sentence)]"""
    u = G.u; S = {n: solid(parts[n], u) for n in NEEDS}; ride = {n: parts[n].extras.get('ride', 'fixed') for n in NEEDS}
    for n in NEEDS:
        if n in BEARING: S[n] = S[n].translate((-G.p / 2, 0, 0)) + S[n].translate((G.p / 2, 0, 0))
    best = {}
    for th in range(0, 360, step):
        M = {n: moved(S[n], ride[n], P, G, th) for n in NEEDS}
        for a, b, need, why in PAIRS:
            A, B = M[a].bounding_box(), M[b].bounding_box()
            if any(A[i] > B[i + 3] + SEARCH or B[i] > A[i + 3] + SEARCH for i in range(3)): continue
            over = (M[a] ^ M[b]).volume() / 1e3; g = -over if over > 1 * u ** 3 else M[a].min_gap(M[b], SEARCH)
            if (a, b) not in best or g < best[a, b][0]: best[a, b] = (g, th)
    return [(a, b, need * u, *best.get((a, b), (SEARCH, None)), why) for a, b, need, why in PAIRS]
