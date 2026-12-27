"""Bedplate: cast cross girders with the main bearings, welded side girders bolted together in the gear bay, oil pan with the bearing oil main, holding down, thrust bearing.
Drawn after the maker's sheets (FD11 and OPS11 in refs/sources.json): D8 = final/p008 (foundation), D9 = final/p009 (main bearing), D6, D7 = final/p006, p007 (sections), M = manual/p167 to p170. Numbers come from engine.json or are read off those sheets.
Assumed (not printed there): fillets, core web 90 and pocket floors, wing plates 40, screws under M42, oil branch 60, post and U bolt sizes, stud M64 for the printed 72 hole, sleeve and spherical washers, epoxy chocks 330 x 245 x 60, side stoppers, sensor and its conduit, end casing sheet 8, joint bolts M42 in the gear bay."""
from cad.dense.kit import *
ZB, ZF, ZP, ZT = L.Z['bed'], L.Z['foot'], L.Z['pan'], L.Z['tanktop']
RJ, RS, W, WS = L.v('geometry.main_journal_diameter') / 2, L.v('bearing.saddle_bore') / 2, 202.5, 212.5         # journal, housing bore, half the saddle, half the shell (D9 type I)
BW = 168                                                                          # half width of the girder's body, D9
SX, SY, NZ, CT = L.v('bearing.stud_x'), L.v('bearing.stud_y'), ZB + L.v('bearing.cover_seat'), L.v('bearing.cover_top')   # cap studs, their nut seat, top of the cap
HY, Y0, Y1, YO, YP = 1090, 2017, 2057, 2240, 1420                                 # half the casting, outer wall from and to, edge of the foot (D8 section F-F: 183), top edge of the pan
TX = L.PORTS['tie_rod']['x']; TY, TB = 912, 93
HX, HOLDY = (-655, -225, 225, 655), 2150                                          # holding down holes of a cylinder and their distance from the middle, D8
JX = (-440, 0, 440)                                                               # jacking screws M70x2, D8 section J-J
XT = -840 - L.v('shaft_line.thrust_bearing_span')                                 # the first bearing, behind the thrust collar, -1750
CA, CB, CR = L.v('crank.collar_x0'), L.v('crank.collar_x1'), L.v('crank.collar_radius')
XA, XE, GX = -1900, 23950, L.GEAR_X                                               # both ends of the bedplate (D8), joint of its two halves
OM = dict(y=885, z=-2250, od=168)                                                 # bearing oil main in the pan, D6 and D7
OFL = [f if isinstance(f, (tuple, list)) else f for f in L.PORTS['oil_main'].get('flanges', [])]
HALF = [Pos(0, 0, 0), Rot(0, 0, 180)]
G, GI, CG, CI = 'steel_painted_green', 'steel_painted_cream', 'cast_painted_green', 'cast_painted_cream'
# ------------------------------------------------------------------ outlines with rounded corners
def outline(pts):
    """Closed face in the XY plane from (a, b) or (a, b, radius) corners."""
    n = len(pts); v = [Vector(p[0], p[1], 0) for p in pts]; r = [p[2] if len(p) > 2 else 0 for p in pts]; legs = [(v[(i + 1) % n] - v[i]).length for i in range(n)]; a, m, b = [], [], []
    for i in range(n):
        u, w = (v[i - 1] - v[i]).normalized(), (v[(i + 1) % n] - v[i]).normalized(); c = max(-1, min(1, u.dot(w))); half = math.acos(c) / 2
        if r[i] <= 0 or c < -.9995: a.append(v[i]); m.append(None); b.append(v[i]); continue
        t = min(r[i] / math.tan(half), legs[i - 1] * .48, legs[i] * .48); q = t * math.tan(half); bi = (u + w).normalized(); a.append(v[i] + u * t); b.append(v[i] + w * t); m.append(v[i] + bi * (q / math.sin(half) - q))
    e = []
    for i in range(n):
        if m[i] is not None: e.append(ThreePointArc(a[i], m[i], b[i]))
        if (a[(i + 1) % n] - b[i]).length > 1e-4: e.append(Line(b[i], a[(i + 1) % n]))
    return make_face(Wire(e))
def yz(pts, x0, x1): return extrude(Plane.YZ.offset(x0) * (outline(pts) if isinstance(pts, list) else pts), amount=x1 - x0, dir=(1, 0, 0))
def xz(pts, y0, y1): return extrude(Plane(origin=(0, y0, 0), x_dir=(1, 0, 0), z_dir=(0, -1, 0)) * (outline(pts) if isinstance(pts, list) else pts), amount=y1 - y0, dir=(0, 1, 0))
def xc(r, x0, x1, y=0, z=0): return Pos((x0 + x1) / 2, y, z) * Rot(0, 90, 0) * Cylinder(r, x1 - x0)
def yc(r, y0, y1, x=0, z=0): return Pos(x, (y0 + y1) / 2, z) * Rot(90, 0, 0) * Cylinder(r, y1 - y0)
def revx(pts, a0=0, a1=360):
    """Turned about the shaft from (r, x) points, from angle a0 to a1 (degrees, 0 at +y, 90 up)."""
    q = revolve(make_face(Polyline(*[(x, r, 0) for r, x in pts], close=True)), Axis.X, a1 - a0); return Rot(a0, 0, 0) * q if a0 else q
def arc_x(r0, r1, x0, x1, a0, a1): return revx([(r0, x0), (r1, x0), (r1, x1), (r0, x1)], a0, a1)
def rect(x0, x1, y0, y1, r): return [(x0, y0, r), (x1, y0, r), (x1, y1, r), (x0, y1, r)]
@memo
def rung(w=295, d=62, h=62, r=12):
    """Bent bar rung standing on the plane x = 0: out, then down, so a boot cannot slide off sideways (D6, D7)."""
    c = [(0, -w / 2, h), (d, -w / 2, h), (d, -w / 2, 0), (d, w / 2, 0), (d, w / 2, h), (0, w / 2, h)]; pts = [c[0]]
    for i in range(1, 5):
        u, v = (Vector(*c[i - 1]) - Vector(*c[i])).normalized(), (Vector(*c[i + 1]) - Vector(*c[i])).normalized(); m = Vector(*c[i]) + (u + v) * 26
        pts += [tuple(m - (v * math.cos(t) + u * math.sin(t)) * 26) for t in (0, math.pi / 6, math.pi / 3, math.pi / 2)]
    return sweep(Plane(origin=pts[0], z_dir=(1, 0, 0)) * Circle(r), Polyline(*(pts + [c[5]])), transition=Transition.RIGHT)

def weld(p, q, u, v, a=11):
    """Fillet weld in a corner from p to q; its legs lie along u and v."""
    p, q, u, v = Vector(*p), Vector(*q), Vector(*u), Vector(*v); f = make_face(Polyline(p, p + u * a, p + (u + v) * a * .62, p + v * a, close=True)); return extrude(f, amount=(q - p).length, dir=tuple(q - p))

# ------------------------------------------------------------------ the casting (D8 section D-D and details B, C; D9; M p167)
def girder(W, BW):
    s = yz([(-HY, ZF), (HY, ZF), (HY, ZB - 6), (RS, ZB - 6), (RS, 0), (-RS, 0), (-RS, ZB - 6), (-HY, ZB - 6)], -BW, BW)
    rim = revx([(RS - 60, -W), (585, -W), (640, -BW), (640, BW), (585, W), (RS - 60, W)], 180, 360); chk = [yz([(sy * RS, 0), (sy * 600, 0), (sy * 600, ZB - 6), (sy * RS, ZB - 6)], -W, W) for sy in (1, -1)]
    f = outline([(50, -1685), (740, -1685), (740, 305), (628, 305), (628, -60), (50, -400)]) - Circle(640); f = f.faces().sort_by(SortBy.AREA)[-1]
    for r in (62, 45, 30, 15):
        try: q = fillet(f.vertices(), r); f = q; break
        except Exception: pass
    c = soft(extrude(f, BW + 10 - 45), 34, lambda q: q.faces().sort_by(Axis.Z)[0].edges()); c = Pos(45, 0, 0) * Plane.YZ.location * c; c = c - revx([(0, 40), (840, 40), (640, BW), (640, BW + 20), (0, BW + 20)]); cut = []
    for sx in (1, -1):
        d = c if sx > 0 else mirror(c, Plane.YZ); cut += [d, mirror(d, Plane.XZ)]
    s = (s.fuse(rim, *chk) - xc(RS, -W - 5, W + 5)).cut(*cut)
    pad = [tube(TB - 1, 178, ZF - 40, ZF + 1).moved(Pos(x, sy * TY, 0)) for x in TX for sy in (1, -1)] + [box(-105, 105, -105, 105, ZF - 8, ZF + 1)]; s = s.fuse(*pad)
    return s.cut(*[xc(95, -60, 60, sy * 400, -1380) for sy in (1, -1)], *[cyl(TB, ZF - 50, ZB + 5, x, sy * TY) for x in TX for sy in (1, -1)], *[cyl(36, 92, ZB + 5, sx * SX, sy * SY) for sx in (1, -1) for sy in (1, -1)],
        cyl(23, ZF - 20, -RS + 5), arc_x(RS - 5, RS + 12, -22, 22, 188, 352), *[yc(12.2, RS - 5, RS + 46, 0, -38) if sy > 0 else yc(12.2, -RS - 46, -RS + 5, 0, -38) for sy in (1, -1)], *([Rot(-145, 0, 0) * Pos(150, 0, 0) * yc(7, RS - 5, 760), Rot(-145, 0, 0) * Pos(150, 0, 0) * yc(17, 652, 760)] if BW == 168 else []))
def cap(W, tf):
    """Bearing cover (D9): an I in section, lined with white metal, its ends on the shims."""
    zt, ys = CT, SY; h = [(126, zt, 6), (126, zt - 22, 14), (330, zt - 62, 300), (512, NZ, 6), (ys + 74, NZ, 8), (ys + 74, NZ - 158, 8), (522, NZ - 170, 60), (500, ZB + 60, 110), (RS - .3, ZB - 12, 20), (RS - .3, 24, 0)]
    s = yz(h + [(-p[0], *p[1:]) for p in reversed(h)], -W, W) - xc(RJ + 3.3, -W - 5, W + 5)
    side = outline([(-498, 420), (498, 420), (498, 1000), (-498, 1000)]) - Circle(616); side = side.faces().sort_by(Axis.Y)[-1]; k = [(-430, 690, 90), (-300, 800, 200), (0, 846, 700), (300, 800, 200), (430, 690, 90), (330, 560, 70), (0, 632, 500), (-330, 560, 70)]
    cut = [yz(side, tf, W + 5), yz(side, -W - 5, -tf), yz(k, 40, tf + 5), yz(k, -tf - 5, -40)] + [cyl(37, NZ - 200, NZ + 5, sx * SX, sy * ys) for sx in (1, -1) for sy in (1, -1)] + [cyl(8.4, zt - 42, zt + 5, 0, y) for y in (-60, 0, 60)]
    return s.cut(*cut)
def threaded(r, z0, z1, p=6):
    """(r, z) points of a big thread: grooves of 60 degrees."""
    n = int((z1 - z0) / p); return [q for i in range(n) for q in ((r - p * .5, z0 + i * p), (r, z0 + (i + .5) * p))] + [(r - p * .5, z0 + n * p)]

def lower_shell(w):
    key = [box(-18.3, 18.3, *(sorted((sy * (RJ + 14), sy * (RS + 5)))), -64, 5) for sy in (1, -1)]; ob = [Rot(a, 0, 0) * yc(12, RJ - 5, RS + 5, x) for a in (-10, 190) for x in (-w * .45, w * .45)]; cut = key + ob + [box(-w * .62, w * .62, *sorted((sy * (RJ - 40), sy * (RJ + 9))), -58, 5) for sy in (1, -1)]
    return arc_x(RJ + 3.3, RS - .05, -w, w, 180, 360).cut(*cut), arc_x(RJ + .3, RJ + 3.3, -w + 3, w - 3, 180, 360).cut(*cut)
def bearing(K):
    """Everything that stands at one main bearing: the sixteen of type I, and the narrow one behind the thrust collar (D9 type II: cover 320, shell 340)."""
    A = Pos(XT, 0, 0)
    def B(name, solid, mat, at=None, fast=False, a=None, ata=None):
        at = [at] if isinstance(at, Location) else at or [Pos(0, 0, 0)]; K.add(name, solid, mat, at, 'bearing', 'fixed', fast)
        if a is not False: K.add(name, a or solid, mat, [A * q for q in (ata or at)], 'engine', 'fixed', fast)
    K.add('cross girder casting', girder(W, BW), CI, None, 'bearing'); K.add('cross girder casting', girder(160, 151), CG, A)
    def seat(w, sy): return box(-w, w, *sorted((sy * 601, sy * HY)), ZB - 6, ZB) - [cyl(TB, 0, 900, x, sy * TY) for x in TX] - [cyl(36.2, 0, 900, sx * SX, sy * SY) for sx in (1, -1)]
    for sy, nm in ((1, 'exhaust side'), (-1, 'fuel side')): B('machined seat of the frame, ' + nm, seat(BW, sy), 'steel_turned', a=seat(151, sy)); B('machined cheek of the saddle, ' + nm, box(-W, W, *sorted((sy * RS, sy * 600.5)), ZB - 6, ZB) - [cyl(36.2, 0, 900, sx * SX, sy * SY) for sx in (1, -1)], 'steel_turned', a=box(-160, 160, *sorted((sy * RS, sy * 600.5)), ZB - 6, ZB) - [cyl(36.2, 0, 900, sx * SX, sy * SY) for sx in (1, -1)])
    B('main bearing cap', cap(W, 123), CI, a=cap(160, 130)); B('cap white metal', arc_x(RJ + .3, RJ + 3.3, -W + 2, W - 2, 2.9, 177.1), 'white_metal', a=arc_x(RJ + .3, RJ + 3.3, -158, 158, 2.9, 177.1))
    l1, w1 = lower_shell(WS); l2, w2 = lower_shell(170); B('main bearing lower shell', l1, 'steel_turned', a=l2); B('lower shell white metal', w1, 'white_metal', a=w2)
    # shims, keys and pins at the joint, M p167 detail A
    def shim(w, z0, z1): return box(-w, w, RJ + .6, RS - .4, z0, z1) - box(-18.4, 18.4, RJ + 14, RS + 5, -5, 40) - [cyl(6.4, -5, 40, x, RJ + 24) for x in (-w * .72, w * .72)] - ([cyl(10.5, -1, 9, x, RJ + 24) for x in (-w * .72, w * .72)] if z0 < 5 else [])
    B('shim', shim(188, .3, 19), 'steel_ground', HALF, a=shim(150, .3, 19)); B('adjusting shim', shim(188, 19, 23.8), 'brass', HALF, a=shim(150, 19, 23.8)); B('shim screw', cap_bolt(12, 40), 'steel_black', [q * Pos(sx * 135.4, RJ + 24, 12) * Rot(180, 0, 0) for q in HALF for sx in (1, -1)], True, ata=[q * Pos(sx * 108, RJ + 24, 12) * Rot(180, 0, 0) for q in HALF for sx in (1, -1)])
    B('joint key', soft(box(-18, 18, RJ + 14.3, RS - .5, -63.5, 18.7), 1.5) - yc(12, 400, 700, 0, -38), 'steel_ground', HALF); B('locating pin', yc(11.9, RJ + 18, RS + 45, 0, -38), 'steel_ground', HALF)
    # cap studs with round nuts, D9
    st = [Pos(sx * SX, sy * SY, 0) for sx in (1, -1) for sy in (1, -1)]
    B('main bearing cap stud', rev([(0, 99), (24, 99), (32, 118), (32, 225), (21, 300), (21, NZ - 90), (32, NZ - 70)] + threaded(32, NZ - 34, NZ + 126, 10) + [(26, NZ + 132), (0, NZ + 132)]), 'steel_bright', st)
    B('main bearing cap nut', rev([(32.1, 0), (52, 0), (66, 14), (66, 58), (62, 62), (32.1, 62)]) - [Rot(0, 0, 45 * i) * Pos(66, 0, 38) * Rot(0, 90, 0) * Cylinder(6.5, 34) for i in range(8)], 'steel_bright', [a * Pos(0, 0, NZ + 10) * Rot(0, 0, 11 + 17 * i) for i, a in enumerate(st)]); B('cap nut washer', tube(33, 68, 0, 10), 'steel_turned', [a * Pos(0, 0, NZ) for a in st])
    B('cap lifting plug', cap_bolt(16, 30), 'steel_black', [Pos(0, y, CT) for y in (-60, 0, 60)], True)
    for i in range(17): K.add('bearing number stamp', extrude(Text(str(i + 1), 54), .8), 'steel_black', Pos((XT if i == 0 else L.BEARING_X[i - 1]) + 78, 0, CT) * Rot(0, 0, -90), fine=.6)
    # tie rod: tube through the casting, thick washer and round nut, bare under the girder (D6); the rod itself comes from the jackets
    tr = [Pos(x, sy * TY, 0) for x in TX for sy in (1, -1)]
    B('tie rod tube', tube(82, TB - .3, ZF - 39, ZB - 30), 'steel_plate_raw', tr); B('tie rod lower washer', rev([(73, ZF - 80), (172, ZF - 80), (176, ZF - 76), (176, ZF - 40), (84, ZF - 40), (73, ZF - 52)]), 'steel_turned', tr)
    B('tie rod lower nut', rev([(70.6, 0), (120, 0), (126, 6), (126, 118), (112, 140), (70.6, 140)]) - [Rot(0, 0, 45 * i) * Pos(126, 0, 70) * Rot(0, 90, 0) * Cylinder(10, 50) for i in range(8)], 'steel_bright', [a * Pos(0, 0, -1880) * Rot(180, 0, 9 * i) for i, a in enumerate(tr)])
    # wings: two plates a side that carry the casting to the outer wall, and what lies between them
    wing = yz([(HY + .2, -1757), (Y0 - .2, -1757), (Y0 - .2, 346.8), (HY + .2, 346.8)], 110, 150) - [xc(38, 100, 160, y, z) for y in (HY, Y0) for z in (-1758, 347)] - [xc(125, 100, 160, 1240, z) for z in (-690, -1150)] - [xc(8, 100, 160, 1155, z) for z in (150, -800, -1500)]
    wat = [Pos(0, 0, 0), Pos(-260, 0, 0), Rot(0, 0, 180), Rot(0, 0, 180) * Pos(-260, 0, 0)]; B('girder wing plate', wing, GI, wat)
    B('wing hole collar', Rot(0, 90, 0) * tube(109, 125, -34, 34), GI, [q * Pos(130, 1240, z) for q in wat for z in (-690, -1150)])
    def ears(w, z0, z1): o = box(-w, w, HY + .2, 1799.8, z0, z1); return o + box(-349, 349, 1456, 1799.8, z0, z1) - [cyl(15.1, 385.8, 420, sx * 300, 1645) for sx in (1, -1)] if w == W else o
    def wt(w): return ears(w, 347, 394) - [cyl(30, 300, 420, 0, 1400)], ears(w, 394, 400) - [cyl(30, 300, 420, 0, 1400)], box(-w, w, HY + .2, YP - .2, -1800, -1757)
    t1, t2 = wt(W), wt(160); B('wing top plate', t1[0], GI, HALF, a=t2[0]); B('machined seat on the wing', t1[1], 'steel_turned', HALF, a=t2[1]); B('wing bottom plate', t1[2], GI, HALF, a=t2[2]); B('wing vent plug', cap_bolt(56, 40), 'steel_black', [q * Pos(0, 1400, 370) for q in HALF], True)
    dia = box(-109.8, 109.8, HY + .2, Y0 - .2, -8, 8) - cyl(70, -20, 20, 0, 1330) - cyl(70, -20, 20, 0, 1760) - [cyl(28, -20, 20, sx * 110, y) for sx in (1, -1) for y in (HY, Y0)]; B('wing cross plate', dia, GI, [q * Pos(0, 0, z) for q in HALF for z in (-60, -480, -920, -1420)])
    B('wing weld to the wall', weld((150, Y0, -1715), (150, Y0, 305), (1, 0, 0), (0, -1, 0)), GI, HALF); B('wing weld to the wall', weld((-150, Y0, -1715), (-150, Y0, 305), (-1, 0, 0), (0, -1, 0)), GI, HALF)
    B('wing weld to the casting', bar((130, HY - 1, -1715), (130, HY - 1, 305), 5) - box(0, 300, 0, HY + .2, -2000, 500) + weld((150, HY + .2, -1715), (150, HY + .2, 305), (0, 1, 0), (-.001, 0, 0)) if False else weld((110, HY, -1715), (110, HY, 305), (-1, 0, 0), (0, 1, 0)), GI, HALF); B('wing weld to the casting', weld((-110, HY, -1715), (-110, HY, 305), (1, 0, 0), (0, 1, 0)), GI, HALF)
    B('wing weld to the top plate', weld((150, 1170, 347), (150, Y0 - 40, 347), (1, 0, 0), (0, 0, -1)), GI, HALF); B('wing weld to the top plate', weld((-150, 1170, 347), (-150, Y0 - 40, 347), (-1, 0, 0), (0, 0, -1)), GI, HALF)
    K.add('wall butt weld', bar((0, Y1 - 3, -1290), (0, Y1 - 3, 336), 6), G, HALF, 'bearing')
    # rungs in the crank pits, five a side (D6, D8)
    pit = [106 - 373 * i for i in range(5)]; rg = lambda sxs: [Pos(sx * 150, sy * 1535, z) * Rot(0, 0, 0 if sx > 0 else 180) for sx in sxs for sy in (1, -1) for z in pit]; B('crank pit rung', rung(), GI, rg((1, -1)), a=False)
    B('rung weld', rev([(11, -.5), (21, -.5), (13, 8), (11, 8)]), GI, [q * Pos(0, dy, 62) * Rot(0, 90, 0) for q in rg((1, -1)) for dy in (-147.5, 147.5)], True, a=False)
    # oil: branch from the main in the pan to the block under the girder, up its bore, round the shell in a groove (D6, D7, M p167)
    y, z, od = OM['y'], OM['z'], OM['od']; b = 60; pts = [(0, y - od / 2 + 4, z), (0, 0, z), (0, 0, ZF - 26)]
    for per, q in (('bearing', 0), ('engine', XT)):
        K.add('bearing oil branch pipe', pipe_solid(pts, b, 95, 7), GI, Pos(q, 0, 0), per); K.flange((q, 730, z), (0, 1, 0), b, per, GI, name='bearing oil branch')
    B('bearing oil block', soft(plate(200, 150, 22, 16, [(sx * 78, sy * 52, 18) for sx in (1, -1) for sy in (1, -1)]), 1.5) - cyl(30.1, -5, 5.9) - cyl(23, 0, 30), GI, Pos(0, 0, ZF - 31.8)); B('oil block gasket', plate(196, 146, 1.6, 14) - cyl(28, -5, 30), 'gasket', Pos(0, 0, ZF - 9.7)); B('oil block screw', hex_bolt(16, 50), 'steel_bright', [Pos(sx * 78, sy * 52, ZF - 31.8) * Rot(180, 0, 0) for sx in (1, -1) for sy in (1, -1)], True)
    B('branch weld to the main', Pos(0, y - od / 2 + 3, z) * Rot(90, 0, 0) * Torus(33, 6), GI)
    # post with saddle and U bolt under the main, D7
    pw = Pos(-215, y, 0); B('oil main post', tube(47, 55, ZP + 14, z - od / 2 - 14), GI, pw, ata=[Pos(215, y, 0)]); B('oil main saddle', box(-40, 40, -120, 120, z - od / 2 - 14, z - od / 2 + 6) - xc(od / 2 + .2, -60, 60, 0, z) - [cyl(8.5, z - 150, z, 0, s * (od / 2 + 9)) for s in (1, -1)], GI, pw, ata=[Pos(215, y, 0)])
    ru = od / 2 + 9; ub = (Pos(0, 0, z) * Rot(0, 90, 0) * Torus(ru, 8) & box(-20, 20, -200, 200, z, z + 200)) + cyl(8, z - od / 2 - 48, z, 0, ru) + cyl(8, z - od / 2 - 48, z, 0, -ru); B('oil main U bolt', ub, 'steel_zinc', pw, ata=[Pos(215, y, 0)]); B('U bolt nut', hex_nut(16), 'steel_zinc', [pw * Pos(0, s * (od / 2 + 9), z - od / 2 - 14 - 13) for s in (1, -1)], True, ata=[Pos(215, y + s * (od / 2 + 9), z - od / 2 - 27) for s in (1, -1)])
    B('pan frame under the girder', pan_frame(), GI, Pos(95, 0, 0), ata=[Pos(95, 0, 0)])
    # temperature sensor of the lower shell, its tube along the girder and through the wall
    a = math.radians(35); e = (0, -math.cos(a), -math.sin(a)); f = Location(Plane(origin=(150, e[1] * 546, e[2] * 546), z_dir=e)); r1 = 688; p = [(150, e[1] * r1, e[2] * r1), (174, -655, -450), (174, -1096, -450), (157, -1130, -450), (157, -2064, -450)]
    B('bearing temperature sensor', cyl(6, 0, 142) + cyl(13, 108, 118) + Pos(0, 0, 118) * extrude(RegularPolygon(14, 6), 22), 'stainless', f, a=False); K.tube_run(p, 10, 'steel_zinc', 'bearing', 'sensor', 5, (-1, 0, 0), r=22)
    K.junction((215, -Y1, -450), (0, -1, 0), 150, 110, 66, 'bearing', 'bearing sensor', (0, 0, -1), 1, length=648, mat='steel_painted_grey')

def pan_frame():
    """Deep frame inside the pan with rounded corners and drain holes, D6 and M p168."""
    o = [(YP - 18.5, -1803), (1038.5, ZP + 14.4, 34), (-1038.5, ZP + 14.4, 34), (-YP + 18.5, -1803)]; i = [(1185, -1790), (948, -2354, 130), (-948, -2354, 130), (-1185, -1790)]
    return (yz(o, -8, 8) - yz(i, -20, 20)) - [xc(32, -20, 20, y, ZP + 14) for y in (-880, -520, -160, 160, 520, 880)]
def bay(K, a, b, at0, per, hold, jacks, chocks, name='', holes=(), ops=(), frames=(), pan=None, rungs=True, blank=True, wire=None):
    """One length of the welded side girders, foot and pan from x = a to b."""
    at = [q0 * q for q0 in at0 for q in HALF]; m, h = (a + b) / 2, (b - a) / 2
    def both(xs): return [q0 * p for q0 in at0 for x in xs for p in (Pos(x, 0, 0), Pos(x, 0, 0) * Rot(0, 0, 180))]
    def S(nm, solid, mat, places=None, fast=False): K.add(name + nm, solid, mat, places or both([m]), per, 'fixed', fast)
    even = all(any(abs(2 * m - x - y) < .1 for y in q) for q in (hold, jacks, holes, [o[0] for o in ops]) for x in q) and wire is None
    def D(nm, fn, mat):
        """A plate with holes: one solid for both sides where the bay is even, else one for each side."""
        for sg in ((1,) if even else (1, -1)): K.add(name + nm, fn(sg), mat, [q0 * Pos(m, 0, 0) * q for q0 in at0 for q in (HALF if even else [HALF[0 if sg > 0 else 1]])], per)
    cut = lambda sg: [xz(rect(sg * (x - m) - w / 2, sg * (x - m) + w / 2, z - hh / 2, z + hh / 2, 70), Y0 - 10, Y1 + 10) for x, w, hh, z in ops] + ([xz(Pos(sg * (wire - m), -450) * Circle(5.3), Y0 - 10, Y1 + 10)] if wire is not None and sg < 0 else [])
    tf = outline([(-h, 1800), (-235, 1800, 30), (-235, 1960, 60), (235, 1960, 60), (235, 1800, 30), (h, 1800), (h, YO), (-h, YO)]) if h > 700 else outline([(-h, 1800), (h, 1800), (h, YO), (-h, YO)])          # notched for the swing of the rod's bottom end, which reaches y 1931 at z 300
    S('top flange plate', Pos(0, 0, 347) * extrude(tf, 47), G); S('machined top face', Pos(0, 0, 394) * extrude(tf, 6), 'steel_turned')
    D('outer wall plate', lambda sg: box(-h, h, Y0 + 7, Y1, -1758, 347) - cut(sg), G); D('inside of the outer wall', lambda sg: box(-h, h, Y0, Y0 + 7, -1758, 347) - cut(sg), GI)
    # foot box, D8 sections E-E, F-F, J-J: top plate 53, side plate, base plate 42, printed holes of 72
    H = lambda sg, xs, r, z0, z1: [cyl(r, z0, z1, sg * (x - m), HOLDY) for x in xs]
    S('foot base plate, inside', box(-h, h, YP, Y0 + 20, -1800, -1758), GI); D('foot base plate', lambda sg: box(-h, h, Y0 + 20, YO, -1800, -1758) - H(sg, hold, 36, -1850, -1700) - H(sg, jacks, 35.2, -1850, -1700), G); D('foot top plate', lambda sg: box(-h, h, Y1, YO, -1353, -1300) - H(sg, tuple(hold) + tuple(jacks), 36, -1400, -1250), G)
    D('foot side plate', lambda sg: box(-h, h, 2214, YO, -1758, -1353) - [Pos(sg * (x - m), 2227, -1555) * Rot(90, 0, 0) * Cylinder(150, 60) for x in holes], G)
    if holes: S('foot hole rim', Rot(90, 0, 0) * tube(136, 149.8, -34, 14), G, [q * Pos(0, 2227, -1555) for q in both(holes)])
    for z, sg in ((347, -1), (-1300, 1)): S('long weld', weld((-h, Y1, z), (h, Y1, z), (0, 1, 0), (0, 0, sg)), G)
    S('long weld inside', weld((-h, Y0, 347), (h, Y0, 347), (0, -1, 0), (0, 0, -1)), GI); S('long weld inside', weld((-h, Y0, -1758), (h, Y0, -1758), (0, -1, 0), (0, 0, 1), 13), GI)
    # holding down studs and jacking screws
    hold_down(K, [q * Pos(0, HOLDY, 0) for q in both(hold)], per, name); chock(K, chocks, hold, at0, per); S('foundation pad under the tank top', box(-h, h, 1960, 2330, ZT - 66, ZT - 25.3) if even else box(-h, h, 1960, 2330, ZT - 66, ZT - 25.3), 'steel_painted_red'); jack(K, [q * Pos(0, HOLDY, 0) for q in both(jacks)], per, name)
    # pan
    if pan:
        pa, pb = pan; pm, ph = (pa + pb) / 2, (pb - pa) / 2; o = [(-YP, -1800), (-1050, ZP, 45), (1050, ZP, 45), (YP, -1800)]; inn = [(YP - 15.5, -1799), (1041, ZP + 14, 32), (-1041, ZP + 14, 32), (-YP + 15.5, -1799)]
        p = yz(o, -ph, ph) - yz(inn, -ph - 5, ph + 5)
        if blank: p = p - cyl(224.3, ZP - 5, ZP + 40, 600 - pm)
        K.add(name + 'oil pan', p, GI, [q * Pos(pm, 0, 0) for q in at0], per); K.add(name + 'pan weld to the foot', bar((-ph, YP - 2, -1800), (ph, YP - 2, -1800), 9), GI, [q0 * p_ for q0 in at0 for p_ in (Pos(pm, 0, 0), Pos(pm, 0, 0) * Rot(0, 0, 180))], per)
        if frames: K.add(name + 'pan frame', pan_frame(), GI, [q * Pos(x, 0, 0) for q in at0 for x in frames], per)
        if rungs:
            sl = math.degrees(math.atan2(370, 794)); K.add(name + 'pan rung', rung(), GI, [q * Pos(m, s * (YP - 15.5 - (-1799 - z - 62) * 363.5 / 781 - .7), z) * Rot(0, 0, -90 * s) for q in at0 for s, z in ((1, -1935), (-1, -1935), (-1, -2235))], per)
def hold_down(K, at, per, name=''):
    nm = 'holding down '; e = 'steel_bright'
    K.add(nm + 'stud M64', rev([(0, -2016), (27, -2016), (32, -2010), (32, -1935), (27, -1925), (27, -1165), (32, -1145)] + threaded(32, -1080, -990, 10) + [(26, -984), (0, -984)]), e, at, per, 'fixed', True); K.add(nm + 'sleeve', rev([(34, -1300), (55, -1300), (55, -1292), (49, -1284), (49, -1132), (55, -1124), (55, -1114), (34, -1114)]), 'steel_turned', at, per)
    K.add(nm + 'spherical washer, lower', rev([(34, -1114), (55, -1114), (55, -1092), (34, -1104)]), 'steel_turned', at, per); K.add(nm + 'spherical washer, upper', rev([(33, -1103.5), (55, -1091.5), (55, -1078), (33, -1078)]), 'steel_turned', at, per); K.add(nm + 'nut under the tank top', hex_nut(64, 54), e, [a * Pos(0, 0, ZT - 66 - 12 - 54) for a in at], per, 'fixed', True); K.add(nm + 'washer under the tank top', tube(34, 58, -12, 0), 'steel_turned', [a * Pos(0, 0, ZT - 66) for a in at], per); K.add(nm + 'nut', hex_nut(64, 54), e, [a * Pos(0, 0, -1078) * Rot(0, 0, 7 * (i * 5 % 8)) for i, a in enumerate(at)], per, 'fixed', True)
def chock(K, spans, hold, at0, per):
    """Epoxy poured between foot and tank top: blocks round the studs with the pouring lip outside the foot, an inner row, foam dams between them."""
    for x0, x1 in spans:
        w = (x1 - x0) / 2; hs = [x for x in hold if x0 < x < x1]; m = (x0 + x1) / 2
        for sg in ((1,) if len(hs) == 1 and abs(hs[0] - m) < .1 else (1, -1)):
            at = [q * Pos(m, 0, 0) * (HALF[0] if g > 0 else HALF[1]) for q in at0 for g in ((1, -1) if len(hs) == 1 and abs(hs[0] - m) < .1 else (sg,))]
            c = box(-w + 14, w - 14, 1960, YO - .3, ZT, ZF) + box(-w + 14, w - 14, YO - 1, YO + 18, ZT, ZF + 12) - [cyl(38, ZT - 5, ZF + 5, sg * (x - m), HOLDY) for x in hs]; K.add('epoxy chock', c, 'cast_painted_grey', at, per)
            K.add('epoxy chock, inner row', box(-w + 14, w - 14, 1500, 1820, ZT, ZF), 'cast_painted_grey', at, per); K.add('foam dam', box(-w, w, 1945, 1959.7, ZT, ZF) + box(-w, -w + 13.7, 1945, YO + 6, ZT, ZF) + box(w - 13.7, w, 1945, YO + 6, ZT, ZF), 'rubber', at, per)
def jack(K, at, per, name=''):
    K.add('jacking screw M70', extrude(RegularPolygon(50, 6, major_radius=False), 45).moved(Pos(0, 0, -1660)) + rev([(0, ZT + 6), (22, ZT + 6), (35, ZT + 24), (35, -1659), (0, -1659)]), 'steel_forged', at, per, 'fixed', True); K.add('jacking screw foot', rev([(0, ZT), (48, ZT), (48, ZT + 12), (24, ZT + 12), (24, ZT + 5.8), (0, ZT + 5.8)]), 'steel_turned', at, per); K.add('jacking screw lock nut', hex_nut(70, 34), 'steel_forged', [a * Pos(0, 0, -1758) for a in at], per, 'fixed', True)
    K.add('jacking hole plug', rev([(0, -1330), (35.5, -1330), (35.5, -1300), (46, -1300), (46, -1292), (40, -1288), (0, -1288)]), 'steel_painted_black', at, per, 'fixed', True)
def foot_rib(K):
    """Ribs in the foot box under every girder with the half round drain hole at the bottom, D6."""
    rb = yz([(Y1 + .2, -1757.8), (2213.8, -1757.8), (2213.8, -1353.2), (Y1 + .2, -1353.2)], -9, 9) - xc(52, -20, 20, 2135, -1758) - [xc(24, -20, 20, y, z) for y, z in ((Y1, -1353), (2214, -1353))]; at = [q * Pos(x, 0, 0) for q in HALF for x in (-130, 130)]; K.add('foot rib', rb, G, at, 'bearing'); K.add('foot rib', rb, G, [Pos(XT, 0, 0) * q for q in at])

def side_cover(K):
    """The covers over the thrust bay in both sides (seen in the maker's outline, final/p005), held by swinging dogs."""
    at = [Pos(-1303, 0, 0) * q for q in HALF]; c = Pos(0, 0, -157); y1 = Y1
    def S(n, s, m, a=None, fast=False): K.add('thrust bay ' + n, s, m, [h * c * q for h in at for q in (a or [Pos(0, 0, 0)])], 'engine', 'fixed', fast)
    ring_ = lambda w, h, r, w2, h2, r2, y0, y1: xz(rect(-w, w, -h, h, r), y0, y1) - xz(rect(-w2, w2, -h2, h2, r2), y0 - 5, y1 + 5); w, h = 204, 307
    S('cover frame', ring_(w + 32, h + 32, 100, w, h, 70, y1, y1 + 30), G); S('cover seal', ring_(w + 30, h + 30, 98, w + 6, h + 6, 76, y1 + 30, y1 + 37), 'rubber')
    S('cover', xz(rect(-w - 40, w + 40, -h - 40, h + 40, 108), y1 + 37, y1 + 49) + ring_(w + 40, h + 40, 108, w + 26, h + 26, 94, y1 + 49, y1 + 61) + box(-w - 26, w + 26, y1 + 48, y1 + 70, -6, 6), G)
    pos = [(x, sz * (h + 74), 90 * sz) for x in (-110, 110) for sz in (1, -1)] + [(sx * (w + 74), z, 0 if sx > 0 else 180) for z in (-200, 0, 200) for sx in (1, -1)]; fr = [Pos(x, y1, z) * Rot(-90, 0, 0) * Rot(0, 0, -a) for x, z, a in pos]
    S('dog stud', stud(20, 100), 'steel_bright', fr, True); S('swinging dog', soft(box(-66, 24, -19, 19, 61, 77), 4) + box(6, 22, -17, 17, 0, 62) - cyl(11, 50, 90), 'steel_forged', fr); S('dog washer', washer(20), 'steel_zinc', [f * Pos(0, 0, 77) for f in fr], True); S('dog nut', hex_nut(20), 'steel_bright', [f * Pos(0, 0, 80) * Rot(0, 0, 13 * (i * 7 % 5)) for i, f in enumerate(fr)], True)
    S('cover bow handle', pipe_solid([(-70, y1 + 47, 0), (-70, y1 + 97, 0), (70, y1 + 97, 0), (70, y1 + 47, 0)], 16, 22), 'steel_painted_black', [Pos(0, 0, sz * 150) for sz in (1, -1)])

def side_stop(K):
    """Side stopper on the tank top with a wedge against the foot, one a side at every girder."""
    at = HALF; st = box(-110, 110, 2276, 2316, ZT + 20, -1700) + box(-130, 130, 2276, 2438, ZT, ZT + 20) + [yz([(2316, ZT + 20), (2430, ZT + 20), (2316, -1710)], x - 9, x + 9) for x in (-80, 80)]; K.add('side stopper', st, 'steel_painted_grey', at, 'bearing')
    K.add('side stopper wedge', yz([(2240.2, ZF + 2), (2275.8, ZF + 2), (2275.8, -1640), (2240.2, -1640)], -60, 60) & (xz([(-46, ZF + 2), (46, ZF + 2), (60, -1640), (-60, -1640)], 2200, 2300)), 'steel_turned', at, 'bearing'); K.add('side stopper weld', weld((-130, 2316, ZT + 20), (130, 2316, ZT + 20), (0, 1, 0), (0, 0, 1)) - box(-90, -70, 2300, 2400, -1900, -1700) - box(70, 90, 2300, 2400, -1900, -1700), 'steel_painted_grey', at, 'bearing')

def main_pipe(K):
    """Bearing oil main in the pan, in two halves that end in blank flanges at the joint (D7)."""
    y, z, od = OM['y'], OM['z'], OM['od']; r, d, n, t = od * .5 + max(22, od * .32), 20, 8, od * .1; rb = r - d * 1.15
    def run(x0, x1, per='engine', at=None): K.add('bearing oil main', xc(od / 2, x0, x1, y, z) - xc(od / 2 - 8, x0 - 5, x1 + 5, y, z), GI, at, per)
    run(-840, 840, 'cylinder'); K.add('oil main butt weld', Pos(0, y, z) * Rot(0, 90, 0) * Torus(od / 2, 5), GI, None, 'bearing')
    x0, x1 = -1905, 23955; run(x0, -840); run(9240 + 1680, GX - 165); run(GX + 165, 11830); run(23590, x1); fl = flange_disc(od * .985, r, t, n, rb, d)
    K.add('oil main end flange', fl, GI, [frame((x0, y, z), (1, 0, 0)), frame((x1, y, z), (-1, 0, 0))])                    # joint faces on the port
    for s, x in ((1, GX - 165), (-1, GX + 165)):
        K.add('oil main flange', fl, GI, frame((x, y, z), (-s, 0, 0))); K.add('oil main blank flange', disc(r, 22, 0, [(rb * math.cos(math.radians(45 * i)), rb * math.sin(math.radians(45 * i)), d * 1.1) for i in range(n)]), GI, frame((x + s * 3, y, z), (s, 0, 0))); K.add('oil main gasket', tube(od * .3, rb - 14, 0, 3), 'gasket', frame((x, y, z), (s, 0, 0)))
        K.bolts([frame((x + s * 25, y, z), (s, 0, 0)) * q for q in ring(n, rb)], 20, t + 25, True, name='oil main flange')

def drain(K):
    """Oil outlets (D8 detail G, section H-H): welded ring, perforated collar 96 high with a cross inside; the other openings carry a blank."""
    x0, y0, z0 = L.PORTS['oil_drain']['p']; od = L.PORTS['oil_drain']['od']; cy = list(range(1, L.N + 1, L.PORTS['oil_drain']['every'])); at = [Pos(L.X(i) + x0, y0, 0) for i in cy]; r = od * .5 + max(22, od * .32); d, n, t = 24, 12, 27; rb = r - d * 1.15
    K.add('oil drain flange', flange_disc(od * .985, r, t, n, rb, d), GI, [a * Pos(0, 0, z0) for a in at])
    g = tube(150, 156, 0, 96) - [Rot(0, 0, 15 * i) * Pos(153, 0, zz) * Rot(0, 90, 0) * Cylinder(9, 30) for i in range(24) for zz in (24, 48, 72)] + tube(150, 232, 0, 6) + tube(20, 151, 90, 96) + box(-152, 152, -3, 3, 5, 95) + box(-3, 3, -152, 152, 5, 95); K.add('oil drain strainer', g, 'steel_galv', [a * Pos(0, 0, z0 + t + .1) for a in at])
    K.add('strainer screw M20', hex_bolt(20, 24), 'steel_zinc', [a * q * Pos(0, 0, z0 + t + 6) for a in at for q in ring(8, 172, 22.5)], fast=True)
    bl = [Pos(L.X(i) + x0, y0, 0) for i in range(1, L.N + 1) if i not in cy]; K.add('blank over the spare oil outlet', plate(560, 560, 14, 60) , GI, [a * Pos(0, 0, z0 + 14) for a in bl]); K.add('blank screw M20', hex_bolt(20, 26), 'steel_zinc', [a * Pos(x, y, z0 + 28) for a in bl for x in (-245, 0, 245) for y in (-245, 0, 245) if x or y], fast=True)

def joint(K):
    """The two halves of the bedplate are bolted together in the middle of the gear bay (D7, D8). The crank gear wheel runs in the round gap."""
    o = [(-YO, -1800), (-1500, -1800), (-1115, -2630), (1115, -2630), (1500, -1800), (YO, -1800), (YO, 400), (1265, 400), (1265, 0), (-1265, 0), (-1265, 400), (-YO, 400)]
    b = [(s * 2150, z) for s in (1, -1) for z in range(-1230, 330, 156)] + [(s * 1940, z) for s in (1, -1) for z in range(-1700, 330, 190)] + [(1345 * math.cos(math.radians(a)), 1345 * math.sin(math.radians(a))) for a in range(183, 358, 9)] + [(s * 1345, z) for s in (1, -1) for z in (130, 290)]
    b += [(y, -1735) for y in range(-1750, 1751, 250)] + [(s * (1395 - k * 47), -1890 - k * 101) for s in (1, -1) for k in range(7)] + [(y, -2525) for y in range(-900, 901, 200) if abs(y) not in (300, 500)]
    s = yz(o, 0, 62) - xc(1265, -5, 70); s = s - [xc(24, -5, 70, y, z) for y, z in b] - [yz([(q * 250, -2578), (q * 600, -2578), (q * 600, -2380, 70), (q * 250, -2380, 70)] if q > 0 else [(-600, -2578), (-250, -2578), (-250, -2380, 70), (-600, -2380, 70)], -5, 70) for q in (1, -1)] - [xc(200, -5, 70, q * 760, -1560) for q in ()]
    K.add('bedplate joint plate', s, G, [Pos(GX - 62.1, 0, 0), Pos(GX + 62.1, 0, 0) * Rot(0, 0, 180)]); K.bolts([Pos(GX + 62.1, y, z) * Rot(0, 90, 0) * Rot(0, 0, 11 * i % 60) for i, (y, z) in enumerate(b)], 42, 124.2, True, name='bedplate joint')
    K.add('joint dowel', cyl(20, -140, 6), 'steel_ground', [Pos(GX + 62, s * 2150, z) * Rot(0, 90, 0) for s in (1, -1) for z in (-1155, 180)], fast=True)

def thrust(K):
    """Thrust bearing (M p168 to p170, D9): seven pads on each side of the collar in the trough between the first two girders, arbor supports that stop them going round, oil pipe with spray nozzles."""
    c = L.v('bearing.thrust_clearance') / 2
    for x, face, s in ((CA - c, XT + 151, -1), (CB + c, -840 - BW, 1)):
        t = abs(face - x) - .3; q = lambda r0, r1, u, v: [(r0, x + s * u), (r1, x + s * u), (r1, x + s * v), (r0, x + s * v)]; prof = [(588, x + s * 5), (CR - 8, x + s * 5), (CR - 8, x + s * (t - 8)), (CR - 16, x + s * t), (662, x + s * t), (588, x + s * (t - 46))]
        pad = revx(prof, -16.4, 16.4) - Pos(x + s * t * .55, CR - 8, 0) * Rot(90, 0, 0) * Cylinder(10, 60); wm = revx(q(592, CR - 12, 0, 5), -16, 16); at = [Rot(-90 + 34 * k, 0, 0) for k in range(-3, 4)]; nm = 'thrust pad' + (', driving end' if s < 0 else ', free end')
        K.add(nm, pad, 'steel_turned', at); K.add('thrust pad white metal', wm, 'white_metal', at); K.add('thrust pad lifting plug', cap_bolt(16, 18), 'steel_black', [a * Pos(x + s * t * .55, CR - 8, 0) * Rot(-90, 0, 0) for a in at], fast=True)
    # trough: plate 40 between the girders, its drain, level plates to the outer wall
    x0, x1 = XT + 150.2, -990.2; tr = arc_x(1300, 1340, x0, x1, 180, 360) + box(x0, x1, 1300, 1340, -.1, 399.9) + box(x0, x1, -1340, -1300, -.1, 399.9) - box(XT + 100, XT + 151.3, -HY - .3, HY + .3, -1900, 500) - box(-840 - BW - .3, -900, -HY - .3, HY + .3, -1900, 500) - cyl(72, -1500, -1200, -1300)
    K.add('thrust trough', tr, GI); K.add('trough drain pipe', tube(62, 71.8, -1780, -1296), GI, Pos(-1300, 0, 0)); K.add('trough drain grid', tube(20, 95, 0, 8) - [r * Cylinder(9, 40) for r in ring(10, 45)] - [r * Cylinder(7, 40) for r in ring(16, 72)], 'steel_galv', Pos(-1300, 0, -1297.5))
    K.add('trough weld', arc_x(1286, 1302, -4, 8, 214, 326), GI, [Pos(XT + 152, 0, 0), Pos(-840 - BW - 5, 0, 0)])
    K.add('thrust bay level plate', box(x0, x1, 1125, Y0 - .3, -730, -705) - xc(1340.3, x0 - 5, x1 + 5) - cyl(110, -800, -600, -1295, 1660), GI, [Pos(0, 0, 0)]); K.add('thrust bay level plate', mirror(box(x0, x1, 1125, Y0 - .3, -730, -705) - xc(1340.3, x0 - 5, x1 + 5) - cyl(110, -800, -600, -1295, 1660), Plane.XZ), GI)
    dk = box(XT + 160.3, -840 - W - .3, 1340.3, 1799.7, 347, 400) - box(-1189.3, -900, 1455.7, 1900, 300, 420); K.add('thrust bay deck plate', dk, GI, [Pos(0, 0, 0)]); K.add('thrust bay deck plate', mirror(dk, Plane.XZ), GI); K.add('thrust bay bottom plate', box(x0, x1, -HY, HY, -1800, -1760) - cyl(80, -1900, -1700, -1300) - [cyl(120, -1900, -1700, -1300, y) for y in (-650, 650)], GI)
    # arbor supports: foot on the deck, arm over the collar to the upper pads
    xl, xr = XT + 170, -1196; prof = [(516, 318), (872, 524), (960, 545), (1250, 401), (1752, 401), (1744, 470, 10), (1640, 640, 60), (1400, 700, 60), (1262, 806, 30), (720, 806, 40), (516, 560, 30)]
    for sy, nm in ((1, 'exhaust side'), (-1, 'fuel side')):
        p = yz([(sy * q[0], *q[1:]) for q in (prof if sy > 0 else prof[::-1])], xl, -1054) - xc(CR + 14, CA - 14, CB + 14) - box(-1196, -1000, *sorted((sy * 1430, sy * 1900)), 300, 900) - [Pos(x, sy * y, 0) * cyl(23, 300, 900) for x in (-1500, -1290) for y in (1470, 1560)] - Pos(-1395, sy * 1680, 0) * cyl(17, 300, 900) - box(XT + 100, -1000, *sorted((sy * 300, sy * 672)), 200, 330)
        p = p - box(-1050, -1000, -9, 9, 0, 1) if False else p; K.add('arbor support, ' + nm, p, CG)
        K.add('arbor support bolt M42', hex_bolt(42, 330), 'steel_bright', [Pos(x, sy * y, 700 if y < 1500 else 668) for x in (-1500, -1290) for y in (1470, 1560)], fast=True); K.add('arbor support bolt M30', hex_bolt(30, 190), 'steel_bright', Pos(-1395, sy * 1680, 568), fast=True); K.add('arbor lifting eye', eye_bolt(24), 'steel_zinc', Pos(-1300, sy * 1000, 812), fast=True)
    # oil pipe through the casing, forked over the collar to a nozzle at each face
    K.pipe([(-1300, 1296, 1420), (-1300, 900, 1190), (-1300, 120, 1190)], 48, GI, 90, name='thrust oil', ends=(True, False)); K.add('thrust oil casing sleeve', frame((-1300, 1190, 1358.4), (0, .865, .502)) * tube(24.2, 44, -30, 24), G); K.add('thrust oil fork', pipe_solid([(CA - 34, 60, 640), (CA - 34, 60, 1190), (CB + 34, 60, 1190), (CB + 34, 60, 640)], 42, 80, 4), GI, Pos(0, 60, 0)); K.add('fork weld', Pos(-1300, 141, 1190) * Rot(90, 0, 0) * Torus(25, 5), GI)
    for x, s in ((CA - 34, 1), (CB + 34, -1)): K.add('thrust spray nozzle', hex_nut(42, 34).moved(Pos(0, 0, -30)) + cyl(20.8, -34, -8) + Pos(0, 0, -34) * Rot(0, -22 * s, 0) * rev([(0, -44), (6, -44), (15, -20), (15, 8), (0, 8)]), 'brass', Pos(x, 120, 640)); K.clamp((x, 120, 960), (0, 0, 1), 42, (0, -1, 0) if False else (s * -1, 0, 0), 62 if s > 0 else 62, 'engine', 'thrust oil') if False else None

def casing(K):
    """End casing over the thrust bearing in three steps, and the two-part oil baffle round the shaft (M p169)."""
    def shell(o, x0, x1, t=8):
        f = outline(o); g = offset(f, -t); return yz(f, x0, x1) - yz(g, x0 - 5, x1 + 5)
    sym = lambda h: h + [(-p[0], *p[1:]) for p in reversed(h)]
    big, neck, low = sym([(1840, 401), (1240, 1657, 180)]), sym([(1446, 401), (1446, 1000, 200), (1165, 1612, 60)]), sym([(1290, 401), (985, 1483, 160)])
    foot = box(-3000, 0, -2500, 2500, 390, 409.2); xs = (-1190, -1590, XT - 160)
    K.add('end casing', shell(big, xs[1], xs[0] - 8) - foot, G); K.add('end casing neck', shell(neck, xs[0], -1072) - foot, G); K.add('end casing, low part', shell(low, xs[2], xs[1] - 8) - foot, G)
    K.add('end casing side plate', yz(big, xs[0] - 8, xs[0]) - yz(offset(outline(neck), -8), xs[0] - 20, xs[0] + 10) - foot, G); K.add('end casing step plate', yz(big, xs[1] - 8, xs[1]) - yz(offset(outline(low), -8), xs[1] - 20, xs[1] + 10) - foot, G)
    fl = yz(offset(outline(neck), 46), -1086, -1071.6) - yz(outline(neck), -1100, -1000) - box(-1200, -1000, -2000, 2000, 0, 500); K.add('end casing flange', fl, G); pt = [(y, 1636) for y in range(-1050, 1051, 175)] + [(s * 1469, z) for s in (1, -1) for z in (560, 720, 880)] + [(s * (1446 - 281 * k + 21), 1000 + 612 * k + 10) for s in (1, -1) for k in (.2, .45, .7)]
    K.add('end casing screw M12', hex_bolt(12, 30), 'steel_zinc', [Pos(-1086, y, z) * Rot(0, -90, 0) for y, z in pt], fast=True)
    for y, x0, x1, n in ((1840, xs[1], xs[0] - 8, 3), (1290, xs[2], xs[1] - 8, 3)):
        K.add('end casing foot bar', box(x0, x1, y - 60, y + 40, 400, 409), G, [Pos(0, 0, 0), Pos(x0 + x1, 0, 0) * Rot(0, 0, 180)]); K.add('casing foot bolt M16', hex_bolt(16, 40), 'steel_zinc', [Pos(x0 + (x1 - x0) * (k + .5) / n, s * (y + 20), 409) for k in range(n) for s in (1, -1)], fast=True)
    # three lids with bow handles
    a = math.degrees(math.atan2(1256, 600)); xm = (xs[0] + xs[1] - 8) / 2; ld = [Pos(xm, 0, 1657), Location(Plane(origin=(xm, 1540, 1029), x_dir=(1, 0, 0), z_dir=(0, .9023, .4311))), Location(Plane(origin=(xm, -1540, 1029), x_dir=(-1, 0, 0), z_dir=(0, -.9023, .4311)))]
    K.add('casing lid gasket', plate(330, 560, 3, 40, window=(270, 500, 20)), 'gasket', ld); K.add('casing lid', soft(plate(330, 560, 8, 40), 2), G, [q * Pos(0, 0, 3) for q in ld]); K.add('lid screw M12', hex_bolt(12, 24), 'steel_zinc', [q * Pos(x, y, 11) for q in ld for x, y in [(sx * 150, y) for sx in (1, -1) for y in (-215, -72, 72, 215)] + [(x, sy * 264) for x in (-85, 85) for sy in (1, -1)]], fast=True); K.add('lid bow handle', pipe_solid([(-60, 0, 9), (-60, 0, 58), (60, 0, 58), (60, 0, 9)], 16, 22), 'steel_painted_black', [q * Pos(0, y, 0) for q in ld for y in (-120, 120)])
    # oil baffle: upper plate closes the casing, lower half ring on the saddle, box with three scraper rings
    xb = XT - 160; up = yz(offset(outline(low), 24), xb - 18, xb) - xc(506, xb - 50, xb + 50) - box(xb - 50, xb + 50, -700, 700, 0, .4) - foot; dn = yz([(-1700, -5), (1700, -5), (1700, 409.2), (-1700, 409.2)], xb - 18, xb) & xc(640, xb - 50, xb + 50) & box(-3000, 0, -900, 900, .4, 409.2)
    K.add('oil baffle, upper plate', up + (dn - xc(506, xb - 50, xb + 50)), G); K.add('oil baffle, lower plate', arc_x(506, 628, xb - 18, xb, 180, 360), G)
    K.add('baffle screw M16', hex_bolt(16, 40), 'steel_zinc', [Pos(xb - 18, y, z) * Rot(0, -90, 0) for y, z in [(606 * math.cos(math.radians(t)), 606 * math.sin(math.radians(t))) for t in range(188, 353, 20)] + [(y, 1492) for y in range(-900, 901, 200)] + [(s * (1290 - 305 * k + 6), 401 + 1082 * k + 2) for s in (1, -1) for k in (.12, .3, .48, .66, .84)]], fast=True)
    bx = revx([(504, xb - 18), (590, xb - 18), (590, xb - 66), (636, xb - 66), (636, xb - 74), (504, xb - 74), (504, xb - 62), (560, xb - 62), (560, xb - 52), (504, xb - 52), (504, xb - 46), (560, xb - 46), (560, xb - 36), (504, xb - 36), (504, xb - 30), (560, xb - 30), (560, xb - 20), (504, xb - 20)], .1, 179.9)
    bx = revx([(504, xb - 18.2), (590, xb - 18.2), (590, xb - 73), (504, xb - 73), (504, xb - 66), (562, xb - 66), (562, xb - 54), (504, xb - 54), (504, xb - 50), (562, xb - 50), (562, xb - 38), (504, xb - 38), (504, xb - 34), (562, xb - 34), (562, xb - 22), (504, xb - 22)], .1, 179.9); lug = [box(xb - 72, xb - 20, sorted((s * 588, s * 640))[0], sorted((s * 588, s * 640))[1], .3, 22) for s in (1, -1)]
    K.add('oil baffle box half', bx + lug, 'cast_painted_green', [Pos(0, 0, 0), Rot(180, 0, 0)]); K.bolts([Pos(xb - 46, s * 616, 22) for s in (1, -1)], 16, 44, True, name='baffle box'); K.add('oil scraper ring half', arc_x(RJ + .6, 560, 0, 11, .2, 179.8), 'bronze', [Pos(xb - v, 0, 0) * q for v in (65.5, 49.5, 33.5) for q in (Pos(0, 0, 0), Rot(180, 0, 0))]); K.add('baffle box screw M16', hex_bolt(16, 80), 'steel_zinc', [Pos(xb - 73, 0, 0) * Rot(t, 0, 0) * Pos(0, 576, 0) * Rot(0, -90, 0) for t in range(20, 360, 32)], fast=True)

def seat(K):
    """Ring welded into the hollows of the last girder: the seat of the axial detuner."""
    q = arc_x(641, 805, 60, 202, 180, 360) - arc_x(600, 900, 40, 210, 200, 226) - girder(W, BW)
    for i, t in enumerate(sorted((t for t in q.solids() if t.volume > 1e5), key=lambda t: -t.volume)): K.add('seat ring of the axial detuner', t, CI, Pos(L.BEARING_X[-1], 0, 0))
def ends(K):
    """End plates of the side girders and of the pan, with the manholes and the ports of the oil main (D6, D8 details B and C)."""
    w = yz([(HY + .3, -1800), (YO, -1800), (YO, 347), (HY + .3, 347)], 0, 40) - yz([(1300, -1500, 90), (1880, -1500, 90), (1880, 60, 90), (1300, 60, 90)], -10, 50); K.add('end plate, driving end', w, G, [Pos(XA, 0, 0), Pos(2 * XA + 40, 0, 0) * Pos(-XA, 0, 0) * Rot(0, 0, 180)])
    lid = [Pos(XA, s * 1590, -720) for s in (1, -1)]; K.add('end plate cover', soft(Rot(0, -90, 0) * plate(1680, 700, 10, 120), 2), G, lid); K.add('end plate cover screw M16', hex_bolt(16, 40), 'steel_zinc', [q * Pos(-10, y, z) * Rot(0, -90, 0) for q in lid for y, z in [(sy * 322, z) for sy in (1, -1) for z in range(-700, 701, 200)] + [(y, sz * 810) for y in (-200, 0, 200) for sz in (1, -1)]], fast=True); K.add('end cover bow handle', pipe_solid([(0, -70, 0), (-50, -70, 0), (-50, 70, 0), (0, 70, 0)], 16, 22), 'steel_painted_black', [q * Pos(-9, 0, z) for q in lid for z in (-420, 420)])
    f = yz([(-YO, -1800), (YO, -1800), (YO, 347), (840, 347), (840, 0), (-840, 0), (-840, 347), (-YO, 347)], 0, 32) - xc(850, -10, 40) - [yz(rect(y - 130, y + 130, -1100, -500, 90), -10, 40) for y in (-1560, 1560)]; K.add('end plate, free end', f, G, Pos(XE - 32, 0, 0)); K.add('free end plate rib', box(0, 90, -8, 8, -1757, -830), GI, [Pos(XE - 122, y, 0) for y in (-420, 0, 420)])
    lid = [Pos(XE, y, -800) for y in (-1560, 1560)]; K.add('free end cover', soft(Rot(0, 90, 0) * plate(700, 360, 10, 110), 2), G, lid); K.add('free end cover screw M16', hex_bolt(16, 34), 'steel_zinc', [q * Pos(10, y, z) * Rot(0, 90, 0) for q in lid for y, z in [(sy * 155, z) for sy in (1, -1) for z in (-220, -75, 75, 220)] + [(0, 325), (0, -325)]], fast=True)
    # pan ends
    y, z, od = OM['y'], OM['z'], OM['od']; o = [(-YP + 3, -1800.3), (-1052, ZP - 30), (1052, ZP - 30), (YP - 3, -1800.3)]; pe = yz(o, 0, 20) - xc(od / 2 + .3, -10, 40, y, z) - xc(200, -10, 40, -410, -2235); K.add('pan end plate', pe, G, [Pos(-1888, 0, 0), Pos(23918, 0, 0)])
    for x, s in ((-1888, -1), (23938, 1)):
        m = frame((x, -410, -2235), (s, 0, 0)); K.add('pan manhole ring', tube(200.2, 262, 0, 14), G, m); K.add('pan manhole gasket', tube(202, 260, 14, 17), 'gasket', m); K.add('pan manhole cover', soft(disc(262, 14), 2), G, m * Pos(0, 0, 17)); K.add('manhole screw M16', hex_bolt(16, 40), 'steel_zinc', [m * q * Pos(0, 0, 31) for q in ring(16, 234)], fast=True); K.add('manhole bow handle', pipe_solid([(-70, 0, 0), (-70, 0, 50), (70, 0, 50), (70, 0, 0)], 16, 22), 'steel_painted_black', [m * Pos(0, v, 31) for v in (110, -110)])
        K.add('oil main weld in the end plate', Pos(x, y, z) * Rot(0, 90, 0) * Torus(od / 2, 6), G)

def small(K):
    """Things a person meets in the pits, and the sensor conduit along the fuel side."""
    K.add('jack rest', box(-125, 125, -30, 30, -1757.8, -1744) + box(-125, -111, -30, 30, -1745, -1706) + box(111, 125, -30, 30, -1745, -1706), GI, [Pos(0, s * 1590, 0) for s in (1, -1)], 'cylinder')          # D7
    y, z = -Y1 - 40, 268; K.add('sensor conduit', xc(21, -840, 840, y, z) - xc(18, -850, 850, y, z), 'steel_zinc', None, 'cylinder'); K.add('conduit coupling', xc(26, -30, 30, y, z) - xc(21, -40, 40, y, z), 'steel_zinc', None, 'bearing')
    c = arc_x(21.2, 25, -14, 14, -10, 190) + [box(-14, 14, sorted((s * 20.8, s * 44))[0], sorted((s * 20.8, s * 44))[1], -3.6, 0) for s in (1, -1)]; at = [Pos(x, y, z) * Rot(90, 0, 0) for x in (-560, 0, 560)]
    K.add('conduit clip', c, 'steel_zinc', at, 'cylinder'); K.add('conduit block', box(-14, 14, -44, 44, -40, -3.6) - xc(21.2, -30, 30), 'steel_zinc', at, 'cylinder'); K.add('conduit clip screw', hex_bolt(8, 45), 'steel_zinc', [a * Pos(0, s * 34, 0) for a in at for s in (1, -1)], 'cylinder', 'fixed', True)
    K.add('conduit outlet box', soft(box(-45, 45, -39.8, 36, -45, 45), 5) - xc(21.2, -60, 60), 'steel_painted_grey', Pos(215, y, z), 'bearing')
    K.junction((-1716, -Y1, 215), (0, -1, 0), 300, 220, 110, 'engine', 'main bearing temperature', cables=0, mat='steel_painted_grey'); K.add('sensor conduit', xc(21, -1552, -840, y, z) - xc(18, -1600, -800, y, z), 'steel_zinc')

def build(K):
    bearing(K); side_stop(K); foot_rib(K); C = L.PITCH / 2; O = [Pos(0, 0, 0)]
    bay(K, -C, C, O, 'cylinder', HX, JX, ((-785, -490), (-390, -60), (60, 390), (490, 785)), holes=(0,), pan=(-C, C), frames=(-370, 270), wire=-C + 157)
    bay(K, XA, -840, O, 'engine', (-1399, -1204, -904), (-1540, -1045), ((-1890, -1595), (-1485, -1100), (-990, -795)), 'thrust bay ', (-1295,), [(-1303, 408, 614, -157)], (), (-1868, -840), False, False)
    bay(K, 10920, GX - 62.1, O, 'engine', (GX - 345,), (GX - 160,), ((10880, 11155),), 'gear bay ', (), (), (), (10920, GX - 62.1), False, False, 10920 + 157); bay(K, GX + 62.1, 11830, O, 'engine', (GX + 345,), (GX + 160,), ((11595, 11870),), 'gear bay ', (), (), (), (GX + 62.1, 11830), False, False)
    bay(K, 23590, XE, O, 'engine', (23775,), (23590,), ((23645, 23940),), 'free end ', (), (), (), (23590, 23918), False, False, 23590 + 157)
    side_cover(K); main_pipe(K); drain(K); joint(K); thrust(K); casing(K); seat(K); ends(K); small(K)

SHOTS = {'foot': dict(eye=(-3300, -4600, -900), at=(-900, -2150, -1500), fov=34, ratio=.75), 'chock': dict(eye=(-1700, -3300, -1300), at=(-225, -2150, -1650), fov=36, ratio=.8, cut=(-3000, -225, -3000, 0, -2100, 0)),
 'close': dict(eye=(-2700, -5200, 900), at=(-250, -2000, -500), fov=38),
 'cut': dict(eye=(-6200, -2600, 1500), at=(-840, 0, -700), fov=38, cut=(-3000, -840, -3000, 3000, -3000, 3000)),
 'long': dict(eye=(-200, -8400, 1300), at=(-200, 0, -700), fov=34, ratio=.7, cut=(-3000, 30000, -3000, 0, -3000, 3000)),
 'pit': dict(eye=(-900, -700, 4000), at=(150, 150, -900), fov=42, ratio=.9),
 'end': dict(eye=(-5400, -3600, 1900), at=(-1500, 0, -200), fov=40, ratio=.9),
 'pan': dict(eye=(-300, -900, -2150), at=(900, 500, -2150), fov=80, ratio=.7),
 'joint': dict(eye=(8800, -4600, 1700), at=(11375, 0, -700), fov=44, ratio=.8)}
