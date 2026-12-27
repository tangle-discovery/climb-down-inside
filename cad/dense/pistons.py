"""Pistons, rings, piston rods and stuffing boxes.
Main sizes are the checked ones of cad/parts/piston.py and the gland box in cad/parts/liner.py. The way the parts are fixed follows the maker's piston assembly drawing and the operating manual's sections of piston and gland box: round nuts, nozzles held from below, guide studs, the splash skirt on one housing half, three part rings.
Assumed: second bronze band at 620 below the rim, screw and pin sizes of plate and skirt and how the twelve small holes share them, O ring sections, garter spring wire, chrome 0.4 thick, distance rings in the rod, foot plugs, carbon and polished lands on the crown, test cock with funnel, painted numbers."""
import math
import numpy as np
from cad.dense.kit import *
from OCP.BRepBuilderAPI import BRepBuilderAPI_MakePolygon, BRepBuilderAPI_MakeFace, BRepBuilderAPI_Sewing
from OCP.gp import gp_Pnt

ZC = 8595.0                                  # rim of the crown at the top
def D(d): return ZC - d                      # height of a point d below the rim
def G(px): return 5205 - (px - 143) * .76    # height in the gland box, read off the manual's section
R_ROD, R_BORE, R_PIPE, R_PIN, NB = 185.0, 98.0, 81.0, 375.0, 12
R_LAND, R_TOP, R_SK, R_BAND = 478.35, 475.85, 479.45, 479.65
GP, GD, TL, CHROME = 53.4, 31.0, 205.0, .4; GH = (20.5, 20.5, 20.4, 20.4)
ZF, FT = 4510.0, 154.0                       # rod foot: seat and thickness
# rows of cooling bores: radius at the closed end, depth of it, tilt, diameter, count, depth of the open end; then the tilt of the nozzle in it
BORES = [(0, 94, 0, 60, 1, 225), (95, 81, 0, 46, 6, 228), (177, 72, 8, 46, 12, 238), (258, 64, 14, 46, 18, 250), (332, 57, 17, 46, 24, 278), (424, 40, 20.5, 54, 24, 392)]
SCREW, GUIDE, DOWEL, JACK = (15, 75, 135, 195, 255, 315), (45, 225), (105, 285), (165, 345)       # degrees; the drawing shows all four kinds, their share is ours
NOZ_TILT = {95: -7, 177: 1, 258: 8, 332: 13, 424: 20.5}

# ------------------------------------------------------------------ helpers
def outline(pts, to3):
    """Closed outline from (a, b[, r]) corners, r rounds the corner with a true arc."""
    n = len(pts); segs = []; V = lambda p: np.array(p[:2], float)
    for i, p in enumerate(pts):
        c, r = V(p), (p[2] if len(p) > 2 else 0)
        if r <= 0: segs.append((c, None, c)); continue
        a, b = V(pts[i - 1]) - c, V(pts[(i + 1) % n]) - c; la, lb = np.linalg.norm(a), np.linalg.norm(b); a, b = a / la, b / lb
        g = math.acos(max(-1, min(1, float(a @ b))))
        if g > math.pi - 1e-3: segs.append((c, None, c)); continue
        t = min(r / math.tan(g / 2), .49 * la, .49 * lb); r = t * math.tan(g / 2); m = (a + b) / np.linalg.norm(a + b); o = c + m * (r / math.sin(g / 2)); segs.append((c + a * t, o - m * r, c + b * t))
    E = []
    for i, (s0, mid, s1) in enumerate(segs):
        if mid is not None: E.append(ThreePointArc(to3(*s0), to3(*mid), to3(*s1)))
        nx = segs[(i + 1) % n][0]
        if np.linalg.norm(nx - s1) > 1e-6: E.append(Line(to3(*s1), to3(*nx)))
    return Wire(E)
def rp(pts, arc=360):
    """Turned part about Z from (r, z[, corner radius]); arc counts from +x toward +y."""
    return revolve(make_face(outline([(max(p[0], 0), *p[1:]) for p in pts], lambda a, b: (a, 0, b))), Axis.Z, arc)
def small_nut(r, af2, h):
    return extrude(RegularPolygon(af2, 6, major_radius=False) - Circle(r), h)
def torus(r, w, z): return rp([(r + 1.04 * w * math.cos(a), z + 1.04 * w * math.sin(a)) for a in (math.radians(22.5 + 45 * k) for k in range(8))])          # an O ring, eight sided to stay light
def turn(a): return Rot(0, 0, a)
def garter(rm, rc, wire, turns, seg=7, side=4):
    """Endless coil spring lying in a circle of radius rm: a closed skin of small triangles."""
    n = turns * seg; P = []
    def c(i): t = 2 * math.pi * i / n; a = turns * t; q = rm + rc * math.cos(a); return np.array([q * math.cos(t), q * math.sin(t), rc * math.sin(a)])
    for i in range(n):
        t = 2 * math.pi * i / n; tg = c(i + .01) - c(i - .01); tg /= np.linalg.norm(tg); u = c(i) - np.array([rm * math.cos(t), rm * math.sin(t), 0]); u -= tg * (u @ tg); u /= np.linalg.norm(u); w = np.cross(tg, u)
        P.append([c(i) + (u * math.cos(b) + w * math.sin(b)) * wire / 2 for b in (2 * math.pi * k / side + .6 for k in range(side))])
    s = BRepBuilderAPI_Sewing(1e-4); pt = [[gp_Pnt(*map(float, q)) for q in r] for r in P]
    for i in range(n):
        j = (i + 1) % n
        for k in range(side):
            l = (k + 1) % side
            for tri in ((pt[i][k], pt[i][l], pt[j][l]), (pt[i][k], pt[j][l], pt[j][k])): s.Add(BRepBuilderAPI_MakeFace(BRepBuilderAPI_MakePolygon(*tri, True).Wire(), True).Face())
    s.Perform(); so = Solid(Shell(s.SewedShape())); return so if so.volume > 0 else Solid(Shell(s.SewedShape().Reversed()))
def thread(r, z0, z1, pitch, depth):
    """(r, z) points up one side of a big thread: rings of 60 degree grooves."""
    n = int((z1 - z0) / pitch); o = []
    for i in range(n): z = z0 + i * pitch; o += [(r, z), (r - depth, z + pitch * .5)]
    return o + [(r, z0 + n * pitch), (r, z1)]

# ------------------------------------------------------------------ crown, rings, skirt
def crown():
    R = R_LAND; z = D
    E = [Line((R - 8, 0, ZC), (R_TOP, 0, ZC - 8)), Spline((0, 0, z(45)), (150, 0, z(44)), (305, 0, z(41)), (384, 0, z(27)), (443, 0, z(7)), (R - 8, 0, ZC), tangents=[(1, 0, 0), (1, 0, .35)])]
    pts = [(R_TOP, ZC - 8), (R_TOP, z(TL) + CHROME)]
    for i in range(4):
        a = z(TL + i * GP); pts += ([(R, a + CHROME)] if i else []) + [(R - GD, a + CHROME), (R - GD, a - GH[i] - CHROME), (R, a - GH[i] - CHROME)]
    pts += [(R, z(410)), (R - 2, z(412)), (R - 28, z(412)), (R - 28, z(432)), (326, z(432)), (326, z(392)), (300, z(372)), (268, z(372)), (262, z(300))]
    E += Polyline(*[(a, 0, b) for a, b in pts]).edges() + [Line((262, 0, z(300)), (262, 0, z(262)))]
    E += [Spline((262, 0, z(262)), (180, 0, z(236)), (95, 0, z(219)), (0, 0, z(212)), tangents=[(-1, 0, .45), (-1, 0, 0)]), Line((0, 0, z(212)), (0, 0, z(45)))]
    body = revolve(make_face(Wire(E)), Axis.Z); tools = []
    for r, d, tilt, dia, n, dn in BORES:
        l = (dn - d + 60) / math.cos(math.radians(tilt)); q = dia / 2; one = Pos(r, 0, z(d)) * Rot(0, tilt, 0) * rp([(0, 0), (q * .55, 0), (q, -q * .7), (q, -l), (0, -l)])
        tools += [turn(360 / n * (k + .5 * (r > 400))) * one for k in range(n)]
    tools += [a * cyl(24, z(437), z(308)) for a in ring(NB, R_PIN)] + [turn(a) * cyl(21, z(437), z(414), R_PIN, 0) for a in SCREW] + [turn(a) * cyl(10, z(437), z(388), R_PIN, 0) for a in GUIDE] + [turn(a) * cyl(12, z(60), ZC + 5, 440, 0) for a in (75, 105, 255, 285)]
    return body.cut(*tools)
def film(dz, t, holes=()):
    """Thin layer lying on the top of the crown, dz above the steel."""
    q = [(0, 45), (150, 44), (305, 41), (384, 27), (443, 7), (R_LAND - 8, 0)]; f = lambda h: Spline(*[(a, 0, D(b) + h) for a, b in q], tangents=[(1, 0, 0), (1, 0, .35)])
    s = revolve(make_face(Wire([f(dz), Line((R_LAND - 8, 0, ZC + dz), (R_LAND - 8, 0, ZC + dz + t)), f(dz + t), Line((0, 0, D(45) + dz + t), (0, 0, D(45) + dz))])), Axis.Z)
    return s.cut(*[turn(a) * cyl(14, D(60), ZC + 9, 440, 0) for a in (75, 105, 255, 285)], *holes)
def flakes():
    """Small patches where the carbon has come off, in loose clusters where the three sprays burn."""
    g = np.random.default_rng(96); o = []
    for k in range(54):
        c = math.radians(L.PORTS['injector']['angles'][k % 3]); x, y = 285 * math.cos(c) + g.normal(0, 62), 285 * math.sin(c) + g.normal(0, 62)
        if math.hypot(x, y) > 415: continue
        w = min(12, 3 + g.exponential(3.5)); n = 7; f = g.uniform(.75, 1.1, n); b = g.uniform(.4, .9); pt = [(w * f[i] * math.cos(2 * math.pi * i / n), w * b * f[i] * math.sin(2 * math.pi * i / n)) for i in range(n)]
        o.append(Pos(x, y, D(60)) * Rot(0, 0, g.uniform(0, 180)) * poly(pt, 80))
    return o
def piston_ring(i, r0, r1):
    """One ring between two radii; ring 1 has the gas tight lap joint, the others an oblique gap."""
    h, w, B, gap, lap = 20.0, 30.0, 480.0, 6.0, 45.0
    pts = [(r0, .6), (r0, h - .6), (r0 + .6, h), (r1 - 2, h), (r1, h - 5), (r1, 5), (r1 - 2, 0), (r0 + .6, 0)] if r1 - r0 > 5 else [(r0, 2), (r0, h - 2), (r1 - .15, h - 2.2), (r1, h - 5), (r1, 5), (r1 - .15, 2.2)]
    s = rp(pts)
    c = [box(B - w - 5, B + 5, -gap / 2, lap, h / 2, h + 1), box(B - w * .45, B + 5, -lap, gap / 2, -1, h / 2 + .01)] if i == 0 else [Pos(B - w / 2, 0, h / 2) * Rot(30, 0, 0) * Box(w + 20, gap, h * 3)]
    return s.cut(*c)
def skirt():
    R = R_SK; z = D; pts = [(326, z(480)), (326, z(432))]
    for r in (338, 424): pts += [(r - 3.6, z(432)), (r - 3.6, z(436.6)), (r + 3.6, z(436.6)), (r + 3.6, z(432))]
    pts += [(451.9, z(432)), (451.9, z(414)), (R - 5, z(414)), (R, z(419))]
    def fine(a, b):
        n = int((b - a) / 7); o = []
        for i in range(n): d = a + (i + .5) * (b - a) / n; o += [(R, z(d - 1.7)), (R - 1.6, z(d)), (R, z(d + 1.7))]
        return o
    pts += fine(424, 463) + [(R, z(466)), (R - 11, z(466)), (R - 11, z(510)), (R, z(510))] + fine(513, 617) + [(R, z(620)), (R - 11, z(620)), (R - 11, z(664)), (R, z(664))] + fine(667, 709)
    pts += [(R, z(714)), (R - 6, z(720)), (440, z(720)), (437, z(717)), (437, z(530), 20), (428, z(510), 10), (428, z(480))]
    for r in (418, 338): pts += [(r + 3.6, z(480)), (r + 3.6, z(475.4)), (r - 3.6, z(475.4)), (r - 3.6, z(480))]
    s = rp(pts)
    h = lambda q, A: [turn(a) * cyl(q, z(485), z(427), R_PIN, 0) for a in A]
    return s.cut(*h(27.5, range(0, 360, 30)), *h(10.5, SCREW), *h(13.4, GUIDE), *h(16, DOWEL), *h(10, JACK))

# ------------------------------------------------------------------ spray plate, rod, pipe, studs
def nozzles():
    """(place of the tip, length, angles of the copies) of one nozzle per row, z down its axis."""
    out = []
    for (r, d, tilt, dia, n, dn), (r1, top, t, foot) in zip(BORES[1:], ((108, 246, -8.6, 457), (160, 246, -.8, 455), (211, 247, 6.5, 457), (263, 262, 13, 461), (335.4, 277, 20.5, 471))):
        out.append((Pos(r1, 0, D(top)) * Rot(0, t, 0), (foot - top) / math.cos(math.radians(t)), [turn(360 / n * (k + .5 * (r > 400))) for k in range(n)]))
    return out
def nozzle(l): return rp([(2.6, 0), (9, -26), (9, -l - .5), (11, -l - .5), (11, -l - 7), (2.6, -l - 7)])
def spray_plate(noz):
    """Domed ring that carries the nozzles; its funnel runs down into the oil pipe."""
    z = D
    s = rp([(81, z(612)), (109, z(480)), (119, z(463), 8), (166, z(455)), (232, z(462)), (272, z(473)), (272, z(480)), (310, z(480)), (310, z(476)), (317, z(476)), (317, z(480)), (322, z(480)), (322, z(416)), (317.5, z(416)), (317.5, z(409)), (322, z(409)), (322, z(394)), (212, z(394)), (136, z(410)), (112, z(424), 14), (75, z(612))])
    t = [a * p * q for p, l, at in noz for q in [cyl(9.2, -l - 60, 20)] for a in at] + [a * cyl(8.6, z(490), z(390)) for a in ring(12, 294)] + [turn(a) * cyl(8, z(490), z(462), 294, 0) for a in (15, 195)]
    return s.cut(*t)
RUN = (4742, 7742)                           # the part of the rod that slides in the stuffing box, induction hardened and ground
def rod():
    z = D; zl = z(720); r = R_ROD
    s = rp([(R_BORE, ZF), (R_BORE, z(612)), (127, z(480), 45), (422, z(480)), (427, z(485)), (427, zl + 4), (423, zl), (r, zl, 115), (r, RUN[1]), (r - 6.2, RUN[1]), (r - 6.2, RUN[0]), (r, RUN[0]), (r, ZF + FT, 40), (r + 52, ZF + FT), (r + 52, ZF), (163.6, ZF), (163.6, ZF + 5), (156.4, ZF + 5), (156.4, ZF)])
    c, fx, fy = 52, 281, 248; foot = extrude(make_face(outline([(-fx + c, -fy, 8), (fx - c, -fy, 8), (fx, -fy + c, 8), (fx, fy - c, 8), (fx - c, fy, 8), (-fx + c, fy, 8), (-fx, fy - c, 8), (-fx, -fy + c, 8)], lambda a, b: (a, b, ZF))), FT, dir=(0, 0, 1))
    foot = chamfer(foot.edges().group_by(Axis.Z)[-1] + foot.edges().group_by(Axis.Z)[0], 5); s = s.fuse(foot - cyl(165, ZF - 5, ZF + FT + 5))
    h = lambda q, z0, z1, A: [turn(a) * cyl(q, z0, z1, R_PIN, 0) for a in A]
    t = h(27.5, zl - 5, z(475), range(0, 360, 30)) + h(8, zl - 5, z(500), SCREW + GUIDE + DOWEL) + h(10, z(526), z(475), SCREW) + h(13.4, z(695), z(475), GUIDE) + h(16, z(512), z(475), DOWEL)
    t += [cyl(37, ZF - 5, ZF + FT + 5, a * 207, b * 193) for a in (-1, 1) for b in (-1, 1)] + [cyl(20.3, ZF - 5, ZF + 64, x, y) for x, y in ((194, -61), (-207, 61))]      # studs and the two dowels of the crosshead pin (running)
    t += [Pos(0, b * (R_BORE + 14), ZF + 45) * Cylinder(36, 100) for b in (-1, 1)] + [a * cyl(8, z(522), z(475)) for a in ring(12, 294)] + [turn(a) * cyl(8, z(498), z(475), 294, 0) for a in (15, 195)]
    t += [cyl(20, ZF - 5, ZF + 45, x, 0) for x in (-130, 130)] + [Pos(x, k * 248, ZF + 80) * Rot(90, 0, 0) * cyl(12, -60, 60) for x in (-120, 120) for k in (-1, 1)]
    return s.cut(*t)
def stud48():
    """Elastic stud: thread in the crown, waist, shoulder in the rod, thread for nut and jack, hexagon to hold it by."""
    z = D; zl = z(720); a = 24
    return rp([(0, z(314)), (18, z(314)), (a, z(320)), (a, z(388)), (15, z(402)), (15, zl + 26), (24, zl + 8)] + list(reversed(thread(24, zl - 90, zl + 4, 8, 3))) + [(19, zl - 94), (0, zl - 94)]) + Pos(0, 0, zl - 112) * extrude(RegularPolygon(17, 6, major_radius=False), 19)

# ------------------------------------------------------------------ stuffing box
GROOVES = [(5134, 5109.1), (5095, 5070.8), (5056, 5025.6), (5011.7, 4951), (4936, 4875.6)]            # closed ring grooves, top and bottom
R0, R1, RS, RG = R_ROD + .3, 208.5, 205.4, 210.3                                                      # segment: running face, back, bottom of the spring seat; circle of the springs
def segment(pts, n, slots=0, z=0, notch=False):
    """One of n segments of a ring with this section; slots let the oil out at height z, notch makes room for a sealing piece at the gap."""
    gap = math.degrees(2.6 / 195); s = turn(gap / 2) * rp(pts, 360 / n - gap); t = [turn(360 / n * (i + .5) / slots) * box(R_ROD + 3, R1 + 5, -7, 7, z - 2.2, z + 2.2) for i in range(slots)]
    if notch: t += [turn(a) * box(190, R1 + 5, -9, 9, -5, 50) for a in (0, 360 / n)]
    return s.cut(*t) if t else s
def flat(h, lips=False):
    """Section of a plain ring h high, seat for one garter spring in its back."""
    c = h / 2; q = [(R0, 0), (R0, h)] if not lips else [(R0, 0), (R0, h * .28), (R0 + 5, h * .36), (R0 + 5, h * .8), (R0, h * .8), (R0, h)]
    return q + [(R1, h), (R1, c + 4.9), (RS, c + 4.9), (RS, c - 4.9), (R1, c - 4.9), (R1, 0)]
TOP = [(R0, 5204.7), (RS, 5199.7), (RS, 5189.8), (R1, 5189.8), (R1, 5187.8), (196, 5187.8), (196, 5174.6), (R1, 5174.6), (R1, 5173.4), (RS, 5173.4), (RS, 5163.6), (R1, 5163.6), (R1, 5161.8), (R0, 5161.8), (R0, 5174), (190, 5174), (190, 5187), (R0, 5187)]
LOW = [(R0, 4861.3), (R1, 4861.3), (R1, 4860), (RS, 4860), (RS, 4850), (R1, 4850), (R1, 4848.4), (199.5, 4848.4), (199.5, 4835.3), (R1, 4835.3), (R1, 4832), (RS, 4832), (RS, 4822), (207, 4819), (197, 4822), (R0, 4818.6), (R0, 4826), (190, 4826), (190, 4855), (R0, 4855)]
JOINT = [(369, G(324)), (279, G(398)), (279, G(530))]; ZDOWEL = G(432)
def gland_half(skirt):
    """Half of the housing, its middle toward +x. One half carries the splash skirt, the other the hole of the test cock."""
    r = R_ROD; rh, rf, b = 347, 401, 187
    pts = [(198.5, 5175), (198.5, 5187), (222, 5184.8), (243, 5179, 10), (245, G(285), 6), (rf - 65, G(285)), (rf - 61, G(285) - 4), (rf - 61, G(298)), (rf - 3, G(298)), (rf, G(298) - 3), (rf, 5046.5), (rh, 5046.5), (rh, 5036), (rh - 5.4, 5036), (rh - 5.4, 5028), (rh, 5028), (rh, G(392) + 3), (rh - 3, G(392)), (325, 5012.6), (297, G(392) + 28, 20), (253, 5042, 14),
           (253, G(545), 24), (r + 100, G(569), 16), (rh - 3, G(575)), (rh, G(575) - 3), (rh, 4859), (rh - 5.4, 4859), (rh - 5.4, 4851), (rh, 4851), (rh, 4830), (rh - 14, 4829), (rh - 26, G(596)), (257, G(588)), (251, 4823), (231.7, 4823), (231.7, 4835.7), (201, 4835.7), (201, 4848), (229.5, 4848), (229.5, 4861.6), (b, 4861.6)]
    for a, h in reversed(GROOVES): pts += [(b, h), (212, h), (229.5, h - 4), (229.5, a), (b, a)]
    s = turn(-90) * rp(pts + [(b, 5148), (212, 5148), (229.5, 5144), (229.5, 5175)], 180)
    s = s.fuse(*[box(0, 40, *sorted((k * 247, k * 316)), G(560), G(385)) for k in (-1, 1)])
    if skirt: s = s.fuse(turn(-63) * rp([(232.6, 4712), (238.4, 4712), (238.4, 4831), (232.6, 4831)], 126))
    t = [Pos(0, k * y, h) * Rot(0, 90, 0) * cyl(11, -5, 90) for k in (-1, 1) for y, h in JOINT] + [Pos(0, k * 279, ZDOWEL) * Rot(0, 90, 0) * cyl(8, -5, 30) for k in (-1, 1)] + [box(40, 95, k * 369 - 21, k * 369 + 21, G(353), G(285)) for k in (-1, 1)]
    t += [turn(a) * bar((226, 0, h + 7), (250, 0, h), 5) for a in (-60, -20, 20, 60) for h in (5146, 5107)] + [turn(a) * bar((226, 0, 5033), (262, 0, 5024), 5) for a in (-60, -20, 20, 60)]          # oil bores: two rows out to the scavenge space, one into the neutral space
    t += [turn(a) * bar((222, 0, 4881), (246.5, 0, 4818), 4) for a in (-75, -45, -15, 15, 45, 75)]                                                                                               # the row underneath, back to the crankcase
    t += [turn(a) * cyl(11, G(360), G(280), 371, 0) for a in (-40, 40)] + [turn(a) * cyl(8, G(360), G(280), 371, 0) for a in (-62.6, -27, 27, 62.6)] + [turn(a) * Pos(401, 0, G(323)) * Rot(0, 90, 0) * cyl(11, -12, 5) for a in (-40, 40)]
    if not skirt: t += [turn(-70) * cyl(9, 4840, 4885, 290, 0)]
    return s.cut(*t)

def build(K):
    P = dict(per='cylinder', move='piston'); F = dict(per='cylinder'); z = D
    # ---- crown
    K.add('piston crown', crown(), 'steel_forged', fine=1.2, **P)
    c0 = tube(R_LAND - GD, R_LAND, 0, CHROME); K.add('groove chrome land', c0, 'chrome', [Pos(0, 0, z(TL + i * GP) + q) for i in range(4) for q in ((0, -GH[i] - CHROME) if i else (-GH[i] - CHROME,))], fine=.2, **P); K.add('groove chrome land, top', tube(R_LAND - GD, R_TOP, 0, CHROME), 'chrome', Pos(0, 0, z(TL)), fine=.2, **P)
    K.add('carbon film on the crown', film(.45, .6, flakes()), 'crown_fired' if 'crown_fired' in MATERIALS else 'soot', fine=1.2, **P); K.add('carbon on the top land', tube(R_TOP + .15, R_TOP + .5, z(TL - 1.5), z(9)), 'soot', fine=.2, **P)
    lands = [(z(TL + i * GP) - GH[i] - CHROME - 1, z(TL + (i + 1) * GP) + CHROME + 1) for i in range(3)] + [(z(TL + 3 * GP) - GH[3] - CHROME - 1, z(409))]
    for i, (a, b) in enumerate(lands): K.add(f'polished ring land {i + 1}', tube(R_LAND + .1, R_LAND + .35, b + 6 + 1.5 * i % 4, a - 7), 'steel_ground', fine=.2, **P)
    K.add('lifting hole plug M24', cap_plug(24, 26), 'steel_bright', [turn(a) * Pos(440, 0, z(14)) for a in (75, 105, 255, 285)], fast=True, **P)
    # ---- rings
    for i, a in enumerate((-118, 28, 164, -74)):
        at = turn(a) * Pos(0, 0, z(TL + i * GP) - GH[i]); K.add(f'piston ring {i + 1}', piston_ring(i, 450, 479.5), 'cast_iron', at, fine=.15, **P); K.add(f'piston ring {i + 1} running face', piston_ring(i, 479.5, 479.9), 'steel_ground', at, fine=.1, **P)
    # ---- skirt
    K.add('piston skirt', skirt(), 'steel_turned', fine=.9, **P); hb = turn(.35) * rp([(R_SK - 10.6, .2), (R_BAND - .4, .2), (R_BAND, .8), (R_BAND, 43.2), (R_BAND - .4, 43.8), (R_SK - 10.6, 43.8)], 179.3)
    K.add('bronze rubbing band half', hb, 'bronze', [turn(a + q) * Pos(0, 0, z(d) - 44) for a, d in ((-105, 466), (-60, 620)) for q in (0, 180)], fine=.15, **P)
    K.add('skirt to crown O ring', torus(424, 3, 0), 'rubber', Pos(0, 0, z(435)), **P); K.add('skirt to crown inner O ring', torus(338, 3, 0), 'rubber', [Pos(0, 0, z(435)), Pos(0, 0, z(477))], **P); K.add('rod to skirt O ring', torus(418, 3, 0), 'rubber', Pos(0, 0, z(477)), **P)
    st = lambda A, h: [turn(a) * Pos(R_PIN, 0, z(h)) for a in A]
    K.add('skirt screw M20', hex_bolt(20, 84), 'steel_black', [a * turn(19 * i) for i, a in enumerate(st(SCREW, 429))], fast=True, **P); K.add('skirt screw washer', tube(10.6, 18, 0, 3), 'steel_bright', st(SCREW, 432), fast=True, **P)
    K.add('guide stud, crown to rod', rev([(0, 0), (8, 0), (10, -3), (10, -40), (13, -42), (13, -232), (7, -262), (0, -262)]), 'steel_ground', st(GUIDE, 390), fast=True, **P); K.add('skirt to rod dowel', cyl(15.9, -76, 0), 'steel_ground', st(DOWEL, 434), fast=True, **P)
    K.add('jacking hole plug M20', cap_plug(20, 26), 'steel_black', st(JACK, 434), fast=True, **P)
    # ---- spray plate and its bundle of nozzles
    noz = nozzles(); K.add('spray plate with funnel', spray_plate(noz), 'steel_turned', fine=1, **P)
    for i, (p, l, at) in enumerate(noz): K.add(f'spray nozzle, row {i + 1}', nozzle(l), 'stainless', [a * p for a in at], fine=.5, **P)
    K.add('spray plate screw M16', hex_bolt(16, 122), 'steel_black', [a * Pos(0, 0, z(391.5)) * turn(23 * i) for i, a in enumerate(ring(12, 294))], fast=True, **P); K.add('spray plate washer', tube(8.6, 14, 0, 2.5), 'steel_bright', [a * Pos(0, 0, z(394)) for a in ring(12, 294)], fast=True, **P)
    K.add('spray plate spring pin', tube(5, 7.9, z(496), z(464)), 'steel_bright', [turn(a) * Pos(294, 0, 0) for a in (15, 195)], fast=True, **P); K.add('spray plate lower O ring', torus(313.5, 2.6, z(478)), 'rubber', fine=.6, **P); K.add('spray plate side O ring', torus(321.6, 3.9, z(412.5)), 'rubber', fine=.6, **P)
    # ---- rod, oil pipe
    K.add('piston rod', rod(), 'steel_forged', fine=1.2, **P); K.add('piston rod hardened running surface', tube(R_ROD - 6, R_ROD, *RUN), 'steel_ground', fine=.2, **P); K.add('foot O ring', torus(160, 3.2, ZF + 3), 'rubber', fine=.6, **P)
    K.add('oil pipe to spray plate', tube(75, R_PIPE, ZF - 190, z(612)), 'steel_turned', fine=.25, **P); K.add('oil pipe weld bead', rp([(81, z(615)), (82.6, z(613.5)), (82.9, z(611)), (81.4, z(609))]), 'steel_forged', fine=.4, **P)
    sp = tube(R_PIPE + .3, R_PIPE + 6, -20, 20) + [turn(a) * box(R_PIPE + 4, 97.6, -9, 9, -20, 20) for a in (0, 120, 240)]; K.add('oil pipe distance ring', sp, 'bronze', [turn(35 * i) * Pos(0, 0, h) for i, h in enumerate((5400, 6200, 7000))], fine=.3, **P)
    fb = rp([(81.2, ZF + 3), (97.7, ZF + 3), (97.7, ZF + 40), (81.2, ZF + 40), (81.2, ZF + 27), (85, ZF + 27), (85, ZF + 20), (81.2, ZF + 20)]).cut(*[cyl(36.5, ZF - 5, ZF + 100, 0, b * 124) for b in (-1, 1)]); K.add('oil pipe foot bush', fb, 'bronze', fine=.3, **P); K.add('oil pipe O ring', torus(83.2, 2.4, ZF + 23.5), 'rubber', fine=.4, **P)
    K.add('foot plug M42', cap_plug(40, 30), 'steel_black', [Pos(x, 0, ZF + 2) * Rot(180, 0, 0) for x in (-130, 130)], fast=True, **P); K.add('foot oil hole plug M24', cap_plug(24, 26), 'steel_bright', [Pos(x, k * 248, ZF + 80) * Rot(-90 * k, 0, 0) for x in (-120, 120) for k in (-1, 1)], fast=True, **P)
    # ---- the twelve elastic studs from rod to crown, round nuts for the hydraulic jack
    zl = z(720); K.add('elastic stud M48', stud48(), 'steel_bright', [a * turn(31 * i) for i, a in enumerate(ring(NB, R_PIN))], fine=.6, **P)
    K.add('round nut M48', ring_nut(48, 38, 36, 6), 'steel_bright', [a * Pos(0, 0, zl) * Rot(180, 0, 0) * turn(37 * i) for i, a in enumerate(ring(NB, R_PIN))], fine=.5, **P)
    gland(K, F)

def cap_plug(d, l):
    """Screwed plug with a hexagon socket, its top flush at z = 0."""
    return rev([(0, 0), (d * .46, 0), (d / 2, -d * .06), (d / 2, -l + d * .1), (d * .4, -l), (0, -l)]) - Pos(0, 0, -d * .45) * extrude(RegularPolygon(d * .27, 6, major_radius=False), d)

def gland(K, F):
    K.add('stuffing box housing half', gland_half(False), 'cast_iron', fine=.7, **F); K.add('stuffing box housing half with splash skirt', gland_half(True), 'cast_iron', turn(180), fine=.7, **F)
    third = lambda q: [turn(q + a) for a in (0, 120, 240)]
    K.add('top scraper segment', segment(TOP, 3), 'bronze', third(20), fine=.15, **F); K.add('upper oil scraper segment', segment(flat(13), 3), 'bronze', [a * Pos(0, 0, 5148.4) for a in third(75)], fine=.15, **F); sp = [5194.7, 5168.5, 5154.9]; pin = [(5161.6, 105)]
    s5 = segment(flat(11.9), 3, notch=True); z5 = (5121.6, 5109.4, 5083.0, 5070.9)
    for i, h in enumerate(z5): K.add(f"sealing ring segment, ring {'5' if i < 2 else '5a'}", s5, 'bronze', [a * Pos(0, 0, h) for a in third(35 + 60 * i)], fine=.15, **F); K.add('sealing piece', box(190.2, RS, -8.8, 8.8, .2, 11.7), 'bronze', [a * Pos(0, 0, h) for a in third(35 + 60 * i)], **F); sp.append(h + 5.95)
    pin += [(5121.5, 65), (5082.9, 65)]; s4 = segment(flat(15, True), 3, 2, 8.6); j = 0
    for a, h in GROOVES[2:]:
        n = round((a - h) / 15.1)
        for i in range(n): j += 1; K.add(f'lower oil scraper segment, ring {j}', s4, 'bronze', [q * Pos(0, 0, h + .1 + 15.05 * i) for q in third(47 * j)], fine=.15, **F); sp.append(h + 7.6 + 15.05 * i); i and pin.append((h + .1 + 15.05 * i, 47 * j + 83))
    K.add('bottom scraper segment', segment(LOW, 4), 'bronze', [turn(12 + 90 * a) for a in range(4)], fine=.15, **F); sp += [4855, 4827]
    # the two springs that are seen from outside are wound close, those inside a little more open
    K.add('garter spring', garter(RG, 3.5, 2.8, 130, 5, 3), 'steel_bright', [turn(31 * i) * Pos(0, 0, h) for i, h in enumerate(sp[1:-1])], **F); K.add('garter spring, outer', garter(RG, 3.5, 2.6, 230, 6, 3), 'steel_bright', [Pos(0, 0, h) for h in (sp[0], sp[-1])], **F); K.add('ring locating pin', cyl(2.6, -4.5, 4.5), 'steel_ground', [q * Pos(196, 0, h) for h, a in pin for q in third(a)], fast=True, **F)
    # test cock under the neutral space, its funnel and bracket
    c = turn(-70) * Pos(290, 0, 0); K.add('test cock pipe', tube(5.5, 8.8, 4812, 4880), 'steel_bright', c, **F); K.add('test cock pipe nut', small_nut(8.9, 13.5, 10), 'brass', c * Pos(0, 0, 4851), fast=True, **F)
    K.add('test cock body', soft(box(-14, 14, -14, 14, 4786, 4812), 3) + cyl(6, 4776, 4788) - cyl(3.5, 4770, 4783), 'brass', c, **F); K.add('test cock plug', Rot(90, 0, 0) * rev([(0, -20), (6, -20), (8, 24), (0, 24)]), 'brass', c * Pos(0, 0, 4799), fast=True, **F); K.add('test cock lever', plate(12, 58, 4, 5) + Pos(0, 24, 0) * cyl(6, 0, 9), 'steel_painted_red', c * Pos(0, -24, 4799 - 20) * Rot(90, 0, 0), fast=True, **F)
    K.add('drain funnel', rp([(5.5, 4716), (8, 4716), (8, 4744), (27, 4766), (27, 4772), (24.5, 4772), (24.5, 4767), (5.5, 4745)]), 'copper', c, **F); K.add('drain funnel bracket', turn(-62) * (box(236, 249, -9, 9, 4818, 4823) + box(236, 241, -9, 9, 4736, 4823)) + turn(-62) * box(236, 241, -9, 9, 4736, 4740) + bar(tuple((turn(-62) * Pos(239, 0, 4738)).position), tuple((turn(-70) * Pos(283, 0, 4738)).position), 4), 'steel_painted_grey', None, **F)
    for i in range(1, L.N + 1): K.add(f'stuffing box number {i}', extrude(Text(str(i), 26), .8), 'steel_painted_white', [Pos(L.X(i), 0, 0) * turn(a) * Pos(371, 0, G(298)) * turn(90) for a in (-51, 129)], fast=True)
    # O rings, bolts
    K.add('stuffing box O ring', torus(343.6, 3.9, 0), 'rubber', [Pos(0, 0, 5032), Pos(0, 0, 4855)], fine=.7, **F)
    K.bolts([Pos(-40, k * y, h) * Rot(0, -90, 0) for k in (-1, 1) for y, h in JOINT], 20, 80, True, 'cylinder', 'steel_bright', 'housing joint'); K.add('housing joint dowel', cyl(8, -28, 28), 'steel_ground', [Pos(0, k * 279, ZDOWEL) * Rot(0, 90, 0) for k in (-1, 1)], **F)
    H = [turn(a) * Pos(371, 0, G(298)) for a in (40, 140, 220, 320)]; K.bolts([a * turn(17 * i) for i, a in enumerate(H)], 20, 48, False, 'cylinder', 'steel_bright', 'stuffing box holding down')
    K.add('guide pin', rp([(0, 389.5), (11, 389.5), (11, 417, 1), (6, 425), (0, 425)]), 'plate_white', [turn(a) * Pos(0, 0, G(323)) * Rot(0, 90, 0) for a in (40, 140, 220, 320)], **F)
    J = [turn(a) * Pos(371, 0, G(298)) for a in (62.6, 117.4, 242.6, 297.4)]; K.add('jacking screw M16', hex_bolt(16, 38), 'steel_bright', [a * Pos(0, 0, 13) * turn(23 * i) for i, a in enumerate(J)], fast=True, **F); K.add('jacking screw lock nut M16', hex_nut(16), 'steel_bright', [a * turn(11 * i) for i, a in enumerate(J)], fast=True, **F)
    K.add('lifting hole plug M16', cap_plug(16, 24), 'steel_bright', [turn(a) * Pos(371, 0, G(298)) for a in (27, 153, 207, 333)], fast=True, **F)
def tube_arc(r0, r1, z0, z1, arc): return rp([(r0, z0), (r1, z0), (r1, z1), (r0, z1)], arc)

# the driver turns cylinder 1 to 27 degrees after the top: the piston stands 193 lower than drawn
SHOTS = {'close': dict(eye=(-900, -1500, 8450), at=(0, -150, 8040), fov=32, ratio=.8), 'crown': dict(eye=(-500, -1150, 9500), at=(0, 0, 8350), fov=38, ratio=.75), 'under': dict(eye=(450, -1050, 6950), at=(0, 0, 7560), fov=42, ratio=.8),
         'gland': dict(eye=(650, -950, 5650), at=(0, 0, 4990), fov=36, ratio=.8), 'gland_low': dict(eye=(-520, -900, 4560), at=(0, 0, 4830), fov=44, ratio=.8), 'cut': dict(eye=(1500, -2100, 8700), at=(60, -60, 7960), fov=27, ratio=.9, cut=(0, 700, -700, 0, 4000, 9000)),
         'cut_gland': dict(eye=(620, -900, 5330), at=(60, -80, 5010), fov=32, ratio=.8, cut=(0, 700, -700, 0, 4000, 9000)), 'cut_rings': dict(eye=(520, -230, 5130), at=(205, 0, 5030), fov=34, ratio=1, cut=(0, 700, -700, 0, 4000, 9000)), 'cut_spray': dict(eye=(480, -900, 8330), at=(60, 0, 8090), fov=34, ratio=.8, cut=(-700, 700, -700, 0, 4000, 9000)), 'cut_foot': dict(eye=(1100, -1500, 5000), at=(0, 0, 4440), fov=30, ratio=.8, cut=(0, 700, -700, 0, 4000, 9000))}
