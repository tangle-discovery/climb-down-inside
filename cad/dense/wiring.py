"""Wiring, sensors, control cabinets and the oil mist detector.
Assumed: every size here except the ports. Cabinet 760 x 1060 x 400 (it has to pass between the ribs under the rail unit), cables 7 to 26 mm, glands a spanner size above their cable, trays 300 wide with a rung every 280 mm.
A cable never runs straight: line() lets it sag and wander a little from a fixed seed, and everything electrical here goes through it. Every cable starts in a gland and ends in a gland, a sensor or a tray."""
import random
from scipy.interpolate import CubicSpline
from cad.dense.kit import *
from OCP.gp import gp_Pnt, gp_Pnt2d, gp_Vec
from OCP.BRep import BRep_Builder, BRep_Tool
from OCP.Poly import Poly_Triangulation, Poly_Triangle
from OCP.OCP.collections import Array2_gp_Pnt, Array1_double, Array1_int
from OCP.Geom import Geom_BSplineSurface
from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeFace, BRepBuilderAPI_MakeWire, BRepBuilderAPI_Sewing, BRepBuilderAPI_MakeSolid
from OCP.BRepLib import BRepLib
from OCP.TopoDS import TopoDS

WHITE, GREY, CREAM = 'plate_white', 'steel_painted_grey', 'steel_painted_cream'
CX, BX = L.CYL_X, L.BEARING_X
U = np.array

# ------------------------------------------------------------------ the hanging cable
def unit(v): v = U(v, float); return v / max(np.linalg.norm(v), 1e-9)
def line(pts, t0=None, t1=None, sag=.05, wander=.014, seed=0, step=420):
    """The way a cable lies through its ties: between two of them it sags by `sag` of the free length and strays sideways by `wander` of it."""
    g = random.Random(seed); P = [U(p, float) for p in pts]; out = [P[0]]
    for a, b in zip(P, P[1:]):
        d = b - a; l = np.linalg.norm(d); flat = math.hypot(d[0], d[1]) / l; s1 = unit(np.cross(d, (0, 0, 1))) if flat > .05 else U((1., 0, 0)); s2 = unit(np.cross(s1, d)); n = 0 if l < 130 else max(1, round(l / step)); w1, w2 = g.uniform(-1, 1), g.uniform(-1, 1)
        for i in range(1, n + 1):
            s = i / (n + 1); q = a + d * s; q[2] -= sag * l * flat * 4 * s * (1 - s); k = wander * l * math.sin(math.pi * s); out.append(q + s1 * k * (w1 + .5 * g.uniform(-1, 1)) + s2 * k * .6 * (w2 + .5 * g.uniform(-1, 1)))
        out.append(b)
    return Way(out, t0, t1)
class Way:
    """A smooth line through points; w @ s is the place and w % s the direction at the share s of its length."""
    def __init__(w, pts, t0=None, t1=None):
        P = U(pts, float); d = np.linalg.norm(np.diff(P, axis=0), axis=1); u = np.concatenate([[0], np.cumsum(d)]); t0 = unit(t0) if t0 is not None else unit(P[1] - P[0]); t1 = unit(t1) if t1 is not None else unit(P[-1] - P[-2])
        w.c = CubicSpline(u, P, bc_type=((1, t0), (1, t1))); f = np.linspace(0, u[-1], 14 * len(P) + 1); q = w.c(f); w.f = f; w.l = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]); t = w.c(f, 1); t /= np.linalg.norm(t, axis=1)[:, None]; w.a = np.concatenate([[0], np.cumsum(np.arccos(np.clip((t[1:] * t[:-1]).sum(1), -1, 1)))])
    def at(w, s): return np.interp(s * w.l[-1], w.l, w.f)
    def __matmul__(w, s): return tuple(w.c(w.at(s)))
    def __mod__(w, s): return tuple(unit(w.c(w.at(s), 1)))
NU = 8; CIRC = [(math.cos(math.tau * i / NU) / .9018, math.sin(math.tau * i / NU) / .9018) for i in range(NU)]
def rope(w, od, turn=.36, gap=420.):
    """A round cable along a Way: its skin is one cubic B-spline surface (a ring of eight poles at every section, sections closer where it bends), closed by two flat ends. Never fails and costs few triangles."""
    m = w.a / turn + w.l / gap; n = max(3, math.ceil(m[-1])); g = np.interp(np.linspace(0, m[-1], n + 1), m, w.f); C = w.c(g); T = w.c(g, 1); T /= np.linalg.norm(T, axis=1)[:, None]; r = od / 2
    u = np.cross(T[0], (.31, .87, .39)); u = u / np.linalg.norm(u); nv = n + 1; A = Array2_gp_Pnt(1, NU, 1, nv)
    for j in range(nv):
        u = u - T[j] * u.dot(T[j]); u /= np.linalg.norm(u); k = np.cross(T[j], u)
        for i, (a, b) in enumerate(CIRC): q = C[j] + (u * a + k * b) * r; A.SetValue(i + 1, j + 1, gp_Pnt(*map(float, q)))
    uk, um = Array1_double(1, NU + 1), Array1_int(1, NU + 1); s = nv - 3; vk, vm = Array1_double(1, s + 1), Array1_int(1, s + 1)
    for i in range(NU + 1): uk.SetValue(i + 1, float(i)); um.SetValue(i + 1, 1)
    for i in range(s + 1): vk.SetValue(i + 1, float(i)); vm.SetValue(i + 1, 4 if i in (0, s) else 1)
    S = Geom_BSplineSurface(A, uk, vk, um, vm, 3, 3, True, False); f = BRepBuilderAPI_MakeFace(S, 1e-6).Face(); sew = BRepBuilderAPI_Sewing(1e-3); sew.Add(f)
    for e in Face(f).edges():
        if (e @ 0 - e @ 1).length < 1e-6: sew.Add(BRepBuilderAPI_MakeFace(BRepBuilderAPI_MakeWire(e.wrapped).Wire(), True).Face())
    sew.Perform(); q = BRepBuilderAPI_MakeSolid(shell_of(sew.SewedShape())).Solid(); BRepLib.OrientClosedSolid_s(q); q = Rope(q); q.bb = Solid(q.wrapped).bounding_box()
    # its own triangles, so that the mesher has nothing to refine: nu round, one ring at every section
    nu = 6 if od < 5 else 8 if od < 10 else 10 if od < 20 else 12; us = [NU * i / nu for i in range(nu)]; vs = np.linspace(0, s, s * (2 if s < 4 else 1) + 1); mv = len(vs); R = [[S.Value(float(a), float(b)) for a in us] for b in vs]; bd = BRep_Builder(); lin = max(.12, min(2.5, q.bb.diagonal * .0022))
    for g in q.faces():
        w1 = g.wrapped
        if g.geom_type == GeomType.PLANE:
            c = g.center(); j = 0 if (Vector(*C[0]) - c).length < (Vector(*C[-1]) - c).length else mv - 1; t = Poly_Triangulation(nu, nu - 2, False); [t.SetNode(i + 1, R[j][i]) for i in range(nu)]; P0 = gp_Pnt(); d1, d2 = gp_Vec(), gp_Vec(); surf = BRep_Tool.Surface_s(w1); surf.D1(0., 0., P0, d1, d2); n1 = d1.Crossed(d2); flip = n1.X() * T[-1 if j else 0][0] + n1.Y() * T[-1 if j else 0][1] + n1.Z() * T[-1 if j else 0][2] < 0
            for i in range(nu - 2): t.SetTriangle(i + 1, Poly_Triangle(1, i + 3, i + 2) if flip else Poly_Triangle(1, i + 2, i + 3))
        else:
            t = Poly_Triangulation(nu * mv, 2 * nu * (mv - 1), True); k = 1
            for j in range(mv):
                for i in range(nu): t.SetNode(j * nu + i + 1, R[j][i]); t.SetUVNode(j * nu + i + 1, gp_Pnt2d(us[i], float(vs[j])))
            for j in range(mv - 1):
                for i in range(nu): a, b = j * nu + i + 1, j * nu + (i + 1) % nu + 1; t.SetTriangle(k, Poly_Triangle(a, b, b + nu)); t.SetTriangle(k + 1, Poly_Triangle(a, b + nu, a + nu)); k += 2
        t.Deflection(lin); bd.UpdateFace(w1, t)
    return q
class Rope(Solid):
    """A cable: remembers its box, because measuring it again would throw its triangles away."""
    def bounding_box(q, *a, **b): return q.bb
def shell_of(s): return TopoDS.Shell_s(s) if hasattr(TopoDS, 'Shell_s') else TopoDS.Shell(s)
def cable(K, name, pts, od, t0=None, t1=None, mat='cable', at=None, sag=.05, wander=.014, seed=0, per='engine', step=420):
    w = line(pts, t0, t1, sag, wander, seed, step); K.add(name, rope(w, od), mat, at, per); return w
def pack(ods, gap=.6):
    """Places of round cables in a bundle, thickest in the middle: each next one goes to the free place nearest the middle."""
    order = sorted(range(len(ods)), key=lambda i: -ods[i]); put = {}
    for i in order:
        if not put: put[i] = (0., 0.); continue
        best = None
        for j, (x, y) in put.items():
            for k in range(24):
                a = math.tau * k / 24 + j; r = (ods[i] + ods[j]) / 2 + gap; q = (x + r * math.cos(a), y + r * math.sin(a))
                if all(math.hypot(q[0] - u, q[1] - v) >= (ods[i] + ods[m]) / 2 + gap * .9 for m, (u, v) in put.items()) and (best is None or math.hypot(*q) + ods[i] / 2 < best[0]): best = (math.hypot(*q) + ods[i] / 2, q)
        put[i] = best[1]
    return [put[i] for i in range(len(ods))], max(math.hypot(*put[i]) + ods[i] / 2 for i in put)
@memo
def tie(r, w=5): return tube(r + .1, r + 1.5, -w / 2, w / 2) + box(r + .6, r + 6.5, -4, 4, -3.4, 3.4) + box(r + 5.5, r + 19, -2, 2, -.8, .8)
def bundle(K, name, sup, ods, heads=None, tails=None, t0=None, t1=None, at=None, seed=0, sag=.05, wander=.01, mats=('cable', GREY, 'cable', WHITE, 'cable'), ties=None, frm=None):
    """Several cables that share their ties. sup: middle of the bundle at each tie; heads / tails: own points of each cable before and after; frm[i]: first tie that cable i passes."""
    off, R = pack(tuple(ods)); S = [U(p, float) for p in sup]; D = [unit((S[min(i + 1, len(S) - 1)] - S[max(i - 1, 0)])) for i in range(len(S))]; u = unit(np.cross(D[0], (.31, .87, .39))); F = []
    for d in D: u = unit(u - d * u.dot(d)); F.append((u.copy(), np.cross(d, u)))
    for i, od in enumerate(ods):
        a = frm[i] if frm else 0; mid = [S[k] + F[k][0] * off[i][0] + F[k][1] * off[i][1] for k in range(a, len(S))]
        cable(K, f'{name} {od} mm', (heads[i] if heads else []) + mid + (tails[i] if tails else []), od, t0, t1, mats[i % len(mats)], at, sag, wander, seed * 97 + i)
    q = [Location(Plane(origin=tuple(S[k]), x_dir=tuple(F[k][0] * math.cos(k * 1.7) + F[k][1] * math.sin(k * 1.7)), z_dir=tuple(D[k]))) for k in (ties if ties is not None else range(len(S)))]
    K.add('cable tie', tie(R), 'rubber', [a * b for a in (at or [Location()]) for b in q], 'engine', 'fixed', True); return R

# ------------------------------------------------------------------ letters drawn with a pen (the build box has no font)
PEN = {'0': '0005454000', '1': '152520', '2': '054543030040', '3': '05454000', '4': '050343', '5': '450503434000', '6': '450500404303', '7': '054520', '8': '0005454000', '9': '4045050343', 'C': '45050040', 'Y': '052245', 'L': '050040', 'S': '450503434000', 'T': '0545', 'O': '0005454000', 'P': '0005454303', 'M': '0005234540', 'I': '2025', 'D': '000535444130', 'E': '45050040', ' ': ''}
EXTRA = {'8': '0343', '3': '0343', '4': '4540', 'Y': '2220', 'T': '2520', 'E': '0333', 'D': '3000'}
@memo
def pen(t, h, d=.8):
    """Text t of height h, middle on z = 0, strokes h / 7 wide, d thick."""
    u = h / 5; k = u * .9; b = h / 7; out = []; W = (len(t) * 4.2 * k + (len(t) - 1) * 1.6 * k)
    for i, c in enumerate(t):
        for run in (PEN[c], EXTRA.get(c, '')):
            q = [(int(run[j]) * k - W / 2 + i * 5.8 * k, int(run[j + 1]) * u - h / 2) for j in range(0, len(run) - 1, 2)]
            for (x0, y0), (x1, y1) in zip(q, q[1:]): l = math.hypot(x1 - x0, y1 - y0); out.append(Pos((x0 + x1) / 2, (y0 + y1) / 2, d / 2) * Rot(0, 0, math.degrees(math.atan2(y1 - y0, x1 - x0))) * Box(l + b, b, d))
    return Compound(out)

# ------------------------------------------------------------------ small hardware
def hexa(af, h, z=0): return Pos(0, 0, z) * extrude(RegularPolygon(af / 2, 6, major_radius=False), h)
def af_of(od): return round(od * 1.25 + 7)
def gland_l(od): return round(af_of(od) * 1.02, 1)
@memo
def gland(od):
    """Cable gland on z = 0: hexagon body, dome nut, rubber lip; the cable goes through."""
    a = af_of(od); h = a * .42; q = a * .5; return hexa(a, h) + rev([(0, h), (q * .82, h), (q * .82, h * 1.18), (0, h * 1.18)]) + (hexa(a, a * .3, h * 1.18)) + rev([(0, h * 1.18 + a * .3), (q * .96, h * 1.18 + a * .3), (q * .84, a * .92), (od * .5 + 1.6, a * 1.0), (0, a * 1.0)]) - cyl(od / 2 + .1, -1, a * 2)
def glands(K, at, od, mat='steel_zinc'): K.add(f'cable gland for {od}', gland(od), mat, at, 'engine', 'fixed', True); K.add(f'gland rubber {od}', tube(od / 2 + .05, od / 2 + 1.5, af_of(od) * .97, af_of(od) * 1.06), 'rubber', at, 'engine', 'fixed', True)
@memo
def pclip(od):
    """Saddle for one cable; steel at z = 0, cable's middle at z = od / 2 + 1.5, along X."""
    z = od / 2 + 1.5; return Pos(0, 0, z) * Rot(0, 90, 0) * tube(od / 2 + .1, od / 2 + 1.6, -6, 6) + (box(-6, 6, od / 2 - .5, od / 2 + 17, 0, 1.5))
def pclips(K, at, od): K.add(f'cable clip {od}', pclip(od), 'steel_zinc', at); K.add('clip screw', cap_bolt(5, 10), 'steel_zinc', [a * Pos(0, od / 2 + 10, 1.5) for a in at], 'engine', 'fixed', True)
def P(f, p): return tuple((f * Pos(*p)).position)
def D(f, d): a, b = U(P(f, (0, 0, 0))), U(P(f, d)); return tuple(b - a)
def wall(x, z, side=-1):
    """On the leaning outer wall of the A frames: Z out of the wall, Y up along it."""
    q = (2010 - 1155) / 4400; return frame((x, side * L.col_y(z), z), (0, side, q), (-side, 0, 0))
@memo
def din(l): return Rot(0, 90, 0) * Pos(0, 0, -l / 2) * extrude(make_face(Polyline((0, -17.5, 0), (0, -12.5, 0), (-6.5, -12.5, 0), (-6.5, 12.5, 0), (0, 12.5, 0), (0, 17.5, 0), (-1, 17.5, 0), (-1, 13.5, 0), (-7.5, 13.5, 0), (-7.5, -13.5, 0), (-1, -13.5, 0), (-1, -17.5, 0), close=True)), l) if False else lift([(-17.5, 6.5), (-13.5, 6.5), (-13.5, 0), (13.5, 0), (13.5, 6.5), (17.5, 6.5), (17.5, 7.5), (12.5, 7.5), (12.5, 1), (-12.5, 1), (-12.5, 7.5), (-17.5, 7.5)], -l / 2, l / 2)
@memo
def terminal():
    """Feed-through terminal 9.4 wide on a rail: stepped shoulders, two screw wells."""
    return lift([(-24, 8), (24, 8), (24, 34), (15, 44), (11, 52), (-11, 52), (-15, 44), (-24, 34)], -4.7, 4.7) - box(-2.6, 2.6, 13, 18, 40, 60) - box(-2.6, 2.6, -18, -13, 40, 60)
def jbox(K, nm, at, w=160, h=110, t=80, bottom=(), top=(), left=(), right=(), mat=CREAM, stand=12):
    """Terminal box on four distance pieces: hollow, rail with terminals inside, seal, lid with four screws, glands on any side.
    Frame: Z out, Y up. Returns the cable ends {'b0': (local point in the gland, direction out, od)}."""
    q = [a * Pos(0, 0, stand) for a in at]; m = nm + ' '
    K.add(m + 'box', soft(box(-w / 2, w / 2, -h / 2, h / 2, 0, t - 10), 6, lambda s: s.edges().filter_by(Axis.Z)) - box(-w / 2 + 3, w / 2 - 3, -h / 2 + 3, h / 2 - 3, 3, t), mat, q); K.add(m + 'seal', plate(w - 4, h - 4, 2.5, 5, window=(w - 14, h - 14, 4)), 'rubber', [a * Pos(0, 0, t - 10) for a in q]); K.add(m + 'lid', soft(plate(w + 3, h + 3, 8, 7), 1.6, lambda s: s.faces().sort_by(Axis.Z)[-1].edges()), mat, [a * Pos(0, 0, t - 7.5) for a in q])
    K.add('lid screw', cap_bolt(5, 12), 'steel_zinc', [a * Pos(x * (w / 2 - 9), y * (h / 2 - 9), t + .5) for a in q for x in (1, -1) for y in (1, -1)], 'engine', 'fixed', True)
    K.add('distance piece', tube(4, 9, 0, stand), 'steel_zinc', [a * Pos(x * (w / 2 - 16), y * (h / 2 - 16), 0) for a in at for x in (1, -1) for y in (1, -1)]); n = max(3, int(w * .62 / 9.5)); K.add('terminal rail', din(round(w * .74)), 'steel_zinc', [a * Pos(0, 0, 3) for a in q])
    if t >= 70: K.add('terminal', terminal(), WHITE, [a * Pos((i - (n - 1) / 2) * 9.5, 0, 0) for a in q for i in range(n)])
    out = {}
    for s, ods in (('b', bottom), ('t', top), ('l', left), ('r', right)):
        for i, od in enumerate(ods):
            c = ((i + 1) / (len(ods) + 1) - .5); f = {'b': Pos(c * w, -h / 2, t * .45) * Rot(90, 0, 0), 't': Pos(c * w, h / 2, t * .45) * Rot(-90, 0, 0), 'l': Pos(-w / 2, c * h, t * .45) * Rot(0, -90, 0), 'r': Pos(w / 2, c * h, t * .45) * Rot(0, 90, 0)}[s]
            glands(K, [a * f for a in q], od); g = Pos(0, 0, stand) * f; out[f'{s}{i}'] = (P(g, (0, 0, -4)), D(g, (0, 0, 1)), od)
    return out
def end(f, e): return P(f, e[0]), D(f, e[1])                                                    # a cable end of jbox in engine places: point, direction out
def out_of(p, d, l): return tuple(U(p) + U(d) * l)

# ------------------------------------------------------------------ ladder trays
LANES = [(-126, 22), (-104, 14), (-86, 18), (-70, 11), (-49, 26), (-26, 16), (-11, 12), (8, 20), (28, 14), (47, 17), (64, 10), (84, 24), (106, 13), (124, 18)]
TOP = [(-114, 15, 20), (-93, 11, 19), (-58, 19, 24), (-18, 13, 17), (19, 16, 19), (55, 9, 17), (95, 18, 22)]
RT = -20                                                                                        # top of the rungs in the tray's own frame
def lanes(w):
    k = w / 300; lo = [(x * k, RT + od / 2, od) for x, od in LANES if k > .9 or abs(x) < 150]; lo = lo if k > .9 else [(-w * .36 + i * w * .72 / 5, RT + od / 2, od) for i, od in enumerate((16, 12, 20, 11, 14, 18))]
    return lo + ([(x, max(y + math.sqrt(max(0, ((od + d) / 2) ** 2 - (x - a) ** 2)) for a, y, d in lo if abs(x - a) < (od + d) / 2), od) for x, od, _ in TOP] if k > .9 else [])
def tray_frame(a, b, up): d = unit(U(b, float) - U(a, float)); return frame(a, tuple(d), tuple(np.cross(up, d)))
COL = ('cable', GREY, 'cable', 'cable', WHITE, 'cable', 'cable_blue')
def tray(K, legs, w=300, module=1680, cables=True, seed=0):
    """Straight legs (a, b, up); between two legs that do not touch a bend is made. Rails, rungs, joints with bolts, cables that wander, ties."""
    H = 38; rail = [(-H, -1), (-H, 11), (-H + 2, 11), (-H + 2, 1), (H - 2, 1), (H - 2, 11), (H, 11), (H, -1)]; F = [tray_frame(*q) for q in legs]; Ls = [float(np.linalg.norm(U(b, float) - U(a, float))) for a, b, _ in legs]; ln = lanes(w); g = random.Random(seed)
    for f, l in zip(F, Ls):
        n = max(1, round(l / module)); m = l / n; key = (round(m), w)
        if key not in tray.memo:
            prof = lambda s: extrude(make_face(Polyline(*[(s * (w / 2 - c), y, 0) for y, c in rail], close=True)), m - 2); r = {'rail': (prof(1), prof(-1)), 'rung': lift([(RT - 14, -11), (RT, -11), (RT, 11), (RT - 14, 11), (RT - 14, 9), (RT - 2, 9), (RT - 2, -9), (RT - 14, -9)], -w / 2 + 1, w / 2 - 1), 'cab': []}
            for v in range(3):
                for i, (x, y, od) in enumerate(ln):
                    q = random.Random(i * 31 + v * 7 + 5); a, b, c = q.uniform(-1, 1), q.uniform(-1, 1), q.uniform(0, 1); up2 = y > RT + od / 2 + 1; k = 3 if up2 else 2.2; pt = []
                    for j in range(9): s = j / 8; e = math.sin(math.pi * s) ** 2; pt.append((x + k * e * (a + b * math.sin(5 * s + i)), y + 0, s * m))
                    r['cab'].append((v, i, od, rope(Way(pt, (0, 0, 1), (0, 0, 1)), od)))
            tray.memo[key] = r
        r = tray.memo[key]; at = [f * Pos(0, 0, i * m) for i in range(n)]
        for s in r['rail']: K.add('tray side rail', s, 'steel_galv', at)
        nr = max(2, round(m / 280)); K.add('tray rung', r['rung'], 'steel_galv', [a * Pos(0, 0, (j + .5) * m / nr) for a in at for j in range(nr)]); e = [a for a in at[1:]]
        if e: K.add('tray joint plate', plate(56, 200, 2, 4), 'steel_galv', [a * Pos(s * (w / 2 + 1), 0, 0) * Rot(0, s * 90, 0) * Rot(0, 0, 90) * Rot(0, 0, 90) for a in e for s in (1, -1)]); K.add('tray bolt M8', hex_bolt(8, 12), 'steel_zinc', [a * Pos(s * (w / 2 + 3), y, z) * Rot(0, s * 90, 0) for a in e for s in (1, -1) for z in (-70, 70) for y in (-14, 14)], 'engine', 'fixed', True)
        if cables:
            for v, i, od, s in r['cab']: K.add(f'tray cable {od} mm', s, COL[(i + v * 0) % 7], [a for k, a in enumerate(at) if (k + seed) % 3 == v] or None) if any((k + seed) % 3 == v for k in range(n)) else None
            K.add('tray tie', TIE(w), 'rubber', [a * Pos(g.uniform(-1, 1) * (w / 2 - 62), 0, (j + .5) * m / nr) for a in at for j in range(g.randint(0, 1), nr, 2) for _ in range(2 if w > 200 else 1)], 'engine', 'fixed', True)
    for (f, l), h in zip(zip(F, Ls), F[1:]):
        a = f * Pos(0, 0, l)
        if (a.position - h.position).length < 5: continue
        d0, d1 = D(a, (0, 0, 1)), D(h, (0, 0, 1)); gap = (a.position - h.position).length
        for s in (1, -1):
            c = Spline(P(a, (s * w / 2, 0, 0)), P(h, (s * w / 2, 0, 0)), tangents=(d0, d1), tangent_scalars=(1.2, 1.2)); K.add('tray bend rail', sweep(Plane(origin=c @ 0, x_dir=D(a, (1, 0, 0)), z_dir=d0) * Rectangle(2.4, 2 * H), c), 'steel_galv')
        c = Spline(P(a, (0, 0, 0)), P(h, (0, 0, 0)), tangents=(d0, d1), tangent_scalars=(1.2, 1.2))
        if cables:
            for i, (x, y, od) in enumerate(ln): K.add(f'tray cable {od} mm', rope(Way([P(a, (x, y, 0)), P(h, (x, y, 0))], d0, d1), od), COL[i % 7])
    return F, Ls
tray.memo = {}
@memo
def TIE(w): return Pos(0, RT + 13, 0) * (extrude(RectangleRounded(92, 52, 9) - RectangleRounded(89.4, 49.4, 8), 2.3, both=True) + box(-4, 4, 25.5, 31, -3.4, 3.4))
def hangers(K, xs, y, z, top, w=300):
    """Two threaded rods and a channel under the tray, hung from the platform's steel at height `top`."""
    K.add('tray hanger channel', lift([(-20, -40), (20, -40), (20, 0), (9, 0), (9, -3), (17, -3), (17, -37), (-17, -37), (-17, -3), (-9, -3), (-9, 0), (-20, 0)], -w / 2 - 75, w / 2 + 75), 'steel_galv', [Pos(x, y, z - 38) * Rot(0, 0, 90) for x in xs]); q = [Pos(x, y + s * (w / 2 + 50), z) for x in xs for s in (1, -1)]; l = top - z
    K.add('tray hanger rod M12', cyl(6, -96, l), 'steel_zinc', q, 'engine', 'fixed', True); K.add('nut M12', hex_nut(12), 'steel_zinc', [a * Pos(0, 0, h) for a in q for h in (-88, -38, l - 18)], 'engine', 'fixed', True); K.add('tray hanger foot', plate(80, 44, 8, 6), 'steel_galv', [a * Pos(0, 0, l - 8) for a in q])
def end_box(K, f, top, w=300, n=0):
    """The tray's end: a box where every cable of the tray goes into its own gland. f: tray frame at its end."""
    ln = lanes(w); G = 360; W, Hh = 640, 420; b = f * Pos(0, -100, G)
    K.add('marshalling box', soft(box(-W / 2, W / 2, -Hh / 2, Hh / 2, 0, 260), 8) - box(-W / 2 + 3, W / 2 - 3, -Hh / 2 + 3, Hh / 2 - 3, 3, 257), CREAM, b); fd = b * Pos(-W / 2, 0, 130) * Rot(0, -90, 0) if D(f, (1, 0, 0))[1] > 0 else b * Pos(W / 2, 0, 130) * Rot(0, 90, 0)
    fd = fd * Rot(0, 0, 90) if abs(D(fd, (0, 1, 0))[2]) < .5 else fd; K.add('marshalling box lid', soft(plate(236, 396, 5, 6), 1.5), CREAM, fd); K.add('lid screw', cap_bolt(6, 14), 'steel_zinc', [fd * Pos(x * 106, y * 184, 5) for x in (1, -1) for y in (1, 0, -1)], 'engine', 'fixed', True)
    o = b.position; K.add('tray hanger rod M12', cyl(6, 0, top - o.Z - Hh / 2 + 14), 'steel_zinc', [Pos(o.X + sx * 90 + D(f, (0, 0, 1))[0] * 130, o.Y + sy * 270, o.Z + Hh / 2 - 14) for sx in (1, -1) for sy in (1, -1)], 'engine', 'fixed', True); K.add('tray hanger foot', plate(80, 60, 8, 6), 'steel_galv', [Pos(o.X + sx * 90 + D(f, (0, 0, 1))[0] * 130, o.Y + sy * 270, top - 8) for sx in (1, -1) for sy in (1, -1)])
    order = sorted(range(len(ln)), key=lambda i: ln[i][0]); rows = 3
    for k, i in enumerate(order):
        x, y, od = ln[i]; r = k % rows; gx = (k / (len(ln) - 1) - .5) * (W - 110); gy = (1 - r) * 110 - 20; h = b * Pos(gx, gy, 0) * Rot(180, 0, 0); glands(K, [h], od); K.add(f'tray cable {od} mm', rope(line([P(f, (x, y, 0)), P(b, (gx, gy, -110)), P(b, (gx, gy, 6))], D(f, (0, 0, 1)), D(f, (0, 0, 1)), 0, .05, n * 50 + i), od), COL[i % 7])
    return b

# ------------------------------------------------------------------ the control cabinet of one cylinder: ENV['fuel']['cabinets'], under the front of the rail box
HW, HH = 620, 632; CF = frame((20, -2630, 7040), (0, -1, 0), (1, 0, 0))                          # cabinet frame: X along the engine, Y up 0..632, Z out 0..186; its middle stands 20 off the cylinder's so that the gland side has more room
OPEN = (2, 10)                                                                                  # these two stand with their doors open
GOD = (14, 11, 16, 9, 18, 12, 14, 11, 20, 9, 14, 12, 16, 11, 14); GL = [(26 if i % 2 else -26, 54 + 37 * i) for i in range(15)]   # fifteen cables from the bottom gland up, in a staggered column
@memo
def trunk(l, w=40, h=60):
    """Slotted wiring trunking along X, open side up: two combs on a floor."""
    n = int(l / 22); e = [-l / 2 + (i + .5) * l / n for i in range(n)]; pts = [(-l / 2, 0), (-l / 2, 14)] + [q for a in e for q in ((a - 6, 14), (a - 6, h), (a + 6, h), (a + 6, 14))] + [(l / 2, 14), (l / 2, 0)]; c = Rot(90, 0, 0) * poly(pts, 1.6)
    return Pos(0, -w / 2 + 1.6, 0) * c + Pos(0, w / 2, 0) * c + box(-l / 2, l / 2, -w / 2, w / 2, 0, 1.6)
@memo
def trunk_lid(l, w=40, h=60): return lift([(-w / 2 - 1.6, h - 7), (-w / 2 - .2, h - 7), (-w / 2 - .2, h + .2), (w / 2 + .2, h + .2), (w / 2 + .2, h - 7), (w / 2 + 1.6, h - 7), (w / 2 + 1.6, h + 1.8), (-w / 2 - 1.6, h + 1.8)], -l / 2, l / 2)
@memo
def grille(w=130, n=9): s = plate(w, w, 6, 8, window=(w - 24, w - 24, 4)); return s + [Pos(0, (i - (n - 1) / 2) * (w - 24) / n, 4.4) * Rot(35, 0, 0) * Box(w - 22, (w - 24) / n * 1.05, 1.4) for i in range(n)]
def cabinets(K):
    at = [Pos(x, 0, 0) * CF for x in CX]; A = lambda *q: [a * b for a in at for b in q]; BK = 'steel_painted_black'
    K.add('cabinet body', box(-HW, HW, 0, HH, 0, 166) - box(-HW + 2, HW - 2, 2, HH - 2, 2, 200) + (box(-HW + 1, HW - 1, 1, HH - 1, 150, 166) - box(-HW + 26, HW - 26, 26, HH - 26, 140, 170)), CREAM, at)
    K.add('cabinet foot', box(-60, 60, -40, 0, 24, 140) - box(-60, 60, -34, -6, 30, 200), 'steel_painted_grey', A(*[Pos(x, 0, 0) for x in (-500, 0, 500)])); K.bolts(A(*[Pos(x, -34, 85) * Rot(-90, 0, 0) for x in (-535, -465, 465, 535)]), 10, 14, False, name='cabinet foot')
    K.add('mounting plate', box(-HW + 25, HW - 25, 22, HH - 22, 9, 12), 'steel_galv', at); K.add('plate stud M8', stud(8, 22), 'steel_zinc', A(*[Pos(x, y, 2) for x in (-586, 0, 586) for y in (32, 600)]), 'engine', 'fixed', True); K.add('nut M8', hex_nut(8), 'steel_zinc', A(*[Pos(x, y, 12) for x in (-586, 0, 586) for y in (32, 600)]), 'engine', 'fixed', True)
    K.add('door seal', plate(2 * HW - 30, HH - 30, 5, 6, window=(2 * HW - 48, HH - 48, 4)), 'rubber', A(Pos(0, HH / 2, 165.5)))
    items = []
    for s in (-1, 1):
        d = box(1.5, HW - 1, 1, HH - 1, 170, 186) - box(3.5, HW - 3, 3, HH - 3, 160, 184); d = soft(d, 3, lambda q: q.edges().filter_by(Axis.Y).sort_by(Axis.Z)[-2:]); d = d if s > 0 else mirror(d, Plane.YZ); items.append((s, 'cabinet door', d, CREAM, [Location()]))
        items.append((s, 'quarter-turn latch', rev([(0, 0), (17, 0), (17, 4), (12, 9), (0, 9)]) + box(-4, 4, -15, 15, 8, 15), BK, [Pos(s * 34, y, 186) * Rot(0, 0, r) for y, r in ((110, 4), (520, -7))])); items.append((s, 'latch cam', box(-9, 9, -40, 9, -26, -22) + cyl(6, -28, 0), 'steel_zinc', [Pos(s * 34, y, 184) * Rot(0, 0, s * 90) for y in (110, 520)]))
        items.append((s, 'door stiffener', box(-14, 14, -250, 250, -12, 0), CREAM, [Pos(s * 430, HH / 2, 184)])); items.append((s, 'vent grille', grille(), BK, [Pos(s * 500, 110 if s < 0 else 520, 186)]))
    items += [(-1, 'document pocket', box(-370, -130, 150, 420, 160, 184) - box(-368, -132, 152, 440, 162, 182), WHITE, [Location()]), (-1, 'cabinet label', plate(170, 50, 2, 3), BK, [Pos(-310, 545, 186)]), (1, 'warning sign', poly([(-32, -26), (32, -26), (0, 29)], 1), 'steel_painted_yellow', [Pos(300, 540, 186)]), (1, 'warning flash', poly([(-3, 14), (5, 14), (2, 2), (8, 2), (-4, -20), (-1, -5), (-8, -5)], .6), BK, [Pos(300, 537, 187)])]
    def swing(s, i): h = Pos(s * (HW - 1), 0, 176); return h * Rot(0, s * (108 if s > 0 else 96), 0) * h.inverse() if i in OPEN else Location()
    for s, n, sol, m, loc in items: K.add(n, sol, m, [a * swing(s, i) * q for i, a in enumerate(at) for q in loc])
    for i, a in enumerate(at): K.add('cabinet label text', pen(f'CYL {i + 1}', 24), WHITE, a * swing(-1, i) * Pos(-310, 545, 188), fast=True)
    K.add('hinge', cyl(5, -28, 28) + box(-5, 3, 0, 26, -28, 28), 'steel_zinc', A(*[Pos(s * (HW + 5), y, 178) * Rot(0, 0, 0 if s > 0 else 180) * Rot(-90, 0, 0) for s in (1, -1) for y in (90, 540)]))
    # glands: a staggered column on the side toward the driving end, one for the rail unit's conduit in the roof
    f = Pos(-HW, 0, 83) * Rot(0, -90, 0); K.add('gland plate', Pos(0, HH / 2, 0) * plate(140, 600, 4, 6), 'steel_galv', A(f)); K.add('bolt M8', hex_bolt(8, 12), 'steel_zinc', A(*[f * Pos(x, y, 4) for x in (-62, 62) for y in (28, 220, 412, 604)]), 'engine', 'fixed', True)
    for od in sorted(set(GOD)): glands(K, A(*[f * Pos(x, y, 4) for (x, y), o in zip(GL, GOD) if o == od]), od)
    glands(K, A(Pos(-16, HH, 90) * Rot(-90, 0, 0)), 32)
    # inside: terminals on the left, control units, breakers and relays on the right
    xl, xr, Zp = -262, 300, 12; K.add('trunking', trunk(516), GREY, A(*[Pos(xl, y, Zp) for y in (590, 316, 44)])); K.add('trunking lid', trunk_lid(516), GREY, A(*[Pos(xl, y, Zp) for y in (590, 316, 44)])); K.add('trunking', trunk(540), GREY, A(*[Pos(xr, y, Zp) for y in (590, 316, 44)])); K.add('trunking lid', trunk_lid(540), GREY, A(*[Pos(xr, y, Zp) for y in (590, 316, 44)]))
    v = [Pos(x, 316, Zp) * Rot(0, 0, 90) for x in (-546, 14, 590)]; K.add('trunking', trunk(588), GREY, A(*v)); K.add('trunking lid', trunk_lid(588), GREY, A(*v)); K.add('terminal rail', din(505), 'steel_zinc', A(*[Pos(xl, y, Zp) for y in (456, 190)], Pos(xr, 190, Zp))); n = 50; tx = [xl + (i - (n - 1) / 2) * 9.6 for i in range(n)]
    for m, pick in ((GREY, lambda i: i not in (0, 6, 7)), ('steel_painted_blue', lambda i: i == 6), ('steel_painted_yellow', lambda i: i == 7), ('plastic_red', lambda i: i == 0)): K.add('terminal', terminal(), m, A(*[Pos(x, y, Zp) for r, y in enumerate((456, 190)) for i, x in enumerate(tx) if pick((i + 5 * r) % 14)]))
    K.add('rail end stop', box(-4, 4, -24, 24, 8, 40), BK, A(*[Pos(xl + s * (n / 2 * 9.6 + 5), y, Zp) for s in (1, -1) for y in (456, 190)]))
    g = random.Random(4); W = [rope(Way([(0, 0, 0), (g.uniform(-2, 2), 10, 15 + g.uniform(-3, 5)), (g.uniform(-4, 4), 44, 15 + g.uniform(-3, 3)), (g.uniform(-4, 4), 84, -4)], (0, .3, 1), (0, .6, -1)), 2.8, .9) for _ in range(5)]
    for k, w in enumerate(W): K.add('core wire', w, ('cable_blue', BK, GREY, 'plastic_red', WHITE)[k], A(*[Pos(x, y + s * 17, Zp + 40) * Rot(0, 0, 0 if s > 0 else 180) for y in (456, 190) for s in (1, -1) for i, x in enumerate(tx) if (i * 3 + (s > 0) + y) % 5 == k and (i + s) % 9]))
    K.add('relay socket', box(-13, 13, -37, 37, 8, 32), BK, A(*[Pos(xr - 30 + 29 * i, 190, Zp) for i in range(9)])); K.add('relay', box(-11, 11, -16, 14, 32, 72), 'steel_painted_blue', A(*[Pos(xr - 30 + 29 * i, 190, Zp) for i in range(9)])); K.add('breaker', lift([(-42, 8), (42, 8), (42, 50), (22, 50), (22, 68), (-22, 68), (-22, 50), (-42, 50)], -8.6, 8.6), WHITE, A(*[Pos(xr - 240 + 17.6 * i, 190, Zp) for i in range(11)])); K.add('breaker toggle', box(-4, 4, -8, 4, 64, 80), BK, A(*[Pos(xr - 240 + 17.6 * i, 190, Zp) for i in range(11)]), 'engine', 'fixed', True)
    u = soft(box(-126, 126, -68, 68, 0, 62), 4, lambda q: q.edges().filter_by(Axis.Z)); u -= [box(x - 2, x + 2, -50, 50, 58, 70) for x in range(-100, 101, 25)]; uc = (xr - 132, xr + 132); K.add('control unit', u, 'aluminium', A(*[Pos(c, 456, Zp) for c in uc])); K.add('unit plug', box(-17, 17, -9, 9, 0, 22), BK, A(*[Pos(c + x, y, Zp + 31) for c in uc for x in (-96, -48, 0, 48, 96) for y in (379, 533)]))
    for q in range(3):
        for sy, y0, dy in ((-1, 379, -40), (1, 533, 34)):
            w = line([(0, 0, 18), (q * 5 - 5, sy * 5, 40), (q * 7 - 7, dy * .75, 30), (0, dy, 6)], (0, 0, 1), (0, sy * .4, -1), 0, .02, q); pl = [(c + x) for c in uc for i, x in enumerate((-96, -48, 0, 48, 96)) if (i + (c > xr)) % 3 == q]
            K.add('loom in white spiral wrap', rope(w, 11), WHITE, A(*[Pos(x, y0, Zp + 31) for x in pl])); K.add('spiral wrap turn', tube(5.5, 6.6, -2.6, 2.6), WHITE, A(*[Pos(x, y0, Zp + 31) * frame(w @ t, w % t) for x in pl for t in (.2, .36, .52, .68)]))
    K.add('earth bar', box(-250, 250, -8, 8, 12, 17), 'copper', A(Pos(xl, 88, Zp))); K.add('earth screw', cap_bolt(5, 8), 'brass', A(*[Pos(xl + x, 88, Zp + 17) for x in range(-240, 241, 32)]), 'engine', 'fixed', True)
def cabinet_cables(K):
    """Fifteen cables leave the gland column, bend down into one bundle, go through the collar in the floor and part in the tray below."""
    K.add('floor collar', plate(156, 105, 8, 10, window=(126, 75, 20)), 'steel_painted_grey', [Pos(x - 686, -2678, 7000) for x in CX]); K.add('floor collar rubber', extrude(RectangleRounded(125.6, 74.6, 19.8) - RectangleRounded(116, 65, 15), 22), 'rubber', [Pos(x - 686, -2678, 6990) for x in CX]); K.add('hex_bolt/collar screw', cap_bolt(6, 16), 'steel_zinc', [Pos(x - 686 + a * 70, -2678 + b * 44, 7008) for x in CX for a in (1, -1) for b in (1, -1)], fast=True)
    zs = [7040 + y for _, y in GL]; ys = [-2713 - x for x, _ in GL]
    for v in range(3):
        at = [Pos(x, 0, 0) for i, x in enumerate(CX) if i % 3 == v]; g = random.Random(v + 11); sup = [(-698 - 6 * v, -2712, 7470), (-694, -2706, 7310), (-690 + 5 * v, -2698, 7150), (-686, -2678, 7006), (-690, -2690, 6890)]
        frm = [next((k for k, q in enumerate(sup) if q[2] < z - 62), 3) for z in zs]; heads = [[(-530, y - 4, z - 70), (-575, y, z - 6), (-655, y, z)] for y, z in zip(ys, zs)]; tails = []
        for j in range(15): d = -1 if (j + v) % 2 else 1; tails.append([(-712 + d * (70 + 6 * j), -2640 - 9 * j, 6800 - 4 * (j % 4)), (-712 + d * (330 + 24 * j), -2628 - 11 * j, 6752), (-712 + d * (520 + 24 * j), -2628 - 11 * j, 6734)])
        off, R = pack(GOD); mats = ('cable', GREY, 'cable', WHITE, 'cable')
        for i, od in enumerate(GOD):
            d = -1 if (i + v) % 2 else 1; mid = [(q[0] + off[i][0], q[1] + off[i][1], q[2]) for q in sup[frm[i]:]]; cable(K, f'cabinet cable {od} mm', heads[i] + mid + tails[i], od, (0, .2, 1), (d, 0, -.04), mats[i % 5], at, 0, .012, v * 97 + i)
        K.add('cable tie', tie(R), 'rubber', [a * Pos(*q) * Rot(0, 0, 50 * k + 40 * v) for a in at for k, q in enumerate(sup) if k != 3], 'engine', 'fixed', True)

# ------------------------------------------------------------------ oil mist detector
def mist(K):
    """One suction pipe along the engine, a branch down to each crankcase, the detector in its cabinet by the middle platform."""
    y, z, od = -1720, 3600, 60; G = 'steel_painted_green'; runs = [[(-500, y, z), (10560, y, z), (10560, y, 2170), (13620, y, 2170), (13620, y, z), (23250, y, z)]]
    legs = [((-500, y, z), (10560, y, z)), ((13620, y, z), (23250, y, z))]
    for (a, _, _), (b, _, _) in legs:
        n = round((b - a) / 3360); d = (b - a) / n
        for i in range(n): p, q = a + i * d, a + (i + 1) * d; end_ = [(q, y, z)] if not (a < 0 and i == n - 1) else [(q, y, z), (q, y, 2170 + 60)]; K.add('mist pipe', pipe_solid([(p, y, z)] + end_, od, 120, 3), G); i and K.flange((p, y, z), (1, 0, 0), od, mat=G, name='mist pipe')
    K.add('mist pipe', pipe_solid([(10560, y, 2230), (10560, y, 2170), (13620, y, 2170), (13620, y, z)], od, 58, 3), G); K.flange((10560, y, 2230), (0, 0, 1), od, mat=G, name='mist pipe')
    K.flange((-500, y, z), (1, 0, 0), od, mat=G, name='mist pipe', blank=True); K.flange((23250, y, z), (1, 0, 0), od, mat=G, name='mist pipe', blank=True)
    q = (2010 - 1155) / 4400; c = math.hypot(1, q); zz = z
    for _ in range(8): t = (-y - L.col_y(zz)) * c; zz = z - q * t / c
    hx = [x - 500 for x in CX if not 10300 < x - 500 < 13700]; w = [wall(x, zz) for x in hx]; K.add('mist pipe bracket plate', plate(110, 150, 10, 8), G, w); K.add('mist pipe bracket arm', box(-25, 25, -25, 25, 10, t - 38) - box(-21, 21, -21, 21, 0, t - 42), G, w); K.bolts([a * Pos(sx * 38, sy * 55, 10) for a in w for sx in (1, -1) for sy in (1, -1)], 12, 12, False, name='mist pipe bracket')
    K.add('mist pipe U bolt', pipe_solid([(0, -36, -52), (0, -36, 36), (0, 36, 36), (0, 36, -52)], 10, 35), 'steel_zinc', [a * Pos(0, 0, t) for a in w]); K.add('nut M10', hex_nut(10), 'steel_zinc', [a * Pos(0, s * 36, t - 42 - h) for a in w for s in (1, -1) for h in (0, 0)][::2], 'engine', 'fixed', True); K.add('U bolt plate', box(-25, 25, -52, 52, -38, -30) - cyl(5.2, -50, 0, 0, 36) - cyl(5.2, -50, 0, 0, -36), G, [a * Pos(0, 0, t) for a in w])
    # branch: tee block, a short bent pipe with a cock to the nipple the frame builder leaves at local (330, -1416, 3578)
    d = unit((0, -1, q)); n0 = U((0, -1416., 3576.)); at = [Pos(x + 330, 0, 0) for x in CX]; pts = [(0, y + 36, z), (0, -1610, z + 2), (0, -1540, z + 2), tuple(n0 + d * 62), tuple(n0 + d * 2)]
    K.add('mist pipe tee', soft(box(-38, 38, -38, 44, -38, 38), 6) - Rot(0, 90, 0) * Cylinder(30.2, 200) - Rot(-90, 0, 0) * cyl(11, 0, 80), 'cast_painted_green', [a * Pos(0, y, z) for a in at if not 10300 < P(a, (0, 0, 0))[0] < 13700]); K.add('sampling pipe', pipe_solid(pts, 22, 60, 2), G, at); K.add('sampling pipe nut', hexa(36, 28) - cyl(11.05, -1, 40), 'steel_zinc', [a * Pos(0, y + 44, z) * Rot(-90, 0, 0) for a in at] + [a * frame(tuple(n0), tuple(d)) for a in at], 'engine', 'fixed', True)
    K.add('sampling cock', soft(box(-20, 20, -18, 18, -20, 20), 4) - Rot(90, 0, 0) * Cylinder(11.05, 60) + cyl(8, 20, 34), 'brass', [a * Pos(0, -1590, z + 2) for a in at]); K.add('sampling cock lever', box(-7, 7, 9, 86, 0, 5) + tube(8.1, 14, -2, 8), 'steel_painted_yellow', [a * Pos(0, -1590, z + 28) * Rot(0, 0, 180 if i % 5 else 262) for i, a in enumerate(at)])
    # detector
    f = wall(8960, 4120) * Pos(0, 0, 40); K.add('detector cabinet strut', box(-250, 250, -20, 20, -40, 0), 'steel_galv', [f * Pos(0, s * 170, 0) for s in (1, -1)]); K.add('detector cabinet', soft(box(-215, 215, -235, 235, 0, 180), 8, lambda s: s.edges().filter_by(Axis.Z)) - box(-212, 212, -232, 232, 3, 200), CREAM, f); K.add('detector cabinet door', soft(plate(430, 470, 18, 8, window=(200, 110, 8)), 2), CREAM, f * Pos(0, 0, 183)); K.add('door seal', plate(424, 464, 3, 8, window=(400, 440, 6)), 'rubber', f * Pos(0, 0, 180)); K.add('detector window', plate(220, 130, 5, 6), 'glass', f * Pos(0, 0, 177))
    K.add('detector unit', soft(box(-150, 150, -90, 110, 3, 130), 6), 'steel_painted_grey', f); K.add('detector display', box(-60, 20, -18, 30, 130, 132), 'steel_painted_black', f); K.add('detector lamp', cyl(7, 130, 140) + Pos(0, 0, 140) * Sphere(7), 'plastic_red', [f * Pos(60 + 26 * i, 10, 0) for i in range(3)]); K.add('quarter-turn latch', rev([(0, 0), (17, 0), (17, 4), (12, 9), (0, 9)]) + box(-4, 4, -15, 15, 8, 15), 'steel_painted_black', [f * Pos(190, s * 150, 201) for s in (1, -1)]); K.add('suction fan', cyl(60, 3, 110), 'cast_iron', f * Pos(-60, -165, 0))
    for sx, xh in ((-60, 8960 - 150), (60, 8960 + 120)): p = P(f, (sx, -235, 90)); K.add('detector suction pipe', pipe_solid([tuple(U(p) + U(D(f, (0, 1, 0))) * 30), tuple(U(p) - U(D(f, (0, 1, 0))) * 70), (xh, y, z + 150), (xh, y, z + 40)], 34, 60), G); K.add('mist pipe tee', soft(box(-38, 38, -38, 38, -38, 44), 6) - Rot(0, 90, 0) * Cylinder(30.2, 200) - cyl(17, 0, 80), 'cast_painted_green', Pos(xh, y, z)); K.add('sampling pipe nut', hexa(50, 34) - cyl(17, -1, 40), 'steel_zinc', Pos(xh, y, z + 44), fast=True)

# ------------------------------------------------------------------ cable ladders up the engine's side between the two trays
RX = (1320, 8040, 19030, 22390)
def risers(K):
    w = 200; h = 62; W = lambda z: -(L.col_y(z) + h * 1.02)
    for n, x in enumerate(RX):
        legs = [((x, -1880, 3485), (x, -1610, 3485), (0, 0, 1)), ((x, W(3650), 3650), (x, W(4700), 4700), (0, -1, .194)), ((x, -1155 - h, 4850), (x, -1155 - h, 6620), (0, -1, 0)), ((x, -1400, 6805), (x, -2560, 6805), (0, 0, -1))]; F, Ls = tray(K, legs, w, 1900, seed=n + 6); ln = lanes(w)
        for i, (lx, ly, od) in enumerate(ln):
            s = 1 if (i + n) % 2 else -1; a = P(F[0], (lx, ly, 0)); b = P(F[-1] * Pos(0, 0, Ls[-1]), (lx, ly, 0)); cable(K, f'riser cable {od} mm', [(a[0] + s * (430 + 50 * i), -2050 + 18 * i - 60, 3414), (a[0] + s * (210 + 30 * i), -2050 + 18 * i - 60, 3420), (a[0] + s * 20, -1950, 3482), a], od, (-s, 0, .02), (0, 1, 0), COL[i % 7], None, 0, .01, i); cable(K, f'riser cable {od} mm', [b, (b[0] + s * 14, -2630, 6800), (b[0] + s * (230 + 30 * i), -2640 - 18 * i, 6752), (b[0] + s * (430 + 50 * i), -2640 - 18 * i, 6738)], od, (0, -1, 0), (s, 0, -.03), COL[i % 7], None, 0, .01, i + 40)
        q = [F[1] * Pos(0, -38, d) for d in (120, 930)] + [F[2] * Pos(0, -38, d) for d in (150, 1000, 1650)]; K.add('riser strut', box(-w / 2 - 45, w / 2 + 45, -24, 0, -20, 20) - box(-w / 2 - 45, w / 2 + 45, -21, -3, -17, 30), 'steel_galv', q); K.bolts([a * Pos(s * (w / 2 + 28), 0, 0) * Rot(-90, 0, 0) for a in q for s in (1, -1)], 10, 24, False, name='riser strut')
        hang_ = [Pos(x + s * 118, yy, 6843) for yy in (-1700, -2350) for s in (1, -1)]; K.add('tray hanger rod M12', cyl(6, -90, 6992 - 6843), 'steel_zinc', hang_, fast=True); K.add('riser cross bar', box(-140, 140, -20, 20, -82, -76), 'steel_galv', [Pos(x, yy, 6843) for yy in (-1700, -2350)])

# ------------------------------------------------------------------ cable from each cover's sensor box down to the tray
def trunk_cables(K):
    for v in range(3):
        at = [Pos(x, 0, 0) for i, x in enumerate(CX) if i % 3 == v]; d = 10 * v
        cable(K, 'cover trunk cable 18 mm', [(9, -865, 8876), (10, -868, 8760), (30 + 2 * d, -960, 8560 - 3 * d), (-20 - d, -1090, 8480), (-60 - d, -1178, 8300), (-66, -1182, 7700), (-60, -1184, 7080), (-70, -1230, 6900), (-110 + d, -1700, 6700 - 2 * d), (-150, -2350, 6800), (-190, -2600, 6800), (-420 - d, -2660, 6750), (-680, -2664, 6734)], 18, (0, 0, -1), (-1, 0, -.03), WHITE, at, .03, .012, v + 300)

# ------------------------------------------------------------------ cables to what the others built
def into_tray(x, y, z, s=1, j=0, w=300):
    """Last points of a cable that comes from above over the side rail and lies down in a tray along x."""
    return [(x, y + (w / 2 + 40) * (-1 if y < 0 else 1) * -1, z + 62), (x + s * 120, y + 70 * (1 if y < 0 else -1), z + 40), (x + s * (330 + 40 * j), y + 24 * j - 40, z + 8), (x + s * (560 + 40 * j), y + 24 * j - 40, z - 10)]
def neighbours(K):
    Z1, Y2, Z2, Z3 = 6745, -2050, 3420, 3950; own = [Pos(x, 0, 0) for x in CX]; V = lambda v: [a for i, a in enumerate(own) if i % 3 == v]
    for v in range(3):
        at = V(v); d = 6 * v
        # cylinder terminal box on the deck edge (jackets): round between two liners to the fuel side and down
        cable(K, 'cylinder box cable 13 mm', [(425, 1021, 7100), (428, 960, 7092), (520 + d, 930, 7030), (690, 800 - d, 7014), (806, 480, 7010), (826, 0, 7010 + d), (806, -480, 7010), (690, -800 + d, 7014), (560, -1080, 7016), (520, -1176, 6990), (505, -1186, 6900), (480 - d, -1700, 6780), (430, -2300, 6810)] + into_tray(400, -2700, Z1, -1, v), 13, (0, -1, 0), (-1, 0, -.05), GREY, at, .01, .004, v + 500)
        # piston underside temperature sensor in the jacket's side (jackets)
        cable(K, 'underside sensor cable 9 mm', [(-560, -996, 5464), (-560, -998, 5395), (-562, -1080, 5340), (-566, -1160, 5385), (-566, -1161, 5700), (-560 - d, -1161, 6100), (-552, -1161, 6500), (-548, -1190, 6760), (-500, -1700, 6700 - 2 * d), (-450, -2300, 6805)] + into_tray(-420, -2700, Z1, 1, v), 9, (0, 0, -1), (1, 0, -.05), 'cable', at, .03, .004, v + 520, step=600)
        # stroke sensor box on the exhaust valve (valves)
        n = (math.cos(math.radians(238)), math.sin(math.radians(238))); g = (n[0] * 407, n[1] * 407, 9595); glands(K, [a * Pos(*g) * Rot(180, 0, 0) for a in at], 11)
        cable(K, 'stroke sensor trunk cable 11 mm', [(g[0], g[1], 9601), (g[0], g[1], 9540), (-250 - d, -470, 9400), (-268, -760, 9330), (-262, -930, 9200), (-240, -960, 8900), (-150, -1010, 8620 - d), (-130, -1110, 8480), (-120, -1184, 8250), (-116, -1188, 7600), (-110, -1190, 7060), (-130, -1240, 6900), (-170, -1700, 6680 - d), (-230, -2300, 6805)] + into_tray(-250, -2700, Z1, 1, v + 1), 11, (0, 0, -1), (1, 0, -.05), 'cable', at, .03, .008, v + 540)
    K.add('cable clip 9', pclip(9), 'steel_zinc', [a * Pos(-566, -1155, z) * Rot(90, 0, 0) * Rot(0, 0, 90) for a in own for z in (5700, 6500)]); K.add('clip screw', cap_bolt(5, 10), 'steel_zinc', [a * Pos(-566, -1155, z) * Rot(90, 0, 0) * Rot(0, 0, 90) * Pos(0, 14.5, 1.5) for a in own for z in (5700, 6500)], 'engine', 'fixed', True)
    # inside lamps' boxes on the frame wall (frames): a run from box to box on both levels
    for s, lx, lz, zc in ((-1, -390, 2755.5, 2752), (-1, 390, 4155.5, 4152), (1, 390, 2755.5, 2742)):
        for i, (a, b) in enumerate(zip(CX, CX[1:])):
            nx = 3 if b - a < 2000 else 5; x0, x1 = a + lx + 70, b + lx - 70; f0, f1 = wall(a + lx, lz, s), wall(b + lx, lz, s); sg = -s; g0, g1 = f0 * Pos(sg * 70, 0, 30) * Rot(0, sg * 90, 0), f1 * Pos(-sg * 70, 0, 30) * Rot(0, -sg * 90, 0); glands(K, [g0, g1], 12); cl = [wall(x0 + (x1 - x0) * (k + 1) / (nx + 1), zc - 26 - 5 * ((k + i) % 3), s) for k in range(nx)]
            pclips(K, cl, 12); cable(K, 'inside lamp cable 12 mm', [P(g0, (0, 0, -5)), P(g0, (0, 0, 70))] + [P(c, (0, 0, 7.5)) for c in cl] + [P(g1, (0, 0, 70)), P(g1, (0, 0, -5))], 12, D(g0, (0, 0, 1)), D(g1, (0, 0, -1)), GREY, None, .02, .006, i + 60)
    # supply unit: two servo pump boxes, pump sensor box, pilot, motors, panel; all go up to the overhead tray
    def up(nm, q, od, mid, tx, s, j, mat='cable', t0=(0, 0, 1), seed=0): cable(K, nm, [q, out_of(q, t0, 75)] + mid + [(tx, -2300, 6812)] + into_tray(tx, -2700, Z1, s, j), od, t0, (s, 0, -.05), mat, None, .03, .012, seed + 700)
    for k, (y, yy) in enumerate(((-2160, -2190), (-2040, -2160), (-2640, -2260), (-2760, -2290))): up('servo pump trunk cable 18 mm', (10515, y, 4050), 18, [(10490 - 12 * k, (y + yy) / 2, 4700 + 60 * k), (10470 - 21 * k, yy, 5500), (10460 - 21 * k, yy + 20, 6300)], 10440 - 26 * k, -1, k, ('cable', GREY)[k % 2], seed=k)
    for k, y in enumerate((-2810, -2500)): up('control oil motor cable 20 mm', (13966, y, 4455), 20, [(13850 - 20 * k, y + 20, 4640), (13835 + 23 * k, -2560 + 60 * k, 5300), (13830 + 23 * k, -2420 + 30 * k, 6200)], 13820 + 24 * k, 1, k, 'cable', (-1, 0, 0), k + 10)
    glands(K, [Pos(13397, -2590 + 80 * i, 5140) for i in (0, 1)], 16); [up('pump sensor trunk cable 16 mm', (13397, -2590 + 80 * i, 5135), 16, [(13380 - 20 * i, -2540 + 40 * i, 5700), (13360 - 22 * i, -2420 + 20 * i, 6300)], 13350 - 24 * i, -1, i + 1, (GREY, 'cable')[i], seed=20 + i) for i in (0, 1)]
    up('filter motor cable 14 mm', (15150, -2279, 5270), 14, [(15130, -2200, 5140), (15040, -2130, 5260), (15010, -2160, 5900), (15000, -2220, 6450)], 14990, 1, 1, GREY, (0, 0, -1), 30); up('flushing pump motor cable 14 mm', (15376, -2719, 4150), 14, [(15270, -2660, 4180), (15250, -2300, 4600), (15060, -2120, 5300), (15030, -2150, 5900), (15022, -2215, 6450)], 15012, 1, 2, 'cable', (-1, 0, 0), 31)
    K.add('cable tie', tie(20), 'rubber', [Pos(15020, -2150, 5900), Pos(15011, -2217, 6450)], fast=True)
    # driving end: main bearing temperature box (bedplate), wheel pick-up box (crankshaft); free end: crank angle encoder box (crankshaft)
    def climb(nm, head, od, x, z0, z1, s, tail, mat, t0, t1, seed, sag=.04):
        n = max(2, round((z1 - z0) / 420)); cl = [wall(x, z0 + (z1 - z0) * k / n, s) * Rot(0, 0, 90) for k in range(n + 1)]; pclips(K, cl, od); cable(K, nm, head + [P(c, (0, 0, od / 2 + 1.5)) for c in cl] + tail, od, t0, t1, mat, None, sag, .006, seed)
    glands(K, [Pos(-1716 + 60 * i, -2107, 105) * Rot(180, 0, 0) for i in (0, 1)] + [Pos(-1310 + 60 * i, Y2, 3110) * Rot(180, 0, 0) for i in (0, 1)], 16)
    for i in (0, 1): climb('bearing temperature trunk cable 16 mm', [(-1716 + 60 * i, -2107, 111), (-1716 + 60 * i, -2107, 40), (-1560 + 50 * i, -2170, -60 - 30 * i), (-1300 + 50 * i, -2200, 80), (-1075 + 40 * i, -2150, 400)], 16, -1040 + 40 * i, 640, 2700, -1, [(-1100 + 40 * i, -1720, 2960), (-1310 + 60 * i, Y2, 3010), (-1310 + 60 * i, Y2, 3116)], ('cable', GREY)[i], (0, 0, -1), (0, 0, 1), 800 + i)
    glands(K, [Pos(-2000, 1500, 1304) * Rot(0, 90, 0), Pos(-1310, 2700, 3640) * Rot(180, 0, 0)], 14); climb('wheel pick-up trunk cable 14 mm', [(-2006, 1500, 1304), (-1930, 1500, 1300), (-1600, 1660, 1130), (-1250, 1830, 1150)], 14, -1040, 1300, 3000, 1, [(-1080, 1700, 3260), (-1240, 2350, 3320), (-1310, 2700, 3540), (-1310, 2700, 3646)], 'cable', (1, 0, 0), (0, 0, 1), 810)
    glands(K, [Pos(24440 + 40 * i, -80, 1965) * Rot(90, 0, 0) for i in (-1, 0)] + [Pos(24060 + 50 * i, Y2, 3110) * Rot(180, 0, 0) for i in (0, 1)], 12)
    for i in (0, 1): climb('crank angle cable 12 mm', [(24440 - 40 * i, -74, 1965), (24440 - 40 * i, -150, 1962), (24330 - 30 * i, -620, 1905), (24080 - 20 * i, -1300, 2010), (23860 - 20 * i, -1640, 2230)], 12, 23790 - 26 * i, 2330, 2760, -1, [(23830 - 20 * i, -1700, 2930), (24060 + 50 * (1 - i), Y2, 3010), (24060 + 50 * (1 - i), Y2, 3116)], ('cable', GREY)[i], (0, -1, 0), (0, 0, 1), 820 + i)

# ------------------------------------------------------------------ boxes on the rails: emergency stop, isolator, sound signal; bundles tied to the knee rail between them
@memo
def around(a, b): return extrude(SlotOverall(a + 3, b + 3) - SlotOverall(a, b), 2.2, both=True) + box(-4, 4, b / 2 + .6, b / 2 + 7, -3.4, 3.4)
def rail_boxes(K):
    ods = (13, 10, 11, 9); R0 = pack(ods)[1]; BK = 'steel_painted_black'
    for lv, (y, z, xs, ty, tz) in enumerate(((-4330, 7000, (-1230, 5180, 11190), -2700, 6745), (-5030, 7000, (12700, 18420, 23960), -2700, 6745), (-4330, 3840, (-1230, 4380, 8700), -2050, 3420), (-4330, 3840, (17480, 23960), -2050, 3420))):
        yk = y + 14 + R0 + 1; at = [frame((x, y + 24, z + 785), (0, 1, 0), (-1, 0, 0)) for x in xs]                                      # Z toward the engine, Y up
        K.add('rail box plate', plate(150, 620, 5, 8), 'steel_galv', at); K.add('rail box clamp', pipe_solid([(0, -34, 18), (0, -34, -24), (0, 34, -24), (0, 34, 18)], 8, 20), 'steel_zinc', [a * Pos(sx * 45, h, 0) for a in at for sx in (1, -1) for h in (-245, 245)]); K.add('nut M8', hex_nut(8), 'steel_zinc', [a * Pos(sx * 45, h + sy * 34, 5) for a in at for sx in (1, -1) for h in (-245, 245) for sy in (1, -1)], fast=True)
        q = [a * Pos(0, 60, 5) for a in at]; e = jbox(K, 'emergency stop', q, 130, 150, 80, bottom=(13, 10, 11, 9, 14), mat='steel_painted_yellow', stand=4); K.add('emergency stop collar', tube(15, 26, 84, 94), BK, q); K.add('emergency stop button', rev([(0, 84), (12, 84), (12, 104), (31, 106), (32, 114), (26, 122), (0, 124)]), 'plastic_red', q); K.add('emergency stop plate text', pen('STOP', 20), BK, [a * Pos(0, 50, 84.5) for a in q], fast=True)
        b = [a * Pos(0, -120, 5) for a in at]; K.add('isolator box', soft(box(-50, 50, -45, 45, 0, 70), 6, lambda t: t.edges().filter_by(Axis.Z)), GREY, b); K.add('isolator plate', plate(70, 70, 3, 4), 'steel_painted_yellow', [a * Pos(0, 0, 70) for a in b]); K.add('isolator handle', cyl(24, 73, 82) + soft(box(-9, 9, -30, 30, 82, 100), 3), 'plastic_red', [a * Rot(0, 0, 0 if i % 2 else 90) for i, a in enumerate(b)])
        for i, a in enumerate(q):                                                               # one cable from the box down along the plate, through the floor, over to the tray
            p, d, od = P(a, e['b4'][0]), D(a, e['b4'][1]), 14; x = p[0]; zf = z - 8; K.add('floor bush', tube(od / 2 + 1, 26, -14, 10), 'brass', Pos(x + 30, y + 92, z)); up_ = 6812 if tz > 6000 else 3490
            cable(K, 'rail box cable 14 mm', [p, out_of(p, d, 60), (x + 34, y + 74, z + 420), (x + 30, y + 92, z + 60), (x + 30, y + 92, z - 40), (x + 20, y + 260, z - 200), (x, (y + ty) / 2, z - 170), (x, ty - 420, up_ + 30 if tz > 6000 else z - 190), (x, ty - 190, up_), (x + 130, ty - 70, tz + 40), (x + 360, ty - 20, tz + 10), (x + 600, ty - 20, tz - 8)], od, d, (1, 0, -.04), 'cable', None, .02, .01, 900 + 10 * lv + i)
        for i, (x0, x1) in enumerate(zip(xs, xs[1:])):                                          # the bundle: sags a little between ties, tied to the knee rail
            n = round((x1 - x0 - 700) / 640); S = [(x0 + 350 + (x1 - x0 - 700) * k / n, yk, z + 540 - 9 - 3 * ((k * 7) % 3)) for k in range(n + 1)]; ln = [0, 1, 2, 3]; F0, F1 = q[i], q[i + 1]
            hd = [[P(F0, e[f'b{j}'][0]), out_of(P(F0, e[f'b{j}'][0]), D(F0, e[f'b{j}'][1]), 60 + 14 * j)] for j in ln]; tl = [[out_of(P(F1, e[f'b{j}'][0]), D(F1, e[f'b{j}'][1]), 60 + 14 * j), P(F1, e[f'b{j}'][0])] for j in ln]
            bundle(K, 'rail bundle cable', S, ods, hd, tl, (0, 0, -1), (0, 0, 1), None, 30 + 7 * lv + i, .025, .008, ties=[]); K.add('cable tie', around(28 + 2 * R0 + 4, 2 * R0 + 6), 'rubber', [Pos(px, (y - 14 + yk + R0) / 2, pz + 3) * Rot(0, 90, 0) * Rot(0, 0, 90) for px, _, pz in S], fast=True)
@memo
def coil(r, od, n, seed=0):
    """Spare cable coiled up: n turns that do not lie quite on each other, hanging in the XY plane from (0, r)."""
    g = random.Random(seed); pt = []
    for i in range(n * 10 + 1): a = math.pi / 2 + math.tau * i / 10; q = r + g.uniform(-7, 7); pt.append((q * math.cos(a) * .94, q * math.sin(a) * (1.05 if math.sin(a) < 0 else 1), (i / 10 - n / 2) * od * .55 + g.uniform(-1, 1) * od * .25))
    return rope(Way(pt), od, .5)
def coils(K):
    """Spare lengths, coiled and tied, on hooks under the trays."""
    for v, (r, od, n) in enumerate(((150, 11, 4), (135, 14, 3), (165, 9, 5))):
        at = [Pos(CX[i] + 60 + 22, y, z) * Rot(90, 0, 90) for i, (y, z) in {0: ((-2494, 6530), (-1836, 3205), (-2494, 6530), (2906, 3735), (-2494, 6530)), 1: ((-1836, 3205), (-2494, 6530), (2906, 3735), (-1836, 3205)), 2: ((-2494, 6530), (2906, 3735), (-1836, 3205), (-2494, 6530))}[v] and [(i, q) for i, q in zip({0: (0, 1, 4, 5, 12), 1: (3, 6, 8, 11), 2: (10, 2, 13, 7)}[v], {0: ((-2494, 6530), (-1836, 3205), (-2494, 6530), (2906, 3735), (-2494, 6530)), 1: ((-1836, 3205), (-2494, 6530), (2906, 3735), (-1836, 3205)), 2: ((-2494, 6530), (2906, 3735), (-1836, 3205), (-2494, 6530))}[v])]]
        K.add('coil of spare cable', coil(r, od, n, v), ('cable', WHITE, GREY)[v], at); K.add('cable tie', around(od * n * .8 + 10, 34), 'rubber', [a * Rot(0, 0, t) * Pos(r * .985, 0, 0) * Rot(90, 0, 0) for a in at for t in (20, 140, 262)], fast=True); K.add('coil hook', pipe_solid([(0, r + 8, 40), (0, r + 8, -26), (0, r + 60, -26)], 7, 12), 'steel_zinc', at)

def build(K):
    cabinets(K); cabinet_cables(K); mist(K); risers(K); trunk_cables(K); neighbours(K); rail_boxes(K); coils(K)
    # ---- trays
    z1, y2, z2, yd, zd, z3, up = 6745, -2050, 3420, -2720, 2600, 3950, (0, 0, 1); a, b = -840, 23590; g = (10920, 11830)
    a, b, g = -420, 23170, (11340, 12250)
    F, l = tray(K, [((a, -2700, z1), (g[0], -2700, z1), up), ((g[0], -2700, z1), (g[1], -2700, z1), up), ((g[1], -2700, z1), (b, -2700, z1), up)], seed=1); end_box(K, F[0] * Rot(0, 180, 0), 6992, n=1); end_box(K, F[-1] * Pos(0, 0, l[-1]), 6992, n=2); hangers(K, [x + 60 for x in CX] + [11500], -2700, z1, 6992)
    F, l = tray(K, [((a, y2, z2), (9240, y2, z2), up), ((9430, -2190, 3200), (9620, -2560, 2820), up), ((9850, yd, zd), (16500, yd, zd), up), ((16780, -2560, 2820), (16970, -2190, 3200), up), ((17160, y2, z2), (b, y2, z2), up)], seed=2); end_box(K, F[0] * Rot(0, 180, 0), 3832, n=3); end_box(K, F[-1] * Pos(0, 0, l[-1]), 3832, n=4); hangers(K, [x + 60 for x in CX if x < 9000 or x > 17000], y2, z2, 3832)
    F, l = tray(K, [((a, 2700, z3), (g[0], 2700, z3), up), ((g[0], 2700, z3), (g[1], 2700, z3), up), ((g[1], 2700, z3), (b, 2700, z3), up)], seed=4); end_box(K, F[0] * Rot(0, 180, 0), 4222, n=7); end_box(K, F[-1] * Pos(0, 0, l[-1]), 4222, n=8); hangers(K, [x + 60 for x in CX] + [11500], 2700, z3, 4222)
    for x in (9960, 10800, 13500, 15190, 16420):                                               # long arms from the frame carry the tray under the supply unit
        f = wall(x, zd - 64); r = -yd + 190 - L.col_y(zd - 64); K.add('tray arm wall plate', plate(160, 220, 14, 8), 'steel_painted_green', f); K.add('tray arm', Pos(x, -L.col_y(zd - 64) - 8, zd - 38) * (box(-35, 35, -r, 0, -60, 0) - box(-31, 31, -r - 1, 0, -56, -4)), 'steel_painted_green'); K.bolts([f * Pos(sx * 60, sy * 85, 14) for sx in (1, -1) for sy in (1, -1)], 16, 16, False, name='tray arm')
    # ---- one sensor box above every crankcase door, a cable that runs from box to box
    for s in (-1, 1):
        at = [wall(x, 2330, s) for x in CX]; e = jbox(K, 'door sensor', at, 120, 86, 64, left=(14,), right=(14,), bottom=(9,), stand=34); K.add('sensor socket', hexa(36, 14, 20) + cyl(13, 0, 22), 'steel_zinc', at)
        for i, (a, b) in enumerate(zip(CX, CX[1:])):
            r, l = ('r0', 'l0') if s < 0 else ('l0', 'r0'); p, d = end(at[i], e[r]); q, c = end(at[i + 1], e[l]); n = 3 if b - a < 2000 else 5; cl = [wall(a + (b - a) * (k + 1) / (n + 1), 2395 + 6 * ((k * i) % 3), s) for k in range(n)]
            pclips(K, cl, 14); cable(K, 'door sensor cable', [p, out_of(p, d, 70)] + [P(c1, (0, 0, 8.5)) for c1 in cl] + [out_of(q, c, 70), q], 14, d, tuple(-U(c)), sag=.02, wander=.006, seed=i + 20)
SHOTS = {'rail': dict(eye=(-300, -2950, 8300), at=(-1300, -4330, 7600), fov=50), 'side': dict(eye=(-1500, -6500, 5000), at=(4200, -1500, 5200), fov=50), 'gear': dict(eye=(9300, -4700, 5700), at=(12600, -2000, 5300), fov=55), 'close': dict(eye=(-1500, -4300, 8250), at=(600, -2700, 7250), fov=46), 'cut': dict(eye=(150, -4500, 7600), at=(0, -2700, 7330), fov=36, ratio=.75, cut=(-800, 800, -2900, -2786, 6990, 7760)),
         'under': dict(eye=(-900, -4000, 5400), at=(1300, -1900, 6300), fov=55), 'doors': dict(eye=(-700, -4300, 1900), at=(1500, -1700, 2900), fov=48), 'mist': dict(eye=(7600, -3900, 5000), at=(9000, -1500, 3850), fov=45), 'gap': dict(eye=(900, -3500, 7700), at=(870, -2700, 7300), fov=40)}
