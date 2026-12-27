"""The engine room around the engine: shell, decks, roof, crane, uptakes, trunks, lamps, pipes, pumps, spares.
Assumed: every size here except the engine's own (from layout.py). Nobody published this room; web frame spacing 3200, side longitudinals 800 apart,
decks at the engine's gallery heights 4230 and 9350 and the floor at 0 are chosen so that beams, pillars and pipes carry what they hold.
All pieces that stand between the camera and the engine when the camera steps out through the ship's near side begin with 'near side'; all roof pieces with 'roof'. Leave those out to look in from outside."""
import math, random
from build123d import *
from cad.dense import layout as L
from cad.dense.kit import *

XA, XF, YN, YE, ZT, ZR = -11900, 33900, -13900, 13900, L.Z['tanktop'], 18950     # inside of the plating; tank top; roof
LEN = XF - XA; DEEP = 900                                                        # web frames are 900 deep
WX = [-9750 + 3200 * i for i in range(14)]                                       # web frames, set so that all four uptakes pass between two roof beams
LZ = [-1400 + 800 * i for i in range(25)]                                        # side longitudinals
D1, D2, D3 = L.Z['gallery_mid'], L.Z['gallery_exhaust'], 14200                   # decks
PIT = (-4300, 26700, -5300, 6500)                                                # opening round the engine
TO = L.PORTS['turbine_outlet']; UP = [x + TO['p'][0] for x in L.TURBO_X]; UR = TO['od'] / 2; UA = Vector(*TO['axis']).normalized()      # uptakes start on the leaning turbine outlets
UL, UB = 620, 1200                                                               # straight part with the bellows, then the bend to upright on this radius
_t = math.acos(UA.Z); US = Vector(0, TO['p'][1], TO['p'][2]) + UA * UL; UC = US + Vector(0, -UA.Z, UA.Y) * UB; UY, UZ = UC.Y + UB, UC.Z       # start and centre of the bend; axis and foot of the upright part
W, CR, GY = 'steel_painted_white', 'steel_painted_cream', 'steel_painted_grey'

def P(x, y, z, rz=0): return Pos(x, y, z) * Rot(0, 0, rz)
def C(*s): return Compound([q for a in s for q in (a if isinstance(a, (list, tuple)) else [a])])
def far(x, z=0): return frame((x, YE, z), (-1, 0, 0), (0, -1, 0))                # local x into the room, y up, z along the ship
def near(x, z=0): return frame((x, YN, z), (1, 0, 0), (0, 1, 0))
def both(x, z=0): return [far(x, z), near(x, z)]
@memo
def hexp(af, h): return extrude(RegularPolygon(af / 2, 6, major_radius=False), h)
@memo
def lowbolt(d, grip): return C(hexp(across(d), d * .65), Pos(0, 0, -grip) * hexp(d * .87, grip))     # for what is only seen from metres away
FLOOR = RED = 'checker_painted_red'                                                # red floor paint on checker plate, as on the test bed photographs
class low:
    """While it lasts, K.bolts makes plain hexagons without washers: for rails and valves seen from metres away."""
    def __init__(s, K): s.K = K
    def __enter__(s):
        def f(at, d, grip, nut=True, per='engine', mat='steel_zinc', name='', move='fixed', under=True):
            n = (name + ' ') if name else ''; s.K.add(n + f'bolt M{d:g}', lowbolt(d, grip + (d * 1.1 if nut else d)), mat, at, per, move, True)
            if nut: s.K.add(n + f'nut M{d:g}', hexp(across(d), d * .8), mat, [a * Pos(0, 0, -grip - d * .8) for a in at], per, move, True)
        s.K.bolts = f
    def __exit__(s, *a): del s.K.bolts
@memo
def hoop(R, q, n=8):
    """A round ring of round stock, cheap: for coils of rope and cable."""
    return revolve(Plane.XZ * Pos(R, 0) * RegularPolygon(q * 1.04, n), Axis.Z)
def tee(l, h, bf, tw=12, tf=16, holes=None, cuts=(), cw=40, ch=200):
    """T beam along +x, its web hanging down from z = 0, flange below, lightening holes (count, diameter), notches cw wide and ch deep from the top at `cuts` where stiffeners pass."""
    s = Pos(l / 2, -h / 2) * Rectangle(l, h)
    if holes:
        for i in range(holes[0]): s -= Pos((i + .5) * l / holes[0], -h * .5) * Circle(holes[1] / 2)
    for c in cuts: s -= Pos(c + cw * .3, -ch / 2) * Rectangle(cw, ch)
    return C(Pos(0, tw / 2, 0) * Rot(90, 0, 0) * extrude(s, tw), box(0, l, -bf / 2, bf / 2, -h - tf, -h))
def angle(l, a=90, h=250, t=12): return lift([(0, 0), (t, 0), (t, -h + t), (a, -h + t), (a, -h), (0, -h)], 0, l)
def knee(a, b, t=14, hole=0):
    """Triangular bracket in the x z plane: a along x, b down, its free edge flanged."""
    s = make_face(Polyline((0, 0), (a, 0), (a, -60), (60, -b), (0, -b), close=True))
    if hole: s -= Pos(a * .3, -b * .3) * Circle(hole / 2)
    d = math.hypot(a - 60, b - 60); return C(Pos(0, t / 2, 0) * Rot(90, 0, 0) * extrude(s, t), Pos((a + 60) / 2, 0, -(b + 60) / 2) * Rot(0, -math.degrees(math.atan2(b - 60, a - 60)), 0) * Box(d, 90, 12))

# ------------------------------------------------------------------ hull
def shell(K):
    n, m = 5, 8; w, h = LEN / n, (ZR - ZT) / m
    s = box(-16, 0, 0, h - 3, 0, w - 3); e = box(-16, 0, 0, h - 3, 0, w - 3)
    K.add('far side shell plate', s, W, [far(XF - i * w, ZT + j * h) for i in range(n) for j in range(m)]); K.add('near side shell plate', s, W, [near(XA + i * w, ZT + j * h) for i in range(n) for j in range(m)])
    sb, vb = bar((0, 0, 0), (0, 0, LEN), 6), bar((0, 0, 0), (0, ZR - ZT, 0), 6)
    for nm, f, x in (('far side', far, XF), ('near side', near, XA)):
        d = -1 if f is far else 1
        K.add(nm + ' seam weld', sb, W, [f(x, ZT + j * h) for j in range(1, m)]); K.add(nm + ' butt weld', vb, W, [f(x + d * i * w, ZT) for i in range(1, n)])
        lg = extrude(make_face(Polyline((0, 0), (250, 0), (250, -90), (236, -90), (236, -12), (0, -12), close=True)), LEN)
        K.add(nm + ' longitudinal', lg, W, [f(x, z) for z in LZ])
        web = Pos(DEEP / 2, (ZR + ZT) / 2) * Rectangle(DEEP, ZR - ZT)
        for z in LZ: web -= Pos(132, z - 38) * Rectangle(264, 118)
        hz = [z + 400 for z in LZ[:-1]]
        for z in hz: web -= Pos(520, z) * RectangleRounded(320, 440, 159)
        K.add(nm + ' web frame', extrude(web, 7, both=True), W, [f(q) for q in WX]); K.add(nm + ' web face plate', box(DEEP, DEEP + 20, ZT, ZR, -150, 150), W, [f(q) for q in WX])
        rim = extrude(RectangleRounded(320, 440, 159) - RectangleRounded(300, 420, 149), 35, both=True); K.add(nm + ' lightening hole rim', rim, W, [f(q) * Pos(520, z, 0) for q in WX for z in hz[::2]])
        K.add(nm + ' collar plate', extrude(Polyline_face([(2, 30), (290, 30), (290, -110), (256, -110), (256, 2), (2, 2)]), 10), W, [f(q) * Pos(0, z, 7) for q in WX for z in LZ])
        K.add(nm + ' web stiffener', box(256, DEEP, -6, 6, 7, 97), W, [f(q) * Pos(0, z, 0) for q in WX for z in LZ[::2]])
        trip = extrude(Polyline_face([(300, 0), (DEEP, 0), (DEEP, 140), (DEEP - 40, 140), (300, 40)]), 6, both=True); K.add(nm + ' tripping bracket', trip, W, [f(q) * Pos(0, z, -7) * Rot(-90, 0, 0) for q in WX for z in LZ[1::3]])
    # end bulkheads: aft at XA (shaft goes through), forward at XF
    wd = (YE - YN) / 4
    for nm, x, sg in (('aft bulkhead', XA, 1), ('forward bulkhead', XF, -1)):
        a = P(x, 0, 0) if sg == 1 else P(x, 0, 0, 180)
        for j in range(m):
            for i in range(4):
                b = Pos(-8, YN + (i + .5) * wd, ZT + (j + .5) * h) * Box(16, wd - 3, h - 3)
                if nm[0] == 'a' and j == 0 and i in (1, 2): b -= Rot(0, 90, 0) * Cylinder(620, 200)
                K.add(nm + ' plate', b, W, a)
        K.add(nm + ' seam weld', bar((0, YN, 0), (0, YE, 0), 6), W, [a * Pos(0, 0, ZT + j * h) for j in range(1, m)])
        st = lift_z([(0, -6), (0, 6), (236, 6), (236, 50), (250, 50), (250, -50), (236, -50), (236, -6)], ZR - ZT)
        ys = [-13200 + 800 * i for i in range(34)]; K.add(nm + ' stiffener', st, W, [a * Pos(0, y, ZT) for y in ys if abs(y) > 700]); cutst = lift_z([(0, -6), (0, 6), (236, 6), (236, 50), (250, 50), (250, -50), (236, -50), (236, -6)], ZR - 900); K.add(nm + ' stiffener over the shaft', cutst, W, [a * Pos(0, y, 900) for y in ys if abs(y) <= 700])
        for y in (-9600, -4800, 4800, 9600): K.add(nm + ' web girder', C(box(0, 700, -7, 7, 0, ZR - ZT), box(700, 720, -140, 140, 0, ZR - ZT)), W, a * Pos(0, y + 400, ZT))
        for z in (2300, 7000, 12000, 16000): K.add(nm + ' stringer', C(box(0, 500, YN, YE, -6, 6) - Pos(330, -3200 * sg, 0) * Cylinder(66, 40), box(500, 514, YN, YE, -90, 60)), W, a * Pos(0, 0, z)); K.add(nm + ' stringer hole rim', Pos(330, -3200 * sg, 0) * tube(66, 78, 6, 30), W, a * Pos(0, 0, z))
    # tank top, opening under the engine's oil pan, recess
    t = [(XA, XF, YN, -1500), (XA, XF, 1500, YE), (XA, -2800, -1500, 1500), (-2800, -2300, -1500, -900), (-2800, -2300, 900, 1500), (-2300, -1850, -1500, 1500), (24200, 24780, -1500, -870), (24200, 24780, 870, 1500), (24780, XF, -1500, 1500)]
    for x0, x1, y0, y1 in t:
        nx, ny = max(1, round((x1 - x0) / 7000)), max(1, round((y1 - y0) / 3000)); w, d = (x1 - x0) / nx, (y1 - y0) / ny
        K.add('tank top plate', box(-w / 2, w / 2 - .8, -d / 2, d / 2 - .8, -25, 0), RED, [Pos(x0 + (i + .5) * w, y0 + (j + .5) * d, ZT) for i in range(nx) for j in range(ny)])
    K.add('sump recess side', box(-1850, 24200, -10, 10, -2600, ZT - 25), RED, [Pos(0, y, 0) for y in (-1500, 1500)]); K.add('sump recess end', box(-10, 10, -1500, 1500, -2600, ZT - 25), RED, Pos(-1850, 0, 0)); K.add('sump recess end', C(box(-10, 10, -1500, 1500, -2600, -2080), box(-10, 10, -1500, -870, -2080, ZT - 25), box(-10, 10, 870, 1500, -2080, ZT - 25)), RED, Pos(24200, 0, 0))
    for nm, x0, x1, y, z in (('turning wheel pit', -2800, -2300, 900, -2100), ('free end well', 24210, 24780, 870, -2080)): K.add(nm, box(x0 - 10, x1 + 10, -y - 10, y + 10, z - 12, ZT - 25) - box(x0 if x0 < 0 else x0 - 20, x1, -y, y, z, ZT), RED)
def Polyline_face(p): return make_face(Polyline(*p, close=True))
def lift_z(p, h): return extrude(Polyline_face(p), h)

def wheel_pit(K):
    """What stands round the turning wheel's pit. The wheel (r 2010) sweeps over the pit's ends at rail height, so the rail runs behind it and round its far side."""
    x0, x1, y = -2800, -2300, 900; f = lambda d, z0, z1: box(x0 - d, x1 + d, -y - d, y + d, z0, z1)
    K.add('wheel pit coaming', f(10, ZT, ZT + 80) - f(0, ZT - 1, ZT + 90), 'steel_painted_yellow'); K.add('wheel pit gutter', (f(130, ZT, ZT + 4) - f(10, ZT - 1, ZT + 9)) + (f(136, ZT, ZT + 40) - f(130, ZT - 1, ZT + 50)), RED)
    K.add('wheel pit gutter drain', Pos(x0 - 70, y - 200, ZT + 4) * disc(50, 3, 0, [(26 * math.cos(q), 26 * math.sin(q), 14) for q in [i * math.pi / 3 for i in range(6)]]), 'steel_galv'); K.add('wheel pit suction', pipe_solid([(x0 + 60, y - 60, -2060), (x0 + 60, y - 60, ZT + 160), (x0 + 60, 2500, ZT + 160), (-3780, 2500, ZT + 160), (-3780, 3700, ZT + 160), (-3780, 3700, ZT + 40)], 60), GY); K.add('wheel pit suction clip', C(box(x0 + 26, x0 + 94, 1300, 1330, ZT, ZT + 128), box(-3400, -3370, 2466, 2534, ZT, ZT + 128)), GY)
    K.rail([(-3000, -1800, ZT), (-3000, 2150, ZT), (-2130, 2150, ZT)], name='wheel pit', step=1200)

# ------------------------------------------------------------------ floors
@memo
def checker(w, d, t=8):
    """Loose floor plate with two lifting holes; its raised pattern is in the material."""
    return Pos(0, 0, -t) * plate(w, d, t, 6, [(-w / 2 + 90, 0, 32), (w / 2 - 90, 0, 32)])
def cells(x0, x1, y0, y1, a=1200, b=2400): nx, ny = max(1, round((x1 - x0) / a)), max(1, round((y1 - y0) / b)); w, d = (x1 - x0) / nx, (y1 - y0) / ny; return w, d, [(x0 + (i + .5) * w, y0 + (j + .5) * d) for i in range(nx) for j in range(ny)]
def floor(K, nm, x0, x1, y0, y1, z=0, kind='checker', holes=(), mat=FLOOR, a=1200, b=2400):
    """Loose plates or gratings. holes: openings left free of panels; THROUGH: round things that come up through a panel and get a hole of their own."""
    w, d, c = cells(x0, x1, y0, y1, a, b); c = [(x, y) for x, y in c if not any(x + w / 2 > h[0] + 5 and x - w / 2 < h[1] - 5 and y + d / 2 > h[2] + 5 and y - d / 2 < h[3] - 5 for h in holes)]
    rnd = random.Random(int(x0 + 7 * y0 + 3 * z)); at = [Pos(x + rnd.uniform(-1, 1), y + rnd.uniform(-1, 1), z) * Rot(0, 0, rnd.uniform(-.06, .06)) if kind == 'checker' else Pos(x, y, z) for x, y in c]; pw, pd = round(w - 7), round(d - 7); own = set()
    for k, (x, y) in enumerate(c):
        h = [q for q in THROUGH if q[3] == z and abs(q[0] - x) < (w + q[2]) / 2 + 12 and abs(q[1] - y) < (d + q[2]) / 2 + 12]
        if not h: continue
        q = checker(pw, pd, 8 if kind == 'checker' else 30)
        for a, b, e, _ in h: q = q - Pos(a - x, b - y, 0) * Cylinder(e / 2 + 12, 90)
        K.add(nm + ' floor plate with hole', q, mat, Pos(x, y, z)); own.add(k)
    for od in {q[2] for q in THROUGH if q[3] == z and q[2] < 400}: K.add(nm + ' floor collar', tube(od / 2 + 1, od / 2 + 60, 0, 6), GY, [Pos(q[0], q[1], z) for q in THROUGH if q[3] == z and q[2] == od and x0 < q[0] < x1 and y0 < q[1] < y1])
    at = [a for i, a in enumerate(at) if i not in own]
    if kind == 'checker':
        worn = [a for a in at if nm == 'lower' and 7500 < a.position.Y < 9000 and 15 <= (a.position.X - XA) / (LEN / 38) < 17]      # two plates by the pumps were changed and are still bare steel
        K.add(nm + ' floor plate', checker(pw, pd), mat, [a for a in at if a not in worn]); worn and K.add(nm + ' floor plate, bare', checker(pw, pd), 'checker_plate', worn)
        K.add(nm + ' floor plate screw', Pos(0, 0, -1) * hexp(18, 3), 'steel_zinc', [q * Pos(sx * (w / 2 - 40), sy * (d / 2 - 40), 0) for q in at for sx in (1, -1) for sy in (1, 0, -1) if rnd.random() > .07], 'engine', 'fixed', True)      # some are missing
    else: K.add(nm + ' grating panel', grate(round(w - 4), round(d - 4), max(6, int(w / 34)), 30), 'steel_galv', at); K.add(nm + ' grating clip', C(box(-22, 22, -14, 14, 0, 4), cyl(8, 4, 12)), 'steel_zinc', [q * Pos(sx * (w / 2 - 60), sy * (d / 2 - 40), 0) for q in at for sx in (1, -1) for sy in (1, -1)], 'engine', 'fixed', True)
def lower_floor(K):
    e = [XA, -7300, -4300, 1700, 4700, 12200, 13700, 21200, 24200, XF]; NB = [(a, b, -8300, -7300, 'grating' if i % 2 else 'checker') for i, (a, b) in enumerate(zip(e, e[1:]))]      # near band: mostly plain, grating in four places
    F = [(XA, XF, -12980, -8300, 'checker'), *NB, (XA, XF, -7300, -5300, 'checker'), (XA, -4300, -5300, -1900, 'checker'), (XA, -4300, 1900, 6500, 'checker'), (26700, XF, -5300, 6500, 'checker'), (XA, XF, 6500, 7500, 'grating'), (XA, XF, 7500, 12980, 'checker')]
    PY = [(-12880, -11000, -9010), *[()] * len(NB), (-5340,), (-5240, -3600, -1960), (1960, 4200, 6440), (-5240, -3300, -1300, 700, 2700, 4700, 6440), (6560,), (10350, 12880)]
    for (x0, x1, y0, y1, k), py in zip(F, PY):
        floor(K, 'lower', x0, x1, y0, y1, 0, k); nx = max(1, round((x1 - x0) / 1200)); w = (x1 - x0) / nx; t = -8 if k == 'checker' else -30
        K.add('floor bearer', C(box(-30, 30, y0, y1, t - 8, t), box(-30, -22, y0, y1, -170, t - 8)), GY, [Pos(x0 + i * w + (34 if i == 0 else -34 if i == nx else 0), 0, 0) for i in range(nx + 1)])
        px = [x0 + i * w + (44 if i == 0 else -40) for i in range(0, nx + 1, 2)]
        if py: K.add('floor post', C(box(-35, 35, -35, 35, ZT + 12, -170), box(-90, 90, -90, 90, ZT, ZT + 12)), GY, [Pos(x if min(abs(x - q) for q in WX) > 260 or not y0 >= 6500 else x + 700, y, 0) for x in px for y in py])
    K.add('floor girder', C([box(XA + 60, XF - 60, y - 40, y + 40, -250, -170) for y in (-8300, -7300)]), GY)
    e = [(-4300, -5300), (26700, -5300), (26700, 6500), (-4300, 6500)]
    K.add('pit edge plate', C(box(-4300, 26700, -5300, -5290, -180, 6), box(-4300, 26700, 6490, 6500, -180, 6), box(26690, 26700, -5300, 6500, -180, 6), box(-4300, -4290, -5300, -1900, -180, 6), box(-4300, -4290, 1900, 6500, -180, 6)), 'steel_painted_yellow')
    K.rail([(XA + 300, -1960, 0), (-4360, -1960, 0), (-4360, -5360, 0)], name='shaft side'); K.rail([(XA + 300, 1960, 0), (-4360, 1960, 0), (-4360, 6560, 0), (26760, 6560, 0), (26760, -5360, 0)], name='floor edge')
    K.rail([(-4280, -5360, 0), (26680, -5360, 0)], name='near floor edge', toe=False)
    for y0, y1, f in ((YN, -12980, 'near side'), (12980, YE, 'far side')):
        s = 1 if y0 < 0 else -1; ya, yb = (y0 + 252, y1 - 20) if s > 0 else (y0 + 20, y1 - 252); bays = [(a + (7 if a > XA else 0), b - (7 if b < XF else 0)) for a, b in zip([XA] + WX, WX + [XF])]
        K.add(f + ' margin plate', C([box(a, b, ya, yb, -10, 0) for a, b in bays]), FLOOR); K.add(f + ' margin plate bearer', C([box(a, b, q - 5, q + 5, -90, -10) for a, b in bays for q in (ya + 60, yb - 60)]), GY)
THROUGH = []                                                                     # what comes up through a floor: (x, y, outside diameter, height of the floor)
def deck(K, nm, x0, x1, y0, y1, z, holes=(), grat=None, edge='near', pillars=True):
    """Deck on T beams at the web frames, stiffeners along the ship, edge girder, pillars down to the tank top."""
    zz = z - 10
    if grat: floor(K, nm, x0, x1, y0, grat, z, 'grating', holes, a=1000, b=1500)
    floor(K, nm, x0, x1, grat or y0, y1, z, 'checker', holes); cw, _, _ = cells(x0, x1, grat or y0, y1); gy = y0 + 300
    ys = [y0 + 440 + 800 * i for i in range(int((y1 - y0 - 440) / 800) + 1)]; zz = z - 30
    K.add(nm + ' deck plate seat', box(-30, 30, grat or y0, y1, -30, -8), W, [Pos(x, 0, z) for i in range(round((x1 - x0) / cw) + 1) for x in [min(max(x0 + i * cw, x0 + 30), x1 - 30)] if not any(h[0] - 30 < x < h[1] + 30 for h in holes)])
    bx = [x for x in WX if x0 - 50 <= x <= x1 + 50] + [x for x in (x0 + 60, x1 - 60) if min(abs(x - w) for w in WX) > 700]
    b = tee(y1 - gy - 8, 480, 200, holes=(max(2, round((y1 - gy) / 800)), 220), cuts=[y - gy - 8 for y in ys], cw=100, ch=190); K.add(nm + ' deck beam', b, W, [P(x, gy + 8, zz, 90) for x in bx])
    K.add(nm + ' deck edge bracket', C(box(-6, 6, y0, gy - 7, -160, 0)), W, [Pos(x, 0, zz) for x in bx]); st = angle(x1 - x0, 70, 180, 10); K.add(nm + ' deck stiffener', st, W, [Pos(x0, y, zz) for y in ys])
    g = tee(x1 - x0, 620, 240, 14, 20, (round((x1 - x0) / 1600), 260)); K.add(nm + ' edge girder', g, W, Pos(x0, gy, zz)); K.add(nm + ' edge flat', box(x0, x1, y0 - 10, y0, z - 200, z + 6), W)
    K.add(nm + ' beam knee', knee(420, 420, 12, 90), W, [P(x, y1, zz - 496, 180 + 90) for x in bx])
    if pillars:
        z0 = pillars; px = [x for i, x in enumerate(bx) if i % 2 == 0]; THROUGH.extend((x, gy, 240, 0) for x in px if z0 == ZT); h = zz - 640 - z0
        K.add(nm + ' pillar', cyl(120, 25, h - 25), W, [Pos(x, gy, z0) for x in px]); K.add(nm + ' pillar plate', plate(420, 420, 25, 20), W, [Pos(x, gy, z0) for x in px] + [Pos(x, gy, z0 + h - 25) for x in px]); K.add(nm + ' pillar gusset', lift_z([(118, -6), (205, -6), (205, 6), (118, 6)], 220), W, [Pos(x, gy, z0 + 25) * Rot(0, 0, a) for x in px for a in (45, 135, 225, 315)])
def decks(K):
    st1, st2 = (-10900, -7300, -4200, -3300), (28500, 32100, -4200, -3300)
    for z, nm, zb in ((D1, 'middle', ZT), (D2, 'upper', D1)):
        deck(K, nm + ' far', -6390, 27990, 6500, 12980, z, grat=9500, pillars=zb); deck(K, nm + ' aft', XA + 520, -6400, -4200, 12980, z, pillars=zb); deck(K, nm + ' forward', 28000, XF - 520, -4200, 12980, z, pillars=zb)
        a, b = (-7654, 29954) if z == D1 else (-7014, 29314)      # tops of the stairs
        K.rail([(a + 760, -4140, z), (-6460, -4140, z), (-6460, 6560, z), (28060, 6560, z), (28060, -4140, z), (b - 760, -4140, z)], name=nm + ' deck'); K.rail([(-10700 if z == D1 else -11300, -4140, z), (a, -4140, z)], name=nm + ' deck'); K.rail([(b, -4140, z), (33000 if z == D1 else 33300, -4140, z)], name=nm + ' deck')
        for x0, x1 in ((a, a + 740), (b - 740, b)) + (((-11380, -10700), (33000, 33380)) if z == D1 else ()):
            K.add(nm + ' stair landing', Pos((x0 + x1) / 2, -4660, z) * grate(round(x1 - x0), 900, int((x1 - x0) / 34), 30), 'steel_galv'); K.add(nm + ' stair landing bearer', C(box(x0, x0 + 8, -5110, -4210, z - 150, z - 30), box(x1 - 8, x1, -5110, -4210, z - 150, z - 30), box(x0, x1, -5118, -5110, z - 150, z + 4)), GY); K.rail([(x0 + 30, -5080, z), (x1 - 30, -5080, z)], name=nm + ' landing', step=700)
    deck(K, 'top far', XA + 520, XF - 520, 9500, 12980, D3, [(q + 1500, q + 3600, 11900, 12980) for q in (20600, -2600)], grat=11000, pillars=False); K.rail([(XA + 600, 9560, D3), (XF - 600, 9560, D3)], name='top deck')
def stair(K, at, h, nm='stair', w=800):
    """Steep stair going up along local +x from the origin."""
    run = h * .72; n = round(h / 225); a = math.degrees(math.atan2(h, run)); l = math.hypot(h, run); s = Rot(0, -a, 0)
    K.add(nm + ' stringer', s * box(0, l, -6, 6, -100, 100), GY, [q * Pos(0, y, 0) for q in at for y in (-w / 2, w / 2)])
    K.add(nm + ' tread', C(grate(230, w - 14, 7, 30), box(-115, -105, -w / 2 + 7, w / 2 - 7, -40, 2)), 'steel_galv', [q * Pos(run * i / n, 0, h * i / n) for q in at for i in range(1, n)])
    for q in at:
        for y in (-w / 2, w / 2):
            K.add(nm + ' handrail', pipe_solid([(0, 0, 900), (run, 0, h + 1000)], 42), 'steel_painted_yellow', q * Pos(0, y, 0)); K.add(nm + ' knee rail', bar((0, 0, 480), (run, 0, h + 520), 14), 'steel_painted_yellow', q * Pos(0, y, 0)); K.add(nm + ' stanchion', cyl(17, 0, 950), 'steel_painted_yellow', [q * Pos(run * i / 4, y, h * i / 4) for i in range(5)])
def stairs(K):
    for z0, z1 in ((0, D1), (D1, D2)): stair(K, [P(-10700, -4660, z0), P(33000, -4660, z0, 180)], z1 - z0, 'end stair', 760)
    stair(K, [P(20600, 12400, D2), P(-2600, 12400, D2), ], D3 - D2, 'top stair', 700)

# ------------------------------------------------------------------ roof and crane
def roof(K):
    n = 9; w = LEN / n
    for y0, y1 in ((YN, -5000), (-5000, 4200), (6400, YE)): K.add('roof plate', box(0, w - 3, y0, y1 - 3, 0, 14), W, [Pos(XA + i * w, 0, ZR) for i in range(n)])
    s = Pos((XA + XF) / 2, 5300) * Rectangle(LEN, 2197)
    for x in UP: s -= Pos(x, UY) * Circle(790)
    K.add('roof plate with uptake openings', extrude(s, 14), W, Pos(0, 0, ZR)); K.add('roof uptake coaming', tube(790, 806, -160, 0), W, [Pos(x, UY, ZR) for x in UP])
    ys = [y for y in [-13600 + 800 * i for i in range(35)] if not 4300 < y < 6300 and abs(y) < 12900]; K.add('roof beam', tee(25960, 1000, 320, 14, 22, (24, 420), [y + 12980 for y in ys], 120, 240), W, [P(x, -12980, ZR, 90) for x in WX])
    K.add('roof stiffener', angle(LEN, 90, 230, 12), W, [Pos(XA, y, ZR) for y in ys])
    for a, b in ((XA, WX[0] - 7), (WX[0] + 7, WX[1] - 7), (WX[-1] + 7, XF)): K.add('roof girder', tee(b - a, 700, 260, 14, 20, (2, 300)), W, [Pos(a + 3200 * i, y, ZR) for i in range(13 if a == WX[0] + 7 else 1) for y in (-6850, 4300, 6750)])
    K.add('roof knee', knee(900, 900, 14, 220), W, [P(x, y, ZR - 1022, r) for x in WX for y, r in ((-12980, 90), (12980, -90))])
def crane(K, x=24600, ty=-1200):
    zr = 15400; Y = (-6700, 2850)                                                # top of rail
    for y in Y:
        K.add('crane runway girder', C(box(XA + 200, XF - 200, -150, 150, -60 - 22, -60), box(XA + 200, XF - 200, -7, 7, -760, -82), box(XA + 200, XF - 200, -130, 130, -782, -760)), W, Pos(0, y, zr)); K.add('crane rail', lift([(-60, -60), (60, -60), (60, -48), (12, -40), (12, -22), (34, -16), (34, 0), (-34, 0), (-34, -16), (-12, -22), (-12, -40), (-60, -48)], XA + 200, XF - 200), 'steel_ground', Pos(0, y, zr))
        K.add('crane rail clip', C(box(-20, 20, 62, 110, -60, -42), box(-20, 20, 50, 62, -48, -36)), 'steel_zinc', [P(XA + 500 + 700 * i, y, zr, r) for i in range(65) for r in (0, 180)], 'engine', 'fixed', True)
        s = 1 if y > 0 else -1; K.add('crane runway hanger', C(box(-120, 120, -8, 8, -700, ZR - 1022 - 15240), box(-120, -106, -90, 90, -700, ZR - 1022 - 15240), box(106, 120, -90, 90, -700, ZR - 1022 - 15240)), W, [Pos(q, y + s * 260, zr - 160) for q in WX]); K.add('crane runway bracket', C(box(-110, 110, -260, -97, -20, 0), box(-8, 8, -260, -97, -300, -20)), W, [P(q, y + s * 267, zr - 182, 0 if s > 0 else 180) for q in WX])
    for dx in (-900, 900):
        K.add('crane bridge girder', C(box(-14, 0, Y[0] - 100, Y[1] + 100, 160, 1100), box(300, 314, Y[0] - 100, Y[1] + 100, 160, 1100), box(-40, 340, Y[0] - 100, Y[1] + 100, 1100, 1120), box(-40, 340, Y[0] - 100, Y[1] + 100, 140, 160)), 'steel_painted_yellow', Pos(x + dx - 150, 0, zr + 296)); K.add('crane trolley rail', box(-30, 30, Y[0], Y[1], 1120, 1170), 'steel_ground', Pos(x + dx, 0, zr + 296))
    for y in Y:
        K.add('crane end carriage', box(-1700, 1700, -130, -118, 20, 420) + box(-1700, 1700, 118, 130, 20, 420) + box(-1700, 1700, -130, 130, 420, 436) + box(1688, 1700, -130, 130, 20, 430) + box(-1700, -1688, -130, 130, 20, 430) - [Pos(q, 0, 175) * Rot(90, 0, 0) * Cylinder(40.5, 400) for q in (-1400, 1400)], 'steel_painted_yellow', Pos(x, y, zr)); K.add('crane wheel', Rot(90, 0, 0) * rev([(40, -60), (200, -60), (200, -45), (175, -42), (175, 42), (200, 45), (200, 60), (40, 60)]), 'steel_forged', [Pos(x + q, y, zr + 175) for q in (-1400, 1400)]); K.add('crane wheel axle', Rot(90, 0, 0) * Cylinder(40, 330), 'steel_turned', [Pos(x + q, y, zr + 175) for q in (-1400, 1400)]); K.add('crane buffer', Rot(0, 90, 0) * rev([(0, 0), (80, 0), (80, 90), (50, 130), (0, 130)]), 'rubber', [Pos(x + 1700, y, zr + 230), Pos(x - 1700, y, zr + 230) * Rot(0, 0, 180)])
    t = Pos(x, ty, zr + 1466); K.add('crane trolley frame', C(box(-1100, 1100, -700, -560, 120, 300), box(-1100, 1100, 560, 700, 120, 300), box(-1000, -900, -600, 600, 120, 300), box(900, 1000, -600, 600, 120, 300), box(-900, 900, -260, 0, 280, 300), box(-760, -628, -560, 560, 280, 300), box(628, 760, -560, 560, 280, 300)), 'steel_painted_yellow', t); K.add('crane trolley wheel', Rot(0, 90, 0) * rev([(30, -50), (150, -50), (150, -38), (125, -36), (125, 36), (150, 38), (150, 50), (30, 50)]), 'steel_forged', [t * Pos(sx * 900, sy * 630, 125) for sx in (1, -1) for sy in (1, -1)])
    K.add('crane hoist drum', Rot(0, 90, 0) * rev([(0, -700), (60, -700), (60, -620), (270, -620), (270, -590)] + [(q, -580 + i * 20 + k) for i in range(58) for k, q in ((0, 240), (10, 228))] + [(240, 588), (270, 590), (270, 620), (60, 620), (60, 700), (0, 700)]), 'steel_painted_red', t * Pos(0, 250, 560)); K.add('crane hoist drum bearing', box(-30, 30, -160, 160, 300, 560) + Pos(0, 0, 560) * Rot(0, 90, 0) * Cylinder(110, 60) - Pos(0, 0, 560) * Rot(0, 90, 0) * Cylinder(60.3, 80), 'cast_painted_yellow' if 0 else 'steel_painted_yellow', [t * Pos(q, 250, 0) for q in (-660, 660)])
    zh = 12900; hb = t.position.Z; K.add('crane wire rope', cyl(9, zh + 350 - hb, 560), 'steel_forged', [t * Pos(sx, 250 + sy, 0) for sx in (-190, -120, 120, 190) for sy in (-238, 238)]); b = Pos(x, ty + 250, zh)
    K.add('crane sheave', Rot(0, 90, 0) * rev([(40, -24), (245, -24), (240, -12), (215, 0), (240, 12), (245, 24), (40, 24)]), 'steel_turned', [b * Pos(q, 0, 350) for q in (-190, -120, 120, 190)]); K.add('crane sheave pin', Rot(0, 90, 0) * Cylinder(40, 520), 'steel_turned', b * Pos(0, 0, 350)); K.add('crane hook block', C(box(-250, -225, -200, 200, 40, 600), box(225, 250, -200, 200, 40, 600), box(-250, 250, -120, 120, 20, 90)), 'steel_painted_yellow', b)
    hk = pipe_solid([(0, 0, 20), (0, 0, -180), (0, -140, -330), (0, 0, -470), (0, 150, -330), (0, 175, -250)], 100, 130); K.add('crane hook', hk, 'steel_forged', b)

# ------------------------------------------------------------------ uptakes, trunks
def uptakes(K):
    R, z1 = UR, ZR + 8; a0 = [frame((x, TO['p'][1], TO['p'][2]), tuple(UA), (1, 0, 0)) for x in UP]; at = [Pos(x, UY, 0) for x in UP]; o = R + 108      # o: outside of the lagging
    K.add('uptake flange', flange_disc(1076, 606, 24, 28, 578, 24), GY, [a * Pos(0, 0, 2) for a in a0]); K.add('uptake gasket', tube(538, 556, 0, 2), 'gasket', a0); K.add('uptake neck', tube(R - 8, R + 4, 26, 40), GY, a0); K.bolts([a * q * Pos(0, 0, 26) for a in a0 for q in ring(28, 578)], 24, 50, True, name='uptake flange')      # mates the turbocharger's flange: r 606, 24 thick, 28 of M24 on r 578, first at +x; K.add('uptake upper neck', tube(R - 8, R + 6, 600, UL), GY, a0)
    K.add('uptake bellows', rev([(q, 40 + i * 40 + k) for i in range(14) for k, q in ((0, R + 6), (20, R + 80))] + [(R + 6, 600), (R - 4, 600)] + [(q - 10, 40 + i * 40 + k) for i in range(13, -1, -1) for k, q in ((20, R + 80), (0, R + 6))]), 'stainless', a0)
    K.add('uptake bellows lug', box(R + 6, R + 135, -25, 25, 26, 38), GY, [a * Rot(0, 0, 45 + 90 * i) * Pos(0, 0, z) for a in a0 for i in range(4) for z in (0, 574)]); K.add('uptake bellows tie rod', cyl(14, 38, 600), 'steel_zinc', [a * Rot(0, 0, 45 + 90 * i) * Pos(R + 108, 0, 0) for a in a0 for i in range(4)]); K.add('uptake tie rod nut', hexp(41, 20), 'steel_zinc', [a * Rot(0, 0, 45 + 90 * i) * Pos(R + 108, 0, z) for a in a0 for i in range(4) for z in (38, 580)], 'engine', 'fixed', True)
    d = math.degrees(_t); ax = Axis((0, UC.Y, UC.Z), (1, 0, 0)); pl = Plane(origin=(0, US.Y, US.Z), x_dir=(1, 0, 0), z_dir=tuple(UA)); up = [Pos(x, 0, 0) for x in UP]
    K.add('uptake bend', revolve(pl * (Circle(R) - Circle(R - 8)), ax, d), 'steel_hot', up); g = revolve(pl * (Circle(o) - Circle(R + 3)), ax, d / 5 - .05); turn = [Pos(0, UC.Y, UC.Z) * Rot(d / 5 * i, 0, 0) * Pos(0, -UC.Y, -UC.Z) for i in range(6)]
    K.add('uptake lagging gore', g, 'lagging', [u * q for u in up for q in turn[:5]]); K.add('uptake lagging gore band', Location(pl) * tube(o, o + 4, -22, 22), 'lagging', [u * q for u in up for q in turn[1:5]]); K.add('uptake lagging end ring', Location(pl) * tube(R + 6, o + 4, -14, 0), 'lagging', up)
    K.add('uptake pipe', tube(R - 8, R, UZ, z1), 'steel_hot', at); n = 8; h = (z1 - UZ) / n
    K.add('uptake lagging sheet', rev([(R + 3, 0), (o, 0), (o, 40), (o - 4, 44), (o - 4, h - 1), (R + 3, h - 1)]), 'lagging', [a * Pos(0, 0, UZ + i * h) * Rot(0, 0, 67 * i) for a in at for i in range(n)]); K.add('uptake lagging seam', box(o - 4.4, o + .4, -22, 22, 50, h - 8), 'lagging', [a * Pos(0, 0, UZ + i * h) * Rot(0, 0, 67 * i) for a in at for i in range(n)])
    K.add('uptake lagging screw', hexp(11, 5), 'steel_zinc', [a * Pos(0, 0, UZ + i * h + 20) * Rot(0, 0, q) * Pos(o, 0, 0) * Rot(0, 90, 0) for a in at for i in range(n) for q in range(0, 360, 20)], 'engine', 'fixed', True)
    hx = Helix(pitch=1000, height=ZR - UZ - 350, radius=o + 3.5); K.add('uptake spiral band', sweep(Plane(origin=hx @ 0, x_dir=(1, 0, 0), z_dir=hx % 0) * Rectangle(6, 60), hx, is_frenet=True), 'lagging', [a * Pos(0, 0, UZ + 120) for a in at])
    q = o + 7
    for z, y1 in ((D3 - 300, 9743), (11300, 6680)): K.add('uptake guide ring', C(tube(q, q + 12, -50, 50), tube(q + 12, q + 90, -8, 8)), W, [a * Pos(0, 0, z) for a in at]); K.add('uptake guide arm', C(box(-60, 60, 580, y1 - UY + 50, 8, 28), box(-6, 6, 660, y1 - UY + 50, -130, 8)), W, [a * Pos(d, 0, z) for a in at for d in (-420, 420)])
    K.add('uptake guide post', C(box(-50, 50, -50, 50, D2 + 12, 11170), box(-110, 110, -110, 110, D2, D2 + 12)), W, [a * Pos(q, 6680 - UY, 0) for a in at for q in (-420, 420)])
def trunk(K, nm, x0, x1, y, z, w, h, face, hang, base=Pos(0, 0, 0)):
    """Air trunk along the ship: sheet sections with flange frames, louvred outlets on the face named, hangers up to `hang`."""
    n = round((x1 - x0) / 1600); l = (x1 - x0) / n; s = box(0, l, -w / 2, w / 2, -h / 2, h / 2) - box(-1, l + 1, -w / 2 + 3, w / 2 - 3, -h / 2 + 3, h / 2 - 3)
    K.add(nm + ' section', s, 'steel_galv', [base * Pos(x0 + i * l, y, z) for i in range(n)]); fr = box(-26, 26, -w / 2 - 40, w / 2 + 40, -h / 2 - 40, h / 2 + 40) - box(-30, 30, -w / 2, w / 2, -h / 2, h / 2); K.add(nm + ' flange frame', fr, 'steel_galv', [base * Pos(x0 + i * l, y, z) for i in range(n + 1)])
    K.add(nm + ' stiffener', box(l / 2 - 15, l / 2 + 15, -w / 2 - 25, w / 2 + 25, h / 2, h / 2 + 25), 'steel_galv', [base * Pos(x0 + i * l, y, z) for i in range(n)])
    f = [base * Pos(x0 + (i + .5) * l, y + face * w / 2, z) * Rot(0, 0, 0 if face < 0 else 180) for i in range(n) if i % 2 == 0]
    K.add(nm + ' louvre frame', box(-450, 450, -70, 0, -260, 260) - box(-415, 415, -80, 10, -225, 225), GY, f); K.add(nm + ' louvre blade', Rot(38, 0, 0) * Box(828, 70, 3), GY, [q * Pos(0, -34, -190 + 54 * i) for q in f for i in range(8)]); K.add(nm + ' louvre screw', hexp(13, 7), 'steel_zinc', [q * Pos(a, -70, b) * Rot(90, 0, 0) for q in f for a in (-432, 0, 432) for b in (-242, 242)], 'engine', 'fixed', True)
    if hang is None: return
    hx = [min(WX, key=lambda q: abs(q - x0 - i * l)) for i in range(n + 1)]; hx = sorted(set(q for q in hx if x0 < q < x1)); K.add(nm + ' hanger rod', cyl(10, z - h / 2 - 66, hang), 'steel_zinc', [Pos(q, y + s * (w / 2 + 100), 0) for q in hx for s in (1, -1)]); K.add(nm + ' hanger channel', box(-40, 40, -w / 2 - 140, w / 2 + 140, z - h / 2 - 50, z - h / 2) - [cyl(10.5, z - h / 2 - 55, z - h / 2 + 5, 0, s * (w / 2 + 100)) for s in (1, -1)], 'steel_galv', [Pos(q, y, 0) for q in hx]); K.add(nm + ' hanger nut', hex_nut(20), 'steel_zinc', [Pos(q, y + s * (w / 2 + 100), z - h / 2 - 66) for q in hx for s in (1, -1)], 'engine', 'fixed', True)
def trunks(K):
    zb = ZR - 1022
    trunk(K, 'near side air trunk', -10550, 32650, -11300, 16600, 1400, 900, 1, zb); trunk(K, 'far side air trunk', -10550, 32650, 8200, 16700, 1600, 1000, -1, zb)
    trunk(K, 'middle deck air trunk', -4150, 26250, 9800, D1 + 3300, 900, 600, -1, D2 - 526); trunk(K, 'lower deck air trunk', -4150, 26250, 11800, D1 - 1100, 800, 500, -1, D1 - 526)

# ------------------------------------------------------------------ light
def flood(K, at, nm):
    """Flood lamp looking along its +z: finned housing, reflector, glowing panel, guard, yoke."""
    K.add(nm + ' flood housing', C(box(-260, 260, -200, 200, 0, 60), [box(-250 + 45 * i, -244 + 45 * i, -190, 190, -50, 0) for i in range(12)]), GY, at); K.add(nm + ' flood panel', box(-235, 235, -175, 175, 60, 68), 'lamp', at)
    K.add(nm + ' flood rim', box(-262, 262, -202, 202, 60, 84) - box(-236, 236, -176, 176, 50, 90), 'steel_painted_black', at); K.add(nm + ' flood guard', C([box(-255 + 85 * i, -251 + 85 * i, -200, 200, 84, 88) for i in range(7)], [box(-255, 255, -120 + 80 * i, -116 + 80 * i, 84, 88) for i in range(4)]), 'steel_zinc', at)
    K.add(nm + ' flood yoke', C(box(-285, -277, -25, 25, -160, 40), box(277, 285, -25, 25, -160, 40), box(-285, 285, -25, 25, -168, -160)), GY, at); K.add(nm + ' flood arm', box(-40, 40, -40, 40, -205, -168), GY, at) if nm[0] == 'n' else None; K.add(nm + ' flood yoke bolt', Rot(0, 90, 0) * cap_bolt(16, 40), 'steel_zinc', [a * Pos(285, 0, 20) for a in at], 'engine', 'fixed', True)
def tubes(K, at, nm, l=1300, strip=False):
    """Open twin tube lamp looking along +z, long along x: housing, reflector, two tubes in their holders, wire guard. No glass before the tubes."""
    K.add(nm + ' tube lamp housing', C(box(-l / 2, l / 2, -45, 45, 0, 60), Pos(0, 0, 60) * Rot(24, 0, 0) * box(-l / 2, l / 2, 0, 110, 0, 2), Pos(0, 0, 60) * Rot(-24, 0, 0) * box(-l / 2, l / 2, -110, 0, 0, 2)), W, at); K.add(nm + ' tube lamp tube', Rot(0, 90, 0) * Cylinder(14, l - 70), 'lamp', [a * Pos(0, y, 114) for a in at for y in (-48, 48)])
    K.add(nm + ' tube lamp holder', box(-12, 12, -66, 66, 60, 134), 'steel_painted_black', [a * Pos(s * (l / 2 - 24), 0, 0) for a in at for s in (1, -1)]); K.add(nm + ' tube lamp guard', C([box(x - 2, x + 2, -112, 112, 140, 144) for x in (-l * .4, -l * .2, 0, l * .2, l * .4)], [box(-l / 2, l / 2, y - 2, y + 2, 144, 148) for y in (-110, -50, 50, 110)], [box(x - 2, x + 2, y - 2, y + 2, 20, 142) for x in (-l * .4, l * .4) for y in (-110, 110)], [box(x - 2, x + 2, min(y, y * .4), max(y, y * .4), 20, 24) for x in (-l * .4, l * .4) for y in (-112, 112)]), 'steel_zinc', at); K.add(nm + ' tube lamp bracket', box(-20, 20, -60, 60, -30, 0), GY, [a * Pos(s * l * .32, 0, 0) for a in at for s in (1, -1)]); strip and K.add(nm + ' tube lamp strip', box(-470, 470, -25, 25, -36, -30), GY, at)
def lamps(K):
    dn = Rot(180, 0, 0); flood(K, [Pos(x, y, ZR - 1022 - 168) * dn for x in WX for y in (-9500, -4200, 700, 6500, 11500)], 'roof')
    for nm, z, y in (('lower', D1 - 562, (7600, 10400, 11800)), ('middle', D2 - 562, (7600, 11400, 12300)), ('top', D3 - 562, (10200, 12200))): tubes(K, [Pos(x + dx, q, z) * dn for x in WX if -4600 < x < 26000 for dx in (0,) for q in y], nm + ' deck', strip=True)
    for nm, z in (('lower', D1 - 562), ('middle', D2 - 562)): tubes(K, [Pos(x, y, z) * dn * Rot(0, 0, 0) for x in (WX[0], WX[1], WX[-2], WX[-1]) for y in (-3000, 200, 3000, 6000, 9000, 11800)], nm + ' end deck', strip=True)
    tubes(K, [frame((x, YN + DEEP + 50, z), (0, 1, 0), (0, 0, 1)) for x in WX for z in (2600, 6600, 10600)], 'near side'); tubes(K, [frame((x, YE - DEEP - 50, z), (0, -1, 0), (0, 0, 1)) for x in WX for z in (2300, 7000, 12200)], 'far side')
    flood(K, [frame((x, YN + DEEP + 190, 13000), (0, .8, -.6), (1, 0, 0)) for x in WX], 'near side')

# ------------------------------------------------------------------ pipes
@memo
def ubolt(od): r = od / 2 + 7; return C(Rot(90, 0, 0) * extrude((Circle(r + 6) - Circle(r - 6)) & Pos(0, r) * Rectangle(4 * r, 2 * r), 5, both=True), box(r - 5, r + 5, -5, 5, -od / 2 - 45, 0), box(-r - 5, -r + 5, -5, 5, -od / 2 - 45, 0))
MIX = [(219, 'steel_painted_green'), (168, 'steel_painted_green'), (114, 'steel_painted_blue'), (114, 'steel_painted_blue'), (89, GY), (140, 'lagging'), (89, 'steel_painted_yellow'), (60, 'steel_painted_yellow'), (60, 'steel_painted_red'), (168, GY), (114, 'lagging'), (76, 'steel_black'), (89, 'steel_painted_blue'), (60, W), (219, 'steel_painted_blue'), (140, 'steel_painted_green'), (76, 'copper'), (60, GY), (114, 'steel_painted_red'), (168, 'lagging')]
def rack(K, nm, x0, x1, y0, z, mix=MIX, gap=70, every=1600, hang=None, joint=6400):
    """Pipes side by side along the ship on angle supports with U bolts; joints staggered."""
    y = y0; ys = []
    for od, m in mix: ys.append(y + od / 2); y += od + gap
    xs = [q for q in [x0 + every / 2 + i * every for i in range(int((x1 - x0) / every))]]; zs = z; w = y - y0
    K.add(nm + ' pipe support', C(box(-40, 40, y0 - 60, y + 10, zs - 8, zs), box(-40, -32, y0 - 60, y + 10, zs - 70, zs - 8)), GY, [Pos(q, 0, 0) for q in xs])
    if hang: hang > zs and K.add(nm + ' pipe rack cross bar', box(-90, -40, y0 - 60, y + 10, hang - 8, hang), GY, [Pos(q, 0, 0) for q in xs]); K.add(nm + ' pipe support drop', box(-48, -40, -30, 30, min(zs - 70, hang), max(zs - 8, hang - 8) if hang > zs else zs - 8), GY, [Pos(q, k, 0) for q in xs for k in (y0 - 30, y - 20)])
    for i, ((od, m), yy) in enumerate(zip(mix, ys)):
        c = zs + od / 2; K.add(nm + f' pipe {od}', bar((x0, 0, 0), (x1, 0, 0), od / 2), m, Pos(0, yy, c)); K.add(nm + ' U bolt', ubolt(od), 'steel_zinc', [Pos(q, yy, c) * Rot(0, 0, 90) for q in xs], 'engine', 'fixed', True); r = od / 2 + 7; K.add(nm + ' U bolt nut', hexp(18, 10), 'steel_zinc', [Pos(q, yy + s * r, zs - 18) for q in xs for s in (1, -1)], 'engine', 'fixed', True)
        joints(K, nm, [frame((q, yy, c), (1, 0, 0)) for q in [x0 + 900 + (i * 730) % 3000 + joint * k for k in range(int((x1 - x0 - 3900) / joint) + 1)]], od, m if m != 'lagging' else GY)
def joints(K, nm, at, od, mat, close=False):
    """Flange pairs at `at`. close: full bolts, washers and nuts for what stands beside a walkway."""
    r = od * .5 + max(22, od * .32); d = 12 if od < 60 else 16 if od < 160 else 20; n = 4 if od < 100 else 8; t = max(12, min(32, od * .1)); rb = r - d * 1.15
    K.add(nm + ' flange', flange_disc(od * .985, r, t, n, rb, d) if close else tube(od * .5, r, 0, t), mat, [f * Pos(0, 0, 1.5) for f in at] + [f * Rot(180, 0, 0) * Pos(0, 0, 1.5) for f in at]); K.add(nm + ' gasket', memo_tube(od * .5, rb - d * .7, 3), 'gasket', at); q = [f * a * Pos(0, 0, t + 1.5) for f in at for a in ring(n, rb)]
    if close: return K.bolts(q, d, 2 * t + 3, True, 'engine', 'steel_zinc', nm, under=False)
    K.add(nm + f' bolt M{d}', lowbolt(d, 2 * t + 3 + d), 'steel_zinc', q, 'engine', 'fixed', True); K.add(nm + f' nut M{d}', hexp(across(d), d * .8), 'steel_zinc', [a * Pos(0, 0, -2 * t - 3 - d * .8) for a in q], 'engine', 'fixed', True)
@memo
def memo_tube(a, b, t): return tube(a, b, -t / 2, t / 2)
def pipes(K):
    rack(K, 'under floor', XA + 60, XF - 60, -8880, -520, MIX[2:], hang=ZT, every=3000, joint=9000); rack(K, 'far under floor', XA + 60, XF - 60, 7810, -520, MIX[::-1][:9], hang=ZT, every=3000, joint=9000)
    for y, od, m in ((7610, 273, 'steel_painted_green'), (9590, 273, 'steel_painted_green'), (11370, 219, 'steel_painted_blue'), (11830, 219, 'steel_painted_blue')):
        K.add('under floor header', bar((XA + 60, y, -1000), (XF - 60, y, -1000), od / 2), m); xs = [XA + 1000 + 4000 * i for i in range(12)]; K.add('under floor header seat', box(-60, 60, -od / 2, od / 2, ZT, -1000 - od / 2), RED, [Pos(x, y, 0) for x in xs]); joints(K, 'under floor header', [frame((x + 2000, y, -1000), (1, 0, 0)) for x in xs[::3]], od, m)
    rack(K, 'under middle deck', -4400, 26600, 6990, D1 - 1000, MIX[:10], hang=D1 - 210); rack(K, 'under upper deck', -4400, 26600, 7100, D2 - 1050, MIX[8:], hang=D2 - 210)
def trays(K):
    for nm, x0, x1, y, z, h in (('lower far', -4400, 26600, 9700, D1 - 900, D1 - 526), ('upper far', -4400, 26600, 10750, D2 - 900, D2 - 526)):
        K.cable_tray([(x0, y, z), (x1, y, z)], 400, name=nm, cables=12); q = [x for x in WX if x0 < x < x1]; K.add(nm + ' tray hanger', C(box(-20, 20, -230, 230, -31, -25), box(-20, 20, -230, -224, -31, h - z), box(-20, 20, 224, 230, -31, h - z), box(-20, 20, -230, 230, h - z - 6, h - z)), 'steel_galv', [Pos(a, y, z) for a in q])

# ------------------------------------------------------------------ machines and spares
def motor(K, at, nm):
    """Finned motor, shaft along +z, foot of the shaft end at z = 0. 320 frame, 700 long."""
    K.add(nm + ' motor', C(cyl(150, 0, 600), [Rot(0, 0, 10 * i) * box(145, 185, -3, 3, 40, 540) for i in range(36)], tube(150, 200, 0, 40), tube(150, 190, 540, 570)), 'cast_painted_blue' if 0 else 'steel_painted_blue', at); K.add(nm + ' motor fan cowl', rev([(150, 571), (192, 571), (192, 690), (180, 704), (60, 704), (60, 700), (150, 700)]), 'steel_painted_blue', at); K.add(nm + ' motor terminal box', box(175, 290, -90, 90, 200, 380), 'steel_painted_blue', at); K.add(nm + ' motor shaft', cyl(28, -223, 0), 'steel_ground', at); K.add(nm + ' motor eye bolt', eye_bolt(16), 'steel_zinc', [a * Pos(0, 200, 300) * Rot(-90, 0, 0) for a in at])
MIDX = [XA + LEN / 38 * (k + .5) for k in range(38)]                              # middles of the far lower floor plates, between two bearers
def mid(x): return min(MIDX, key=lambda q: abs(q - x))
PUMPX, COOLX = [mid(x) for x in (-2200, -900, 700, 3600, 5000, 6500, 13900, 15400, 18300, 19800, 24200, 25700)], [mid(x - 1611) + 1611 for x in (-2100, 2300, 9700, 15600, 23000)]
def pumps(K):
    at = [Pos(x, 8600, 0) for x in PUMPX]; nm = 'cooling pump'
    K.add(nm + ' foundation', C(box(-420, 420, -420, 420, 0, 20), box(-380, -366, -380, 380, 20, 260), box(366, 380, -380, 380, 20, 260), box(-420, 420, -420, 420, 260, 285)), GY, at); K.add(nm + ' casing', C(rev([(0, 300), (330, 300), (360, 380), (360, 560), (300, 640), (0, 640)]), Pos(0, 0, 460) * Rot(90, 0, 0) * Cylinder(130, 1076), box(-250, 250, -250, 250, 285, 320)), 'cast_painted_green', at)
    K.add(nm + ' lantern', C(tube(190, 260, 640, 670), tube(190, 260, 1090, 1120), [Rot(0, 0, 90 * i + 45) * box(200, 250, -40, 40, 670, 1090) for i in range(4)]), 'cast_painted_green', at); K.add(nm + ' coupling', C(tube(30, 95, 830, 893), tube(28, 95, 897, 960)), 'steel_turned', at); K.add(nm + ' shaft', cyl(30, 641, 893), 'steel_ground', at); motor(K, [a * Pos(0, 0, 1120) for a in at], nm)
    K.bolts([a * q * Pos(0, 0, 670) for a in at for q in ring(8, 235)], 16, 40, False, name=nm); K.bolts([a * Pos(sx * 390, sy * 390, 20) for a in at for sx in (1, -1) for sy in (1, -1)], 24, 30, False, name=nm + ' foundation')
    for s in (1, -1):
        joints(K, nm, [a * frame((0, s * 562, 460), (0, 1, 0)) for a in at], 219, 'cast_painted_green'); K.add(nm + ' connecting pipe', pipe_solid([(0, s * 575, 460), (0, s * 990, 460), (0, s * 990, -1000 + 136)], 219), 'steel_painted_green', at)
def coolers(K):
    at = [P(x, 11600, 0) for x in COOLX]; nm = 'plate cooler'; n = 60
    K.add(nm + ' frame plate', box(-40, 40, -450, 450, 60, 2200) + box(-40, 40, -430, -250, 0, 61) + box(-40, 40, 250, 430, 0, 61) - [Pos(0, 0, z) * Rot(0, 90, 0) * Cylinder(40.5, 200) for z in (2090, 110)] - [Pos(0, y, z) * Rot(0, 90, 0) * Cylinder(18.5, 200) for y in (-425, 425) for z in (300, 700, 1100, 1500, 1900)], 'cast_painted_blue' if 0 else 'steel_painted_blue', [a * Pos(-900, 0, 0) for a in at] + [a * Pos(500, 0, 0) for a in at]); K.add(nm + ' plate', C(box(-3, 3, -400, 400, 150, 2050)), 'stainless', [a * Pos(-845 + i * 21.6, 0, 0) for a in at for i in range(n)]); K.add(nm + ' plate gasket', C(box(-4, 4, -406, 406, 176, 2024)), 'rubber', [a * Pos(-834 + i * 21.6, 0, 0) for a in at for i in range(n)])
    K.add(nm + ' carrying bar', Rot(0, 90, 0) * Cylinder(40, 2500), 'steel_ground', [a * Pos(200, 0, z) for a in at for z in (2090, 110)]); K.add(nm + ' end post', box(-50, 50, -80, 80, 20, 2200) + box(-120, 120, -200, 200, 0, 20) - [Pos(0, 0, z) * Rot(0, 90, 0) * Cylinder(40.5, 200) for z in (2090, 110)], 'steel_painted_blue', [a * Pos(1400, 0, 0) for a in at]); K.add(nm + ' tie bolt', Rot(0, 90, 0) * Cylinder(18, 1800), 'steel_zinc', [a * Pos(-150, s * 480 - s * 55, z) for a in at for s in (1, -1) for z in (300, 700, 1100, 1500, 1900)]); K.add(nm + ' tie bolt nut', hex_nut(36), 'steel_zinc', [a * Pos(x, s * 425, z) * Rot(0, r, 0) for a in at for x, r in ((-940, -90), (540, 90)) for s in (1, -1) for z in (300, 700, 1100, 1500, 1900)], 'engine', 'fixed', True)
    for y in (-230, 230):
        for z in (420, 1800): joints(K, nm, [a * frame((-1200, y, z), (1, 0, 0)) for a in at], 168, 'steel_painted_blue'); K.add(nm + ' nozzle', bar((-1190, y, z), (-935, y, z), 84), 'steel_painted_blue', at); K.add(nm + ' pipe', pipe_solid([(-1210, y, z), (-1500 - z * .1, y, z), (-1500 - z * .1, y, -1000 + 107)], 168), 'steel_painted_blue', at)
def shaft(K):
    # flange meets the intermediate shaft at x1; the crankshaft builder draws the 12 coupling bolts (M80 on r 640, first at the +y side)
    x1, x0 = L.X0 - 1500, XA - 60; sh = Rot(0, 90, 0) * rev([(0, x0), (430, x0), (430, x1 - 160), (445, x1 - 150), (780, x1 - 110), (780, x1), (0, x1)])
    for q in range(12): sh -= Rot(30 * q, 0, 0) * Pos(x1 - 60, 640, 0) * Rot(0, 90, 0) * Cylinder(41, 200)
    K.add('propeller shaft', sh, 'steel_turned', move='shaft')
    b = Pos(-8200, 0, 0); K.add('plummer bearing lower half', box(-550, 550, -760, 760, -760, -4) - Rot(0, 90, 0) * Cylinder(452, 1200), 'cast_painted_green', b); K.add('plummer bearing cap', (box(-550, 550, -760, 760, 4, 60) + Rot(0, 90, 0) * Cylinder(620, 940) & box(-560, 560, -770, 770, 4, 800)) - Rot(0, 90, 0) * Cylinder(452, 1200), 'cast_painted_green', b); K.add('plummer bearing shell', Rot(0, 90, 0) * tube(431, 452, -540, 540), 'white_metal', b)
    K.bolts([b * Pos(sx * 420, sy * 690, 60) for sx in (1, 0, -1) for sy in (1, -1)], 48, 110, False, name='plummer bearing'); K.add('plummer bearing eye bolt', eye_bolt(36), 'steel_zinc', [b * Pos(sx * 300, 0, 620) for sx in (1, -1)]); K.add('plummer bearing foundation', C(box(-650, 650, -900, 900, -800, -760), box(-650, 650, -880, -860, ZT, -800), box(-650, 650, 860, 880, ZT, -800), [box(x - 10, x + 10, -860, 860, ZT, -800) for x in (-600, 0, 600)]), RED, b)
    a = Rot(0, 90, 0); K.add('aft bulkhead shaft seal housing', a * rev([(445, XA + 5), (760, XA + 5), (760, XA + 45), (600, XA + 55), (600, XA + 180), (445, XA + 180)]), 'cast_painted_green'); K.add('aft bulkhead shaft seal bolt', hex_bolt(24, 40), 'steel_bright', [a * Rot(0, 0, q) * Pos(710, 0, XA + 45) for q in range(0, 360, 15)], 'engine', 'fixed', True)
SPARE = ((30017, -1650), (30017, -150), (31362, -1650))                             # between two deck beams, two stiffeners and two plate seats
def spares(K):
    zc = D1; at = [Pos(x, y, 0) for x, y in SPARE]                                  # spare pistons hang in deck openings, rods below the deck
    pr = [(0, 700), (455, 700), (478, 660), (478, 560)] + [q for i in range(5) for q in ((478, 540 - 60 * i), (452, 540 - 60 * i), (452, 522 - 60 * i), (478, 522 - 60 * i))] + [(478, 60), (440, 0), (0, 0)]
    K.add('spare piston', rev(pr), 'steel_forged', [a * Pos(0, 0, zc + 40) for a in at]); K.add('spare piston rod', rev([(0, 0), (150, 0), (150, -3000), (210, -3040), (210, -3160), (0, -3160)]), 'steel_ground', [a * Pos(0, 0, zc + 40) for a in at]); K.add('spare piston collar', tube(300, 620, 0, 40), 'steel_painted_red', [a * Pos(0, 0, zc) for a in at])
    ln = rev([(480, 0), (560, 0), (570, 1400), (640, 1420), (640, 2500), (760, 2520), (760, 2950), (700, 2990), (700, 3230), (480, 3230)]); K.add('spare liner', ln, 'cast_iron', [Pos(31400, 1900, 60), Pos(31400, 3700, 60)]); K.add('spare liner seat', tube(470, 720, 0, 60), 'wood', [Pos(31400, 1900, 0), Pos(31400, 3700, 0)])
    K.add('workbench', C(box(-1200, 1200, -400, 400, 850, 910)), 'wood', P(30000, 5300, 0)); K.add('workbench frame', C([box(x - 30, x + 30, y - 30, y + 30, 0, 850) for x in (-1150, 1150) for y in (-350, 350)], box(-1150, 1150, -350, 350, 200, 206)), 'steel_painted_green', P(30000, 5300, 0))

# ------------------------------------------------------------------ end walls, near side, small gear
def ends(yc): return [P(XA, yc, 0), P(XF, yc, 0, 180)]                            # places on both end bulkheads: local x into the room, y along the wall
def end_walls(K):
    at = [P(XA, -10900, 0), P(XF, -11500, 0, 180)]; zt = 17000                   # clear of the walls' web girders (aft at y -9200, forward at -10000)
    for i, (od, m) in enumerate([(168, 'steel_painted_green'), (114, GY), (140, 'steel_painted_green'), (89, 'steel_painted_blue'), (114, 'lagging'), (60, 'steel_painted_yellow'), (89, W)]):
        y = -900 + 290 * i; K.add('end wall riser', cyl(od / 2, -500, zt), m, [a * Pos(690 + od / 2, y, 0) for a in at]); joints(K, 'end wall riser', [a * Pos(690 + od / 2, y, 1700 + 130 * (i % 3) + 5200 * k) for a in at for k in range(3)], od, m if m != 'lagging' else GY)
        K.add('end wall riser U bolt', ubolt(od), 'steel_zinc', [a * frame((690 + od / 2, y, z), (1, 0, 0), (0, 1, 0)) for a in at for z in (2300, 4650, 7000, 9500, 12000, 14000, 16000)], 'engine', 'fixed', True)
    K.add('end wall riser rail', C(box(514, 520, -1100, 1100, -40, 40), box(520, 690, -1100, -1060, -40, 40), box(520, 690, 1060, 1100, -40, 40), box(672, 690, -1100, 1100, -40, 40)), GY, [a * Pos(0, 0, z) for a in at for z in (2300, 7000, 12000, 16000)]); K.add('end wall riser rail', C(box(250, 262, -1300, 1100, -40, 40), box(262, 690, -1100, -1060, -40, 40), box(262, 690, 1060, 1100, -40, 40), box(672, 690, -1100, 1100, -40, 40)), GY, [a * Pos(0, 0, z) for a in at for z in (4650, 9500, 14000)])
    for i, b in enumerate(ends(0)): trunk(K, 'end wall air trunk', -11600, 12400, 0, 13100, 1100, 700, -1 if i else 1, None, b * Pos(1290, 0, 0) * Rot(0, 0, 90) if i == 0 else b * Pos(1290, 0, 0) * Rot(0, 0, 90) * Pos(0, 0, 0))
    K.add('end wall air trunk bracket', C(box(720, 1860, -40, 40, 12692, 12750), box(720, 1700, -6, 6, 12430, 12692)), GY, [a * Pos(0, y, 0) for a in ends(0) for y in (-9200, -4400, 5200, 10000)])
    for x, sg in ((XA, 1), (XF, -1)): K.cable_tray([(x + sg * 1180, -12500, 8500), (x + sg * 1180, 12500, 8500)], 400, name='end wall', cables=10); K.cable_tray([(x + sg * 1180, -12500, 3300), (x + sg * 1180, -4900, 3300)], 400, name='end wall', cables=10)
    K.add('end wall tray bracket', C(box(720, 1400, -30, 30, -34, -26), box(720, 1250, -4, 4, -200, -34)), GY, [a * Pos(0, y, 8507) for a in ends(0) for y in (-9200, -4400, 5200, 10000)] + [P(XA, -9200, 3307), P(XA, -5600, 3307), P(XF, -10000, 3307, 180), P(XF, -5200, 3307, 180)]); K.add('end wall tray strut', box(250, 724, -30, 30, -200, 10), GY, P(XA, -5600, 3307))
    tubes(K, [a * frame((750, y, z), (1, 0, 0), (0, 0, 1)) for a in ends(0) for y in (-9200, 10000) for z in (1500, 5600, 9200, 15000)] + [a * frame((750, y, z), (1, 0, 0), (0, 0, 1)) for a in ends(0) for y in (-4400, 5200) for z in (15000,)], 'end wall')
    # fire main beside the decks: foot on the tank top, clamps on the stiffeners, one hose valve on the floor and on each deck
    m = [P(XA, -3200, 0), P(XF, -3200, 0, 180)]; K.add('fire main riser', cyl(57, ZT + 16, 13000, 330), 'steel_painted_red', m); K.add('fire main foot', C(Pos(330, 0, ZT) * plate(260, 260, 16, 10), [Pos(330, 0, ZT + 16) * Rot(0, 0, q) * box(57, 120, -5, 5, 0, 110) for q in (0, 90, 180, 270)]), 'steel_painted_red', m); K.bolts([a * Pos(330 + sx * 100, sy * 100, ZT + 16) for a in m for sx in (1, -1) for sy in (1, -1)], 20, 20, False, name='fire main foot')
    zc = (-900, 700, 3400, 5000, 8300, 10000, 12600); K.add('fire main clamp bar', C(box(250, 262, -450, 450, -30, 30)), GY, [a * Pos(0, 0, z) for a in m for z in zc]); K.add('fire main clamp', extrude(Circle(63) - Circle(57), 22, both=True) + box(-68, -57, -100, 100, -22, 22) - Cylinder(57, 100), 'steel_painted_red', [a * Pos(330, 0, z) for a in m for z in zc]); K.bolts([a * Pos(273, s * 84, z) * Rot(0, 90, 0) for a in m for z in zc for s in (1, -1)], 12, 23, True, name='fire main clamp', under=False)
    joints(K, 'fire main', [a * Pos(330, 0, z) for a in m for z in (1900, 5800, 10800)], 114, 'steel_painted_red'); K.add('fire main cap', cyl(66, 13000, 13020, 330), 'steel_painted_red', m); hv = [a * Pos(0, 0, z) for a in m for z in (1050, D1 + 1050, D2 + 1050)]
    K.add('hose valve branch', Rot(0, 90, 0) * cyl(38, 386, 560), 'steel_painted_red', hv); K.add('hose valve body', C(Pos(610, 0, 0) * Sphere(68), Pos(610, 0, 0) * Rot(0, 90, 0) * Cylinder(46, 104), cyl(34, 40, 120, 610), cyl(38, -120, -30, 610)), 'cast_painted_red', hv); K.add('hose valve spindle', cyl(9, 120, 176, 610), 'steel_ground', hv); K.add('hose valve handwheel', handwheel(80), 'cast_painted_red', [a * Pos(610, 0, 172) for a in hv]); K.add('hose valve cap', cyl(48, -156, -120, 610), 'brass', hv)
    # watertight door to the shaft tunnel
    d = P(XA, 3200, 60); K.add('tunnel door frame', box(0, 90, -350, 350, 0, 1900) - box(-10, 100, -290, 290, 60, 1840), W, d); K.add('tunnel door', soft(box(92, 122, -330, 330, 30, 1870), 8), GY, d); K.add('tunnel door seal', box(88, 93, -310, 310, 45, 1855) - box(80, 100, -285, 285, 70, 1830), 'rubber', d); K.add('tunnel door dog', C(box(122, 140, -20, 90, -14, 14), Pos(131, 0, 0) * Rot(0, 90, 0) * Cylinder(22, 60)), 'steel_painted_red', [d * Pos(0, sy * 250, z) * Rot(0 if sy > 0 else 180, 0, 0) for sy in (1, -1) for z in (300, 750, 1200, 1650)]); K.add('tunnel door hinge', C(box(80, 150, -60, 0, -40, 40), Pos(136, -10, 0) * Cylinder(16, 120)), GY, [d * Pos(0, -320, z) for z in (400, 1500)]); K.add('tunnel door handwheel', Rot(0, 90, 0) * handwheel(170), 'cast_painted_red', d * Pos(190, 0, 950)); K.add('tunnel door spindle', Pos(150, 0, 950) * Rot(0, 90, 0) * Cylinder(16, 120), 'steel_ground', d)
def hydrants(K, at, high=()):
    """Fire hydrant valve on a stub of the red main, hose box with door, coil and nozzle inside, extinguisher. Local: wall at x = 0, y along it, x into the room."""
    allp = list(at) + list(high); K.add('hydrant back frame', C([box(-10, 0, y - 30, y + 30, -60, 1400) for y in (0, -420, 900)], box(-10, 0, -520, 1000, 1100, 1160), box(-10, 0, -520, 1000, 560, 620)), GY, allp); K.add('hydrant stub', pipe_solid([(150, 0, -40), (150, 0, 1050), (330, 0, 1050)], 76), 'steel_painted_red', at); high and K.add('hydrant drop pipe', pipe_solid([(330, 0, 1050), (150, 0, 1050), (150, 0, 3500), (752, 0, 3500)], 76), 'steel_painted_red', list(high)); at = list(at) + list(high); K.add('hydrant valve', C(Pos(390, 0, 1050) * Sphere(75), Pos(390, 0, 1050) * Rot(0, 90, 0) * Cylinder(48, 170), cyl(40, 1050, 1180, 390), Pos(390, 0, 960) * Cylinder(42, 130)), 'cast_painted_red', at); K.add('hydrant handwheel', handwheel(95), 'cast_painted_red', [a * Pos(390, 0, 1250) for a in at]); K.add('hydrant spindle', cyl(10, 1170, 1262, 390), 'steel_ground', at); K.add('hydrant cap', C(Pos(390, 0, 880) * Cylinder(52, 40)), 'brass', at); K.add('hydrant pipe clip', C(box(0, 104, -30, 30, 480, 520), Pos(150, 0, 500) * extrude(Circle(47) - Circle(38), 20, both=True)), GY, [a for a in allp[:len(allp) - len(high)]] + [a * Pos(0, 0, 780) for a in high])
    K.add('hose box', box(0, 260, 260, 1000, 500, 1300) - box(20, 300, 280, 980, 520, 1280), 'steel_painted_red', at); K.add('hose box door', soft(box(260, 278, 262, 998, 502, 1298), 6), 'steel_painted_red', at); K.add('hose box handle', C(box(278, 310, 930, 950, 860, 880), box(278, 310, 930, 950, 960, 980), box(302, 312, 930, 950, 860, 980)), 'steel_zinc', at); K.add('hose box hinge', cyl(9, -50, 50), 'steel_zinc', [a * Pos(282, 262, z) for a in at for z in (650, 1150)]); K.add('fire hose coil', C(Pos(140, 630, 820) * Rot(0, 90, 0) * extrude(Circle(300) - Circle(60), 40, both=True)), 'braid', at); K.add('hose box foot', C(box(20, 60, 300, 340, -8, 500), box(20, 60, 920, 960, -8, 500)), 'steel_painted_red', at)
    K.add('fire extinguisher', rev([(0, 0), (82, 0), (90, 12), (90, 430), (70, 490), (30, 510), (26, 540), (0, 540)]), 'steel_painted_red', [a * Pos(150, -420, 500) for a in at]); K.add('fire extinguisher valve', C(cyl(22, 540, 580), box(-20, 100, -12, 12, 580, 594), box(-20, 90, -12, 12, 610, 620)), 'steel_painted_black', [a * Pos(150, -420, 500) for a in at]); K.add('fire extinguisher bracket', C(box(0, 40, -470 + 0, -370, 480, 500), box(0, 250, -520, -320, 480, 500), box(0, 8, -500, -340, 500, 900), Pos(150, -420, 760) * extrude(Circle(97) - Circle(90), 15, both=True), box(8, 58, -440, -400, 745, 775)), GY, at); K.add('fire extinguisher hose', pipe_solid([(210, -420, 1085), (290, -420, 1060), (270, -420, 800), (252, -420, 700)], 18, 60), 'rubber', at)
def near_side(K):
    y = YN + DEEP + 20                                                            # inner edge of the web frames
    for z in (4700, 9000): K.cable_tray([(XA + 300, y + 260, z), (XF - 300, y + 260, z)], 400, name='near side', cables=12); K.add('near side tray arm', C(box(-30, 30, 0, 500, -34, -26), box(-4, 4, 0, 300, -180, -34)), GY, [Pos(x, y, z + 7) for x in WX])
    for i, (od, m, z) in enumerate([(219, 'steel_painted_red', 3500), (168, W, 3800), (114, 'steel_painted_blue', 5050), (114, 'steel_painted_green', 4080), (89, 'steel_painted_yellow', 4280), (168, 'lagging', 12100), (140, GY, 12450)]):
        c = y + 90 + od / 2; K.add('near side main', bar((XA + 60, c, z), (XF - 60, c, z), od / 2), m); K.add('near side main U bolt', ubolt(od), 'steel_zinc', [frame((x, c, z), (0, 1, 0), (0, 0, 1)) for x in WX], 'engine', 'fixed', True); K.add('near side main seat', box(-60, 60, 0, 90, -od / 2 - 40, od / 2 + 40), GY, [Pos(x, y, z) for x in WX]); joints(K, 'near side main', [frame((XA + 1300 + 500 * i + 6000 * k, c, z), (1, 0, 0)) for k in range(7)], od, m if m != 'lagging' else GY)
        if m == W: K.add('near side flow band', tube(od / 2, od / 2 + 1.5, -90, 90), 'steel_painted_red', [frame((x + 700, c, z), (1, 0, 0)) for x in WX])
    hydrants(K, high=[P(x, YN + 260, 0, 90) for x in (-8150, 7900, 20700)], at=[P(XA + 260, -6400, 0), P(XF - 260, -6400, 0, 180), P(11000, YE - 260, 0, -90), P(11000, YE - 260, D1, -90), P(11000, YE - 260, D2, -90)])
    K.add('near side ladder flat', box(-20, 20, -13650, -13642, 0, 12000), GY, [Pos(4700 + q, 0, 0) for q in (-209, 209)]); K.ladder((4700, -13642 + 158, 0), 12000, out=(0, 1, 0), name='near side ladder'); trunk(K, 'near side low air trunk', -10550, 32650, -12420, 13900, 900, 600, 1, None); K.add('near side low air trunk bracket', C(box(-40, 40, y, y + 1150, 13542, 13600), box(-6, 6, y, y + 900, 13290, 13542)), GY, [Pos(x, 0, 0) for x in WX])
def roof_lines(K):
    for y in (-8300, -2700, 1200, 6900, 10800):                                  # foam line with nozzles under the roof beams
        z = ZR - 1022 - 90; K.add('roof foam pipe', bar((XA + 60, y, z), (XF - 60, y, z), 44), 'steel_painted_red'); K.add('roof foam pipe U bolt', Rot(180, 0, 0) * ubolt(89), 'steel_zinc', [Pos(x, y, z) * Rot(0, 0, 90) for x in WX], 'engine', 'fixed', True); K.add('roof foam nozzle', C(cyl(14, -110, -40), cyl(30, -150, -110), cyl(46, -156, -150)), 'brass', [Pos(x + 1600, y, z) for x in WX[:-1]]); joints(K, 'roof foam pipe', [frame((x + 700, y, z), (1, 0, 0)) for x in WX[::2]], 89, 'steel_painted_red')
    for y in (-7800, 9600): K.cable_tray([(XA + 300, y, ZR - 1260), (XF - 300, y, ZR - 1260)], 400, name='roof', cables=8); K.add('roof tray hanger', C(box(-20, 20, -230, 230, -31, -25), box(-20, 20, -230, -224, -31, 238), box(-20, 20, 224, 230, -31, 238)), 'steel_galv', [Pos(x, y, ZR - 1260) for x in WX])
def pit(K):
    """Bilge main with branches and valves on the tank top, bilge wells with grids, all outside the engine's own pipes."""
    for y, od, m, z, x0, x1, vx in ((-5130, 219, 'steel_painted_green', -1560, XA + 80, XF - 80, (-2300, 3100, 8100, 15500, 20600)), (-4740, 168, 'steel_painted_blue', -1600, -1400, 21200, (900, 6000, 11300, 17000))):
        l2 = od * 1.15 + 61.5; e = [x0] + [q for v in vx for q in (v - l2, v + l2)] + [x1]
        for a, b in zip(e[::2], e[1::2]): K.add('pit main', bar((a, y, z), (b, y, z), od / 2), m)
        for v in vx: K.valve((v, y, z), (1, 0, 0), od, name='bilge main' if od == 219 else 'cooling main', body='cast_painted_green'); K.add('bonnet joint ring', tube(od * .3, od * .8, od * .9 + max(12, od * .1) / 2 - .2, od * .9 + max(12, od * .1) / 2 + 2.2), 'gasket', [Pos(v, y, z) for v in vx])
        xs = [x for x in [-3900 + 2500 * i for i in range(13)] if x0 < x < x1 and min(abs(x - v) for v in vx) > l2 + 80]; K.add('pit main U bolt', ubolt(od), 'steel_zinc', [Pos(x, y, z) * Rot(0, 0, 90) for x in xs], 'engine', 'fixed', True); K.add('pit main seat', C(box(-50, 50, -od / 2 - 40, od / 2 + 40, ZT - z, -od / 2)), RED, [Pos(x, y, z) for x in xs]); joints(K, 'pit main', [frame((x + 700, y, z), (1, 0, 0)) for x in xs if min(abs(x + 700 - v) for v in vx) > l2 + 120 and x + 900 < x1][::2], od, m)
    for x, s in ((-1400, -1), (21200, 1)): K.add('cooling main riser', pipe_solid([(x, -4740, -1600), (x + s * 400, -4740, -1600), (x + s * 400, -4740, -1150), (x + s * 400, -5500, -1150), (x + s * 400, -5500, -560)], 168), 'steel_painted_blue')
    w = [Pos(x, -3700, ZT) for x in (-3780, 26180)] + [Pos(x, 3700, ZT) for x in (-3780, 26180)]; K.add('bilge well coaming', box(-420, 420, -420, 420, 0, 60) - box(-400, 400, -400, 400, -10, 70), RED, w); K.add('bilge well grid', grate(799, 799, 22, 30), 'steel_galv', [a * Pos(0, 0, 50) for a in w]); K.add('bilge well suction', pipe_solid([(0, 0, 50), (0, 0, 640), (0, -1430, 640), (0, -1430, 409)], 114), GY, w[:2])
# ------------------------------------------------------------------ what stands on the decks
def cabinets(K, at, nm):
    K.add(nm + ' cabinet', C(box(-390, 390, -300, 300, 100, 2100), box(-380, 380, -290, 290, 0, 100)), 'steel_painted_beige', at); K.add(nm + ' cabinet door', soft(box(-376, 376, -326, -302, 130, 2070), 5), 'steel_painted_beige', at); K.add(nm + ' cabinet door seal', box(-370, 370, -303, -299, 136, 2064), 'rubber', at); K.add(nm + ' cabinet handle', C(box(310, 330, -352, -326, 1000, 1160), Pos(320, -345, 1130) * Rot(90, 0, 0) * Cylinder(16, 40)), 'steel_painted_black', at); K.add(nm + ' cabinet hinge', cyl(9, -45, 45), 'steel_zinc', [a * Pos(-378, -322, z) for a in at for z in (400, 1100, 1800)])
    K.add(nm + ' meter', C(box(-62, 62, -14, 0, -62, 62)), 'steel_painted_black', [a * Pos(x, -326, 1780) for a in at for x in (-190, 0, 190)]); K.add(nm + ' meter dial', box(-52, 52, -16, -13, -52, 52), 'dial', [a * Pos(x, -326, 1780) for a in at for x in (-190, 0, 190)]); K.add(nm + ' signal lamp', Rot(90, 0, 0) * rev([(0, 0), (16, 0), (16, 12), (9, 20), (0, 22)]), 'plastic_red', [a * Pos(-230 + 90 * i, -326, 1580) for a in at for i in range(4)]); K.add(nm + ' switch', C(Rot(90, 0, 0) * Cylinder(24, 24), box(-6, 6, -34, -8, -22, 22)), 'steel_painted_black', [a * Pos(x, -332, 1400) for a in at for x in (-150, 0, 150)]); K.add(nm + ' vent louvre', C([box(-200, 200, -334, -325, 300 + 30 * i, 312 + 30 * i) for i in range(8)]), 'steel_painted_beige', at); K.add(nm + ' cabinet plate', box(-60, 60, -328, -325, 1920, 1960), 'plate_white', at)
def receivers(K, at):
    """Upright starting air receiver on a skirt, head fittings, manhole, gauge line."""
    K.add('air receiver', rev([(0, 260), (380, 300), (700, 420), (850, 640), (850, 3100), (700, 3320), (380, 3440), (0, 3480)]), GY, at); K.add('air receiver skirt', tube(700, 720, 0, 421), GY, at); K.add('air receiver foot ring', tube(720, 870, 0, 25), GY, at); K.add('air receiver foot bolt', hex_bolt(30, 40), 'steel_zinc', [a * q * Pos(0, 0, 25) for a in at for q in ring(12, 795)], 'engine', 'fixed', True); K.add('air receiver weld', tube(848, 855, -6, 6), GY, [a * Pos(0, 0, z) for a in at for z in (660, 1880, 3080)])
    K.add('air receiver manhole', Pos(0, -830, 1300) * Rot(90, 0, 0) * Cylinder(250, 116) + Pos(0, -905, 1300) * Rot(90, 0, 0) * Cylinder(310, 34) - Cylinder(850.5, 6000), GY, at); K.add('air receiver manhole bolt', Rot(90, 0, 0) * hex_bolt(24, 40), 'steel_zinc', [a * Pos(0, -922, 1300) * Rot(0, q, 0) * Pos(0, 0, 280) for a in at for q in range(0, 360, 30)], 'engine', 'fixed', True); K.add('air receiver head valve', C(cyl(110, 3480, 3640), Pos(0, 0, 3720) * Sphere(120), Pos(170, 0, 3720) * Rot(0, 90, 0) * Cylinder(70, 200), cyl(40, 3800, 3900)), 'cast_painted_red', at); K.add('air receiver head handwheel', handwheel(140), 'cast_painted_red', [a * Pos(0, 0, 3910) for a in at])
    for a in at: q = a.position; K.gauge((q.X - 420, q.Y - 860, q.Z + 1900), (0, -1, 0), 160, name='receiver'); K.plate((q.X + 380, q.Y - 790, q.Z + 1900), (0, -1, 0), 200, 120, name='receiver'); K.add('receiver gauge bracket', box(-430, -410, -818, -700, 1850, 1950) - Cylinder(850.3, 6000), GY, a); K.add('receiver plate bracket', box(370, 390, -789, -700, 1850, 1950) - Cylinder(850.3, 6000), GY, a)
    K.add('air receiver pipe', pipe_solid([(270, 0, 3720), (520, 0, 3720), (520, 0, 4060)], 140), 'steel_painted_red', at)
def purifiers(K, at):
    K.add('purifier frame', soft(C(box(-600, 600, -420, 420, 0, 90)), 6), 'cast_painted_green', at); K.add('purifier drive housing', rev([(0, 90), (360, 90), (380, 160), (380, 560), (430, 620), (0, 620)]), 'cast_painted_green', [a * Pos(-150, 0, 0) for a in at]); K.add('purifier bowl hood', rev([(0, 625), (440, 625), (440, 760), (400, 940), (240, 1120), (110, 1170), (110, 1290), (0, 1290)]), 'cast_painted_silver', [a * Pos(-150, 0, 0) for a in at]); K.add('purifier hood clamp', C(box(425, 480, -30, 30, 590, 700), Pos(465, 0, 640) * Rot(90, 0, 0) * Cylinder(18, 90)), 'steel_zinc', [a * Pos(-150, 0, 0) * Rot(0, 0, 60 * i) for a in at for i in range(6)]); motor(K, [a * Pos(225, 0, 340) * Rot(0, 90, 0) * Rot(0, 0, 90) for a in at], 'purifier'); K.add('purifier motor seat', box(300, 580, -150, 150, 90, 200), 'cast_painted_green', at)
    K.add('purifier pipe', C(pipe_solid([(-150, 0, 1280), (-150, 0, 1500), (-150, 520, 1500), (-150, 520, -200)], 76), pipe_solid([(-190, 400, 760), (-190, 700, 760), (-190, 700, -200)], 60)), 'stainless', at)
def tanks(K, at):
    K.add('service tank', box(-900, 900, -600, 600, 350, 2500), GY, at); K.add('service tank stiffener', C([box(x - 5, x + 5, -660, -600, 350, 2500) for x in (-600, -200, 200, 600)], box(-900, 900, -660, -600, 1400, 1412)), GY, at); K.add('service tank leg', C([box(x - 60, x + 60, y - 60, y + 60, 0, 350) for x in (-800, 800) for y in (-500, 500)]), GY, at); K.add('service tank level glass', cyl(12, 600, 2300, 0, -700), 'glass', at); K.add('service tank level cock', C(box(-24, 24, -740, -600, -30, 30), Pos(0, -752, 0) * Rot(90, 0, 0) * Cylinder(20, 24)), 'brass', [a * Pos(0, 0, z) for a in at for z in (580, 2320)]); K.add('service tank level guard', C(box(-24, -16, -724, -716, 610, 2290), box(16, 24, -724, -716, 610, 2290)), 'brass', at); K.add('service tank vent', pipe_solid([(500, 200, 2500), (500, 200, 3100), (500, 420, 3100), (500, 420, 2900)], 89), GY, at); K.add('service tank hatch', C(Pos(-300, 0, 2520) * Cylinder(260, 40)), GY, at); K.add('service tank hatch bolt', hexp(24, 12), 'steel_zinc', [a * Pos(-300, 0, 2540) * q for a in at for q in ring(12, 225)], 'engine', 'fixed', True)
def heaters(K, at):
    """Shell and tube cooler lying on two saddles."""
    x = Rot(0, 90, 0); K.add('tube cooler shell', x * Cylinder(330, 2600), 'steel_painted_green', [a * Pos(0, 0, 900) for a in at]); K.add('tube cooler head', x * rev([(0, 0), (420, 0), (420, 50), (330, 50), (330, 180), (220, 300), (0, 330)]), 'cast_painted_green', [a * Pos(1303, 0, 900) for a in at] + [a * Pos(-1303, 0, 900) * Rot(0, 0, 180) for a in at]); K.add('tube cooler flange', x * tube(330, 420, -25, 25), 'steel_painted_green', [a * Pos(s * 1274, 0, 900) for a in at for s in (1, -1)]); K.add('tube cooler bolt', x * lowbolt(24, 110), 'steel_zinc', [a * Pos(1353, 0, 900) * Rot(q, 0, 0) * Pos(0, 0, 378) for a in at for q in range(0, 360, 20)] + [a * Pos(-1353, 0, 900) * Rot(0, 0, 180) * Rot(q, 0, 0) * Pos(0, 0, 378) for a in at for q in range(0, 360, 20)], 'engine', 'fixed', True)
    K.add('tube cooler saddle', C(box(-60, 60, -330, 330, 0, 20), Rot(90, 0, 90) * extrude(make_face(Polyline((-300, 20), (300, 20), (300, 800), (-300, 800), close=True)) - Pos(0, 900) * Circle(327.5), 8, both=True)), GY, [a * Pos(s * 850, 0, 0) for a in at for s in (1, -1)])
    for dx in (-900, 900): joints(K, 'tube cooler', [a * Pos(dx, 0, 1330) for a in at], 168, 'steel_painted_green'); K.add('tube cooler nozzle', cyl(84, 1200, 1331, dx), 'steel_painted_green', at); K.add('tube cooler pipe', pipe_solid([(dx, 0, 1331), (dx, 0, 1900), (dx, 900, 1900), (dx, 900, 2900)], 168), 'steel_painted_green', at)
def drums(K, at, nm=''): K.add(nm + 'oil drum', rev([(0, 8), (278, 8), (284, 0), (290, 8), (286, 290), (294, 300), (286, 310), (286, 580), (294, 590), (286, 600), (290, 872), (284, 880), (278, 872), (0, 872)]), 'steel_painted_red', at); K.add(nm + 'oil drum bung', cyl(30, 872, 884, 0, 190), 'steel_zinc', at)
@memo
def coil(r=310, od=26):
    """A cable coil as a hand lays it: turns a little off each other, three ties."""
    t = [(0, 0, 0, 0), (9, -6, 1, 1), (-8, 10, 2, -14), (12, 7, 3, 10), (-5, -11, 4, 22), (6, 4, 5, -26)]; return Compound([Pos(x, y, od * (.5 + .8 * k)) * Rot(dr * .1, -dr * .08, 0) * hoop(r + dr, od / 2) for x, y, k, dr in t])
def walkway(K):
    """White lines that keep the way along the pit and the way along the wall free. Painted plate by plate, worn where people cross."""
    w = LEN / 38; rnd = random.Random(5); full, short, chip = box(-w / 2 + 6, w / 2 - 6, -40, 40, 0, .5), box(-w / 2 + 6, w * .18, -40, 40, 0, .5), box(-w * .1, w / 2 - 6, -34, 40, 0, .5)
    for y in (-5900, -7200, -8420, -11900):
        for q in MIDX:
            if y == -7200 and q > 26000: continue
            u = rnd.random(); K.add('walkway line', full if u < .72 else short if u < .84 else chip, W, Pos(q, y, 0), fast=True) if u < .95 else None
def left_behind(K):
    """What people left on the near floor. Low things only: the camera looks over them."""
    K.add('drip tray', box(-520, 520, -520, 520, 0, 120) - box(-514, 514, -514, 514, 6, 130), 'steel_galv', P(3500, -8900, 0, 8)); K.add('drip tray grid', Pos(0, 0, 60) * grate(1024, 1024, 24, 25), 'steel_galv', P(3500, -8900, 0, 8)); K.add('drip tray foot', C([box(x - 20, x + 20, y - 20, y + 20, 6, 35) for x in (-480, 480) for y in (-480, 480)]), 'steel_galv', P(3500, -8900, 0, 8)); drums(K, [P(3440, -8860, 60, 40)])
    K.add('bucket', rev([(0, 0), (110, 0), (145, 290), (150, 290), (150, 296), (141, 296), (106, 5), (0, 5)]), 'steel_painted_blue', Pos(4420, -8560, 0)); K.add('bucket handle', pipe_solid([(-146, 0, 280), (-146, 90, 200), (-90, 180, 130), (90, 180, 130), (146, 90, 200), (146, 0, 280)], 7, 60), 'steel_zinc', Pos(4420, -8560, 0))
    tie = C([Rot(0, 0, q) * Pos(310, 0, 64) * Rot(90, 0, 0) * extrude(RectangleRounded(112, 152, 40) - RectangleRounded(106, 146, 37), 5, both=True) for q in (20, 140, 260)])
    f = frame((15400, -5360 - 40, 760), (0, -1, 0), (1, 0, 0)); at = [P(900, -6700, 0, 25), f]; K.add('cable coil', coil(), 'cable', at); K.add('cable coil tie', tie, 'rubber', at, 'engine', 'fixed', True)
    K.add('cable coil hook', C(box(15370, 15430, -5388, -5332, 1071, 1077), box(15370, 15430, -5394, -5388, 1030, 1077), box(15370, 15430, -5520, -5388, 1030, 1036), box(15370, 15430, -5526, -5520, 1030, 1070)), 'steel_zinc')
    K.add('loose floor plate', checker(1000, 1200), FLOOR, Pos(8300, -5732, 0) * Rot(71.6, 0, 0) * Pos(0, 600, 8))
def shelves(K, at, w=2300, nm='near side'):
    """Rack of spare parts: uprights, four shelves with a lip, crates, valve spindles on pegs, rings, tins. Local: back at x = 0, x into the room, y along."""
    K.add(nm + ' rack upright', C([box(x - 20, x + 20, y - 20, y + 20, 0, 2000) for x in (30, 500) for y in (-w / 2, w / 2)]), 'steel_painted_green', at); K.add(nm + ' rack shelf', C(box(10, 520, -w / 2 + 20, w / 2 - 20, 0, 6), box(514, 520, -w / 2 + 20, w / 2 - 20, 6, 40)), 'steel_painted_green', [a * Pos(0, 0, z) for a in at for z in (200, 700, 1250, 1750)])
    n = int(w / 520); K.add(nm + ' rack crate', C(box(-170, 170, -210, 210, 0, 20), box(-170, -152, -210, 210, 20, 240), box(152, 170, -210, 210, 20, 240), box(-152, 152, -210, -192, 20, 240), box(-152, 152, 192, 210, 20, 240)), 'wood', [a * P(265, (i - (n - 1) / 2) * 500, 206, 3 * (-1) ** i) for a in at for i in range(n)]); K.add(nm + ' rack crate part', C(tube(60, 100, 24, 200)), 'steel_turned', [a * P(265 + dx, (i - (n - 1) / 2) * 500 + dy, 206, 3 * (-1) ** i) for a in at for i in range(n) for dx, dy in ((-30, -106), (30, 98)) if (i + dx) % 3])
    K.add(nm + ' rack spare ring', tube(170, 200, 0, 34), 'steel_ground', [a * Pos(265, -w / 2 + 330, 706 + 34 * i) for a in at for i in range(6)]); K.add(nm + ' rack tin', rev([(0, 0), (80, 0), (80, 180), (74, 186), (0, 186)]), 'steel_painted_beige', [a * Pos(200 + 90 * (i % 2), -w / 2 + 700 + 175 * i, 706) for a in at for i in range(int((w - 900) / 175))]); K.add(nm + ' rack spare flange', disc(150, 28, 60, [(110 * math.cos(q), 110 * math.sin(q), 20) for q in [i * math.pi / 4 for i in range(8)]]), 'steel_plate_raw', [a * Pos(265, w / 2 - 300, 1256 + 28 * i) for a in at for i in range(5)])
    K.add(nm + ' rack box', soft(box(-190, 190, -230, 230, 0, 260), 6), 'steel_painted_blue', [a * P(265, -w / 2 + 320 + 520 * i, 1256, 2 * i) for a in at for i in range(max(1, n - 2))]); K.add(nm + ' rack rope coil', C([Pos(0, 0, 14 + 24 * k) * hoop(150 - 6 * (k % 2), 13) for k in range(4)]), 'lagging_cloth', [a * Pos(265, y, 1756) for a in at for y in (-w / 2 + 400, w / 2 - 420)])
def coil_hooks(K, at, nm='near side'):
    """Three coils on hooks along a flat bar."""
    K.add(nm + ' coil bar', C(box(0, 12, -1100, 1100, -40, 40), [box(-60, 0, y - 20, y + 20, -30, 30) for y in (-800, 0, 800)]), GY, [a * Pos(60, 0, 1900) for a in at]); K.add(nm + ' coil hook', C(box(12, 190, -20, 20, -20, -12), box(182, 190, -20, 20, -12, 50)), GY, [a * Pos(60, y, 1900) for a in at for y in (-700, 0, 700)])
    f = [(a * Pos(75, y, 1900 - 318), y) for a in at for y in (-700, 0, 700)]; K.add(nm + ' cable coil', coil(), 'cable', [q * Rot(0, 90, 0) for q, y in f if y < 0]); K.add(nm + ' hose coil', coil(300, 40), 'rubber', [q * Rot(0, 90, 0) * Rot(0, 0, 70) for q, y in f if y == 0]); K.add(nm + ' cable coil', coil(305, 20), 'cable_blue', [q * Rot(0, 90, 0) * Rot(0, 0, 40) for q, y in f if y > 0])
def drum_row(K, at, n, nm):
    """Drums side by side in a low frame against the wall, held by a flat bar across them. Local: back at x = 0, y along the wall."""
    l = 620 * n + 40; K.add(nm + ' drum frame', C(box(0, 660, -l / 2, l / 2, 40, 46), box(0, 6, -l / 2, l / 2, 46, 140), box(654, 660, -l / 2, l / 2, 46, 140), box(0, 660, -l / 2, -l / 2 + 6, 46, 140), box(0, 660, l / 2 - 6, l / 2, 46, 140), [box(0, 660, y - 40, y + 40, 0, 40) for y in (-l / 2 + 60, 0, l / 2 - 60)]), 'steel_painted_yellow', at)
    drums(K, [a * P(330, (i - (n - 1) / 2) * 620, 46, 70 * i) for a in at for i in range(n)], nm + ' '); K.add(nm + ' drum bar post', box(20, 640, -4, 4, 140, 700) - box(60, 600, -5, 5, 180, 660), 'steel_painted_yellow', [a * Pos(0, s * (l / 2 - 3), 0) for a in at for s in (1, -1)]); K.add(nm + ' drum bar', box(624, 632, -l / 2 - 20, l / 2 + 20, 560, 610), 'steel_painted_yellow', at); K.add(nm + ' drum bar pin', Rot(0, 90, 0) * cap_bolt(16, 30), 'steel_zinc', [a * Pos(632, s * (l / 2 + 8), 585) for a in at for s in (1, -1)], 'engine', 'fixed', True)
def lived_in(K):
    """The bays of the near wall, the foot of the forward wall, and wear on the near floor."""
    b = lambda i: P(WX[i] + 1600, YN + 270, 0, 90); shelves(K, [b(i) for i in (1, 3, 7, 10, 12)]); coil_hooks(K, [b(i) * Pos(-20, 0, -145) for i in (2, 8, 11)]); drum_row(K, [b(6) * Pos(0, 0, 0)], 4, 'near side')
    f = lambda y: P(XF - 262, y, 0, 180); shelves(K, [f(-8180)], 1400, 'forward wall'); coil_hooks(K, [f(-3600) * Pos(-12, 0, 0)], 'forward wall')
def machines(K):
    cabinets(K, [Pos(13600 + 790 * i, 12000, D1) for i in range(12)], 'switchboard'); cabinets(K, [P(33000, 7000 + 790 * i, 0, -90) for i in range(6)], 'pump starter'); receivers(K, [Pos(x, 11400, D1) for x in (-2700, -500, 1700, 3900)]); purifiers(K, [Pos(x, 11300, 0) for x in (5400, 7100, 18600, 20200)]); tanks(K, [Pos(x, 11900, D2) for x in (700, 2900, 5100, 11600, 13800, 16000)] + [Pos(x, 11900, D1) for x in (24600, 7000, 9200)]); heaters(K, [Pos(x, 10700, D2) for x in (7900, 18700, 25600)] + [P(-9400, y, D1) for y in (3000, 6000)] + [P(-9400, 5200, D2)])
    drum_row(K, [P(XA + 262, 7000, 0)], 3, 'aft wall'); drum_row(K, [P(XF - 262, 2600, D1, 180)], 2, 'spare oil')
def build(K):
    THROUGH[:] = [(x, y, 219, 0) for x in PUMPX for y in (7610, 9590)] + [(x - 1500 - z * .1, y, 168, 0) for x in COOLX for y in (11370, 11830) for z in (420, 1800)] + [(x, y, 440, D1) for x, y in SPARE] + [(x0 + s * (690 + od / 2), yc + s * (290 * i - 900), od, 0) for x0, yc, s in ((XA, -10900, 1), (XF, -11500, -1)) for i, od in enumerate((168, 114, 140, 89, 114, 60, 89))] + [(x0 + s * 330, -3200, 114, 0) for x0, s in ((XA, 1), (XF, -1))]
    with low(K): shell(K); wheel_pit(K); decks(K); lower_floor(K); stairs(K); pit(K); near_side(K)
    roof(K); crane(K)
    with low(K): uptakes(K); pumps(K)
    trunks(K); lamps(K); pipes(K); trays(K); coolers(K); shaft(K); spares(K); end_walls(K); roof_lines(K); machines(K); left_behind(K); walkway(K); lived_in(K)

SHOTS = {
 'hero':    dict(eye=(-10600, -12600, 8300), at=(9000, 1500, 4200), fov=62, ratio=.6),
 'free_end':dict(eye=(32600, -12500, 9000), at=(14000, 2000, 4300), fov=62, ratio=.6),
 'gallery': dict(eye=(25600, -4600, 8700), at=(2000, 9000, 6500), fov=62, ratio=.65),
 'floor':   dict(eye=(27300, 9300, 1700), at=(5000, 8800, 2200), fov=60, ratio=.65),
 'aft':     dict(eye=(-3200, -4600, 1700), at=(-11000, 600, 900), fov=62, ratio=.7),
 'back':    dict(eye=(-6500, 11800, 11200), at=(14000, -9000, 6500), fov=62, ratio=.6),
 'above':   dict(eye=(-6000, -8000, 13200), at=(24000, 2000, 10800), fov=60, ratio=.6)}
