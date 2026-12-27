"""Four turbochargers, axial turbine and radial compressor on one shaft, in the order the maker draws them: gas in at the outer end, nozzle, blades, gas out in the middle, bearing pedestal, compressor, silencer.
Shapes are read off the section and pedestal drawings of an MET83SEII (FD11 PDF 162 to 167, outline PDF 5 and 6): points (u, v) below are picture units of that section, 2.11 mm each, zero at the outlet's middle and the shaft line. Eleven full and eleven splitter blades: engine.json.
Assumed: 40 turbine blades, 24 nozzle vanes, 23 diffuser vanes, blade angles, all screws, sheet and pipe sizes, silencer slats, seat plates, instruments and their pipes."""
import random
from cad.dense.kit import *
P = L.PORTS; YA, ZA = P['turbo_axis']['y'], P['turbo_axis']['z']; S = 2.11; UO, V0 = 707.0, 603.0
XI, XO = P['turbine_inlet']['p'][0], P['turbine_outlet']['p'][0]; PO = P['turbine_outlet']['p']; ZO = ZA + math.hypot(PO[1] - YA, PO[2] - ZA)      # the gas outlet is drawn upright and then leaned outboard with TL
XA = P['air_down']['p'][0]
AX = Location(Plane(origin=(0, YA, ZA), x_dir=(0, 0, 1), z_dir=(1, 0, 0)))        # local z along the shaft, local x up; angles: 0 up, 90 engine side, 180 down, 270 outboard
NK = frame(P['turbine_inlet']['p'], tuple(-a for a in P['turbine_inlet']['axis']), (1, 0, 0))      # on the gas inlet's port, looking up into the gas
TL = AX * Rot(0, 0, -math.degrees(math.atan2(PO[1] - YA, PO[2] - ZA))) * AX.inverse()              # 30 degrees outboard
rnd = random.Random(83)
def X(u): return XO + (u - UO) * S
def R(v): return abs(v - V0) * S
def turn(*it, arc=360):
    """Turned part from a closed outline in picture units; a list inside is a smooth curve through its points."""
    e, cur, first = [], None, None; q = lambda p: Vector(R(p[1]), 0, X(p[0]))
    for i in it:
        pts = [q(p) for p in i] if isinstance(i, list) else [q(i)]
        if cur is None: first = pts[0]
        elif (pts[0] - cur).length > .02: e.append(Line(cur, pts[0]))
        if len(pts) > 1: e.append(Spline(*pts))
        cur = pts[-1]
    if (cur - first).length > .02: e.append(Line(cur, first))
    return revolve(make_face(e), Axis.Z, arc)
def ringu(u0, u1, v0, v1): return tube(R(v0), R(v1), X(u0), X(u1))
def bc(n, r, x, s=1, start=0, skip=(), turnit=True):
    """Places on a bolt circle round the shaft at x, looking to +x (s = 1) or -x."""
    return [AX * Rot(0, 0, start + 360 * i / n) * Pos(r, 0, x) * (Rot(0, 0, rnd.uniform(0, 60) if turnit else 0) if s > 0 else Rot(180, 0, 0) * Rot(0, 0, rnd.uniform(0, 60) if turnit else 0)) for i in range(n) if i not in skip]
def polar(a, r, x):
    """World point at angle a (0 up, 90 engine side), radius r, x."""
    q = math.radians(a); return (x, YA - r * math.sin(q), ZA + r * math.cos(q))
def rrect(x0, x1, y0, y1, r, z): return Pos((x0 + x1) / 2, (y0 + y1) / 2, z) * RectangleRounded(x1 - x0, y1 - y0, r)

# ------------------------------------------------------------------ blades
def foil(c, b0, b1, tm, te, n=9):
    """Aerofoil outline on a curved mean line: axial length c, angles from axial at nose and tail, greatest thickness tm, tail te. Points (a, t), upper then lower."""
    m0, m1 = math.tan(math.radians(b0)), math.tan(math.radians(b1)); up, lo = [], []
    for i in range(n):
        q = (1 - math.cos(math.pi * i / (n - 1))) / 2; a = q * c; y = m0 * a + (m1 - m0) * a * a / (2 * c); s = m0 + (m1 - m0) * q; k = 1 / math.hypot(1, s)
        h = .5 * (tm * 2.6 * (math.sqrt(q) * (1 - q) ** .9) * .95 + te * q); up.append((a - s * k * h, y + k * h)); lo.append((a + s * k * h, y - k * h))
    return up, lo
def foil_face(c, b0, b1, tm, te, z, a0=None, mid=True):
    up, lo = foil(c, b0, b1, tm, te); ym = np.mean([p[1] for p in up + lo]) if mid else 0; a0 = -c / 2 if a0 is None else a0; w = lambda p: Vector(p[0] + a0, -(p[1] - ym), z)
    return Wire([Spline(*[w(p) for p in up]), Line(w(up[-1]), w(lo[-1])), Spline(*[w(p) for p in reversed(lo)])])
BF = Location(Plane(origin=(0, 0, 0), x_dir=(0, 0, 1), z_dir=(1, 0, 0)))          # blade frame: x along the shaft, z outward
NT, NN, ND = 40, 24, 23
RD, RH, RT = 300.0, R(747), R(816) - 1.6                                         # disc rim, blade foot, blade tip
TREE = [(302, 10.5), (297, 10.5), (293.5, 14.5), (289.5, 14.5), (285, 8.8), (281.5, 8.8), (278, 11.8), (274.5, 11.8), (270.5, 6.4), (267.5, 6.4), (265, 8.4), (262.5, 7)]
def tree(g=0, top=302): p = [(max(r, 0) if i else top, w + g) for i, (r, w) in enumerate(TREE)]; p[-1] = (p[-1][0] - g, p[-1][1]); return p
def fir(l, g=0, top=302):
    """Fir tree root lying along the shaft, middle at zero, in the blade frame."""
    q = tree(g, top); o = [(w, r) for r, w in q] + [(-w, r) for r, w in reversed(q)]; return extrude(make_face(Polyline(*[(-l / 2, a, b) for a, b in o], close=True)), amount=l, dir=(1, 0, 0))
def turbine_blade():
    s = Solid.make_loft([foil_face(84 - 32 * k, 42 - 60 * k, -58 - 9 * k, 17 - 11.5 * k, 2.6 - 1.2 * k, RH - 3 + (RT - RH + 9) * k) for k in (0, .25, .5, .75, 1)], False) & Rot(0, 90, 0) * cyl(RT, -80, 80)
    plat = Rot(0, 90, 0) * Rot(0, 0, 180 - 360 / NT / 2 + .06) * Pos(0, 0, -47.5) * revolve(make_face(Polyline((RD + .4, 0, 0), (RH, 0, 0), (RH, 0, 95), (RD + .4, 0, 95), close=True)), Axis.Z, 360 / NT - .12)
    return fir(95) + plat + s
def nozzle_vane():
    return Solid.make_loft([foil_face(100, 0, 66 + 3 * k, 24, 2.4, R(740) + (R(822) - R(740)) * k) for k in (0, 1)], True) & Rot(0, 90, 0) * tube(R(747) + .05, R(816) - .05, -80, 80)
def diffuser_vane():
    up, lo = foil(1, 0, 0, .1, .012, 7); r0, r1 = R(857), R(935)
    def w(p):
        r = r0 + (r1 - r0) * p[0]; a = 1.35 * math.log(r / r0) * 1.25 - .0 + p[1] * (r1 - r0) / r * 1.9; return Vector(r * math.cos(a), r * math.sin(a), 0)
    return extrude(make_face([Spline(*[w(p) for p in up]), Line(w(up[-1]), w(lo[-1])), Spline(*[w(p) for p in reversed(lo)])]), X(1070) - X(1046.4))
HUB = [(1190, 662), (1160, 668), (1130, 681), (1100, 699), (1080, 718), (1065, 740), (1055, 765), (1049, 795), (1046.6, 823)]
SHR = [(1190, 760), (1170, 760), (1150, 760), (1120, 766.5), (1095, 783), (1080, 803), (1071.5, 823)]
def path(pts, n):
    """n even stations along a smooth curve: arrays of radius, x."""
    s = Spline(*[Vector(R(v) - (.8 if pts is SHR else 0), 0, X(u)) for u, v in pts]); p = [s @ (i / (n - 1)) for i in range(n)]; return np.array([q.X for q in p]), np.array([q.Z for q in p])
def compressor_blades(n=25, part=0):
    """One blade by laying flat cuts along the flow from hub to rim: bent back at the rim, screwed forward at the inlet. part: share of the length left out at the nose (splitter)."""
    (rh, xh), (rs, xs) = path(HUB, n), path(SHR, n); m = np.linspace(0, 1, n)
    def wrap(r, x, b0, bm): b = np.radians(np.interp(m, [0, .45, .8, 1], [b0, bm, 30, 38])); ds = np.hypot(np.diff(r), np.diff(x)); dt = .5 * (np.tan(b[1:]) / r[1:] + np.tan(b[:-1]) / r[:-1]) * ds; return np.concatenate([[0], np.cumsum(dt)])[-1] - np.concatenate([[0], np.cumsum(dt)])
    ts, th = wrap(rs, xs, 60, 34), wrap(rh, xh, 34, 12); th = th * (ts[0] + .10) / th[0]           # both edges nearly radial
    H = np.stack([rh * np.cos(th), rh * np.sin(th), xh], 1); T = np.stack([rs * np.cos(ts), rs * np.sin(ts), xs], 1); M = (H + T) / 2; dM = np.gradient(M, axis=0); out = []
    for i in range(int(part * (n - 1)), n, 2):
        sp = T[i] - H[i]; l = np.linalg.norm(sp); q = np.cross(dM[i], sp); q /= np.linalg.norm(q); f = min(1, .35 + 2.5 * (m[i] - part)); a, b = 13 * f, 4.2 * f; h = H[i] - sp / l * 7
        out.append(Polyline(*[Vector(*p) for p in (h - q * a / 2, h + q * a / 2, T[i] + q * b / 2, T[i] - q * b / 2)], close=True))
    return Solid.make_loft([Wire(w.edges()) if not isinstance(w, Wire) else w for w in out], False)

def rotor(K):
    A = lambda n, s, m, at=None, **k: K.add(n, s, m, at or AX, 'turbo', 'rotor', **k)
    teeth_l = [p for i in range(5) for p in ((578.5, 698 + 5.4 * i), (573.5, 701 + 5.4 * i))]; teeth_r = [p for i in range(5) for p in ((623.5, 722 - 5.4 * i), (619, 719 - 5.4 * i))]
    rim = V0 + RD / S; c = X(598.5)
    body = turn((525, 603), (525, 631), (559, 631), (559, 646), [(559, 646), (564, 652), (571, 675), (574, 694)], *teeth_l, (576, 726), (576, rim), (621, rim), (621, 726), *teeth_r, (620, 694), [(620, 694), (622, 675), (628, 652), (634, 642)], (668, 641.5), (668, 637.5), (678, 637.5), (678, 633), (948, 633), (948, 625), (1022, 625), (1030, 621), (1140, 621), (1144, 619.5), (1184, 619.5), (1184, 618), (1222, 618), (1224, 616), (1224, 603))
    slot = Pos(0, 0, c) * BF * (fir(120, .15, 306) + box(-60, 60, -5.3, 5.3, 259.3, 264)); body = body - [Rot(0, 0, 360 * i / NT) * slot for i in range(NT)]
    body -= Pos(0, 0, X(525)) * (cyl(17, -1, 62) + Pos(0, 0, 62) * Cone(17, 2, 12, align=(Align.CENTER, Align.CENTER, Align.MIN))); body -= Pos(0, 0, X(1224)) * cyl(8.5, -60, 1)
    A('rotor shaft with turbine disc', body, 'steel_turned')
    A('turbine blade', turbine_blade(), 'nimonic', [AX * Rot(0, 0, 360 * i / NT) * Pos(0, 0, c) * BF for i in range(NT)], fine=.35)
    A('blade stopper', box(-46, 46, -5, 5, 259.5, 262) + box(46, 48.5, -5, 5, 259.5, 270), 'stainless', [AX * Rot(0, 0, 360 * i / NT) * Pos(0, 0, c) * BF for i in range(NT)])
    hub = turn((1186, 621.4), (1186, 647), (1200, 647), (1200, 660.5), [(1200, 660.5)] + HUB, (1040.5, 823), [(1040.5, 823), (1038.5, 800), (1037, 760), (1033.5, 700), (1026, 665), (1018, 647)], (1012.5, 641), (1012.5, 621.4))
    full, half = compressor_blades(), compressor_blades(part=.34); A('compressor wheel', Compound([hub] + [Rot(0, 0, 360 * i / 11) * full for i in range(11)] + [Rot(0, 0, 360 * (i + .5) / 11) * half for i in range(11)]), 'aluminium', fine=.5)
    A('thrust collar', ringu(955, 975, 625.1, 655), 'steel_ground'); A('claw sleeve', turn((975.2, 625.1), (975.2, 637), (985, 637), (985, 635.5), (1008, 635.5), (1008, 632), (1012.4, 632), (1012.4, 625.1)) + [Rot(0, 0, 45 * i) * Pos(R(630), 0, X(1015)) * Box(14, 16, 14) for i in range(0, 8, 2)], 'steel_ground')
    A('wheel washer', ringu(1186.2, 1195, 619.7, 646), 'steel_turned'); A('wheel lock nut', Pos(0, 0, X(1195.1)) * ring_nut(R(618) * 2, R(637), 44, 8), 'steel_bright')
    A('wheel end cap', turn((1200.2, 652), (1200.2, 660.5), [(1200.2, 660.5), (1218, 656), (1234, 645), (1244, 630), (1249, 608)], (1249, 603), (1240, 603), (1240, 610), [(1240, 610), (1236, 626), (1226, 640), (1212, 649)], (1212, 652)) - cyl(9, X(1230), X(1260)), 'aluminium'); A('end cap bolt M16', hex_bolt(16, 110), 'steel_bright', AX * Pos(0, 0, X(1250)), fast=True); A('tongued washer', washer(16, 2.4), 'stainless', AX * Pos(0, 0, X(1249)), fast=True)
    A('balance screw', cap_bolt(10, 14), 'steel_bright', [AX * Rot(0, 0, a) * Pos(R(640), 0, X(525) + 72.5) * Rot(180, 0, 0) for a in (0, 90, 180, 270)] , fast=True)

def bearings(K):
    A = lambda n, s, m, at=None, **k: K.add(n, s, m, at or AX, 'turbo', **k)
    jb = lambda u0, u1: turn((u0, 633.4), (u0, 644.6), (u0 + 14, 644.6), (u0 + 14, 642.5), (u1 - 14, 642.5), (u1 - 14, 644.6), (u1, 644.6), (u1, 633.4)) - [Rot(0, 0, 45 + 90 * i) * Pos(R(638), 0, X((u0 + u1) / 2)) * Rot(0, 90, 0) * Cylinder(5, 60) for i in range(4)] - [Rot(0, 0, 90 * i) * Pos(R(633.4), 0, X((u0 + u1) / 2)) * Box(5, 16, (u1 - u0) * S - 16) for i in range(4)]
    A('journal bearing, turbine side', jb(681, 718), 'bronze'); A('journal bearing, compressor side', jb(909, 944), 'bronze'); A('bearing lock pin', cyl(6, -4, 34), 'steel_ground', [AX * Rot(0, 0, 180) * Pos(R(641), 0, X(u)) * Rot(180 if s < 0 else 0, 0, 0) for u, s in ((716, -1), (911, 1))], fast=True)
    def thrust(u0, u1, v0, v1, n, side):
        s = ringu(u0, u1, v0, v1); f = u1 if side > 0 else u0
        return s - [Rot(0, 0, 360 * i / n) * Pos((R(v0) + R(min(v1, 656))) / 2, 0, X(f)) * Box(R(min(v1, 656)) - R(v0) - 8, 7, 9) for i in range(n)]
    A('thrust bearing, compressor side', thrust(975.4, 988, 637.4, 684, 12, -1) - [Rot(0, 0, 60 * i) * Pos(R(671), 0, 0) * cyl(8.5, X(970), X(995)) for i in range(6)], 'bronze'); A('thrust bearing, turbine side', thrust(946, 954.8, 634, 674, 8, 1) - [Rot(0, 0, 30 + 60 * i) * Pos(R(665), 0, 0) * cyl(8.5, X(940), X(960)) for i in range(6)], 'bronze')
    K.bolts(bc(6, R(671), X(975.4), -1), 16, 34, False, 'turbo', name='thrust bearing'); K.bolts(bc(6, R(665), X(954.8), 1, 30), 16, 30, False, 'turbo', name='thrust bearing')
    A('bearing support', turn((989, 686.8), (989, 660), (997, 660), (997, 644), (1008, 644), [(1008, 644), (1015, 646), (1021, 662), (1028, 700), (1031, 745), (1032, 779)], (1020.4, 779), (1020.4, 733), (1013.4, 729.5), (1013.4, 686.8)), 'cast_iron')
    K.bolts(bc(8, R(715), X(1028.5), 1, 22.5), 16, 34, False, 'turbo', name='bearing support'); A('bearing support O ring', Pos(0, 0, X(1002)) * Torus(R(686), 3), 'rubber')
    lab = [p for i in range(7) for p in ((1035, 785.5 + 5.3 * i), (1037.6, 787 + 5.3 * i), (1035, 788.5 + 5.3 * i))]; A('air labyrinth', turn((1027.4, 783), (1033, 783), *lab, (1035, 823), (1027.4, 823)), 'aluminium'); A('air labyrinth screw M10', cap_bolt(10, 30), 'steel_bright', [q * Pos(0, 0, -9) for q in bc(8, R(821), X(1035), 1)], fast=True)
    ol = [p for i in range(4) for p in ((998 + 2.4 * i, 640), (998.8 + 2.4 * i, 636.2), (999.6 + 2.4 * i, 640))]; A('oil labyrinth, compressor side', turn((996.8, 643.9), (996.8, 640), *ol, (1007.8, 640), (1007.8, 643.9)), 'bronze')
    ot = [p for i in range(6) for p in ((640 + 4.4 * i, 646), (641 + 4.4 * i, 642.3), (642 + 4.4 * i, 646))]; A('oil labyrinth, turbine side', turn((638, 657), (638, 646), *ot, (668.5, 646), (668.5, 638.6), (677.5, 638.6), (677.5, 657.6), (646, 657.6), (646, 657)), 'bronze'); A('oil labyrinth O ring', Pos(0, 0, X(652)) * Torus(R(658), 3.5), 'rubber')
    gl = [p for i in range(5) for p in ((627.5, 725 - 5.4 * i), (624.6, 723.5 - 5.4 * i), (627.5, 722 - 5.4 * i))]; A('gas labyrinth', turn((645, 662), (645, 727.5), (627.5, 727.5), *gl, (629, 692), (637, 690), (637, 662)), 'cast_iron'); A('gas seal ring', turn((636.5, 728), (636.5, 722), (640, 722), (640, 728)) - Pos(R(725), 0, X(638)) * Box(30, 5, 30), 'cast_iron')
    at = bc(6, R(677), X(636.6), -1, 15); K.bolts(at, 16, 34, False, 'turbo', name='gas labyrinth')
    w = [polar(15 + 60 * i, R(677), X(631)) for i in range(6)]
    for i in (0, 2, 4): A('locking wire', bar(w[i], w[i + 1], 1.3), 'stainless', Location(), fast=True)

def pedestal(K):
    A = lambda n, s, m, at=None, **k: K.add(n, s, m, at or Location(), 'turbo', **k); G = 'cast_painted_grey'
    s = AX * turn((645.4, 658), (645.4, 692), (655, 693), (712, 693), [(712, 693), (735, 703), (770, 717), (800, 730), (820, 745), (850, 775), (880, 800), (920, 840), (950, 868), (968, 895), (978, 925), (981, 958)], (976, 962), (976, 1030), (1046.4, 1030), (1046.4, 823.4), (1027, 823.4), (1027, 782.6), (1020, 779.4), (1020, 733), (1013, 729.8), (1013, 687), (988.4, 687), (988.4, 685), (955.4, 685), (955.4, 675), (945.6, 675), (945.6, 645), (907, 645), (907, 688), (992, 749), (1001, 775), (1007, 805), (1018, 840), (1031, 872), (1037, 902), (1037, 1018), (986, 1018), (986, 960), [(986, 960), (983, 925), (972, 890), (955, 862), (925, 835), (885, 795), (855, 768), (822, 740), (800, 722), (770, 709), (735, 700)], (720, 697), (720, 645), (678, 645), (678, 658))
    x0, x1 = X(976), X(1046.4); xi0, xi1 = X(986), X(1037); web = lambda y0, y1, z0, z1: box(xi0 - 8, xi1 + 8, y0, y1, z0, z1)
    # sump below, head tank above on the outboard side, webs between (section B-B of the maker's sheet)
    s += box(x0, x1, YA - 766, YA + 766, ZA - 1068, ZA - 647) - AX * cyl(R(1010), -2000, 2000); s += box(x0, x1, YA - 117, YA + 900, ZA + 383, ZA + 985)
    s -= box(xi0, xi1, YA - 740, YA + 740, ZA - 1046, ZA - 560) ; s -= box(xi0, xi1, YA + 92, YA + 874, ZA + 409, ZA + 990); s -= box(xi0, xi1, YA - 91, YA + 66, ZA + 330, ZA + 990)
    ribs = [AX * Rot(0, 0, a) * box(R(790), R(1022), -11, 11, xi0 - 6, xi1 + 6) for a in (45, 90, 127, 233, 270)]
    s = s + ribs
    for y in (-1, 1):
        s += box(X(903), X(1068), YA + y * 500, YA + y * 870, 7000, 7056); s += [lift([(YA + y * a, 7050), (YA + y * (a + 26), 7050), (YA + y * (a + 26), 7060), (YA + y * a, 7060)], x0, x1) for a in (510,)]
        for a in (520, 730): s += extrude(make_face(Polyline((X(908), YA + y * a, 7050), (X(982), YA + y * a, 7050), (X(982), YA + y * a, 7330), (X(960), YA + y * a, 7330), close=True)), amount=22, dir=(0, 1, 0)); s += box(X(1040), X(1066), YA + y * a, YA + y * a + 22, 7050, 7120)
    s += box(X(962), X(1058), YA - 145, YA + 928, ZA + 962, ZA + 1002) - box(xi0, xi1, YA + 92, YA + 874, ZA + 900, ZA + 1010) - box(xi0, xi1, YA - 91, YA + 66, ZA + 900, ZA + 1010)
    n = 24; hol = [q * Cylinder(18, 700) for q in bc(n, R(1011), X(1010), 1, 7.5, turnit=False)]; s -= hol
    s -= [Pos(X(929), YA + y * a, 7030) * Cylinder(17.5, 90) for y in (1, -1) for a in (560, 810)] + [Pos(X(1052), YA + y * a, 7030) * Cylinder(17.5, 90) for y in (1, -1) for a in (560, 810)]
    A('bearing pedestal', s, G)
    A('turbocharger foot bolt', hex_bolt(33, 78), 'steel_bright', [Pos(X(u), YA + y * a, 7061.5) for u in (929, 1052) for y in (1, -1) for a in (560, 810)], fast=True); A('foot bolt washer', washer(33), 'steel_bright', [Pos(X(u), YA + y * a, 7056) for u in (929, 1052) for y in (1, -1) for a in (560, 810)], fast=True)
    for y in (-1, 1):
        A('pedestal seat plate', box(X(903) - 20, X(1068) + 16, YA + y * 480, YA + y * 890, 6950, 6985), 'steel_painted_green'); A('pedestal chock', box(X(910), X(1062), YA + y * 505, YA + y * 865, 6985, 7000), 'steel_turned')
        A('oil sump side flange', box(X(966), X(1056), YA + y * 767, YA + y * 787, ZA - 1066, ZA - 650), G); A('oil sump gasket', box(X(970), X(1052), YA + y * 766, YA + y * 767, ZA - 1062, ZA - 654), 'gasket')
        K.bolts([frame((X(u), YA + y * 787, ZA - 1066 + 27 + 90.5 * i), (0, y, 0)) for u in (970.5, 1051.5) for i in range(5)] , 16, 40, False, 'turbo', name='sump flange')
    A('head tank cover', plate(X(1058) - X(962), 1073, 20, 10, [(X(1011.5) + 3 - (X(962) + X(1058)) / 2, -403.5, 86.1), (X(1011.5) + 3 - (X(962) + X(1058)) / 2, 368.5, 52)]), G, Pos((X(962) + X(1058)) / 2, YA + 391.5, ZA + 1004)); A('head tank gasket', plate(X(1057) - X(963), 1068, 2, 10, window=(150, 1000, 8)), 'gasket', Pos((X(962) + X(1058)) / 2, YA + 391.5, ZA + 1002))
    K.bolts([Pos(X(u), YA - 122 + 1027 * i / 9, ZA + 1024) for u in (969.5, 1050.5) for i in range(10)], 16, 34, False, 'turbo', name='head tank')

def turbine_casings(K):
    A = lambda n, s, m, at=None, **k: K.add(n, s, m, at or Location(), 'turbo', **k); C = 'cast_iron'
    hubw = [(627, 745), (660, 747), (700, 757), (740, 769), (780, 782), (810, 800), (840, 830), (860, 865), (869, 900)]
    zt, yo = ZA + 897, 665; hub_in = [(869, 900), (864, 930), (850, 946), (835, 951)]
    s = AX * turn((550, 884), (550, 950), (573, 950), (573, 908), (600, 908), (672, 925), (690, 950), (750, 961), (850, 962), (868, 980), (935, 981), (960, 990), (960, 1030), (975.6, 1030), (975.6, 971), (885, 971), [(885, 971), (880, 935), (878, 900), (867, 858), (846, 820), (816, 790), (786, 772), (746, 758), (700, 746), (662, 732)], (637, 731), (627, 735), (627, 745), (577, 884))
    void = AX * turn((577, 884), (577, 897), (610, 897), (682, 914), (703, 942), (750, 950), hub_in[::-1], hubw[::-1], (560, 745), (560, 884))
    out = TL * extrude(rrect(X(563), X(852), YA - yo - 16, YA + yo + 16, 90, ZA + 90), zt - ZA - 90) - AX * cyl(600, X(500), X(900)); vo = TL * extrude(rrect(X(577), X(838), YA - yo, YA + yo, 76, ZA + 108), 900) - AX * cyl(606, X(500), X(900))
    boss = AX * Rot(0, 0, 180) * Pos(R(951) + 46, 0, X(709)) * Rot(0, 90, 0)
    s = s + out + TL * extrude(rrect(X(542), X(877), YA - yo - 82, YA + yo + 82, 130, zt - 32), 32) + boss * Cylinder(62, 110) - void - vo - boss * Cylinder(40, 200)
    A('gas outlet casing', s, C)
    # nozzle ring, guide behind the blades, inner horn, outer casing with its neck
    A('nozzle ring, inner', turn((517.5, 662), (517.5, 747), (574.5, 747), (574.5, 742), (541, 741), (532.5, 733), (532.5, 662)), 'stainless', AX); A('nozzle ring, outer', ringu(523, 574.5, 816, 821), 'stainless', AX)
    A('nozzle vane', nozzle_vane(), 'nimonic', [AX * Rot(0, 0, 360 * i / NN) * Pos(0, 0, X(549)) * BF for i in range(NN)], fine=.5)
    A('gas outlet guide', turn((537, 846), (537, 890), (550, 890), (550, 862), (559, 859), (562, 854), (612, 854), (641, 828), [(641, 828), (660, 832), (682, 842), (702, 855)], (703, 874), (709.5, 874), (709.5, 851), [(709.5, 851), (688, 836), (662, 823), (636, 816.6), (612, 816)], (575, 816), (575, 823), (617, 823.4), (622, 830), (606, 846)), C, AX)
    K.bolts(bc(20, R(877), X(537), -1, 9), 16, 34, False, 'turbo', name='gas outlet guide', mat='stainless')
    gasin = [(133, 945), (140, 932), (151, 910), (166, 885), (190, 858), (222, 834), (260, 812), (300, 792), (350, 772), (400, 758), (440, 750.5), (478, 747.6)]; back = [(470, 731), (440, 741), (400, 750), (350, 764), (300, 783), (258, 804), (215, 829), (184, 852), (158, 881), (143, 907), (130, 934)]
    A('gas inlet inner casing', turn((94, 935), (94, 972.6), (106.8, 972.6), (106.8, 945.4), (133, 945), gasin, (517.2, 747.6), (517.2, 700), (505, 700), (505, 725), (478, 728), back), C, AX)
    A('gas inlet guide ring', turn((457.6, 950.5), (450, 951), (440, 949), [(440, 949), (443, 895), (458, 851), (480, 829), (500, 820.4)], (522.6, 818.4), (522.6, 826), (500, 828), [(500, 828), (484, 836), (466, 856), (452, 898), (449, 943)], (450, 945), (457.6, 945)), C, AX)
    nk = NK
    s = AX * turn((107, 945.6), (107, 974), (128, 974), (140, 962), (455, 960), (470, 960), (470, 944), (493, 905), (527, 912), (535.4, 920), (535.4, 948), (549.8, 948), (549.8, 898), (488, 898), (458, 951), (125, 953), (125, 945.6))
    s = (s + nk * cyl(360, -900, -30) + nk * cyl(450, -36, 0)) - AX * cyl(R(951.6), X(126), X(457)) - AX * cyl(R(945.6), X(100), X(130)) - nk * cyl(344, -1000, 10); A('gas inlet outer casing', s - [nk * q * Cylinder(16.5, 100) for q in ring(24, 412, 7.5)], C)      # the bolts in this flange are drawn by exhaust
    A('gas inlet end ring', turn((84, 938), (84, 974), (93.8, 974), (93.8, 938)) - [Rot(0, 0, 360 * i / 24 + 7.5) * Pos(R(959), 0, X(84)) * Cylinder(11, 100) for i in range(24)], 'steel_painted_grey', AX)
    at = bc(24, R(959), X(84), -1, 7.5); K.studs(at, 20, 22, 'turbo', name='gas inlet end', mat='steel_black')
    K.bolts(bc(28, R(935), X(535.4), -1, 6.43), 20, 62, False, 'turbo', name='gas inlet flange', mat='steel_black')
    A('blind cover', tube(0, R(725), X(480), X(489.6)), 'steel_painted_grey', AX); A('blind cover gasket', ringu(489.6, 491.5, 700, 725), 'gasket', AX); A('blind cover spacer ring', turn((491.5, 690), (491.5, 725), (504.8, 725), (504.8, 690)), C, AX); K.bolts(bc(12, R(707), X(480), -1, 15), 16, 60, False, 'turbo', name='blind cover')
    A('blind cover handle', pipe_solid([(0, -70, 0), (0, -70, 62), (0, 70, 62), (0, 70, 0)], 18, 26), 'steel_painted_grey', AX * Pos(0, 0, X(480)) * Rot(180, 0, 0))
    A('nozzle bolt M16', hex_bolt(16, 46), 'stainless', bc(12, R(722), X(532.5), 1, 5), fast=True)
    K.bolts(bc(24, R(1011), X(960), -1, 7.5), 30, 160, False, 'turbo', name='pedestal joint', mat='steel_black')
    A('support plate, turbine side', box(X(573.05), X(580.5), YA - 640, YA + 640, 7045, ZA - 330) - AX * cyl(R(912), X(540), X(600)) + box(X(497), X(580.5), YA - 640, YA + 640, 7000, 7045) - [Pos(X(534), YA + y, 7000) * Cylinder(17.5, 200) for y in (-540, -200, 200, 540)] + [extrude(make_face(Polyline((X(573), YA + y, 7044), (X(505), YA + y, 7044), (X(573), YA + y, 7190), close=True)), amount=14, dir=(0, 1, 0)) for y in (-600, -380, -20, 360, 586)], 'steel_painted_grey')
    A('turbine seat plate', box(X(497) - 20, X(580) + 30, YA - 670, YA + 670, 6950, 6985), 'steel_painted_green'); A('turbine side chock', box(X(503), X(577), YA + 0, YA + 280, 6985, 7000), 'steel_turned', [Pos(0, y, 0) for y in (-630, -290, 60, 350)])
    A('turbocharger foot bolt', hex_bolt(33, 78), 'steel_bright', [Pos(X(534), YA + y, 7050.5) for y in (-540, -200, 200, 540)], fast=True); A('foot bolt washer', washer(33), 'steel_bright', [Pos(X(534), YA + y, 7045) for y in (-540, -200, 200, 540)], fast=True)
    return zt, yo

def uptake(K, zt, yo):
    """Long flange on the casing, square to round piece, bellows, round flange on the port."""
    A = lambda n, s, m, at=None, **k: K.add(n, s, m, [TL * q for q in (at if isinstance(at, list) else [at or Location()])], 'turbo', **k); M = 'steel_plate_raw'; ym = YA; xm = (X(577) + X(838)) / 2
    fl = extrude(rrect(X(542), X(877), YA - yo - 82, YA + yo + 82, 130, 0) - rrect(X(577), X(838), YA - yo, YA + yo, 76, 0), 24); A('gas outlet gasket', extrude(rrect(X(550), X(869), YA - yo - 60, YA + yo + 60, 110, 0) - rrect(X(577), X(838), YA - yo, YA + yo, 76, 0), 3), 'gasket', Pos(0, 0, zt)); A('square to round flange', fl, 'steel_painted_grey', Pos(0, 0, zt + 3))
    xs = [X(542) + 33, X(877) - 33]; ys = np.linspace(YA - yo - 82 + 150, YA + yo + 82 - 150, 15); at = [(x, y) for x in xs for y in ys] + [(x, y) for y in (YA - yo - 82 + 33, YA + yo + 82 - 33) for x in np.linspace(X(542) + 150, X(877) - 150, 5)] + [(x, y) for sx, xx in ((1, xs[0]), (-1, xs[1])) for y, sy in ((YA - yo - 49, 1), (YA + yo + 49, -1)) for x, y in ((xx + sx * 29, y + sy * 29),)]
    K.bolts([TL * Pos(x, y, zt + 27) for x, y in at], 24, 59, True, 'turbo', name='gas outlet', mat='steel_black')
    z0, z1 = zt + 27, ZO - 24; lo = lambda g, z: rrect(X(577) - g, X(838) + g, YA - yo - g, YA + yo + g, 76 + g, z).faces()[0]; hi = lambda g, z: (Pos(XO, YA, z) * Circle(538 + g)).faces()[0]
    s = loft([lo(8, z0), hi(8, z1)]) - loft([lo(0, z0 - .01), hi(0, z1 + .01)]); A('square to round piece', s, M); A('uptake flange', flange_disc(1076, 606, 24, 28, 578, 24), 'steel_painted_grey', Pos(XO, YA, ZO - 24))          # the room's builder brings the other flange, gasket and bolts

def compressor_casings(K):
    A = lambda n, s, m, at=None, **k: K.add(n, s, m, at or Location(), 'turbo', **k); C = 'cast_painted_grey'; xl = X(1046.6)
    pu = 262; w = [(1173, 791), (1186, 806), (1215, 792), (1245, 800), (1268, 820), (1296, 824), (1306, 838), (1318, 862), (1318, 900), (1322, 940), (1340, 945), (1392, 945), (1412, 950), (1417, 985)]; way = pipe_solid([polar(pu, R(v), X(u)) for u, v in w[4:12]], 20, 40)
    A('air inlet guide', AX * turn([(1071.4, 824)] + [(1080, 803.2), (1095, 783.2), (1120, 766.8), (1150, 760.2), (1190, 760.2), (1240, 771), (1280, 794), (1325.8, 819)], (1325.8, 851), (1315, 851), (1315, 830), (1281, 830), (1281, 801), [(1281, 801), (1240, 782), (1200, 774), (1150, 774), (1118, 781), (1096, 797), (1090, 815)], (1093, 829), (1074, 829)) - way, C)
    A('diffuser plate', ringu(1070.2, 1083, 829.5, 963), 'cast_iron', AX); A('diffuser vane', diffuser_vane(), 'cast_iron', [AX * Rot(0, 0, 360 * i / ND) * Pos(0, 0, X(1046.4)) for i in range(ND)])
    def sc(g):
        """The spiral air passage as lofted ovals, grown by g for the wall. Air turns with the wheel, from just past the bottom round to the bottom again."""
        w = []
        for i in range(12):
            f = i / 11; th = 192 + 338 * f; a, b, rc = np.interp(f, [0, .486, 1], [110, 213, 250]), np.interp(f, [0, .486, 1], [108, 173, 236]), 760 + 14 * f; q = math.radians(th)
            pl = Plane(origin=(rc * math.cos(q), rc * math.sin(q), X(1046.6) + a), x_dir=(0, 0, 1), z_dir=(-math.sin(q), math.cos(q), 0)); w.append((pl * Ellipse(a + g, b + g)).faces()[0])
        return AX * loft(w)
    zf = 7207; cx0, cx1, cy = 476, 1144, 430; void, body = sc(0), sc(16)
    ch = lambda g, z0: extrude(rrect(cx0 - g, cx1 + g, YA - cy - g, YA + cy + g, 90 + g, z0), 7640 - z0)
    tongue = lambda r: (AX * cyl(r, xl - 50, 1400)) & box(-100, 1500, YA + 150, YA + 1200, 6000, ZA); core = AX * cyl(765.8, xl - 50, X(1500)); left = box(xl - 400, xl, YA - 1300, YA + 1300, ZA - 1300, ZA + 1300)
    chest, chv = ch(16, zf) - tongue(868), ch(0, zf - 5) - core - tongue(886)
    o = body + chest + AX * ringu(1150, 1395, 960, 972.5) + AX * ringu(1385, 1398, 960, 999) + AX * ringu(1046.6, 1073, 985, 1030) + extrude(rrect(cx0 - 82, cx1 + 74, YA - cy - 82, YA + cy + 82, 120, zf), 30)
    o = o + [AX * Rot(0, 0, 360 * (i + .5) / 24) * box(R(1008), R(1029), -7, 7, X(1072), X(1086)) for i in range(24) if abs(i + .5 - 12) > 4]
    o = o - void - chv - core - left - AX * ringu(1040, 1083, 930, 968)
    A('outer scroll', o, C)
    n = body & (AX * cyl(765.2, X(1083.4), X(1400))); n = n + AX * ringu(1240, 1395, 957, 965) + AX * ringu(1083.4, 1097, 829.5, 925) + AX * ringu(1300, 1311, 830, 962) + AX * ringu(1385, 1397.8, 900, 965); n = n - void - chv - AX * ringu(1040, 1083.4, 700, 1000) - way; A('inner scroll', n, C)
    K.bolts(bc(24, R(838), X(1097), 1, 7.5), 20, 46, False, 'turbo', name='diffuser'); K.bolts(bc(24, R(843), X(1325.8), 1, 0), 20, 48, False, 'turbo', name='air inlet guide')
    A('scroll O ring', Pos(0, 0, X(1078)) * Torus(R(827), 4), 'rubber', AX); A('scroll joint screw M16', cap_bolt(16, 60), 'steel_black', bc(16, R(934), X(1397.8), 1, 11), fast=True)
    # speed pick-up in the inlet guide, its cable in a conduit
    r0 = R(760.4); A('speed sensor', cyl(8, 0, 58) + hex_nut(16, 12).moved(Pos(0, 0, 32)), 'stainless', AX * Rot(0, 0, pu) * Pos(r0 + 1, 0, X(1173)) * Rot(0, 90, 0))
    A('speed sensor cable', pipe_solid([polar(pu, R(v), X(u)) for u, v in w[:8]], 7, 40), 'cable'); A('sensor conduit', pipe_solid([polar(pu, R(v), X(u)) for u, v in w[7:13]] + [polar(pu, R(985), X(1417)), polar(pu, 1112, X(1417))], 14, 40), 'steel_zinc')
    # down to the cooler: flange, skewed piece, gasket, bolts through the flange that air draws
    K.bolts([Pos(x, y, zf + 30) for x in np.linspace(cx0 - 10, cx1 + 10, 8) for y in (YA - cy - 52, YA + cy + 52)] + [Pos(x, y, zf + 30) for x in (cx0 - 50, cx1 + 44) for y in np.linspace(YA - cy + 60, YA + cy - 60, 8)], 20, 58, True, 'turbo', name='air outlet')
    A('air outlet gasket', extrude(rrect(cx0 - 24, cx1 + 24, YA - cy - 24, YA + cy + 24, 100, zf - 3) - rrect(cx0, cx1, YA - cy, YA + cy, 90, zf - 3), 3), 'gasket'); A('air outlet piece flange', extrude(rrect(cx0 - 82, cx1 + 74, YA - cy - 82, YA + cy + 82, 120, zf - 28) - rrect(cx0, cx1, YA - cy, YA + cy, 90, zf - 28), 25), C)
    q = lambda g, z: rrect(cx0 - g, cx1 + g, YA - cy - g, YA + cy + g, 90 + g, z).faces()[0]; c = lambda g, z: (Pos(XA, YA, z) * Circle(450 + g)).faces()[0]
    A('air outlet piece', loft([q(12, zf - 28), q(12, zf - 80)]) + loft([q(12, zf - 80), c(10, 6984)]) - (loft([q(0, zf - 27.9), q(0, zf - 80)]) + loft([q(0, zf - 80), c(0, 6983.9)])), 'steel_painted_grey')
    A('air outlet round flange', flange_disc(900, 525, 32, 24, 490, 24), 'steel_painted_grey', Pos(XA, YA, 6952)); A('air outlet round gasket', tube(450, 474, 6950, 6952), 'gasket', Pos(XA, YA, 0)); K.bolts([Pos(XA, YA, 6984) * r for r in ring(24, 490)], 24, 64, True, 'turbo', name='cooler inlet')
    return sc(16.6), zf, cx0, cx1, cy

def silencer(K):
    A = lambda n, s, m, at=None, **k: K.add(n, s, m, at or AX, 'turbo', **k); G = 'steel_painted_grey'; W = 'lagging_cloth'
    r0, r1, rs = 655, 1030, 1062; xa, xb = X(1438), X(1746)                                  # inner cage, felt belts, outside of the slats; inside faces of the two end plates
    A('silencer mounting ring', turn((1398.2, 895), (1398.2, 999), (1405, 999), (1405, 919), (1431.4, 919), (1431.4, 912), (1405, 912), (1405, 895)) - AX.inverse() * bar(polar(262, R(945), X(1390)), polar(262, R(947), X(1410)), 11), G); K.bolts(bc(24, R(986), X(1405), 1, 7.5), 20, 40, False, 'turbo', name='silencer')
    A('silencer front plate', tube(R(912), 1046, X(1431.5), X(1438)), G); A('silencer gusset', extrude(make_face(Polyline((R(919.2), 0, X(1405.1)), (R(995), 0, X(1405.1)), (R(1075), 0, X(1431.3)), (R(919.2), 0, X(1431.3)), close=True)), amount=8, dir=(0, 1, 0)), G, [AX * Rot(0, 0, 30 * i + 15) for i in range(12)])
    A('inlet cone', turn((1326, 822), (1331, 822), (1331, 852), (1326, 852)) + turn((1331, 817), (1441, 876), (1460, 910), (1460, 913.5), (1438.6, 878.5), (1331, 820.5)), G)
    A('front felt', tube(r0 + 4, r1 - 14, xa, X(1459)), W); A('front felt sheet', tube(r0 + 4, r1 - 14, X(1459), X(1460)), 'steel_galv')
    wh = Rot(0, 0, 292) * cyl(9.5, X(1380), xb + 20, 58); A('silencer end plate', tube(R(622), 1065, xb, xb + 7) - wh, G); A('end felt', tube(R(628), r1 - 14, X(1723), xb) - wh, W); A('end felt sheet', tube(R(640), r1 - 14, X(1722), X(1723)), 'steel_galv')
    wh = Rot(0, 0, 292) * cyl(9.5, X(1380), xb + 20, 58); A('silencer cone felt', turn((1463, 623), (1463, 653), (1722, 798), (1722, 623)) - wh, W); A('silencer cone sheet', turn((1462, 623), (1462, 654), (1722, 799.6), (1722, 798), (1463, 653), (1463, 623)) - wh, 'steel_galv')
    A('middle tube', tube(R(619), R(622), X(1388), xb + 6), G); A('middle tube felt', tube(16, R(619), X(1390), xb - 2), W); A('middle rod', cyl(12, X(1386), xb + 33), 'steel_zinc'); A('middle rod nut', hex_nut(24), 'steel_zinc', [AX * Pos(0, 0, xb + 9), AX * Pos(0, 0, X(1387) - 19)], fast=True); A('middle rod washer', tube(13, R(622), 0, 5), 'steel_zinc', [AX * Pos(0, 0, X(1387) - 0), AX * Pos(0, 0, xb + 7 - 2.9)], fast=True)
    # sound baffles standing radially between the cage and the felt belts
    A('sound baffle felt', box(r0 + 6, r1 - 24, -9, 9, X(1462), X(1720)), W, [AX * Rot(0, 0, 15 * i) for i in range(24)]); A('sound baffle sheet', box(r0 + 4, r1 - 22, 9, 10.2, X(1461), X(1721)) + box(r0 + 4, r1 - 22, -10.2, -9, X(1461), X(1721)) + box(r0 + 2.8, r0 + 4, -10.2, 10.2, X(1461), X(1721)), 'steel_galv', [AX * Rot(0, 0, 15 * i) for i in range(24)])
    A('silencer stay', cyl(11, X(1431), xb + 30), 'steel_zinc', [AX * Rot(0, 0, 45 * i + 7.5) * Pos(r1 - 46, 0, 0) for i in range(8)]); A('silencer stay nut', hex_nut(22), 'steel_zinc', [AX * Rot(0, 0, 45 * i + 7.5) * Pos(r1 - 46, 0, xb + 7) for i in range(8)], fast=True)
    # wire cage, three felt belts with straps, ring frames, slats
    A('cage hoop', tube(r1 - 17.4, r1 - 10.8, -1.5, 1.5), 'steel_zinc', [AX * Pos(0, 0, x) for x in np.linspace(xa + 20, xb - 20, 13)]); A('cage wire', cyl(2.5, xa, xb, r1 - 8.2), 'steel_zinc', [AX * Rot(0, 0, 360 * i / 72) for i in range(72)])
    bw = (xb - xa) / 3
    A('filter felt belt', tube(r1 - 5.6, r1 + 8, 4, bw - 4), 'lagging_cloth', [AX * Pos(0, 0, xa + bw * i) for i in range(3)])
    A('ring frame', tube(r1 + 8.2, rs, -5, 5), G, [AX * Pos(0, 0, xa + bw * i + (5 if i == 0 else -5 if i == 3 else 0)) for i in range(4)])
    A('silencer slat', Rot(0, 0, 32) * box(-15, 15, -1.2, 1.2, 5, bw - 5) + box(-8, 8, -2.4, 0, 5, 9) + box(-8, 8, -2.4, 0, bw - 9, bw - 5), 'steel_galv', [AX * Rot(0, 0, 360 * i / 96) * Pos(r1 + 22, 0, xa + bw * j) for i in range(96) for j in range(3)])
    A('frame screw', cap_bolt(8, 16), 'steel_zinc', [AX * Rot(0, 0, 30 * i + 5) * Pos(rs, 0, xa + bw * j) * Rot(0, 90, 0) for i in range(12) for j in (1, 2)], fast=True)
    K.bolts(bc(24, R(1096), xb + 7, 1, 3.75), 12, 18, False, 'turbo', name='end plate', mat='steel_zinc')
    for a in (30, 150, 270): A('lifting lug', extrude(Pos(rs + 2, 0) * RectangleRounded(70, 60, 14) - Pos(rs + 16, 0) * Circle(13), 14), G, AX * Rot(0, 0, a - 30) * Pos(-28, 0, xb + 7))
    A('end plate stiffener', box(70, 1000, -4, 4, xb + 7, xb + 24), G, [AX * Rot(0, 0, 60 * i + 22) for i in range(6)])

# ------------------------------------------------------------------ lagging
def seam(K, at, l, what, step=95, w=15):
    """Lacing across a joint of two mats: hooks left and right, wire in a zigzag. Places: x along the joint, z outward."""
    n = max(3, int(l / step)); xs = [l * (i + .5) / n for i in range(n)]
    K.add('lacing hook', LACE(), 'stainless', [a * Pos(x, w if i % 2 else -w, 0) for a in at for i, x in enumerate(xs)], 'turbo', fast=True, fine=.8); K.add('lacing wire', LWIRE(round(l), n, w), 'stainless', at, 'turbo', fast=True, fine=.8)
@memo
def LACE(): return rev([(0, -4), (3, -4), (3, 0), (9, 0), (9, 1.2), (3, 1.8), (3, 6), (6.5, 7), (6.5, 8.5), (0, 8.5)])
@memo
def LWIRE(l, n, w): return pipe_solid([(l * (i + .5) / n, (w + 3.4) if i % 2 else -(w + 3.4), 4) for i in range(n)], 2.2, 3.4)
@memo
def toggle():
    """Toggle latch across a sheet joint: base, lever, loop and catch as one closed thing each would be too fine; three solids that touch."""
    return Compound([box(-16, 16, -38, -6, 0, 2.5), box(-11, 11, -34, 2, 2.4, 9), box(-13, -10, -20, 26, 5, 8), box(10, 13, -20, 26, 5, 8), box(-13, 13, 23, 26, 5, 8), box(-16, 16, 14, 40, 0, 2.5), box(-9, 9, 20, 23, 2.4, 11)])
def sheet_screws(K, at): K.add('sheet screw', cyl(5, 0, 2.6) + cyl(2, -8, 0), 'steel_zinc', at, 'turbo', fast=True, fine=.6)

def lagging(K, zt, yo):
    A = lambda n, s, m, at=None, **k: K.add(n, s, m, at or AX, 'turbo', **k); W = 'lagging_cloth'; nk = NK
    # round the gas inlet casing: eight mats, the neck comes through one
    m = lambda arc: turn((112, 974.2), (128, 974.2), (141, 962.2), (455, 960.15), (468, 960.15), (468, 988), (112, 988), arc=arc)
    one = soft(m(44.4), 11); hole = AX.inverse() * nk * cyl(364, -1100, 0)
    A('gas inlet mat', one, W, [AX * Rot(0, 0, 7.5 + .3 + 45 * i) for i in range(1, 7)]); [A('gas inlet mat at the neck', Rot(0, 0, 7.8 + 45 * i) * one - hole, W) for i in (0, 7)]
    seam(K, [AX * Rot(0, 0, 7.5 + 45 * i) * Pos(R(988), 0, X(118)) * BF for i in range(2, 8)], (468 - 118) * S, '')
    for u in (165, 415): A('mat strap', Rot(0, 0, 45) * rev([(R(988) + 1, X(u)), (R(988) + 2.4, X(u)), (R(988) + 2.4, X(u) + 25), (R(988) + 1, X(u) + 25)], 304), 'stainless'); A('strap buckle', box(-4, 34, -20, 20, 0, 9), 'stainless', AX * Rot(0, 0, 200 + u / 10) * Pos(R(988) + 1.6, 0, X(u)) * BF)
    # inside the open end: wool behind a cone of bright sheet, down to the blind cover
    A('end cone wool', turn((97, 888), (97, 934), [(128, 934), (143, 906.4), (158, 880), (184, 851), (215, 828), (258, 803), (300, 782), (350, 763), (400, 749), (440, 740), (470, 730)], (473, 726.5), (306, 726.5), arc=44.6), W, [AX * Rot(0, 0, 45 * i + .2) for i in range(8)])
    A('end cone sheet', turn((94, 888.6), (94, 934), (97, 934), (97, 887.4), (306.3, 725.8), (479, 725.8), (479, 725.2), (305.8, 725.2), arc=44.9), 'lagging', [AX * Rot(0, 0, 45 * i) for i in range(8)])
    v = lambda t: (94 + (306 - 97) * t + 3, 887.6 - (887.6 - 725.6) * t); k = math.degrees(math.atan2((887.6 - 725.6), (306 - 97)))
    sheet_screws(K, [AX * Rot(0, 0, 45 * i + .8) * Pos(R(v(t)[1]), 0, X(v(t)[0])) * Rot(0, -90 - k, 0) for i in range(8) for t in (.08, .24, .4, .56, .72, .88)] + [AX * Rot(0, 0, 45 * i + 6 + 11 * j) * Pos(R(915), 0, X(94)) * Rot(180, 0, 0) for i in range(8) for j in range(4)])
    # gas outlet casing: mats under the belly, slabs beside the trunk
    m = turn((590, 912.6), (601, 912), (672, 929), (690, 954), (750, 965), (852, 966), (868, 984), (893, 985), (893, 1006), (590, 1006), arc=27.6); m = soft(m, 9); dr = Rot(0, 0, 180) * Pos(700, 0, X(709)) * Rot(0, 90, 0) * Cylinder(75, 900)
    for i in range(6): q = Rot(0, 0, 67.6 + 27.55 * i) * m; A('gas outlet mat', q - dr if i in (3, 4) else q, W)
    seam(K, [AX * Rot(0, 0, 67.4 + 27.55 * i) * Pos(R(1006), 0, X(596)) * BF for i in (1, 2, 3, 5)], (893 - 596) * S, '')
    for y in (-1, 1):
        f = lambda a: YA + y * a; q = lift([(f(682), zt - 112), (f(742), zt - 112), (f(846), ZA + 60), (f(846), ZA - 86), (f(700), ZA - 86), (f(682), ZA + 120)], X(590), X(866)) - AX * turn((560, 603), (560, 954), (690, 956), (750, 966), (852, 967), (870, 985), (900, 985), (900, 603)); A('gas outlet side mat', soft(q, 10), W, TL)
    A('gas outlet strap', rev([(R(1006) + 1, 0), (R(1006) + 2.4, 0), (R(1006) + 2.4, 25), (R(1006) + 1, 25)], 163), 'stainless', [AX * Rot(0, 0, 68.5) * Pos(0, 0, X(u)) for u in (640, 850)])
    # between the hot passage and the bearing pedestal
    hot = [(692, 739), (740, 750), (782, 758.5), (812, 774), (838, 795), (862, 823), (880, 861), (889, 900), (893, 935), (893, 969)]; A('inner wool, half', turn(hot, (885.8, 969), [(885.8, 969), (880.8, 935), (878.8, 900), (867.8, 857.4), (846.6, 819.2), (816.4, 789.2), (786.3, 771.2), (746.3, 757.2), (700.3, 745.3)], arc=179.5), W, [AX * Rot(0, 0, 90), AX * Rot(0, 0, 270)])
    # square to round piece
    z0, z1, z2 = zt + 70, ZO - 80, ZO - 24; z00 = zt + 27; g = lambda e, z: rrect(X(577) - e, X(838) + e, YA - yo - e, YA + yo + e, 76 + e, z).faces()[0]; h = lambda e, z: (Pos(XO, YA, z) * Circle(538 + e)).faces()[0]
    full = lambda e: loft([g(e, z00), h(e, z2)]); w = (full(56) - full(8.6)) & box(-2000, 2000, 2000, 6000, z0, z1)
    for a, sx in ((0, 1), (1, -1)):
        for sy in (1, -1): c = w & box(XO + 2 if sx > 0 else XO - 900, XO + 900 if sx > 0 else XO - 2, YA + 2 if sy > 0 else YA - 1000, YA + 1000 if sy > 0 else YA - 2, z0, z1); A('uptake mat', c, W, TL)
    for sy in (1, -1): seam(K, [TL * frame((XO, YA + sy * (yo + 60 - 14), z0 + 6), (0, sy * .8, .6), (0, -sy * .6, .8))], 150, '')

def scroll_jacket(K, body, zf, cx0, cx1, cy):
    """Ten wool blocks and ten sheet panels with toggles, open at the bottom for the air outlet."""
    A = lambda n, s, m, at=None, **k: K.add(n, s, m, at or AX, 'turbo', **k); n, a0, da = 10, 212.0, 29.6; ua, ub = 1077, 1363; ro = R(1094)
    fin = [Rot(0, 0, 212 + 18.5 * i + 3) * box(600, R(1064), -7, 7, X(1088), X(1300)) for i in range(16)]; hoop = tube(700, R(1066), X(1150) - 8, X(1150) + 8) + tube(700, R(1040), X(1240) - 8, X(1240) + 8)
    rib = (AX * (hoop + fin)) - body - AX * cyl(R(972.6), 0, 1500) - box(cx0 - 120, cx1 + 115, YA - cy - 100, YA + cy + 100, 7000, ZA - 300); A('scroll ribs', rib, 'cast_painted_grey', Location()); body = body + rib
    keep = body + box(cx0 - 100, cx1 + 95, YA - cy - 86, YA + cy + 86, 7000, ZA - 300) + AX * ringu(1060, 1090, 900, 1031)
    w = AX * ringu(ua, ub, 1001, 1093.6) - keep
    for i in range(n): A('scroll wool', w & (AX * Rot(0, 0, a0 + da * i + .1) * rev([(700, X(ua) - 5), (1200, X(ua) - 5), (1200, X(ub) + 5), (700, X(ub) + 5)], da - .2)), 'lagging_cloth', Location())
    b = lambda u: [(u - 5, 1094.2), (u - 3, 1097), (u + 3, 1097), (u + 5, 1094.2)]; b2 = lambda u: [(u + 5, 1095.1), (u + 3, 1097.9), (u - 3, 1097.9), (u - 5, 1095.1)]
    pan = turn((ua - 1, 1062), (ua - 1, 1095.1), *[q for u in (1130, 1220, 1310) for q in reversed(b2(u))], (ub + 1, 1095.1), (ub + 1, 1050), (ub + .1, 1050), (ub + .1, 1094.2), *[q for u in (1310, 1220, 1130) for q in reversed(b(u))], (ua - .1, 1094.2), (ua - .1, 1062), arc=da + .5)
    K.add('scroll jacket panel', pan, 'lagging', [AX * Rot(0, 0, a0 + da * i) for i in range(n)], 'turbo')
    for a, s in ((a0, 1), (a0 + n * da, -1)): A('scroll jacket end sheet', AX * Rot(0, 0, a) * box(R(1030), ro + 1, -1, 1, X(ua), X(ub)) - keep, 'lagging', Location())
    at = [AX * Rot(0, 0, a0 + da * i + .3) * Pos(R(1095.1), 0, X(u)) * BF for i in range(1, n) for u in (1105, 1175, 1265, 1340)]; A('toggle latch', toggle(), 'steel_zinc', at, fine=.8)
    sheet_screws(K, [AX * Rot(0, 0, a0 + da * i + .35 + d) * Pos(R(1095.1), 0, X(u)) * Rot(0, 90, 0) for i in range(n) for d in (.6,) for u in (1085, 1118, 1150, 1200, 1240, 1290, 1325, 1355)] + [AX * Rot(0, 0, a0 + da * i + 3 + 4.7 * j) * Pos(R(1078), 0, X(ub + 1)) for i in range(n) for j in range(6)])
    A('panel handle', pipe_solid([(-60, 0, 0), (-60, 0, 42), (60, 0, 42), (60, 0, 0)], 12, 16), 'steel_zinc', [AX * Rot(0, 0, a0 + da * (i + .5)) * Pos(R(1094.6), 0, X(1265)) * BF for i in range(n)])

@memo
def pin(): return cyl(17, 0, 1.6) + cyl(2.5, -30, 6) + cyl(8, 1.6, 3)
def pins(K, lagtop):
    """Pins with spring washers that hold the mats down."""
    at = [AX * Rot(0, 0, 7.5 + 45 * i + d) * Pos(R(988), 0, X(u)) * Rot(0, 90, 0) for i in range(1, 7) for d in (12, 33) for u in (205, 295, 380)] + [AX * Rot(0, 0, 67 + 27.67 * i + d) * Pos(R(1006), 0, X(u)) * Rot(0, 90, 0) for i in range(6) for d in (9, 19) for u in (690, 790)]
    for sy in (1, -1):
        n = Vector(0, sy * (lagtop - 112 - ZA - 60), 104).normalized(); at += [TL * frame((X(u), YA + sy * (742 + 104 * t), lagtop - 112 - (lagtop - 112 - ZA - 60) * t), tuple(n)) for u in (640, 730, 820) for t in (.12, .37, .62, .87)] + [TL * frame((X(u), YA + sy * 846, ZA - 30), (0, sy, 0)) for u in (640, 820)]
    K.add('lagging pin with washer', pin(), 'stainless', at, 'turbo', fast=True, fine=.8)

def services(K, zt):
    """Oil, drains, cleaning gear, instruments, plates. Pipes leave toward the outboard side at y 5400, where the engine's pipework takes over."""
    A = lambda n, s, m, at=None, **k: K.add(n, s, m, at or Location(), 'turbo', **k); T = 'turbo'; G = 'steel_painted_green'; yt = YA + 900; zc = ZA + 1024; xm = X(1011.5); O = dict(per=T)
    # oil in: through the head tank's cover, over the top, down outboard; overflow; drain from the sump with a flow sight
    for y, d, nm in ((YA - 12, 89, 'oil inlet'), (YA + 760, 60, 'oil overflow')):
        A(nm + ' pad', plate(150 + d * .4, 150 + d * .4, 16, 10) - cyl(d / 2 - 4, -1, 20), 'cast_painted_grey', Pos(xm + 3, y, zc)); K.bolts([Pos(xm + 3 + a * (52 + d * .2), y + b * (52 + d * .2), zc + 16) for a in (1, -1) for b in (1, -1)], 12, 26, False, T, name=nm + ' pad'); A(nm + ' weld', Torus(d / 2 + 1, 4), G, Pos(xm + 3, y, zc + 16))
    A('oil inlet drop pipe', tube(36, 43, ZA + 520, zc), 'steel_painted_grey', Pos(xm + 3, YA - 12, 0))
    K.pipe([(xm + 3, YA - 12, zc + 16), (xm + 3, YA - 12, 9360), (355, 5290, 9360), (355, 5290, 7560), (355, 5386, 7560)], 89, G, 95, T, 'oil inlet', (False, True), flanges=(.75,))
    K.clamp((355, 5290, 8760), (0, 0, 1), 89, (0, -1, 0), 5290 - yt, T, 'oil inlet'); K.clamp((355, 5290, 8960), (0, 0, 1), 89, (0, -1, 0), 5290 - yt, T, 'oil inlet')
    K.pipe([(xm + 3, YA + 760, zc + 16), (xm + 3, YA + 760, 9282), (264, 5172, 9282), (264, 5172, 7720), (xm, 5172, 7500), (xm, 5172, 7234 + 85)], 60, G, 70, T, 'oil overflow', (False, False), flanges=(.5,)); K.clamp((264, 5172, 8790), (0, 0, 1), 60, (0, -1, 0), 5172 - yt, T, 'oil overflow'); K.clamp((264, 5172, 8960), (0, 0, 1), 60, (0, -1, 0), 5172 - yt, T, 'oil overflow'); A('oil overflow weld', Torus(31, 4), G, Pos(xm, 5172, 7234 + 81))
    zd = 7234; A('oil drain stub', frame((xm, YA + 787, zd), (0, 1, 0)) * tube(74, 84, 0, 42), G); A('oil drain weld', frame((xm, YA + 787, zd), (0, 1, 0)) * Torus(85, 5), G)
    q = frame((xm, 4880, zd), (0, 1, 0)); K.pipe([(xm, YA + 787 + 60, zd), (xm, 5386, zd)], 168, G, None, T, 'oil drain', (True, True))
    for sx in (1, -1):
        f = frame((xm + sx * 82, 5010, zd), (sx, 0, 0)); A('flow sight body', tube(38, 62, -44, 26) - Pos(0, 0, -82) * Rot(0, 90, 0) * Cylinder(84.05, 300), 'cast_painted_grey', f); A('flow sight glass', cyl(46, 26, 36), 'glass', f); A('flow sight ring', disc(62, 14, 40, [(50 * math.cos(a), 50 * math.sin(a), 11) for a in np.radians(range(0, 360, 60))]), 'brass', f * Pos(0, 0, 36)); K.bolts([f * Pos(50 * math.cos(a), 50 * math.sin(a), 50) for a in np.radians(range(0, 360, 60))], 10, 30, False, T, name='flow sight')
    K.thermometer((xm, 5095, zd + 84), (0, 0, 1), 170, T, 'oil drain')
    # gauge on the tank's side
    A('gauge bracket', box(X(1046.4), 505, 4890, 4898, 8690, 8860) + box(X(1046.4), X(1046.4) + 8, 4830, 4898, 8690, 8860), G); K.bolts([frame((X(1046.4) + 8, 4860, z), (1, 0, 0)) for z in (8720, 8830)], 12, 14, False, T, name='gauge bracket'); K.gauge((446, 4940, 8780), (0, 1, 0), 140, T, 'oil pressure', [(446, 5000, 8540), (446, 5290, 8480), (400, 5290, 8480)])
    K.plate((xm, yt, 8628), (0, 1, 0), 118, 84, T, 'data'); A('eye bolt', eye_bolt(30), 'steel_zinc', [Pos(xm, YA + 210, zc + 1), Pos(xm, YA + 560, zc + 1)], fast=True)
    # vacuum breaker and blank covers on the pedestal's rim
    f = frame((xm, YA - 904, ZA), (0, -1, 0)); A('vacuum breaker', box(-48, 48, -48, 48, 3, 16) + cyl(26, 16, 58) + cyl(31, 58, 70), 'cast_painted_grey', f); K.bolts([f * Pos(a * 36, b * 36, 16) for a in (1, -1) for b in (1, -1)], 10, 24, False, T, name='vacuum breaker'); A('vacuum breaker pad', f * box(-52, 52, -52, 52, -6, 2.9) - AX * cyl(R(1030) + .05, 0, 900), 'cast_painted_grey')
    cv = rev([(R(1030) + .3, X(982)), (R(1030) + 3, X(982)), (R(1030) + 3, X(1041)), (R(1030) + .3, X(1041))], 22); cs = (14, 38, 62, 97, 233); A('pedestal blank cover', cv, 'steel_painted_grey', [AX * Rot(0, 0, t) for t in cs]); K.add('cover screw', cap_bolt(8, 16), 'steel_zinc', [AX * Rot(0, 0, t + d) * Pos(R(1030) + 3, 0, X(u)) * Rot(0, 90, 0) for t in cs for d in (1.2, 11, 20.8) for u in (986, 1037)], T, fast=True)
    # drain of the gas outlet casing with its cock
    xd = X(709); zb = ZA - R(951) - 101; K.flange((xd, YA, zb - 14), (0, 0, 1), 60, T, 'steel_painted_grey', 4, 'gas side drain'); K.pipe([(xd, YA, zb - 16), (xd, YA, 7165), (xd, 4840, 7165)], 60, 'steel_painted_grey', 80, T, 'gas side drain', (False, False)); K.valve((xd, 4840 + 129, 7165), (0, 1, 0), 63, (0, 0, 1), T, name='gas side drain'); K.pipe([(xd, 4840 + 258, 7165), (xd, 5386, 7165)], 60, 'steel_painted_grey', None, T, 'gas side drain', (False, True))
    A('drain pipe post', box(-30, 30, -4, 4, 6958, 7120) + box(-45, 45, -45, 45, 6950, 6958), G, [Pos(xd, y, 0) for y in (4500, 5180)]); K.add('drain pipe U bolt', pipe_solid([(-36, 0, -54), (-36, 0, 35), (36, 0, 35), (36, 0, -54)], 10, 35), 'steel_zinc', [Pos(xd, y, 7165) for y in (4500, 5180)], T, fast=True); A('drain pipe saddle', box(-52, 52, -16, 16, 7120, 7134.6), G, [Pos(xd, y, 0) for y in (4500, 5180)]); A('U bolt nut', hex_nut(10), 'steel_zinc', [Pos(xd + a * 36, y, 7135) for y in (4500, 5180) for a in (1, -1)], fast=True)
    # dry cleaning of the turbine: pot on a post, cock below, pipe to the gas pipe
    nk = NK; px_, py_, dz = -1505.8, 4770, -560; b = lambda r, z=-150: tuple((nk * Pos(0, r, z)).position)
    A('cleaning pot post', box(-1590, -1580, 4740, 4800, 8690, 9060) + AX * Rot(0, 0, 305) * box(R(974) + .4, 930, -26, 26, -1590, -1580), G); K.bolts([frame((-1590, py_ + a * 11, z), (-1, 0, 0)) for a in (1, -1) for z in (8902, 8982)], 8, 11, False, T, name='cleaning pot band')
    A('cleaning pot', rev([(0, 9360), (17, 9360), (17, 9385), (65, 9430), (65, 9570), (30, 9578), (0, 9578)]), 'stainless', Pos(px_, py_, dz)); A('cleaning pot cap', rev([(0, 9578.2), (36, 9578.2), (38, 9582), (38, 9606), (34, 9610), (0, 9610)]) + Pos(0, 0, 9617) * Box(76, 12, 14), 'brass', Pos(px_, py_, dz)); A('cleaning pot band', tube(65.3, 68, 9450, 9474) + box(-20, 20, -74.2, -66, 9450, 9474), 'stainless', [Pos(px_, py_, dz) * Rot(0, 0, -90), Pos(px_, py_, dz + 80) * Rot(0, 0, -90)])
    A('ball cock body', hex_nut(34, 30).moved(Pos(0, 0, -40)) + cyl(24, -12, 26) + hex_nut(34, 30).moved(Pos(0, 0, 24)) + cyl(17, -40, 54) + Rot(90, 0, 0) * cyl(11, 0, 34), 'brass', [Pos(px_, py_, 9306 + dz)]); A('ball cock lever', box(-9, 9, -44, -34.2, -110, 12), 'steel_painted_red', [Pos(px_, py_, 9306 + dz)])
    K.tube_run([(px_, py_, 9265 + dz), (px_, py_, 8640), (-1400, 4706, 8700), (XI, 4560, 9010), b(520), b(385)], 27, 'stainless', T, 'cleaning', r=60); A('cleaning boss', cyl(26, 330, 384) - Rot(90, 0, 0) * Cylinder(360.05, 200), 'cast_iron', nk * Pos(0, 0, -150) * Rot(-90, 0, 0))
    tq = nk * Rot(0, 0, 62) * Pos(360, 0, -150) * Rot(0, 90, 0); K.thermometer(tuple(tq.position), tuple((tq * Pos(0, 0, 1)).position - tq.position), 190, T, 'gas inlet')
    A('air nipple', cyl(9, 60, 96) + hex_nut(20, 16).moved(Pos(0, 0, 66)) + cyl(13, 96, 122), 'brass', Pos(px_, py_ + 5.2, 9540 + dz) * Rot(-90, 0, 0)); to = TL * Pos(XO + 110, YA + 681, zt - 72) * Rot(-90, 0, 0); K.thermometer(tuple(to.position), tuple((to * Pos(0, 0, 1)).position - to.position), 180, T, 'gas outlet')
    # washing of the compressor: tank on two bars at the silencer's end plate, cock, pipe through the end plate to the nose
    xe = X(1746) + 7; xt, yw = xe - 78, 5200
    for z in (8715, 8870): A('wash tank bar', box(xe, xe + 8, YA + 690, yw + 60, z - 18, z + 18), G); K.bolts([frame((xe + 8, y, z), (1, 0, 0)) for y in (YA + 715, YA + 800 if z < 8800 else YA + 770)], 10, 12, False, T, name='wash tank bar')
    A('wash tank', rev([(0, 8650), (14, 8650), (14, 8664), (72, 8672), (72, 8920), (0, 8920)]), 'stainless', Pos(xt, yw, 0)); A('wash tank lid', rev([(0, 8920.2), (76, 8920.2), (76, 8926), (0, 8930)]) + Pos(0, 0, 8938) * Box(60, 10, 16), 'stainless', Pos(xt, yw, 0)); A('wash tank band', tube(72.2, 74.6, -13, 13) + box(72.2, 77.9, -22, 22, -13, 13), 'stainless', [Pos(xt, yw, z) for z in (8715, 8870)]); K.bolts([frame((xe + 8, yw + d, z), (1, 0, 0)) for d in (-15, 15) for z in (8715, 8870)], 8, 9, False, T, name='wash tank band')
    A('wash cock', hex_nut(24, 20).moved(Pos(0, 0, 14)) + cyl(17, -16, 14) + hex_nut(24, 20).moved(Pos(0, 0, -34)) + cyl(12, -34, 34) + Rot(-90, 0, 0) * cyl(8, 0, 26), 'brass', Pos(xt, yw, 8616)); A('wash cock lever', box(-7, 7, 26.2, 34, -84, 9), 'steel_painted_red', Pos(xt, yw, 8616))
    n1, n0 = polar(292, 1000, xe + 11), polar(292, 80, xe + 11); hol = polar(292, 58, 0); K.tube_run([(xt, yw, 8582), (xt, yw, 8520), (xt + 30, yw - 40, 8470), (xe + 11, YA + 960, 8184 + 960 * .404), n0, (xe + 11, hol[1], hol[2])], 17, 'stainless', T, 'wash water', clips=4, to=(-1, 0, 0), r=30); A('wash pipe through the silencer', bar((xe + 2, hol[1], hol[2]), (X(1392), hol[1], hol[2]), 8.4), 'stainless'); A('wash nozzle', cyl(12, 0, 16) + cyl(6, 16, 26), 'brass', frame((X(1392), hol[1], hol[2]), (-1, 0, 0)))
    # water gauge for the filter's loss
    f = frame((xe, YA + 470, ZA - 390), (1, 0, 0), (0, 1, 0)); A('manometer board', plate(92, 500, 5, 8), 'plate_white', f); A('manometer tube', pipe_solid([(-20, 205, 11), (-20, -190, 11), (20, -190, 11), (20, 205, 11)], 11, 19), 'glass', f); A('manometer clip', box(-34, 34, -5, 5, 5, 17.5), 'steel_zinc', [f * Pos(0, y, 0) for y in (170, -140)]); A('manometer scale', Compound([box(-7, 7 if i % 5 == 0 else 1, -170 + 17 * i, -168.6 + 17 * i, 5, 5.5) for i in range(20)]), 'steel_painted_black', f); A('manometer screw', cap_bolt(6, 12), 'steel_zinc', [f * Pos(a * 38, b * 240, 5) for a in (1, -1) for b in (1, -1)], fast=True)
    # terminal box of the speed sensor on a bracket at the silencer's front plate
    zb_, yb = 8184 - .139 * 1112, 5133; xk = X(1431.4); A('terminal box bracket', box(1060, xk, yb - 8, yb, zb_ - 80, zb_ + 80) + box(xk - 8, xk, 4960, yb, zb_ - 80, zb_ + 80) - Pos(X(1417), yb, zb_) * Rot(90, 0, 0) * Cylinder(8, 60), G); K.bolts([frame((xk - 8, 4995, zb_ + a * 50), (-1, 0, 0)) for a in (1, -1)], 10, 12, False, T, name='terminal box bracket')
    K.junction((1124, yb, zb_), (0, 1, 0), 130, 130, 80, T, 'speed sensor', cables=0); A('cable gland', hex_nut(18, 14) + tube(9, 13, 14, 26), 'brass', Pos(1124, yb + 36, zb_ - 65) * Rot(180, 0, 0), fast=True); K.add('signal cable', pipe_solid([(1124, yb + 36, zb_ - 60), (1118, yb + 34, 7700), (1140, yb + 60, 7420), (1125, 5270, 7270), (1125, 5400, 7240)], 13, 120), 'cable', Location(), T)
    for i, x in enumerate(L.TURBO_X):
        f = frame((x + xe, YA, ZA + 760), (1, 0, 0), (0, 1, 0)); K.add('number plate', plate(420, 190, 2, 8), 'steel_painted_white', f, 'engine'); K.add('painted number', extrude(Text(f'T/C {i + 1}', 130), .8), 'steel_painted_black', f * Pos(0, 0, 2), 'engine', fast=True)
    c = lambda q, r: (r * math.cos(math.radians(q)), r * math.sin(math.radians(q)), 0); A('turning arrow', extrude(make_face(Polyline(*([c(q, 262) for q in range(60, 97, 6)] + [c(96, 285), c(109, 243), c(96, 201)] + [c(q, 224) for q in range(96, 59, -6)]), close=True)), 1), 'steel_painted_red', frame((xe, YA, ZA), (1, 0, 0), (0, 1, 0)), fast=True)

def build(K):
    rotor(K); bearings(K); pedestal(K); zt, yo = turbine_casings(K); uptake(K, zt, yo); sc = compressor_casings(K); silencer(K); lagging(K, zt, yo); scroll_jacket(K, *sc); pins(K, zt); services(K, zt)
    for r in K.rows.values():
        if r['fast'] and r['fine'] is None: r['fine'] = .4                          # screws: a little coarser, there are thousands

SHOTS = {'close': dict(eye=(2214 - 3800, YA + 4300, ZA + 1500), at=(2214, YA, ZA), fov=30), 'cut': dict(eye=(2214 - 600, YA + 6200, ZA + 1500), at=(2214, YA, ZA), fov=32, ratio=.7, cut=(-2000, 5000, YA, YA + 3000, 6000, 12000)),
         'rotor': dict(eye=(2214 - 2300, YA + 2600, ZA + 900), at=(2214, YA, ZA), fov=26)}
