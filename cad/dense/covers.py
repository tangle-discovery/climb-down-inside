"""Cylinder covers with everything that stands on them, drawn round x = 0 for one cylinder.
Cover, studs and bores follow cad/parts/cover.py (each size with its source there). The starting valve is the maker's (manual sheet 2728-1, scaled from the section): block, ring, stepped piston,
housing, screwed seat, spindle, 5/2-way solenoid valve; its air comes level through the cover. The indicator valve follows its own instruction sheet (piece, body, seat, slanting spindle in its guide, cap on a chain).
Assumed: relief valve inside, sleeves, sensor box, small lines, sized by load, spanner and photograph."""
from cad.dense.kit import *
J = L.Z['cover0']; TOP = 570.0; SEAT = 497.0          # liner joint; cover top and stud seat above it
W, RC, RS = 825.0, 910.0, L.PORTS['cover_studs']['r']  # half width across the flats, corner radius, stud circle
STUD_A = [q * 90 + b for q in range(4) for b in (27, 63)]; INJ = L.PORTS['injector']; SV_R = L.PORTS['starting_valve']['r']
RV_A = L.PORTS['relief_valve']['angle']; RV_P = (Rot(0, 0, RV_A) * Pos(700, 0, J)).position; RV_E = Vector(-795, -520, 0); RV = Pos(*RV_P) * Rot(0, 0, math.degrees(math.atan2(RV_E.Y - RV_P.Y, RV_E.X - RV_P.X)) - 90)          # relief valve: its own y looks along the outlet, to the gap beside the next cover
IC = Rot(0, 0, 20) * Pos(L.PORTS['indicator_cock']['r'], 0, J); SV_A = L.PORTS['starting_valve']['angle']; SV = Rot(0, 0, SV_A + 90) * Pos(0, -SV_R, J)          # starting valve: its own y looks to the cylinder's middle, its x along the long side of its block
AIR = L.PORTS['start_air']['stub']; AIR_Z = AIR['p'][2] - J; AIR_T = math.hypot(*AIR['p'][:2]) - (RC - 5);       # the flange stands on a spot face 5 deep in the round corner
WX, WZ = -300, 9000; WD = Vector(math.sin(math.radians(25)), -math.cos(math.radians(25)), 0)   # level drilling into the ring space round the valve cage for thermometer and vent, 25 degrees off square to pass the stud
TC = ((175, 690), (122, -692))                         # two thermocouples in the cover
SIDE_A = (225, 45, 135)                                # lifting holes in the side: the one in front stands open, the others are plugged
GX = -112                                              # where the vent of the water guide ring climbs the cover's front
def water(s, z=0): return Vector(WX, W, WZ) + WD * s + Vector(0, 0, z)
def inj(a): return Rot(0, 0, a) * Pos(INJ['r'][0], 0, J + 78) * Rot(0, INJ['tilt'], 0)

def turned(pts):
    """Turned solid about Z from (r, z) or (r, z, corner radius) points."""
    n = len(pts); E = []; ends = []
    for i in range(n):
        p = Vector(pts[i][0], 0, pts[i][1])
        if len(pts[i]) < 3: ends.append((p, None, p)); continue
        a, b = (Vector(pts[i - 1][0], 0, pts[i - 1][1]) - p), (Vector(pts[(i + 1) % n][0], 0, pts[(i + 1) % n][1]) - p); la, lb = a.length, b.length; a, b = a.normalized(), b.normalized()
        th = math.acos(max(-1, min(1, a.dot(b)))) / 2; r = pts[i][2]; t = min(r / math.tan(th), la * .49, lb * .49); r = t * math.tan(th); m = (a + b).normalized(); ends.append((p + a * t, p + m * (r / math.sin(th) - r), p + b * t))
    for i in range(n):
        p, m, q = ends[i]; nx = ends[(i + 1) % n][0]
        if m is not None: E.append(ThreePointArc(p, m, q))
        if (nx - q).length > 1e-4: E.append(Line(q, nx))
    return revolve(make_face(Wire(E)), Axis.Z)
@memo
def oring(r, w=7): return rev([(r + w / 2 * math.cos(math.radians(45 * i + 22.5)), w / 2 * math.sin(math.radians(45 * i + 22.5))) for i in range(8)])
def threads(r, z0, z1, p):
    """(r, z) points of a big thread as 60 degree rings."""
    n = int((z1 - z0) / p); d = p * .54; out = []
    for i in range(n): a = z0 + i * p; out += [(r, a), (r - d, a + p * .44), (r - d, a + p * .56)]
    return out + [(r, z0 + n * p)]
def hang(pts, od, turn=34, longest=400):
    """A cable through points: a smooth curve taken as few arcs that meet without a kink (a swept spline costs many times the triangles)."""
    w = Spline(*[Vector(*p) for p in pts]); n = round(w.length / 14); q = [w @ (i / n) for i in range(n + 1)]; d = [w % (i / n) for i in range(n + 1)]; v = [q[0]]; k = 0
    for i in range(1, n):
        if d[k].get_angle(d[i]) > turn or (q[i] - q[k]).length > longest: v.append(q[i]); k = i
    if (q[-1] - v[-1]).length < 12 and len(v) > 2: v.pop()
    v.append(q[-1]); E = []; last = v[0]
    for i in range(1, len(v) - 1):
        a, b = v[i] - v[i - 1], v[i + 1] - v[i]; t = min(a.length, b.length) * .498; a, b = a.normalized(), b.normalized(); c = max(-1, min(1, a.dot(b)))
        if c > .99995: continue
        h = math.acos(c) / 2; f, g = v[i] - a * t, v[i] + b * t; m = v[i] + (b - a).normalized() * (t / math.sin(h) - t / math.tan(h))
        if (f - last).length > 1e-3: E.append(Line(last, f))
        E.append(ThreePointArc(f, m, g)); last = g
    E.append(Line(last, v[-1])); return sweep(Plane(origin=v[0], z_dir=v[1] - v[0]) * Circle(od / 2), Wire(E))
def drill(p, q, r, n=12):
    """A small bore as a twelve-sided prism: one looks at the end of forty of them, not into them."""
    d = Vector(*q) - Vector(*p); return frame(p, tuple(d)) * extrude(RegularPolygon(r, n), d.length)
def clip(A, K, p, d, up, od, name='cable'):
    """Two-screw saddle over a tube or cable that runs along d at p and lies on the steel under it."""
    f = frame(tuple(p), up, d)
    A(name + ' saddle', saddle(od), 'steel_zinc', f); A(name + ' saddle screw', cap_bolt(5, 12), 'steel_zinc', [f * Pos(0, s * (od * .5 + 9), -od * .5 + 1.6) for s in (1, -1)], fast=True)
@memo
def saddle(od):
    q = Rot(0, 90, 0) * extrude(Circle(od * .5 + 1.6) - Circle(od * .5), 7, both=True) & box(-20, 20, -od, od, -od * .5 + .5, od * 2)
    return q + [box(-7, 7, *sorted((s * (od * .5 + .6), s * (od * .5 + 16))), -od * .5, -od * .5 + 1.6) for s in (1, -1)]
def port_flange(port, bore):
    """Our half of a joint at a port, sized as K.flange does; its face lies at the port. The pipework brings gasket, bolts and the other half."""
    od = port['od']; r = od * .5 + max(22, od * .32); d, n, t = 16, 4 if od < 100 else 8, max(12, min(32, od * .1)); return Pos(0, 0, -t) * flange_disc(bore, r, t, n, r - d * 1.15, d)
def cover_solid():
    s = turned([(366, 570), (366, 349), (319, 349), (319, 241), (281, 241), (262, 207), (286, 170, 40), (338, 135, 90), (462, 92, 40), (486, 40, 30), (486, 4), (552, 4), (555, 3.1), (583, 3.1), (586, 4),
                (671, 4, 4), (671, 128, 6), (745, 128), (745, 154, 14), (1000, 154), (1000, 500), (612, 500, 14), (606, 545, 12), (410, 570)]) & box(-W, W, -W, W, -5, 600) & cyl(RC, -5, 600)      # after the maker's section of cover and exhaust valve
    s = soft(s, 7, lambda q: [e for e in q.edges() if (abs(e.center().Z - 500) < 1 or abs(e.center().Z - 154) < 1) and math.hypot(e.center().X, e.center().Y) > 780 and e.length > 100])
    t = []
    t += [Rot(0, 0, a) * Pos(RS, 0, 0) * (cyl(56, 100, 600) + cyl(105, SEAT, 600)) for a in STUD_A]
    pocket = turned([(0, -40), (12, -40), (12, 22), (33, 48), (33, 150), (43, 172), (52, 172), (52, 430), (72, 430), (72, 900), (0, 900)]); t += [Pos(0, 0, -J) * inj(a) * q for a in INJ['angles'] for q in (pocket, cyl(15, 424, 640, 0, 92), cyl(15, 424, 640, 0, -92))]      # with the tapped holes of the injector's clamp
    sv = Pos(0, 0, -J) * SV; o = SV_R + 10 - W; t += [sv * turned([(0, 108), (12, 108), (24, 140), (68.5, 207), (68.5, 255), (80.3, 255), (80.3, 640), (0, 640)]), sv * bar((0, 0, 172), (0, 92, 88), 26), sv * bar((0, 0, AIR_Z), (0, -500, AIR_Z), 46), sv * cyl(106, 562, 640)] + [sv * cyl(18, 450, 640, x, y) for x in (-115, 115) for y in (-50, 50)]
    fa = Pos(0, 0, -J) * frame(AIR['p'], AIR['axis'], (1, 0, 0)); t += [fa * q * cyl(8, -62, 0) for q in ring(8, 75.1)] + [fa * cyl(98, -AIR_T, 0)]                                      # tapped holes of the air flange
    t += [cyl(52, 350, 600, x, 0) for x in (-454, 454)] + [cyl(12, 539, 600, 0, 400)]                                                          # the valve cage's two studs and its dowel
    keep = [9 * k for k in range(40) if min(abs((9 * k - b + 180) % 360 - 180) - w for b, w in (*((a, 7.5) for a in INJ['angles']), (SV_A, 7.5), (RV_A, 3), (19, 3))) > 0]
    t += [Rot(0, 0, a) * q for a in keep for q in (drill((683, 0, 58), (322, 0, 202), 11), drill((341, 0, 196), (341, 0, 385), 9))] + [Rot(0, 0, a + 4.5) * drill((683, 0, 78), (512, 0, 50), 8, 10) for a in keep]     # to the ring space, and short blind ones along the joint
    t += [Rot(0, 0, RV_A) * q for q in (bar((425, 0, 95), (700, 0, 510), 12), cyl(82, SEAT, 560, 700, 0), cyl(22, 470, 510, 700, 0))]                                     # relief valve
    c, d = (Rot(0, 0, 18.4) * Pos(430, 0, 98)).position, (Rot(0, 0, 20) * Pos(700, 0, 505)).position; t += [bar(tuple(c), tuple(d), 8), Rot(0, 0, 20) * (cyl(34, SEAT, 560, 700, 0) + cyl(17, 470, 510, 700, 0))]
    t += [Pos(0, 0, -J) * bar(tuple(water(-10)), tuple(water(515)), 14), Pos(0, 0, -J) * bar(tuple(water(-30)), tuple(water(14)), 31)]; q = water(180, -J); t += [cyl(12, 399, 520, q.X, q.Y)]; q = water(330, -J); t += [cyl(7, 399, 590, q.X, q.Y), cyl(20, 548, 600, q.X, q.Y)]
    t += [Rot(0, 0, a) * Pos(RC, 0, 330) * Rot(0, 90, 0) * turned([(0, 10), (29, 10), (29, -4), (25, -8), (25, -86), (0, -100)]) for a in SIDE_A]      # tapped holes for lifting eyes in the round corners
    t += [Rot(0, 0, a) * cyl(18, 100, 510, 706, 0) for a in (90, 270)] + [Rot(0, 0, a) * cyl(24, 410, 510, 706, 0) for a in (45, 135)]                    # jacking screws, lifting holes
    t += [Rot(0, 0, a) * cyl(10, 130, 200, 790, 0) for a in range(0, 360, 45)] + [cyl(6, 300, 520, x, y) for x, y in TC]                         # water guide's hanging studs, thermocouples
    for x in t: s = s - x
    return s
def nut_solid():
    s = turned([(50.4, 0), (86, 0), (91, 5), (91, 26), (88, 29), (88, 33), (91, 36), (91, 98), (85, 104), (56, 104), (50.4, 98)])
    return s - [Rot(0, 0, 36 * i) * Pos(85, 0, 66) * Rot(0, 90, 0) * Cylinder(8, 40) for i in range(10)]

def build(K):
    def A(name, solid, mat, at=None, **k): return K.add(name, solid, mat, at, per='cylinder', **k)
    C = dict(per='cylinder'); up = Pos(0, 0, J)
    # ---- the forging, its joint and water guide ring
    A('cylinder cover', cover_solid(), 'steel_turned', up, fine=1.2); A('joint ring', tube(555, 583, 0, 3.1), 'copper', up)
    w = turned([(675, 4.5), (822, 4.5, 6), (822, 40, 30), (762, 85, 30), (762, 125), (675, 125), (675, 99), (713, 99, 8), (713, 24, 8), (675, 24)]) + bar((GX, -740, 104), (GX, -784, 104), 13)
    w = w - [Rot(0, 0, a) * cyl(57, 0, 140, RS, 0) for a in STUD_A] - [Rot(0, 0, 15 * k) * drill((690, 0, 0), (690, 0, 30), 7, 10) for k in range(24)] - [Rot(0, 0, 45 * k) * cyl(11, 0, 140, 790, 0) for k in range(8)] - tube(660, 678.5, 9.5, 19.5) - bar((GX, -700, 104), (GX, -800, 104), 5)
    A('water guide ring', w, 'cast_painted_green', up, fine=1.5); A('water guide O ring', oring(675.6, 8), 'rubber', up * Pos(0, 0, 14.5)); A('water guide lower joint', tube(699, 737, 2.8, 4.5), 'gasket', up); A('water guide upper joint', tube(680, 744, 125, 128), 'gasket', up)
    hs = [up * Rot(0, 0, a) * Pos(790, 0, 0) for a in range(0, 360, 45)]; A('water guide hanging stud M20', stud(20, 212), 'steel_zinc', [h * Pos(0, 0, -30) for h in hs], fast=True); A('water guide washer 20', washer(20), 'steel_zinc', [h * Pos(0, 0, 1.3) for h in hs], fast=True); A('water guide nut M20', hex_nut(20), 'steel_zinc', [h * Pos(0, 0, -14.7) * Rot(0, 0, 19 * i) for i, h in enumerate(hs)], fast=True)
    # ---- studs, nuts, caps
    st = [up * Rot(0, 0, a) * Pos(RS, 0, 0) for a in STUD_A]; zj = 7000 - J
    A('cover stud', turned([(0, zj - 246), (44, zj - 246), (50, zj - 240), (50, zj + 12), (36, zj + 46, 20), (36, 400, 20)] + [(50, 440)] + [(50, 606)] + threads(50, 612, 636, 6) + [(50, 768), (43, 775), (0, 775)]), 'steel_hot', st)
    A('cover stud washer', tube(52, 96, SEAT, SEAT + 10), 'steel_ground', st); nut = nut_solid(); A('cover stud hydraulic nut', nut, 'steel_bright', [s * Pos(0, 0, SEAT + 10) * Rot(0, 0, 7 + 47 * i) for i, s in enumerate(st)])
    A('cover stud hole seal', tube(36.6, 55.5, 158, 170), 'rubber', st)
    t = [7 + 47 * i for i in range(8)]; A('yellow tick on the nut', Rot(0, 0, 18) * box(90.4, 91.6, -4, 4, 38, 94), 'steel_painted_yellow', [s * Pos(0, 0, SEAT + 10) * Rot(0, 0, 200 + 90 * (i % 2) + a) for i, (s, a) in enumerate(zip(st, t))], fast=True); A('yellow tick on the cover', Rot(0, 0, 18) * box(106, 128, -4, 4, 499.8, 500.4), 'steel_painted_yellow', [s * Rot(0, 0, 200 + 90 * (i % 2) + a) for i, (s, a) in enumerate(zip(st, t)) if i in (0, 3, 5, 6)], fast=True)
    cap = turned([(53.5, 0), (63, 0), (63, 14), (59, 18), (59, 164, 14), (40, 172, 8), (0, 172), (0, 150), (22, 150), (22, 164), (53.5, 160)]); A('cover stud cap', cap, 'plastic_black', [s * Pos(0, 0, 625.2 + (i % 3) * .5) * Rot(0, 0, 77 * i) * Rot((0, 1, .4, 1.3, .3, 1.2, 0, .8)[i], 0, 0) for i, s in enumerate(st)])
    # ---- injector sleeves
    for a in INJ['angles']:
        f = inj(a); A('injector sleeve', turned([(46, 172), (51.7, 172), (51.7, 200), (48.5, 200), (48.5, 206), (51.7, 206), (51.7, 430), (69, 430), (69, 441), (46, 441)]) - [q * cyl(4.6, 420, 450) for q in ring(6, 60)], 'stainless', f); A('injector sleeve O ring', oring(50.2, 5.4), 'rubber', f * Pos(0, 0, 203)); A('injector sleeve screw', cap_bolt(8, 26), 'steel_black', [f * q * Pos(0, 0, 441) for q in ring(6, 60)], fast=True)
    # ---- starting valve
    A('starting valve joint ring', tube(69.5, 79.5, 255, 256.5), 'copper', SV); A('starting valve seat', turned([(48, 300), (56.8, 300), (56.8, 266), (79.5, 266), (79.5, 256.5), (67.5, 256.5), (66, 243), (56, 243), (48, 254)]), 'stainless', SV)
    h = turned([(80, 266.2), (80, 299, 6), (63, 318, 8), (63, 396, 8), (77, 432, 6), (77, 505), (80, 510), (80, 566), (100, 566), (100, 645), (88.3, 645), (88.3, 592), (51.7, 592), (51.7, 448), (40, 430), (40, 397), (30, 397), (30, 386), (48, 372), (48, 304), (57, 304), (57, 266.2)])
    A('starting valve housing', h - [Rot(0, 0, 45 * i) * Rot(0, 90, 0) * Pos(-AIR_Z, 0, 60) * Cylinder(19, 60) for i in range(8)] - [Rot(0, 0, 90 * i + 45) * Rot(0, 90, 0) * Pos(-462, 0, 65) * Cylinder(6, 40) for i in range(4)] - tube(77, 82, 530, 537), 'steel_turned', SV); A('starting valve housing O ring', oring(79, 5), 'rubber', SV * Pos(0, 0, 533.5))
    A('starting valve guide bush', tube(26.2, 39.9, 397, 428), 'bronze', SV); A('starting valve spring', spring(33, 9, 132, 6.5), 'steel_bright', SV * Pos(0, 0, 428), fine=1.2)
    A('starting valve spindle', turned([(0, 210), (17, 210), (17, 224), (46, 224), (52, 232), (52, 248.3), (48, 253.8), (38, 258), (17, 296, 26), (16, 376), (26, 396), (26, 546), (19, 546), (19, 696), (16, 700), (16, 736), (0, 736)]), 'steel_ground', SV)
    A('starting valve piston', turned([(19.2, 546.2), (28, 546.2), (28, 560), (51.4, 560), (51.4, 612, 4), (60, 617), (88, 617), (88, 640), (72, 646), (67, 652), (67, 690), (62, 694), (19.2, 694)]) - [tube(ro - 5, ro + 3, z - 3.2, z + 3.2) for ro, z in PR], 'steel_turned', SV)
    for ro, z in PR: A(f'starting valve piston seal {2 * ro:g}', tube(ro - 4.9, ro + .2, -3, 3), 'plastic_black', SV * Pos(0, 0, z))
    A('starting valve ring', turned([(67.4, 691.6), (100, 691.6), (100, 645.2), (88.4, 645.2), (84, 656), (71, 668), (67.4, 673)]), 'steel_turned', SV); A('starting valve spindle nut', hex_nut(32, 25), 'steel_black', SV * Pos(0, 0, 694), fast=True); A('starting valve spindle lock nut', hex_nut(32, 11), 'steel_black', SV * Pos(0, 0, 719) * Rot(0, 0, 13), fast=True)
    c, w = 46, 100; b = Pos(0, 0, 691.8) * poly([(-150, -w + c), (-150 + c, -w), (150 - c, -w), (150, -w + c), (150, w - c), (150 - c, w), (-150 + c, w), (-150, w - c)], 87.4); b = soft(b, 3, lambda q: q.faces().sort_by(Axis.Z)[-1].edges())
    b = b - cyl(33, 690, 742) - cyl(74, 690, 696) - [cyl(18.6, 690, 790, x, y) for x in (-115, 115) for y in (-50, 50)] - [cyl(8, 690, 790, *q) for q in ((84, -84), (-84, 84))] - [cyl(8, 755, 790, 0, y) for y in (-79, 79)] - bar((84, -w - 1, 735), (84, 20, 735), 5) - bar((84, 20, 735), (151, 20, 735), 5) - bar((20, -12, 735), (151, -12, 735), 5)
    A('starting valve cover block', b, 'cast_painted_green', SV); A('starting valve jacking screw', cap_bolt(16, 85), 'steel_black', [SV * Pos(*q, 779.2) for q in ((84, -84), (-84, 84))], fast=True); A('starting valve eye bolt', eye_bolt(16), 'steel_zinc', [SV * Pos(0, y, 779.2) * Rot(0, 0, a) for y, a in ((-79, 20), (79, 95))], fast=True)
    at = [SV * Pos(x, y, 0) for x in (-115, 115) for y in (-50, 50)]; A('starting valve stud M36', stud(36, 368), 'steel_bright', [a * Pos(0, 0, 452) for a in at], fast=True); A('starting valve washer 36', washer(36), 'steel_bright', [a * Pos(0, 0, 779.2) for a in at], fast=True); A('starting valve nut M36', hex_nut(36), 'steel_bright', [a * Pos(0, 0, 785) * Rot(0, 0, 17 * i) for i, a in enumerate(at)], fast=True)
    # solenoid valve on the end of the block, control air from the inlet flange
    f = SV * Pos(150, 0, 0); A('solenoid valve body', soft(box(0, 44, -60, 60, 700, 768), 3), 'aluminium', f); A('solenoid valve screw', cap_bolt(8, 58), 'steel_black', [f * Pos(44, y, z) * Rot(0, 90, 0) for y in (-52, 52) for z in (709, 759)], fast=True); A('solenoid valve coil', soft(box(44, 98, -44, 4, 710, 758), 5), 'plastic_black', f)
    A('solenoid valve plug', soft(box(98, 122, -34, -6, 718, 750), 4), 'plastic_black', f); A('solenoid valve plug gland', hex_nut(16, 9) + tube(5.7, 11, 8, 18), 'steel_zinc', f * Pos(122, -20, 734) * Rot(0, 90, 0), fast=True); A('solenoid valve end cap', cyl(15, 0, 14) + cyl(9, 14, 22), 'steel_zinc', f * Pos(44, 32, 734) * Rot(0, 90, 0)); A('solenoid valve silencer', hex_nut(16, 8) + cyl(9, 8, 34), 'bronze', [f * Pos(22, y, 700) * Rot(180, 0, 0) for y in (-36, 36)], fast=True)
    fa = frame(AIR['p'], AIR['axis'], (1, 0, 0)); t = AIR_T
    A('starting air inlet flange', Pos(0, 0, -t) * (tube(46, 93.5, 1, t) - [q * cyl(8.8, -5, 60) for q in ring(8, 75.1)]) - Rot(0, 0, -22.5) * bar((0, 40, -t / 2), (0, 100, -t / 2), 4), 'cast_painted_green', fa); A('starting air inlet gasket', Pos(0, 0, -t) * tube(47, 66, 0, 1), 'gasket', fa)
    u = lambda x, y, z: tuple((SV * Pos(x, y, z)).position); a = (fa * Rot(0, 0, -22.5) * Pos(0, 93.5, -t / 2)).position; b = (fa * Rot(0, 0, -22.5) * Pos(0, 132, -t / 2)).position; y = -(math.hypot(a.X, a.Y) - SV_R) if False else SV_R - (Rot(0, 0, -SV_A) * Pos(a.X, a.Y, 0)).position.X
    K.tube_run([tuple(a), tuple(b), u(84, y, 506.5), u(84, -250, 506.5), u(84, -205, 550), u(84, -150, 560), u(84, -150, 735), u(84, -w, 735)], 12, 'copper', name='control air', r=20, **C); clip(A, K, u(84, -335, 506.5), tuple(Vector(*u(0, 1, 0)) - Vector(*u(0, 0, 0))), (0, 0, 1), 12, 'control air')
    # ---- relief valve
    A('relief valve body', turned([(12, 498), (76, 498), (76, 520), (44, 526, 10), (44, 660), (62, 664), (62, 680), (34, 680), (34, 560), (12, 548)]) + Pos(0, 0, 604) * Rot(-90, 0, 0) * cyl(30, 30, 92) + Pos(0, 0, 604) * Rot(-90, 0, 0) * cyl(56, 78, 92) - cyl(33.9, 560, 690) - Pos(0, 0, 604) * Rot(-90, 0, 0) * cyl(23, 20, 100), 'cast_painted_green', RV)
    A('relief valve gasket', tube(24, 48, SEAT, 498), 'copper', RV); A('relief valve disc', turned([(0, 546), (10.5, 546), (11, 547.7), (31, 558.6), (31, 574), (12, 578), (12, 590), (0, 590)]), 'stainless', RV); A('relief valve spindle', cyl(7, 590, 772), 'steel_ground', RV); A('relief valve spring', spring(24, 8, 128, 8), 'steel_bright', RV * Pos(0, 0, 598), fine=1.2); A('relief valve spring plate', turned([(7.2, 0), (30, 0), (30, 6), (18, 6), (18, 12), (7.2, 12)]), 'steel_turned', [RV * Pos(0, 0, 592), RV * Pos(0, 0, 732) * Rot(180, 0, 0)])
    A('relief valve bonnet', turned([(33.8, 681), (62, 681), (62, 696), (44, 702, 8), (40, 750), (24, 762), (13, 762), (13, 742), (33.8, 736)]), 'cast_painted_green', RV); A('relief valve adjusting screw', tube(7.3, 12.9, 732, 780) + tube(7.3, 17, 780, 792), 'brass', RV); A('relief valve lock nut', hex_nut(24, 12), 'brass', RV * Pos(0, 0, 762), fast=True)
    K.bolts([RV * q * Pos(0, 0, 696) for q in ring(6, 53)], 10, 32, True, name='relief valve bonnet', **C); K.studs([RV * q * Pos(0, 0, 520) for q in ring(4, 61, 45)], 20, 36, name='relief valve', **C)
    A('relief valve outlet pipe', pipe_solid([(0, 94, 604), (0, (RV_E - Vector(RV_P.X, RV_P.Y, 0)).length, 604), (0, (RV_E - Vector(RV_P.X, RV_P.Y, 0)).length, 390)], 60, 80, 4), 'steel_painted_green', RV); A('relief valve outlet flange', flange_disc(60, 56, 14, 4, 43, 12), 'steel_painted_green', RV * Pos(0, 92, 604) * Rot(-90, 0, 0)); K.bolts([RV * Pos(0, 106, 604) * Rot(-90, 0, 0) * q for q in ring(4, 43, 45)], 12, 28, True, name='relief valve outlet', **C)
    # ---- indicator valve and pressure transducer
    A('indicator valve gasket', tube(9, 22, 0, 2), 'copper', [IC * Pos(0, 0, SEAT), IC * Pos(0, 0, 570)]); A('indicator valve piece', tube(5, 22, 499, 570) + tube(5, 16.5, 474, 499.5) + Pos(0, 0, 535) * Rot(90, 0, 0) * cyl(15, 12, 40), 'stainless', IC)
    f = IC * Pos(0, 0, 584) * Rot(0, 45, 0); b = turned([(0, 562), (36, 562), (36, 598, 10), (24, 624, 12), (24, 640), (19, 643), (19, 664), (0, 664)]) + Pos(0, 0, 584) * Rot(0, 45, 0) * cyl(23, 0, 70) + box(-42, -30, -4, 4, 584, 600)
    b = b - cyl(22.3, 560, 572) - cyl(9, 570, 584) - cyl(4, 600, 665) - cyl(12, 646, 665) - Pos(0, 0, 584) * Rot(0, 45, 0) * (cyl(5, -5, 20) + cyl(13, 20, 80)); A('indicator valve body', b, 'cast_iron', IC, fine=.3)
    A('indicator valve seat', tube(6.5, 12.9, 20, 26), 'stainless', f); A('indicator valve spindle', turned([(0, 22), (3, 22), (9, 28), (9, 40), (6, 44), (6, 112), (0, 112)]) + box(-4.6, 4.6, -4.6, 4.6, 111, 126), 'steel_ground', f); A('indicator valve guide', tube(6.2, 12.9, 46, 72) + tube(6.2, 22, 70, 74) + (extrude(Pos(0, 0, 73) * RegularPolygon(18, 6, major_radius=False), 16) - cyl(6.2, 60, 100)), 'steel_zinc', f); A('indicator valve U nut', extrude(Pos(0, 0, 89) * RegularPolygon(12, 6, major_radius=False), 12) - cyl(6.1, 80, 110), 'steel_bright', f * Rot(0, 0, 14))
    A('indicator valve cap', turned([(19.2, 648), (27, 648), (27, 672, 3), (9, 674), (9, 680), (13, 681), (13, 688), (0, 688), (0, 666), (19.2, 666)]), 'steel_zinc', IC); lk = oring(4.2, 2.6); ch = [(-12, 678), (-20, 679.5), (-27.5, 677), (-33, 671), (-36, 663.5), (-37.5, 655.5), (-38.2, 647.5), (-38.5, 639.5), (-38.5, 631.5), (-38, 623.5), (-37, 615.5), (-36.2, 607.5), (-36, 600)]
    A('indicator valve cap chain link', lk, 'brass', [IC * Pos(x, 0, z) * Rot(0, math.degrees(math.atan2(ch[min(i + 1, 12)][0] - ch[max(i - 1, 0)][0], ch[min(i + 1, 12)][1] - ch[max(i - 1, 0)][1])), 0) * Rot(0, 90, 0) * Rot(90 * (i % 2), 0, 0) * Pos(0, 0, 0) for i, (x, z) in enumerate(ch)], fast=True)
    A('pressure transducer', turned([(0, 40), (11, 40), (11, 52), (15, 52), (15, 100), (10, 104), (10, 120), (0, 120)]), 'stainless', IC * Pos(0, 0, 535) * Rot(90, 0, 0))
    # ---- thermometer and vent of the ring space round the valve cage, on a level drilling that ends in a screwed plug
    a = frame(tuple(water(14)), tuple(WD * -1)); A('water drilling plug', extrude(RegularPolygon(20, 6, major_radius=False), 16) + cyl(25, -2.5, 2) + cyl(13.8, -36, 0), 'steel_zinc', a * Pos(0, 0, 2.5), fast=True)
    K.thermometer(tuple(water(180, 500 - 399)), (0, 0, 1), 210, name='cooling water', **C)
    q = water(330, 0); q = Pos(q.X, q.Y, J + 548); A('vent cock body', turned([(4, -20), (6.8, -20), (6.8, 2), (17, 2), (17, 18), (11, 20), (11, 60), (4, 60)]) + Pos(0, 0, 40) * Box(30, 30, 30), 'brass', q); A('vent cock handle', cyl(6, 0, 26) + box(-6, 6, -8, 70, 20, 25), 'plastic_red', q * Pos(15, 0, 40) * Rot(0, 90, 0)); 
    # ---- jacking screws, plugs
    K.add('jacking screw', hex_bolt(36, 420), 'steel_bright', [up * Rot(0, 0, a) * Pos(706, 0, 520) for a in (90, 270)], 'cylinder', fast=True); K.add('jacking screw lock nut', hex_nut(36, 20), 'steel_bright', [up * Rot(0, 0, a) * Pos(706, 0, 500) for a in (90, 270)], 'cylinder', fast=True)
    lp = [up * Rot(0, 0, a) * Pos(706, 0, 500) for a in (45, 135)]; A('lifting plug', turned([(0, -70), (20, -70), (23.8, -66), (23.8, 0), (34, 0), (34, 10, 3), (0, 10)]) - Pos(0, 0, 2) * extrude(RegularPolygon(12, 6), 20), 'steel_black', lp, fast=True)
    A('side lifting hole plug', turned([(0, -40), (24.8, -40), (24.8, 0), (0, 0)]) - Pos(0, 0, -18) * extrude(RegularPolygon(14, 6), 30), 'steel_black', [up * Rot(0, 0, a) * Pos(RC - 4, 0, 330) * Rot(0, 90, 0) for a in SIDE_A[1:]], fast=True)
    # ---- vent of the water guide ring: up the front with clips to a cock whose spout stands over a drip tray; the tray's drain goes back down beside it and ends open, where a drip is seen
    zt, yf = J + 505, -W - 5; p = [(GX, -784, J + 104), (GX, yf, J + 104), (GX, yf, zt), (GX, -742, zt)]; K.tube_run(p, 10, 'steel_painted_green', name='water guide vent', r=16, **C)
    for z in (190, 330, 450): clip(A, K, (GX, yf, J + z), (0, 0, 1), (0, -1, 0), 10, 'vent tube')
    clip(A, K, (GX, -775, zt), (0, 1, 0), (0, 0, 1), 10, 'vent tube'); q = Pos(GX, -716, J + 500); A('vent cock 2 block', soft(box(-14, 14, -26, 26, 0, 34), 2) + Pos(0, 0, 22) * Rot(0, -90, 0) * cyl(6, 10, 26), 'brass', q); A('vent cock 2 handle', cyl(5, 34, 46) + box(-34, 5, -5, 5, 46, 50), 'steel_zinc', q); A('vent cock 2 spout', pipe_solid([(GX - 24, -716, J + 522), (GX - 58, -716, J + 522), (GX - 58, -716, J + 506)], 9, 12), 'brass'); A('vent cock 2 screw', cap_bolt(6, 44), 'steel_zinc', [q * Pos(0, y, 34) for y in (-19, 19)], fast=True)
    tr = soft(box(-58, 58, -50, 50, 0, 26), 8, lambda b: b.edges().filter_by(Axis.Z)); tr = tr - box(-56, 56, -48, 48, 2, 40) - cyl(6, -5, 20, -40, -36); t0 = Pos(-190, -716, J + 500); A('drip tray', tr, 'steel_painted_green', t0); A('drip tray screw', cap_bolt(6, 12), 'steel_zinc', [t0 * Pos(x, y, 2) for x, y in ((-38, 34), (40, 34), (40, -34))], fast=True)
    x = -240; A('drip tray drain tube', pipe_solid([(x, -765.9, J + 505), (x, yf, J + 505), (x, yf, J + 90)], 10, 16), 'steel_painted_green')
    for z in (170, 300, 430): clip(A, K, (x, yf, J + z), (0, 0, 1), (0, -1, 0), 10, 'drain tube')
    # ---- thermocouples, junction box on the corner, cables
    for i, (x, y) in enumerate(TC): A('cover thermocouple', cyl(3, 310, 500) + extrude(Pos(0, 0, 500) * RegularPolygon(12, 6), 12) + cyl(8, 512, 540) + cyl(5, 540, 552), 'stainless', up * Pos(x, y, 0))
    f = frame((85, -W, J + 356), (0, -1, 0), (1, 0, 0)); A('junction box bracket', box(-55, 55, -60, 108, .2, 8), 'steel_painted_green', f); K.bolts([f * Pos(x, 92, 8) for x in (-36, 0, 36)], 12, 8, False, name='junction box bracket', **C)
    b = f * Pos(0, 0, 8); K.junction(b.position, (0, -1, 0), 200, 150, 66, name='cover sensors', cables=0, mat='steel_painted_beige', **C)
    g = [b * Pos(76 - 38 * i, -75, 32) * Rot(90, 0, 0) for i in range(5)]; A('cable gland', hex_nut(18, 14) + tube(5.7, 13, 13, 28), 'brass', g[:4], fast=True); A('trunk cable gland', hex_nut(24, 16) + tube(9.2, 16, 15, 34), 'brass', g[4], fast=True)
    zc = J + 505.8; c = (IC * Pos(0, -118, 535)).position; W1, W2 = 'plate_white', 'steel_painted_grey'
    def drop(i):             # over the front edge beside the box, down, a loop, up into its gland; each hangs a little differently
        x = 201 + 15 * i; e = g[i].position; m = e.X
        return [(x, -640 - 12 * i, zc), (x - 1, -730, zc), (x, -790, zc + 2), (x + 1, -817, zc + 5), (x + 2, -835, zc - 26), (x + 4, -833, J + 380), (x + 5, -838, J + 276), (x - 6 - 4 * i, -850, J + 206 - 9 * i), ((x + m) / 2, -864, J + 172 - 15 * i), (m + 16, e.Y - 1, J + 196 - 10 * i), (m + 1, e.Y, J + 232), (m, e.Y, J + 262), (m, e.Y, J + 285)]
    lane = lambda i: [(612 - 13 * i, -262 - 4 * i, zc), (560 - 8 * i, -424 + 10 * i, zc), (470 - 8 * i, -524 + 12 * i, zc), (352 - 10 * i, -590 + 13 * i, zc)]
    A('transducer cable', hang([(c.X, c.Y, c.Z), (c.X + 3, c.Y - 26, c.Z - 5), (c.X + 2, 50, zc + 4), (694, -20, zc), (676, -130, zc)] + lane(0) + drop(3), 11), W1)
    x, y = TC[0]; A('thermocouple cable, rear', hang([(x, y, J + 550), (x + 3, y - 4, J + 590), (x + 34, y - 30, J + 596), (x + 78, y - 84, J + 524), (330, 540, zc), (440, 446, zc), (556, 304, zc), (600, 212, zc), (640, 100, zc), (668, -20, zc), (655, -140, zc)] + lane(1) + drop(2), 11), W1)
    x, y, z = (SV * Pos(286, -20, 734)).position; A('solenoid valve cable', hang([(x, y, z), (x + 20, y + 14, z - 5), (x + 56, y + 12, z - 60), (x + 74, y - 30, J + 560), (x + 60, y - 90, zc + 2)] + lane(2)[1:] + drop(1), 11), W1)
    x, y = TC[1]; A('thermocouple cable, front', hang([(x, y, J + 550), (x + 3, y - 2, J + 586), (x + 30, y - 6, J + 590), (x + 60, y - 14, J + 530), (x + 77, y - 50, zc)] + drop(0)[2:], 11), W2)
    for i, (p, d) in enumerate((((694, -20, zc), (.05, 1, 0)), ((668, -20, zc), (0, 1, 0)))): clip(A, K, p, d, (0, 0, 1), 11)
    tie = extrude(RectangleRounded(42, 15, 6.5) - RectangleRounded(39.2, 12.2, 5.4), 5) + box(20, 27, -4, 4, -1, 6)
    for k in (1, 2, 3): p, a, b = (Vector(*lane(j)[k]) for j in (1, 0, 2)); A('cable tie', tie, 'plastic_black', frame(tuple(p), tuple((b - a).cross(Vector(0, 0, 1))), tuple(b - a)) * Pos(0, 0, -2.5), fast=True)
    for i in range(4): clip(A, K, (205 + 15 * i, -834, J + 400), (0, 0, 1), (0, -1, 0), 11, 'cable') if i in (0, 3) else None
    # ---- number plates, numbers painted by hand on the starting valves
    for i in range(1, 15):
        q = Pos(L.X(i) - 186, -W, J + 330) * Rot(90, 0, 0); K.add('cylinder number plate', NP, 'aluminium', q); K.add(f'cylinder number {i}', extrude(Text(str(i), 76, font_style=FontStyle.BOLD, align=(Align.CENTER, Align.CENTER)), .9), 'plastic_black', q * Pos(0, 0, 2)); K.add('cylinder number plate rivet', rev([(0, -8), (3, -8), (3, 0), (5, 0), (3.6, 2.6), (0, 3.2)]), 'steel_bright', [q * Pos(a * 46, b * 43, 2) for a in (-1, 1) for b in (-1, 1)], fast=True)
        q = Pos(L.X(i), 0, 0) * SV * Pos(2 * (i % 4) - 3, -6 + 5 * (i % 3), 779.2) * Rot(0, 0, -16 + (i * 37) % 33); K.add(f'painted number {i}', extrude(Text(str(i), 62, align=(Align.CENTER, Align.CENTER)), .4), 'steel_painted_white', q * Pos(0, 4, 0)); K.add('painted number underline', box(-26, 24, -29.5, -25.5, 0, .4), 'steel_painted_white', q)
NP = plate(106, 100, 2, 8); PR = ((51.4, 574), (51.4, 590), (88, 628), (67, 682))      # number plate; seals on the starting valve's piston (radius, height)

SHOTS = {'close': dict(eye=(-900, -2600, 10500), at=(0, -150, 9050), fov=34), 'cut': dict(eye=(2600, -1500, 9900), at=(0, -80, 8980), fov=30, cut=(0, 1000, -1000, 1000, 6000, 9600)), 'cut_start': dict(eye=(2100, -2300, 9950), at=(340, -340, 9050), fov=22, cut=(339.4, 1000, -1000, -339.4, 6000, 9600)), 'cut_y': dict(eye=(700, -2700, 9700), at=(0, 0, 8900), fov=32, cut=(-1000, 1000, -1000, 0, 6000, 9600)),
 'start': dict(eye=(700, -1700, 9850), at=(40, -520, 9200), fov=26), 'indicator': dict(eye=(1400, -350, 9750), at=(650, 220, 9180), fov=20), 'corner': dict(eye=(1500, -2100, 9900), at=(560, -640, 9010), fov=26), 'under': dict(eye=(-1700, -2100, 8300), at=(0, 0, 8650), fov=28), 'back_side': dict(eye=(-1500, 2300, 10100), at=(-200, 300, 9100), fov=28)}
