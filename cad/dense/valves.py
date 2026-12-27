"""Exhaust valve with its water cooled cage, air spring and hydraulic drive, one per cylinder, and the three long pipes that serve all valves.
Drawn after the maker's exhaust valve assembly (final drawings p015, sections p006 and p007, water diagram p027) and the manual, 2751-1 (names of the parts). Printed there: stroke 118, greatest 122.5, spindle 1865, disc face 167 and oil inlet 2232 above the liner joint, cage 845 and drive 932 high, 85 cap, fuel side face 365, outlet at 490 / 1150 tilted 40 degrees, bore 430, 20 x M20 on 620, air and leak oil bores 55 below the cage top.
All else is scaled from those sheets, about +-4 mm. Assumed: seals, screw counts not shown, wall of the pipes, shape of the header's hangers, terminal box and leads. The spindle is drawn in two lengths, parted where the chromium layer begins, so that each has its own finish. The outside piston's own short first step is not shown.
Joints with others: arch pipe ends at y -268, z 10833 on my connection block; exhaust gasket and loose flange lie from 0 to 38 off my outlet face; cage water comes only through the cover's ring space."""
from cad.dense.kit import *
P = 'cylinder'; V = dict(per=P, move='valve'); SILVER, G = 'cast_painted_silver', 'steel_painted_green'
ZT = 10016                                                 # top of the cage
OUT, D = L.PORTS['valve_outlet']['p'], L.PORTS['valve_outlet']['axis']; FL = Plane(origin=OUT, x_dir=(1, 0, 0), z_dir=D)   # local x = engine x, y down and out, z out of the flange
ZO = 10833                                                 # hydraulic oil inlet
HY, HZ, HOD, WOD = 1327, 11322, 273, 88.9                  # cooling water header and the branch of each cylinder
AY, AZ, AOD, LY, LZ, LOD = 1068, 11181, 48.3, 1296, 9315, 60.3   # air spring air main, leak oil main
HX, BX = 560, -455                                         # hanger and water branch, x from the cylinder's middle
ENDS = [-620, 2520, 5880, 9240, 11375, 13510, 16870, 20230, 23590]
APAD, RPAD = 24.2, 475.6                                     # where air comes in (180 - APAD) and leak oil goes out (APAD) of the cage's deck

def side(a, r, z): return Rot(0, 0, a) * Pos(r, 0, z) * Rot(0, 90, 0)      # a place on a round body, Z looking outward
def xz(pts, y0, y1): return extrude(make_face(Polyline(*[(x, y0, z) for x, z in pts], close=True)), amount=y1 - y0, dir=(0, 1, 0))
def oring(r, d, z=0): return Pos(0, 0, z) * rev([(r + d / 2 * math.cos(math.radians(a)), d / 2 * math.sin(math.radians(a))) for a in range(0, 360, 45)])
def split_ring(r0, r1, z0, z1, gap, a): return tube(r0, r1, z0, z1) - Rot(0, 0, a) * box(r0 - 5, r1 + 5, -gap / 2, gap / 2, z0 - 1, z1 + 1)
def ubolt(r, d, leg):
    """U bolt over a pipe along X, legs down."""
    w = Wire([Line((0, -r, -leg), (0, -r, 0)), ThreePointArc((0, -r, 0), (0, 0, r), (0, r, 0)), Line((0, r, 0), (0, r, -leg))]); return sweep(Plane(origin=(0, -r, -leg), z_dir=(0, 0, 1)) * Circle(d / 2), w)
def wire(pts, od, r=42): w = bend(pts, r); return sweep(Plane(origin=tuple(pts[0]), z_dir=tuple(Vector(*pts[1]) - Vector(*pts[0]))) * RegularPolygon(od / 2, 8), w)
def round_pts(*q): return [(r * math.cos(math.radians(a)), r * math.sin(math.radians(a)), z) for a, r, z in q]      # (angle, radius, height) on a round body
def turned(at): return [a * Rot(0, 0, (37 * i) % 60) for i, a in enumerate(at)]                                    # no two nuts stand alike
def cover(K, f, r, n, d, t, name, mat=SILVER):
    """Flat round cover on a boss, f looks outward: gasket, plate with a chamfer, bolts, two jacking screws."""
    rb = r - d * 1.25; pl = rev([(0, 2), (r, 2), (r, t - 2), (r - 2.5, t + 2), (0, t + 2)]) - [q * cyl(d * .55, 0, t * 3) for q in ring(n, rb)]; K.add(name, pl, mat, f, P); K.add(name + ' gasket', tube(rb - d, r - 1, 0, 2), 'gasket', f, P)
    K.bolts(turned([f * q * Pos(0, 0, t + 2) for q in ring(n, rb)]), d, t + 2, False, P, 'steel_zinc', name); K.add(name + ' jacking screw', cap_bolt(8, t), 'steel_black', [f * q * Pos(0, 0, t + 2) for q in ring(2, rb, 180 / n)], P, fast=True)
def square_flange(K, f, od, w, e, d, name, t=16):
    """Square flange welded to a pipe and screwed on a flat of a casting, f looks out of it."""
    b = od / 2 - 4; h = [(x, y, d + 2) for x in (e, -e) for y in (e, -e)]; K.add(name + ' flange', plate(w, w, t, 8, [(0, 0, 2 * b)] + h) + rev([(b, t - 1), (od / 2 + 7, t - 1), (od / 2 + 1, t + 8), (b, t + 8)]), G, f * Pos(0, 0, 2), P); K.add(name + ' gasket', plate(w - 4, w - 4, 2, 6, [(0, 0, 2 * b)] + h), 'gasket', f, P)
    K.bolts(turned([f * Pos(x, y, t + 2) for x, y, _ in h]), d, t + 2, False, P, 'steel_zinc', name)
def ball_valve(K, p, axis, up, od, l, name, lever=320, grip='steel_painted_red'):
    """Flanged ball valve l long: body, ball, two seat rings, stem, gland, lever with sleeve, stop, nut; flange pairs at both ends."""
    f = frame(p, up, axis); R = od / 2; q = tuple(Vector(*axis).normalized()); T = 14
    b = Rot(0, 90, 0) * rev([(0, -l / 2 + T), (R * 1.1, -l / 2 + T), (R * 1.75, -R * 1.2), (R * 1.75, R * 1.2), (R * 1.1, l / 2 - T), (0, l / 2 - T)]) + cyl(R * .75, 0, R * 2.1) + cyl(R * .95, R * 2.1 - 8, R * 2.1); K.add(name + ' body', b - Rot(0, 90, 0) * Cylinder(R * .88, l * 2) - Sphere(R * 1.42) - cyl(R * .3, 0, R * 3), 'cast_painted_green', f, P)
    K.add(name + ' ball', Sphere(R * 1.38) - Rot(0, 90, 0) * Cylinder(R * .86, R * 4), 'stainless', f, P); K.add(name + ' stem', cyl(R * .28, R * 1.3, R * 2.7), 'stainless', f, P); K.add(name + ' gland', tube(R * .3, R * .62, R * 2.1, R * 2.35), 'steel_zinc', f, P); K.add(name + ' gland screw', cap_bolt(6, 16), 'steel_zinc', [f * a * Pos(0, 0, R * 2.1) for a in ring(4, R * .78, 45)], P, fast=True)
    K.add(name + ' lever', box(-R * .5, lever, -13, 13, R * 2.5, R * 2.5 + 7) - cyl(R * .29, 0, R * 3), 'steel_zinc', f, P); K.add(name + ' lever sleeve', box(lever - 130, lever + 4, -16, 16, R * 2.5 - 3, R * 2.5 + 10) - box(lever - 140, lever, -13, 13, R * 2.5, R * 2.5 + 7), grip, f, P); K.add(name + ' lever nut', hex_nut(16), 'steel_zinc', f * Pos(0, 0, R * 2.5 + 7), P, fast=True)
    for s in (1, -1): K.flange(Vector(*p) + Vector(*q) * (s * l / 2), q, od, P, G, name=name)
def cock(K, p, axis, up, od, name, grip='steel_painted_red', turn=0):
    """Small ball cock: body, two hexagon ends, stem, lever with a coloured sleeve, nut. 2.6 od long each way from p."""
    f = frame(p, up, axis); g = f * Rot(0, 0, turn); K.add(name + ' body', Sphere(od * 1.05) + Rot(0, 90, 0) * Cylinder(od * .8, od * 3) + cyl(od * .45, 0, od * 1.5), 'brass', f, P); K.add(name + ' end nut', hex_nut(od, od * 1.1), 'brass', [f * Pos(q * od * 2.05, 0, 0) * Rot(0, 90, 0) * Rot(0, 0, 14 * q) * Pos(0, 0, -od * .55) for q in (1, -1)], P, fast=True); h = od * 1.5
    K.add(name + ' lever', box(-od * .5, od * 1.4, -od * .4, od * .4, h, h + 4) + box(od * 1.2, od * 4.4, -od * .32, od * .32, h, h + 4), 'steel_zinc', g, P); K.add(name + ' lever sleeve', box(od * 1.9, od * 4.5, -od * .42, od * .42, h - 2, h + 6) - box(od * 1.8, od * 4.4, -od * .32, od * .32, h, h + 4), grip, g, P); K.add(name + ' lever nut', hex_nut(8), 'steel_zinc', g * Pos(0, 0, h + 4), P, fast=True); K.add(name + ' stem', cyl(4, h - 2, h + 13), 'steel_zinc', g, P, fast=True)
def clip(K, p, out, along, od, name):
    """Saddle clip with two screws over a thin line that lies on a face; out: away from the face."""
    f = frame(p, out, along); K.add(name + ' clip', (Rot(0, 90, 0) * tube(od / 2, od / 2 + 1.6, -6, 6) & box(-9, 9, -od, od, -od / 2 + .2, od)) + [box(-6, 6, min(q * (od / 2 + .6), q * (od / 2 + 15)), max(q * (od / 2 + .6), q * (od / 2 + 15)), -od / 2, -od / 2 + 1.6) for q in (1, -1)], 'steel_zinc', f, P); K.add(name + ' clip screw', cap_bolt(5, 12), 'steel_zinc', [f * Pos(0, q * (od / 2 + 9), -od / 2 + 1.6) for q in (1, -1)], P, fast=True)

# ------------------------------------------------------------------ valve cage, seat, studs (manual: 1, 20)
def cage(K):
    path = Spline((0, 0, 8970), (0, 60, 9361), OUT, tangents=[(0, 0, 1), D]); w0 = Plane(origin=(0, 0, 8970), z_dir=(0, 0, 1)); run = lambda r: sweep(w0 * Circle(r), path)
    foot = rev([(0, 8979.5), (236, 8979.5), (236, 8936), (311, 8936), (314, 8952), (325, 8976), (325, 8998), (308, 9004), (308, 9058), (333, 9064), (333, 9116), (357, 9120), (363, 9126), (363, 9168), (360, 9176), (352, 9182), (352, ZT - 5), (347, ZT), (0, ZT)])
    duct = FL * cyl(348, -640, -4) + FL * rev([(0, -4), (348, -4), (344, 0), (0, 0)]); duct = duct & box(-400, 400, -340, 800, 9186, ZT)
    half = [(342, 267), (412, 243), (452, 154), (522, 104), (578, 63), (578, -63), (522, -108), (420, -132), (318, -162)]; ln = FilletPolyline(*[(x, y, 0) for x, y in half + [(-x, y) for x, y in reversed(half)]], radius=20, close=True)
    deck = Pos(0, 0, 9908) * extrude(make_face(ln), ZT - 9908); deck = soft(deck, 8, lambda s: s.edges().group_by(Axis.Z)[0] + s.edges().group_by(Axis.Z)[-1])
    col = rev([(0, 9314), (103, 9314), (109, 9320), (112, 9590), (124, 9655), (124, 9960), (0, 9960)]); cols = [Pos(s * 454, 0, 0) * col for s in (1, -1)]
    # body and stud columns as one outline, so that the hollows between them have the radius a pattern maker gives them
    pl = Circle(351.4) + [Pos(s * 454, 0) * Circle(113) for s in (1, -1)] + Rectangle(800, 130); inner = [v for v in pl.vertices() if 300 < abs(v.X) < 440 and abs(v.Y) > 40]
    try: pl = fillet(inner, 34)
    except Exception: pass
    neck = Pos(0, 0, 9326) * extrude(pl, 590); seam = (rev([(300, 9190), (354, 9190), (354, 9990), (300, 9990)]) & box(-2.5, 2.5, -500, 0, 9100, 10100)) - [side(-90, 0, z) * cyl(98, 300, 400) for z in (9793, 9332)]
    nose = soft(box(-46, 46, 300, 425, 9176, 9330), 10, lambda s: s.edges().filter_by(Axis.Z)); ug = FL * Pos(0, 0, -256) * Rot(-90, 0, 0)
    boss = [side(-90, 0, z) * cyl(82, 300, 365) for z in (9793, 9332)] + [Pos(0, 315, 9604) * Rot(0, s * 90, 0) * cyl(54, 300, 357) for s in (1, -1)] + [ug * cyl(82, 300, 360)]
    out = foot + [neck, duct, deck, *cols, nose, *boss]; at_pad = lambda e: e.geom_type == GeomType.BSPLINE and 480 < e.length < 540
    try: out = out.fillet(14, out.edges().filter_by(at_pad))
    except Exception: pass
    out += seam; out -= FL * box(-700, 700, -700, 700, 0, 600)      # nothing of the cage stands beyond the plane of the outlet
    guide = rev([(0, 9632), (88, 9632), (96, 9640), (101, 9700), (101, 9950), (0, 9950)])
    gas = run(212) + FL * cyl(215, -40, 60) + cyl(212, 8900, 8990) - guide
    wall = run(240) + cyl(240, 8900, 9010)
    water = rev([(0, 9194), (288, 9194), (304, 9200), (316, 9236), (318, 9270), (318, 9870), (300, 9908), (0, 9908)]) + (FL * tube(246, 302, -640, -72) & box(-400, 400, 0, 800, 9240, 9905)); ribs = [Rot(0, 0, a) * box(200, 330, -10, 10, 9180, 9420) for a in (215, 325)]
    water = water - wall - guide - ribs
    n = 24; holes = [Rot(0, 0, 360 / n * i) * cyl(8, 8900, 9215, 294, 0) for i in range(n)] + [Rot(0, 0, 360 / n * i) * side(0, 0, 9034) * cyl(7, 294, 330) for i in range(0, n, 2)]
    holes += [side(-90, 0, z) * cyl(46, 280, 400) for z in (9793, 9332)] + [Pos(0, 315, 9604) * Rot(0, s * 90, 0) * cyl(28, 262, 400) for s in (1, -1)] + [ug * cyl(46, 270, 400)]
    holes += [Pos(s * 454, 0, 0) * rev([(0, 9300), (76, 9300), (76, 9760), (53, 9800), (53, 10100), (0, 10100)]) for s in (1, -1)] + [Pos(s * 454, -90, 9470) * Rot(90, 0, 0) * extrude(Rot(0, 0, 90) * SlotOverall(250, 96), 60, both=True) for s in (1, -1)]       # cored for the stud, and the window one sees it through
    holes += [cyl(68.5, 9500, 10100), cyl(115.5, 9950, 10100), cyl(221.5, 9990, 10100)] + [q * cyl(8, 9918, 10000) for q in ring(8, 93)] + [Pos(x, y, 0) * cyl(18.5, 9926, 10100) for x in (171, -171) for y in (223, -223)]
    holes += [side(180 - APAD, 0, 9961) * cyl(9, 124, 600), Rot(0, 0, 180 - APAD) * cyl(9, 9952, 10000, 128, 0), side(APAD, 0, 9961) * cyl(16, 236, 600), Rot(0, 0, APAD) * cyl(14.5, 9956, 10100, 256, 0), side(-39, 0, 9926) * cyl(4, 100, 400)]
    holes += [Pos(-277, 199, 0) * cyl(22, 9860, 10100)] + [FL * q * cyl(8.6, -43, 5) for q in ring(20, 310, 9)] + [cyl(12.2, 9150, 9226, 0, 400)] + [Pos(s * 334, 49, 0) * cyl(18.3, 9940, 10100) for s in (1, -1)] + [Pos(s * 578, y, 9935) * Rot(0, s * 90, 0) * cyl(8, -30, 5) for s in (1, -1) for y in (40, -40)] + [tube(357, 370, z - 5, z + 5) for z in (9139, 9155)]
    K.add('valve cage', out - water - gas - holes, SILVER, per=P, fine=1.2); K.add('cage O ring', oring(359.4, 9.4), 'rubber', [Pos(0, 0, z) for z in (9139, 9155)], P)
    K.add('soot in the gas way', ((sweep(w0 * (RegularPolygon(211.3, 40) - RegularPolygon(208.8, 40)), path) & FL * box(-700, 700, -700, 700, -1500, -45)) & box(-700, 700, -700, 700, 8992, 10100)) - cyl(103, 9560, 10100), 'soot', per=P, fine=1)
    for z in (9793, 9332): cover(K, side(-90, 365, z), 77.5, 6, 12, 13, 'cage cover')
    for s in (1, -1): cover(K, Pos(s * 357, 315, 9604) * Rot(0, s * 90, 0), 50, 4, 10, 12, 'duct side cover')
    cover(K, ug * Pos(0, 0, 360), 77.5, 6, 12, 13, 'duct lower cover')
    s = rev([(212, 8978), (235.4, 8978), (235.4, 8935.4), (318, 8935.4), (318, 8842.3), (281.4, 8842.3), (262.6, 8808.6), (258, 8806), (253.5, 8800.4), (214.6, 8827.6), (209, 8845), (207, 8880), (209, 8935)]) - [Rot(0, 0, 360 / n * i) * bar((294, 0, 8940), (257, 0, 8829), 7) for i in range(n)] - [tube(313, 330, z - 4, z + 4) for z in (8912, 8872)] - tube(231, 240, 8955, 8963)
    K.add('valve seat', s, 'steel_turned', per=P, fine=.6); K.add('valve seat O ring', oring(315, 7.4), 'rubber', [Pos(0, 0, z) for z in (8912, 8872)], P); K.add('valve seat inner O ring', oring(233.4, 7.4, 8959), 'rubber', per=P)
    K.add('bolt tick', box(20, 60, -3, 3, .1, .8), 'steel_painted_yellow', [Pos(x, y, 10094) * Rot(0, 0, a) for x, y, a in ((171, 223, 200), (-171, 223, -30), (171, -223, 95), (-171, -223, 62))], P); K.add('cage dowel pin', cyl(12, 9141, 9224, 0, 400), 'steel_ground', per=P); K.add('leak check plug M10', hex_nut(10, 8) + cyl(4, -14, 8), 'steel_zinc', side(-39, 352, 9926), P, fast=True)
    # studs in the outlet face; between them lie the exhaust builder's gasket and loose flange, 0 to 38
    at = turned([FL * q for q in ring(20, 310, 9)]); K.add('outlet stud M20', stud(20, 92), 'steel_bright', [a * Pos(0, 0, -28) for a in at], P, fast=True); K.add('outlet washer 20', washer(20, 3), 'steel_bright', [a * Pos(0, 0, 38) for a in at], P, fast=True); K.add('outlet nut M20', hex_nut(20), 'steel_bright', [a * Pos(0, 0, 41) for a in at], P, fast=True)
    # one stud each side, with the same nut and hat as on the cover
    K.add('cage stud M100', rev([(0, 8951), (45, 8951), (50, 8957), (50, 9120), (42, 9150), (42, 9960), (50, 9985), (50, 10176), (45, 10184), (0, 10184)]), 'steel_forged', [Pos(s * 454, 0, 0) for s in (1, -1)], P); K.add('cage stud round nut', ring_nut(100, 95, 91, 8), 'steel_turned', [Pos(s * 454, 0, ZT) * Rot(0, 0, 13 + 9 * s) for s in (1, -1)], P, fine=.5)
    K.add('stud cap', rev([(50.8, 0), (59, 0), (59, 160), (52, 172), (0, 172), (0, 166), (46, 166), (50.8, 157)]), 'rubber', [Pos(454, 0, 10111) * Rot(1.5, 1, 0), Pos(-454, 0, 10111) * Rot(-1, 2.5, 0)], P); K.add('paint tick', box(94.4, 95.7, -4, 4, 4, 84) + box(95, 116, -4, 4, .2, .9), 'steel_painted_yellow', [Pos(454, 0, ZT) * Rot(0, 0, -72), Pos(-454, 0, ZT) * Rot(0, 0, -118)], P)
    K.add('lifting eye M36', eye_bolt(36), 'steel_zinc', [Pos(s * 334, 49, ZT) * Rot(0, 0, 90 + 14 * s) for s in (1, -1)], P)

# ------------------------------------------------------------------ what moves with the valve (6, 10, 12, 13, 5) and its guide (7, 9, 16)
def spindle(K):
    neck = Polyline((0, 0, 8768), (236, 0, 8768), (252, 0, 8773), (257, 0, 8783), (257, 0, 8797.6), (214, 0, 8827.4)).edges() + Spline((214, 0, 8827.4), (169.7, 0, 8842.8), (138.5, 0, 8860), (114.4, 0, 8877.5), (96.4, 0, 8895), (82.7, 0, 8912.5), (72.3, 0, 8930), (64.8, 0, 8947.6), (57.4, 0, 8978), (54, 0, 9050), tangents=[(-1, 0, .3), (0, 0, 1)]).edges() + Polyline((54, 0, 9050), (54, 0, 9120), (47, 0, 9124), (47, 0, 9655), (0, 0, 9655), (0, 0, 8768)).edges()
    hub = rev([(40, 9119), (68, 9119), (80, 9132), (84, 9150), (84, 9254), (80, 9271), (68, 9284), (40, 9284)]); wing = [Rot(0, 0, 90 * k + 12) * Pos(0, 0, 9201) * Rot(14, 0, 0) * xz([(70, -68), (133, -72), (139, 60), (112, 72), (70, 72)], -5, 5) for k in range(4)]
    K.add('valve spindle, head with rotation wings', revolve(make_face(Wire(neck)), Axis.Z) + hub + wing, 'steel_hot', fine=.6, **V)
    K.add('valve spindle, chromium plated stem', rev([(0, 9655), (47, 9655), (50, 9660), (50, 10274), (46, 10277), (46, 10296), (50, 10299), (50, 10462), (44, 10470), (44, 10625), (40, 10631), (32, 10631), (32, 10602), (0, 10602)]), 'chrome', fine=.4, **V); K.add('thrust piece', rev([(0, 10602.3), (31.6, 10602.3), (31.6, 10630), (30, 10633), (0, 10633)]), 'steel_ground', **V)
    six = ring(6, 78); half = rev([(46.3, 10277.5), (50.3, 10273.5), (50.3, 10223), (53, 10223), (63.8, 10272), (63.8, 10297), (50.3, 10297), (46.3, 10295.5)]) & box(.6, 200, -200, 200, 10000, 11000)
    K.add('clamping cone half', half, 'steel_ground', [Location(), Rot(0, 0, 180)], **V)
    K.add('air spring piston', rev([(50.5, 10213), (112, 10213), (114.6, 10216), (114.6, 10244), (107, 10244), (107, 10253), (114.6, 10253), (114.6, 10270), (64.1, 10270), (53.3, 10221), (50.5, 10220)]) - [q * cyl(7, 10228, 10280) for q in six], 'steel_turned', fine=.4, **V); K.add('air spring piston ring', split_ring(107.6, 114.95, 10244.3, 10252.7, 4, 40), 'bronze', fine=.4, **V)
    K.add('measuring cone', rev([(50.4, 10297.4), (63.5, 10297.4), (63.5, 10372), (98, 10372), (98, 10270.4), (112.5, 10270.4), (112.5, 10290), (105, 10440), (105, 10452), (96, 10452), (96, 10428), (50.4, 10428)]) - [q * cyl(8.6, 10360, 10440) for q in six], 'steel_ground', fine=.4, **V)
    K.add('piston screw M16', cap_bolt(16, 190), 'steel_black', [q * Pos(0, 0, 10428) for q in six], fast=True, **V)
    K.add('inside piston', rev([(0, 10633.4), (48, 10633.4), (51, 10637), (51, 10656), (49.4, 10656), (49.4, 10660), (51, 10660), (51, 10676), (49.4, 10676), (49.4, 10680), (51, 10680), (51, 10721.5), (0, 10721.5)]), 'steel_ground', fine=.3, **V); K.add('damping ring', rev([(28.2, 10722), (51, 10722), (51, 10757), (34, 10757), (28.2, 10750)]) - [q * cyl(3.4, 10700, 10800) for q in ring(6, 40)], 'bronze', fine=.3, **V); K.add('damping ring screw M6', cap_bolt(6, 40), 'steel_black', [q * Pos(0, 0, 10750.5) for q in ring(6, 40)], fast=True, **V)
def guide(K):
    eight = ring(8, 93)
    K.add('guide bush', rev([(50.6, 9602), (62, 9602), (68, 9640), (68, 9950.5), (115, 9950.5), (115, 9989.6), (50.6, 9989.6)]) - [q * cyl(8.6, 9940, 10000) for q in eight] - [tube(48, 53, h, h + 4) for h in range(9680, 9940, 40)], 'cast_iron', per=P, fine=.4)
    K.add('distance ring', rev([(58, 9990), (135.4, 9990), (135.4, 10020), (133, 10023), (62, 10023), (62, 10014), (58, 10014)]) - [q * (cyl(8.6, 9980, 10030) + cyl(13, 10006, 10030)) for q in eight] - Rot(0, 0, 180 - APAD) * box(116, 142, -10, 10, 9980, 10040), 'steel_turned', per=P, fine=.5); K.add('distance ring screw M16', cap_bolt(16, 74), 'steel_black', [q * Pos(0, 0, 10006) for q in eight], P, fast=True)
    K.add('stem seal', rev([(50.2, 9998), (57.6, 9990.5), (57.6, 10013), (54, 10013)]), 'rubber', per=P)
    a = [(62, 7), (123.6, 0), (123.6, 14), (62, 21)]; K.add('disc spring', rev(a), 'steel_ground', [Pos(0, 0, 10023.4), Pos(0, 0, 10065.8)], P, fine=.4); K.add('disc spring', rev([(r, 21 - z) for r, z in reversed(a)]), 'steel_ground', Pos(0, 0, 10044.6), P, fine=.4)

# ------------------------------------------------------------------ lower housing (2), intermediate flange (11), upper housing (3)
def housings(K):
    base = Pos(0, 0, ZT + .5) * extrude(RectangleRounded(426, 528, 28) + Circle(255), 77.5); base = soft(base, 5, lambda s: s.edges().group_by(Axis.Z)[-1])
    h = rev([(136, 9991), (218, 9991), (221, 9994), (221, 10020), (236, 10020), (236, 10096), (230, 10108), (176, 10204), (174, 10216), (174, 10345), (194, 10380), (194, 10480), (191, 10483), (128, 10483), (128, 10372), (122, 10340), (115, 10290), (115, 10112), (124.5, 10094), (124.5, 10024), (136, 10024)])
    rib = Rot(0, 0, APAD) * (box(120, 256, -27, 27, ZT + .5, 10260) + cyl(27, ZT + .5, 10262, 256, 0) + bar((150, 0, 10305), (304, 0, 10249), 29)); inside = cyl(140, 9900, 10024) + cyl(126, 9900, 10096) + cyl(116, 10000, 10300) + cyl(129, 10280, 10500)
    s90 = [side(a, 0, 10319) for a in (0, 180)]; hole = [q * cyl(37, 143, 260) for q in s90] + [q * box(-43, 43, -43, 43, 173.6, 300) for q in s90] + [q * cyl(9.6, 90, 200) for q in s90] + [side(a, 0, 10439) * cyl(10, 100, 260) for a in (50, 230)] + [Rot(0, 0, APAD) * (bar((108, 0, 10320.4), (292, 0, 10253.4), 9) + cyl(9, 10040, 10270, 256, 0) + cyl(14.3, 9990, 10041, 256, 0))]
    hole += [Pos(x, y, 0) * cyl(22, 9990, 10200) for x in (171, -171) for y in (223, -223)] + [q * cyl(11.5, 10425, 10500) for q in ring(8, 166, 22.5)] + [cyl(10, 9990, 10120, x, y) for x, y in ((107, 245), (-107, -245))] + [side(a, 0, 10439) * cyl(20, 192, 260) for a in (50, 230)]
    K.add('lower housing', h + [base - inside, rib - inside] - hole, SILVER, per=P, fine=.8); K.add('housing dowel pin', cyl(10, 9986, 10102), 'steel_ground', [Pos(x, y, 0) for x, y in ((107, 245), (-107, -245))], P); K.add('housing spigot O ring', oring(219, 6, 10004), 'rubber', per=P)
    K.bolts(turned([Pos(x, y, 10094) for x in (171, -171) for y in (223, -223)]), 42, 104, False, P, 'steel_bright', 'lower housing'); K.add('screw plug M24', hex_nut(16, 13) + cyl(8, 0, 13) + tube(8, 16, -3, 0) + cyl(9.6, -30, 0), 'steel_zinc', [side(a, 194, 10439) for a in (50, 230)], P)
    r = Rot(0, 0, APAD); K.add('leak oil connecting bush', r * (tube(9, 14, 9985, 10040) & cyl(14, 9985, 10040, 0, 0)), 'steel_turned', Rot(0, 0, APAD) * Pos(256, 0, 0) * Rot(0, 0, -APAD), P); d = Vector(152, 0, -55.3).normalized(); K.add('leak oil bore plug', hex_nut(18, 14) + cyl(9, -20, 14) + tube(9, 17, -2.5, 0), 'steel_zinc', r * frame((306, 0, 10248.3), tuple(d)), P)
    for q in s90:       # stroke sensor (19): holder let into the wall, sensor looking at the cone, gland below
        K.add('stroke sensor holder', cyl(36.6, 143.5, 176) + soft(box(-42, 42, -42, 42, 174, 208), 6) - cyl(9.2, 100, 260), 'steel_black', q, P); K.add('stroke sensor', cyl(9, 117, 206) + cyl(6, 206, 214), 'stainless', q, P); K.add('stroke sensor cap', extrude(Pos(0, 0, 214) * RegularPolygon(10, 6), 9) + tube(6, 14, 208, 214), 'steel_zinc', q, P); K.add('stroke sensor screw M8', cap_bolt(8, 50), 'steel_black', [q * Pos(a, b, 208) for a in (31, -31) for b in (31, -31)], P, fast=True)
        K.add('stroke sensor gland', hex_nut(14, 12) + tube(7, 10, 12, 24), 'brass', q * Pos(42, 0, 192) * Rot(0, 90, 0), P, fast=True)
    K.add('intermediate flange', tube(55, 190, 10483.5, 10532) - [q * cyl(14, 10400, 10600) for q in ring(8, 166, 22.5)] - tube(140, 147, 10478, 10487) - tube(140, 147, 10528.5, 10540), 'steel_turned', per=P, fine=.6); K.add('intermediate flange O ring', oring(143.5, 6.4), 'rubber', [Pos(0, 0, 10484.2), Pos(0, 0, 10531.4)], P)
    u = rev([(93.4, 10532.5), (194, 10532.5), (194, 10598), (189, 10603), (140, 10604), (130, 10616), (130, 10940), (122, 10948), (0, 10948), (0, 10700), (93.4, 10700)]) + soft(box(-115, 115, -158, -40, 10717, 10948), 9, lambda s: s.edges().filter_by(Axis.Y) + s.edges().group_by(Axis.Y)[0]) + Pos(0, 0, 10850) * Rot(-90, 0, 0) * rev([(0, 100), (46, 100), (40, 128), (30, 158), (27, 162), (0, 162)])
    u = u - rev([(0, 10500), (93.4, 10500), (93.4, 10613), (69, 10613), (69, 10838), (62, 10848), (0, 10848)]) - cyl(31, 10800, 10920) - cyl(52, 10912, 11000) - Pos(0, 0, ZO) * Rot(90, 0, 0) * cyl(25, 0, 200) - Pos(0, 0, ZO) * Rot(90, 0, 0) * cyl(69, 130, 200) - Pos(0, 0, 10850) * Rot(-90, 0, 0) * (cyl(2.5, 0, 140) + cyl(8, 126, 200))
    u = u - [q * cyl(14, 10500, 10700) for q in ring(8, 166, 22.5)] - [Pos(x, 0, ZO + z) * Rot(90, 0, 0) * cyl(10.4, 92, 200) for x in (80, -80) for z in (80, -80)] - [cyl(13, 10870, 11000, x) for x in (80, -80)]
    K.add('upper housing', u, SILVER, per=P, fine=.8); at = ring(8, 166, 22.5); K.add('housing stud M27', stud(27, 212), 'steel_bright', [q * Pos(0, 0, 10428) for q in at], P, fast=True); K.add('housing washer 27', washer(27), 'steel_bright', [q * Pos(0, 0, 10603) for q in at], P, fast=True); K.add('housing nut M27', hex_nut(27), 'steel_bright', turned([q * Pos(0, 0, 10607.3) for q in at]), P, fast=True)
    # inside: step piston, its guide, the plug whose rod end damps the closing
    K.add('piston guide', rev([(56.6, 10533), (93, 10533), (93, 10612.5), (60, 10612.5), (56.6, 10609)]) - [tube(54, 58.6, z, z + 4) for z in (10552, 10574)] - tube(89, 96, 10570, 10577), 'bronze', per=P, fine=.3); K.add('piston guide O ring', oring(91, 6.4, 10573.5), 'rubber', per=P)
    K.add('outside piston', rev([(30, 10760), (51.4, 10760), (51.4, 10553), (56.2, 10553), (56.2, 10627), (68.7, 10627), (68.7, 10660), (66.8, 10660), (66.8, 10665), (68.7, 10665), (68.7, 10700), (66.8, 10700), (66.8, 10705), (68.7, 10705), (68.7, 10796), (55, 10810), (30, 10810)]), 'steel_ground', per=P, fine=.3)
    K.add('top plug with damping rod', rev([(0, 10726), (26, 10726), (27.6, 10729), (27.6, 10744), (25.6, 10744), (25.6, 10748), (27.6, 10748), (27.6, 10766), (23, 10772), (23, 10852), (30.6, 10858), (30.6, 10913), (51.4, 10913), (51.4, 10926), (47.6, 10926), (47.6, 10934), (51.4, 10934), (51.4, 10951), (0, 10951)]), 'steel_ground', per=P, fine=.3); K.add('top plug O ring', oring(49.6, 7, 10930), 'rubber', per=P)
    K.add('top yoke', soft(box(-114, 114, -56, 56, 10951, 11033), 8) - [cyl(16, 10900, 11100, x) for x in (80, -80)] - cyl(12.3, 10960, 11100), 'steel_turned', per=P); K.bolts(turned([Pos(x, 0, 11033) for x in (80, -80)]), 30, 116, False, P, 'steel_bright', 'top yoke'); K.add('lifting eye M24', eye_bolt(24), 'steel_zinc', Pos(0, 0, 11033) * Rot(0, 0, 90), P)
    K.add('vent screw', Rot(-90, 0, 0) * (rev([(0, 130), (3, 128), (7.8, 136), (7.8, 162), (16, 162), (16, 165), (0, 165)]) + extrude(Pos(0, 0, 165) * RegularPolygon(15, 6), 16)), 'steel_zinc', Pos(0, 0, 10850), P)
    # hydraulic oil connection (14): block with four long screws; the arch pipe ends in it at y -268
    f = Pos(0, 0, ZO) * Rot(90, 0, 0); K.add('hydraulic oil connection', soft(box(-100.5, 100.5, -101.5, 101.5, 158.4, 268), 7) + cyl(68.4, 131, 159) - cyl(22.5, 100, 300) - tube(40, 46, 129, 134.6) - tube(34, 40, 264.6, 270) - [cyl(13, 100, 300, x, y) for x in (80, -80) for y in (80, -80)], 'steel_turned', f, P); K.add('oil connection seal', oring(43, 6.4), 'rubber', f * Pos(0, 0, 132), P); K.add('arch pipe seal', oring(37, 6.4), 'rubber', f * Pos(0, 0, 267), P)
    K.add('oil connection screw M24', cap_bolt(24, 172), 'steel_black', turned([f * Pos(x, y, 268) for x in (80, -80) for y in (80, -80)]), P, fast=True)

# ------------------------------------------------------------------ pipes of one valve
def pipes(K):
    c = Pos(-277, 199, ZT); square_flange(K, c, WOD, 124, 47, 16, 'cage water outlet', 18); K.add('orifice 32', disc(40, 3, 16), 'stainless', c * Pos(0, 0, 21), P)
    K.pipe([(-277, 199, ZT + 28.2), (-277, 199, 10225), (-277, 405, 10225), (BX, 610, 10225), (BX, 742, 10225)], WOD, G, 105, P, 'cage water outlet', (False, True)); y0, y1 = 757, 985
    # flexible pipe: two ends and a corrugated middle
    w = [(38, 0), (44.4, 0), (44.4, 30)] + [q for i in range(11) for q in ((44.4, 33 + 15 * i), (57, 37 + 15 * i), (57, 42 + 15 * i), (44.4, 46 + 15 * i))] + [(44.4, y1 - y0), (38, y1 - y0)] + [q for i in reversed(range(11)) for q in ((42, 45 + 15 * i), (54.6, 41 + 15 * i), (54.6, 38 + 15 * i), (42, 34 + 15 * i))]
    K.add('flexible pipe', rev(w), 'stainless', Pos(BX, y0, 10225) * Rot(-90, 0, 0), P); K.pipe([(BX, y1 + 14, 10225), (BX, 1177, 10225), (BX, 1177, 10748)], WOD, G, 120, P, 'cage water branch', (True, False))
    ball_valve(K, (BX, 1177, 10838), (0, 0, 1), (0, -1, 0), WOD, 180, 'branch valve'); K.pipe([(BX, 1177, 10928), (BX, 1177, 11062), (BX, 1261.5, 11208.3)], WOD, G, 150, P, 'header branch', (False, False)); f = frame((BX, HY - HOD / 4 + .5, HZ - HOD / 2 * .866 + 1), (0, -.5, -.866)); K.add('header branch weld', f * Torus(47, 6), G, per=P)
    # thermometer and vent cock on the outlet pipe
    K.thermometer((-277, 330, 10268), (0, 0, 1), 190, P, 'cage water'); K.add('vent boss', cyl(13, 0, 27), G, Pos(-277, 262, 10268), P); cock(K, (-277, 262, 10333), (0, 0, 1), (-1, 0, 0), 15, 'air vent cock', turn=0); K.tube_run([(-277, 262, 10372), (-277, 262, 10440), (-330, 262, 10440), (-330, 262, 10340)], 14, 'copper', P, 'air vent', r=26)
    # air to the air spring, with the non-return valve (18) in the end of its bore
    a = 180 - APAD; e = side(a, RPAD, 9961); square_flange(K, e, 33.7, 98, 37, 12, 'air inlet'); K.add('air inlet non-return valve', rev([(4, -26), (8.8, -26), (8.8, 0), (4, 0)]), 'brass', e, P); K.add('non-return valve ball', Sphere(6.5), 'stainless', e * Pos(0, 0, -30), P)
    q = round_pts((a, RPAD + 26.2, 9961), (a, 652, 9961))[1]; K.pipe([round_pts((a, RPAD + 26.2, 9961))[0], q, (q[0] - 12, AY, 9961), (q[0] - 12, AY, 10688)], 33.7, G, 60, P, 'air spring air', (False, False)); XA = q[0] - 12; K.add('air spring air riser', tube(13.9, 16.85, 10832, AZ - AOD / 2 + 3), G, Pos(XA, AY, 0), P)
    cock(K, (XA, AY, 10760), (0, 0, 1), (0, -1, 0), 33.7, 'air spring cock', 'steel_painted_blue', 0); K.add('air branch boss', tube(16.9, 24, 0, 26), G, Pos(XA, AY, AZ - AOD / 2 - 24), P)
    # leak oil out of the space above the air spring piston, falling to its main
    e = side(APAD, RPAD, 9961); square_flange(K, e, LOD, 100, 38, 12, 'leak oil outlet'); q = round_pts((APAD, RPAD + 26.2, 9961), (APAD, 748, 9961)); K.pipe([q[0], q[1], (q[1][0], LY, 9850), (q[1][0], LY, LZ + LOD / 2 - 3)], LOD, G, 95, P, 'leak oil', (False, False)); K.add('leak oil branch weld', Pos(q[1][0], LY, LZ + LOD / 2) * Torus(31, 4), G, per=P)
    K.clamp((q[1][0], 1143, 9850 + 111 * (LY - 1143) / (LY - q[1][1])), (0, 1, 0), LOD, (-1, 0, 0), q[1][0] - HX - 40, P, 'leak oil'); v = Vector(BX - XA, 1177 - AY, 0); K.add('pipe link', frame((XA, AY, 10460), tuple(v), (0, 0, 1)) * box(-20, 20, -5, 5, 20, v.length - 47), G, per=P)
    for x, y, od in ((XA, AY, 33.7), (BX, 1177, WOD)): K.add('pipe link strap', tube(od / 2, od / 2 + 5, -20, 20), G, Pos(x, y, 10460), P)

# ------------------------------------------------------------------ the long pipes and what carries them
def mains(K):
    y0 = HY + HOD / 2; yp = HY - HOD / 2; plt = box(HX - 100, HX + 100, y0, y0 + 16, 11140, 11504) - [Pos(HX + a, 0, HZ + b) * Rot(90, 0, 0) * Cylinder(11.5, 5000) for a in (62, -62) for b in (148, -148)]; K.add('header hanger plate', plt, G, per=P)
    A = lambda r, a: (2400 + r * math.cos(math.radians(a)), 10426 + r * math.sin(math.radians(a))); y1 = y0 + 16
    web = lift([(y1, 11204), (1600, 11204), A(1086, 122.5)] + [A(1026, q) for q in (122.5, 119, 115, 111, 107)] + [(1960, 11432), (y1, 11432)], -5, 5); K.add('header hanger web', web - Pos(0, 1585, 11318) * Rot(0, 90, 0) * Cylinder(52, 40), G, [Pos(HX + a, 0, 0) for a in (50, -50)], P); K.add('header hanger flange plate', box(-68, 68, y1, 1950, 0, 10), G, Pos(HX, 0, 11432), P); K.add('header hanger lower plate', box(-68, 68, y1, 1598, 0, 10), G, Pos(HX, 0, 11194), P)
    K.add('header hanger foot', lift([A(1014.3, a) for a in range(105, 125, 3)] + [A(1026, a) for a in range(123, 104, -3)], HX - 78, HX + 78), G, per=P)      # welded to the pad on the receiver's drum
    K.add('hanger weld', bead([(0, y1 + 4, 0), (0, 1940, 0)], 5), G, [Pos(HX + a, 0, 11431) for a in (55.5, -55.5)], P)
    K.add('header U bolt M20', ubolt(148, 20, HOD / 2 + 60), 'steel_zinc', [Pos(HX + a, HY, HZ) * Rot(90, 0, 0) for a in (62, -62)], P); at = [Pos(HX + a, y1, HZ + b) * Rot(-90, 0, 0) for a in (62, -62) for b in (148, -148)]; K.add('header U bolt washer', washer(20), 'steel_zinc', at, P, fast=True); K.add('header U bolt nut', hex_nut(20), 'steel_zinc', turned([q * Pos(0, 0, 3.2) for q in at]), P, fast=True)
    # post in front of the header, tied to the plate over and under it; it carries the two small mains
    post = box(HX - 40, HX + 40, 1100, yp - 1, 9240, 11500) - box(HX - 33, HX + 33, 1109, 1200, 9000, 11600); K.add('mains post', post, G, per=P); K.add('post tie', box(HX - 32.5, HX + 32.5, 1109.5, y0, 0, 12), G, [Pos(0, 0, 11482), Pos(0, 0, 11160)], P)
    K.add('air main packing', box(HX - 30, HX + 30, AY + AOD / 2 - 1, 1100, AZ - 40, AZ + 40) - Pos(HX, AY, AZ) * Rot(0, 90, 0) * Cylinder(AOD / 2, 400), G, per=P); r = AOD / 2 + 5.5; K.add('air main U bolt M10', ubolt(r, 10, 54), 'steel_zinc', Pos(HX, AY, AZ) * Rot(90, 0, 0), P); K.add('air main U bolt nut', hex_nut(10), 'steel_zinc', [Pos(HX, 1109, AZ + s * r) * Rot(-90, 0, 0) * Rot(0, 0, 25 * s) for s in (1, -1)], P, fast=True)
    arm = box(HX - 32, HX + 32, 1109.5, 1350, LZ - LOD / 2 - 10, LZ - LOD / 2) + [lift([(1109.5, LZ - LOD / 2 - 5), (1340, LZ - LOD / 2 - 5), (1109.5, LZ - LOD / 2 + 90)], HX + a - 4, HX + a + 4) - Pos(HX, LY, LZ) * Rot(0, 90, 0) * Cylinder(LOD / 2 + 14, 300) for a in (28, -28)]; K.add('leak oil main arm', arm - [cyl(6, 9000, 9500, HX, LY + s * 36.2) for s in (1, -1)], G, per=P); K.add('leak oil main U bolt M12', ubolt(36.2, 12, 58), 'steel_zinc', Pos(HX, LY, LZ), P); K.add('leak oil main U bolt nut', hex_nut(12), 'steel_zinc', [Pos(HX, LY + s * 36.2, z) * Rot(0, 0, 20 * s) for s in (1, -1) for z in (LZ - LOD / 2, LZ - LOD / 2 - 20)], P, fast=True)
    for i, (a, b) in enumerate(zip(ENDS, ENDS[1:])):
        for y, z, od, n in ((HY, HZ, HOD, 'cooling water header'), (AY, AZ, AOD, 'air spring air main'), (LY, LZ, LOD, 'leak oil main')): K.pipe([(a + (1.5 if i else 0), y, z), (b - 1.5, y, z)], od, G, None, 'engine', n, (False, False)); K.flange((b, y, z), (1, 0, 0), od, 'engine', G, name=n)
    K.add('header blank end', rev([(0, 0), (136.5, 0), (136.5, 12), (120, 30), (70, 44), (0, 48)]), G, Pos(ENDS[0], HY, HZ) * Rot(0, -90, 0)); K.add('small main end cap', rev([(0, 0), (30, 0), (30, 26), (24, 34), (0, 34)]), G, [Pos(ENDS[0], y, z) * Rot(0, -90, 0) for y, z in ((AY, AZ), (LY, LZ))])

# ------------------------------------------------------------------ leads, plates, numbers
def wires(K):
    n = round_pts((238, 1, 0))[0]; b = side(238, 0, 9640); K.add('sensor box bracket', b * (box(-60, 60, -45, 45, 376, 380) + [box(x0, x0 + 18, q - 9, q + 9, 350, 377) for x0 in (-54, 36) for q in (-30, 30)]), 'steel_painted_grey', per=P); K.junction((n[0] * 380, n[1] * 380, 9640), n, 120, 90, 60, P, 'stroke sensor', cables=0); g = [b * Pos(-45, q, 407) for q in (-22, 22)]; K.add('sensor box gland', hex_nut(12, 12) + tube(6, 9, 12, 22), 'brass', [q * Rot(0, -90, 0) for q in g], P, fast=True)
    l1 = [(-192, 0, 10254), (-198, -10, 10190), (-248, -40, 10120), (-272, -90, 10028), (-268, -165, 10021)] + round_pts((228, 357, 10021), (228, 357, 9985), (229, 357, 9800), (234, 400, 9730))
    l2 = [(192, 0, 10254), (198, -10, 10190), (248, -40, 10120), (272, -90, 10028), (262, -170, 10021)] + round_pts((-50, 357, 10021), (-52, 357, 9975), (-62, 358.5, 9952), (-76, 358.5, 9946), (-90, 358.5, 9944), (-104, 358.5, 9944), (-116, 358.5, 9940), (-122.5, 357, 9900), (-123, 357, 9800), (-121, 400, 9735))
    for q, l in zip(g, (l1, l2)): e = (q * Pos(-10, 0, 0)).position; K.add('stroke sensor lead', wire(l + [(e.X, e.Y, 9712), (e.X, e.Y, 9686)], 7), 'cable', per=P)
    for a, z in ((228.5, 9900), (-123, 9860)): p = round_pts((a, 355.6, z))[0]; clip(K, p, (p[0], p[1], 0), (0, 0, 1), 7, 'sensor lead')
    for a in (-69, -110): p = round_pts((a, 355.6, 9948.5 if a == -69 else 9942))[0]; clip(K, p, (p[0], p[1], 0), (-p[1], p[0], 0), 7, 'sensor lead')
def labels(K):
    K.plate((100.7, -213, ZO + 8), (1, 0, 0), 84, 56, P, 'valve drive')
    for i, x in enumerate(L.CYL_X): K.add(f'painted number {i + 1}', extrude(Text(str(i + 1), font_size=104), 1.2), 'steel_painted_black', Pos(x - 100.6, -213, ZO) * Rot(90, 0, -90) * Rot(0, 0, (-4, 3, 0, 6, -2)[i % 5]))
SHOTS = {
 'close': dict(eye=(-1700, -2300, 11050), at=(-30, 60, 10060), fov=44, ratio=1.2),
 'cut': dict(eye=(3000, -350, 10250), at=(0, 170, 9930), fov=42, ratio=1.25, cut=(0, 1600, -1500, 3000, 8000, 12000)),
 'cut_top': dict(eye=(1500, -600, 10700), at=(0, 0, 10440), fov=40, ratio=1.3, cut=(0, 1600, -1500, 3000, 8000, 12000)),
 'side': dict(eye=(2100, 1500, 10900), at=(60, 300, 10150), fov=50, ratio=1.0),
 'header': dict(eye=(-2300, -900, 12300), at=(0, 1000, 10750), fov=42, ratio=.9)}
def build(K):
    cage(K); guide(K); spindle(K); housings(K); pipes(K); mains(K); wires(K); labels(K)
