"""Common rail unit in two halves, injection control and exhaust valve drive units, three injectors per cylinder, high-pressure pipes, arch pipes to the exhaust valves.
Places and shapes come from the maker's sheets of the 11-cylinder sister: cross section (final p006), plans (manual p086, p101, p181), front view and pipe joint (p348), injector (p180), piping diagrams (final p026, p029); scaled there, about +-20 mm.
Assumed: rail bores (fuel 90, servo 180, from the hoop stress at 1000 and 200 bar), the inside of the units, all screw sizes, louvres, trays, the stay of the front pipe, the handrail.
Known: high-pressure pipe 9 inside 20 outside, pipe to the exhaust valve 45 inside 75 outside, five nozzle holes 1.275 to 1.425, needle lift 1.6 (engine.json)."""
from cad.dense.kit import *
SEAT = .4; G, C, BK, BR = 'steel_painted_green', 'cast_painted_green', 'steel_black', 'steel_bright'
OL = 'steel_painted_olive' if 'steel_painted_olive' in MATERIALS else 'steel_painted_green'
FY, FZ, FR = -1635, 8090, 114; SY, SZ, SR = -2460, 7850, 136.5; CY, CZ, CR = -1926, 7950, 30       # fuel rail, servo oil rail, control oil rail (final p006, manual p086)
RY, RZ = -2136, 7930; IY, IZ = -2700, 7814; LY, LZ = -2060, 7121                                    # oil return pipe, oil inlet pipe, fuel leakage pipe
PX = (-100, 0, 100); LID = 8508; TOP = 8500; YF, YB = -2754, -1211; BX = (-560, 520); U = 8306          # outlets, lid, frame faces, bulkheads, axis of the control unit
END = L.PORTS['actuator_pipe']['end']; EXT = 396                                                     # each half reaches this much further into the gear bay
JOINTS = [(L.X(i) + L.X(i + 1)) / 2 for i in range(1, L.N) if i != L.GEAR_AFTER]
ENDS = [(L.X(1) - 834, -1), (L.X(7) + 834 + EXT, 1), (L.X(8) - 834 - EXT, -1), (L.X(14) + 834, 1)]; HALF = [(ENDS[0][0], ENDS[1][0]), (ENDS[2][0], ENDS[3][0])]
CYL = dict(per='cylinder')

def face(pts): return make_face(Polyline(*[(a, b) for a, b in pts], close=True))
def rc(a0, a1, b0, b1): return Pos((a0 + a1) / 2, (b0 + b1) / 2) * Rectangle(a1 - a0, b1 - b0)
def yz(sk, x0, x1): return extrude(Plane.YZ.offset(x0) * sk, x1 - x0)
def xcyl(r, x0, x1, y, z): return Pos((x0 + x1) / 2, y, z) * Rot(0, 90, 0) * Cylinder(r, x1 - x0)
def out(x, y, z): return Location(Plane(origin=(x, y, z), x_dir=(1, 0, 0), z_dir=(0, -1, 0)))       # local x along the engine, y up, z toward the man on the walkway
def along(x, y, z, s=1): return frame((x, y, z), (s, 0, 0), (0, 1, 0))
def run(path, r, r0=0):
    pl = Plane(origin=path @ 0, z_dir=path % 0); s = pl * Circle(r)
    if r0: s -= pl * Circle(r0)
    return sweep(s, path)
def way(pts, r):
    """Straight legs and true arcs through pts; r: one bend radius or one for every corner. Gives [('L', p, q)] and [('A', centre, axis, degrees, p, tangent)]."""
    v = [Vector(*q) for q in pts]; n = len(v) - 2; R = list(r) if isinstance(r, (list, tuple)) else [r] * n; dirs = [(b - a).normalized() for a, b in zip(v, v[1:])]; legs = [(b - a).length for a, b in zip(v, v[1:])]; half = []
    for i in range(n): half.append(math.tan(math.acos(max(-1, min(1, dirs[i].dot(dirs[i + 1])))) / 2))
    t = [R[i] * half[i] for i in range(n)]
    for i in range(n + 1):                                                       # two bends share a leg: both shrink alike when it is too short
        a, b = (t[i - 1] if i else 0), (t[i] if i < n else 0)
        if a + b > legs[i] * .98: k = legs[i] * .98 / (a + b); t[i - 1:i] = [a * k] if i else []; t[i:i + 1] = [b * k] if i < n else []
    out_ = []; last = v[0]
    for i in range(n):
        if half[i] < 1e-4: continue
        a, b = dirs[i], dirs[i + 1]; p, q = v[i + 1] - a * t[i], v[i + 1] + b * t[i]; ax = a.cross(b).normalized(); rr = t[i] / half[i]; c = p + ax.cross(a) * rr
        if (p - last).length > 1e-3: out_.append(('L', last, p))
        out_.append(('A', c, ax, math.degrees(2 * math.atan(half[i])), p, a)); last = q
    if (v[-1] - last).length > 1e-3: out_.append(('L', last, v[-1]))
    return out_
def swept(w, r, r0=0, sides=0, sides0=0):
    """Pipe along a way from true cylinders and tori: exact, and light to mesh."""
    parts = []
    for e in w:
        p, d = (e[1], (e[2] - e[1]).normalized()) if e[0] == 'L' else (e[4], e[5]); pl = Plane(origin=p, z_dir=d); q = pl * ((RegularPolygon(r, sides) if sides else Circle(r)) - (RegularPolygon(r0, sides0) if sides0 else Circle(r0)) if r0 else RegularPolygon(r, sides) if sides else Circle(r))
        parts.append(extrude(q, amount=(e[2] - e[1]).length, dir=d) if e[0] == 'L' else revolve(q, Axis(e[1], e[2]), e[3]))
    return parts[0] + parts[1:] if len(parts) > 1 else parts[0]
def on(w, s):
    """Point and direction at length s along a way (negative: from the end)."""
    ln = [(e[2] - e[1]).length if e[0] == 'L' else math.radians(e[3]) * (e[4] - e[1]).length for e in w]; s = s if s >= 0 else sum(ln) + s
    for e, l in zip(w, ln):
        if s <= l + 1e-6 or e is w[-1]:
            if e[0] == 'L': d = (e[2] - e[1]).normalized(); return e[1] + d * s, d
            a = math.radians(s / l * e[3]); u = e[4] - e[1]; return e[1] + u * math.cos(a) + e[5] * u.length * math.sin(a), e[5] * math.cos(a) - u.normalized() * math.sin(a)
        s -= l
def length(w): return sum((e[2] - e[1]).length if e[0] == 'L' else math.radians(e[3]) * (e[4] - e[1]).length for e in w)
@memo
def coil(r, wire, l, turns):
    """Coil spring from eight-sided wire: looks the same, a tenth of the triangles."""
    h = Helix(pitch=(l - wire) / turns, height=l - wire, radius=r); return Pos(0, 0, wire / 2) * sweep(Plane(origin=h @ 0, z_dir=h % 0) * RegularPolygon(wire / 2, 6), h, is_frenet=True)
@memo
def oring(r, d): return rev([(r + d / 2 * math.cos(math.radians(60 * i)), d / 2 * math.sin(math.radians(60 * i))) for i in range(6)])
def small(K, pts, od, mat, name, r=None, clips=(), to=(0, 0, -1), per='cylinder', nuts=(True, True)):
    """Small steel or copper tube with union nuts and two-screw clips at the given lengths."""
    w = way(pts, r or od * 3); K.add(name + ' tube', swept(w, od / 2), mat, None, per)
    for on_, q, sg in ((nuts[0], 0, 1), (nuts[1], -1e-6, -1)):
        if on_: a, d = on(w, q if q >= 0 else length(w)); K.add(name + ' union nut', hex_nut(od, od * 1.2), 'brass', frame(a, d * sg), per, fast=True)
    c = Rot(0, 90, 0) * extrude(Circle(od * .5 + 2) - Circle(od * .5), 8, both=True) + Pos(0, od * .5 + 11, -od * .5 + 1) * Box(16, 20, 2) + Pos(0, -od * .5 - 11, -od * .5 + 1) * Box(16, 20, 2)
    for x in clips: a, d = on(w, x); f = frame(a, Vector(*to) * -1, d); K.add(name + ' clip', c, 'steel_zinc', f, per); K.add(name + ' clip screw', cap_bolt(6, 12), 'steel_zinc', [f * Pos(0, sg * (od * .5 + 13), -od * .5 + 2) for sg in (1, -1)], per, fast=True)
def lead(K, pts, d, name, mat='cable', r=90, per='cylinder'): K.add(name, swept(way(pts, r), d / 2, 0, 9 if d < 12 else 0), mat, None, per)
def half_flange(K, name, p, axis, od, mat, per='engine'):
    """My half of a joint, face at p; the neighbour brings gasket and bolts. Sizes as K.flange."""
    rr = od * .5 + max(22, od * .32); d, n, t = (12 if od < 60 else 16), (4 if od < 100 else 8), max(12, min(32, od * .1)); K.add(name, flange_disc(od * .985, rr, t, n, rr - d * 1.15, d), mat, frame(p, axis, (1, 0, 0)) * Pos(0, 0, -t), per)
def cable(K, pts, d, name='cable', mat='cable', per='cylinder', t0=None, t1=None):
    w = Spline(*[tuple(p) for p in pts], tangents=[t0, t1]) if t0 else Spline(*[tuple(p) for p in pts]); K.add(name, run(w, d / 2), mat, None, per)

STROKES = {'0': [[(.3, 0), (.05, .2), (.03, .8), (.3, 1), (.55, .8), (.57, .2), (.3, 0)]], '1': [[(.1, .75), (.35, 1), (.33, 0)]], '2': [[(.05, .8), (.3, 1), (.55, .8), (.5, .55), (.04, .02), (.58, 0)]], '3': [[(.05, .92), (.35, 1), (.55, .78), (.28, .54), (.57, .3), (.35, 0), (.04, .1)]], '4': [[(.42, 0), (.4, 1), (.02, .32), (.6, .3)]],
           '5': [[(.55, 1), (.1, .97), (.07, .57), (.38, .6), (.57, .33), (.35, 0), (.04, .08)]], '6': [[(.5, 1), (.12, .6), (.04, .25), (.3, 0), (.55, .22), (.38, .5), (.08, .38)]], '7': [[(.03, .97), (.57, 1), (.22, 0)]], '8': [[(.3, .53), (.07, .78), (.3, 1), (.52, .78), (.3, .53), (.04, .25), (.3, 0), (.57, .25), (.3, .53)]], '9': [[(.55, .7), (.3, .45), (.06, .72), (.3, 1), (.55, .75), (.45, .3), (.25, 0)]]}
def number(i, h, w=.13):
    """A number painted by hand with a flat brush, centred."""
    t = str(i); s = None
    for j, c in enumerate(t):
        for st in STROKES[c]:
            for p, q in zip(st, st[1:]):
                p, q = [((a + .75 * (j - (len(t) - 1) / 2) - .3) * h, (b - .5) * h) for a, b in (p, q)]; l = math.dist(p, q); e = Pos((p[0] + q[0]) / 2, (p[1] + q[1]) / 2) * Rot(0, 0, math.degrees(math.atan2(q[1] - p[1], q[0] - p[0]))) * SlotCenterToCenter(l, h * w); s = e if s is None else s + e
    return s
# ------------------------------------------------------------------ the box
def lbar(y0, y1, z0, z1, t, side):
    """Angle bar outline: side gives the corner that is full."""
    c = rc(y0, y1, z0, z1); fy, fz = side; return c - (rc(y0 + t, y1 + 9, z0 + t, z1 + 9) if (fy, fz) == (0, 0) else rc(y0 + t, y1 + 9, z0 - 9, z1 - t) if (fy, fz) == (0, 1) else rc(y0 - 9, y1 - t, z0 + t, z1 + 9) if (fy, fz) == (1, 0) else rc(y0 - 9, y1 - t, z0 - 9, z1 - t))
def longs(): return [('rail box front sill', lbar(-2626, -2562, 7002, 7082, 8, (0, 0))), ('rail box rear sill', lbar(-1275, YB, 7002, 7082, 8, (1, 0))), ('door sill', lbar(YF, YF + 64, 7640, 7700, 8, (0, 1))), ('rail box top front angle', lbar(YF, YF + 60, TOP - 60, TOP, 8, (0, 1))), ('rail box top rear angle', lbar(YB - 60, YB, TOP - 60, TOP, 8, (1, 1))), ('rear sheet sill', lbar(YB - 60, YB, 8040, 8100, 8, (1, 0)))]
JB = [(-2724, z) for z in range(7760, 8440, 160)] + [(y, 7040) for y in range(-2500, -1300, 230)] + [(y, 8474) for y in range(-2620, -1300, 230)] + [(-1240, z) for z in range(7160, 8000, 200)]
def portal():
    """Outline of the end frame: a cut-out above for the rails, the cross brace below, the notched rib between the cabinets in front."""
    s = face([(YF, 7700), (YF, TOP), (YB, TOP), (YB, 7002), (-2820, 7002), (-2820, 7150), (-2808, 7150), (-2808, 7230), (-2820, 7230), (-2820, 7330), (-2808, 7330), (-2808, 7410), (-2820, 7410), (-2820, 7694), (YF, 7700)][:-1]); up = face([(-2690, 7710), (-2690, 8380), (-2630, 8440), (-1340, 8440), (-1280, 8380), (-1280, 7700), (-1340, 7640), (-2620, 7640)])
    return s - up - brace(-2560, -1280, 7082, 7580) - [Pos(y, z) * Circle(11) for y, z in JB]
def brace(y0, y1, z0, z1, t=88):
    """The four openings left by a cross brace."""
    c = ((y0 + y1) / 2, (z0 + z1) / 2); a = math.degrees(math.atan2(z1 - z0, y1 - y0)); l = math.hypot(y1 - y0, z1 - z0); w = rc(y0, y1, z0, z1)
    for s in (1, -1): w -= Pos(*c) * Rot(0, 0, s * a) * Rectangle(l + 200, t)
    return w
def box_frame(K):
    K.add('rail box end frame', yz(portal(), 0, 12), G, [Pos(-834, 0, 0), Pos(822, 0, 0)], fine=.8, **CYL)
    for n, sk in longs(): K.add(n, yz(sk, -822, 822), G, **CYL)
    # two bulkheads carry the rails and the pipes between them
    s = rc(-2626, YB - 9, 7012, 7600) - brace(-2560, -1290, 7090, 7560) + face([(-2600, 7590), (-2652, SZ), (-2268, SZ), (-2240, 7780), (-2232, 8012), (-1862, 8012), (-1830, 7900), (-1800, FZ), (-1470, FZ), (-1540, 7590)])
    s = s - Pos(SY, SZ) * Circle(SR + SEAT) - Pos(FY, FZ) * Circle(FR + SEAT) - Pos(RY, RZ) * Circle(57.6) - Pos(CY, CZ) * Circle(CR + .6) - Pos(-2040, 7730) * Circle(64) - Pos(-1690, 7780) * Circle(84) - Pos(-1880, 7710) * Circle(46) - Pos(-2300, 7660) * Circle(34) - [Pos(y, 7075) * Circle(18) for y in (-2600, -1310)] - [q for q in (rc(-2640, -2554, 7000, 7090), rc(-1284, -1200, 7000, 7090))]
    b = yz(s, -10, 10); ears = [box(-27, 27, y - 27, y + 27, z - 60, z) for y, z in ((SY - 151, SZ), (SY + 151, SZ), (FY - 130, FZ), (FY + 130, FZ))]; b = b + [e - xcyl(SR + SEAT, -60, 60, SY, SZ) - xcyl(FR + SEAT, -60, 60, FY, FZ) for e in ears]; K.add('rail bulkhead', b, G, [Pos(x, 0, 0) for x in BX], fine=.4, **CYL)
    K.add('bulkhead foot', box(-60, 60, -2554, -1284, 7002, 7012), G, [Pos(x, 0, 0) for x in BX], **CYL); K.bolts([Pos(x + a, y, 7012) for x in BX for a in (-40, 40) for y in (-2500, -2120, -1720, -1340)], 20, 24, True, 'cylinder', 'steel_zinc', 'bulkhead foot')
    for nm, y, z, R, e in (('servo rail', SY, SZ, SR, 151), ('fuel rail', FY, FZ, FR, 130)):
        cap = yz((Pos(y, z) * Circle(R + 24) + rc(y - e - 26, y + e + 26, z, z + 34)) & rc(y - 400, y + 400, z + 1, z + 400), -26, 26) - xcyl(R + SEAT, -50, 50, y, z); K.add(nm + ' clamp cap', cap, C, [Pos(x, 0, 0) for x in BX], fine=.4, **CYL); K.studs([Pos(x, y + s1 * e, z + 34) for x in BX for s1 in (1, -1)], 20, 40, 'cylinder', BR, nm + ' clamp')
    # posts, bearers under the lid
    K.add('rail box front post', box(-30, 30, YF, YF + 8, 7700, TOP - 60) + box(22, 30, YF + 7, YF + 44, 7700, TOP - 60), G, **CYL); K.add('rail box rear post', box(-25, 25, YB - 8, YB, 7082, 8040) + box(-4, 4, YB - 40, YB - 7, 7082, 8040), G, [Pos(-410, 0, 0), Pos(410, 0, 0)], **CYL)
    K.add('lid bearer', box(-5, 5, YF + 9, YB - 9, 8424, 8491.5) + box(-28, 28, YF + 61, YB - 61, 8491, TOP), G, [Pos(x, 0, 0) for x in (-600, -212, 248, 640)], **CYL)
    # tray under the rails, in three lengths between the bulkheads
    tr = [(-2610, 7660), (-2610, 7622), (-2090, 7606), (-1500, 7622), (-1500, 7660), (-1503, 7660), (-1503, 7625), (-2090, 7609), (-2607, 7625), (-2607, 7660)]
    for a, b_ in ((-820, BX[0] - 12), (BX[0] + 12, BX[1] - 12), (BX[1] + 12, 820)):
        t = yz(face(tr), a, b_) + yz(face([(-2610, 7660), (-2610, 7622), (-2090, 7606), (-1500, 7622), (-1500, 7660)]), a, a + 3) + yz(face([(-2610, 7660), (-2610, 7622), (-2090, 7606), (-1500, 7622), (-1500, 7660)]), b_ - 3, b_); m = (a + b_) / 2; K.add('drain tray', t - cyl(20, 7590, 7640, m, -2090), 'steel_galv', **CYL); K.add('drain tray outlet', cyl(24, LZ + 30, 7607, m, -2090) - cyl(20, LZ, 7650, m, -2090) - xcyl(38, m - 50, m + 50, LY, LZ), OL, **CYL)
    K.add('drain tray bearer', box(-15, 15, -2562, -1540, 7596, 7606), G, [Pos(x, 0, 0) for x in (-700, -300, 200, 700)], **CYL)
    # joint to the next module, end sheets
    K.add('module joint packing', yz(rc(YF, YF + 60, 7700, TOP) + rc(-2626, YB, 7002, 7070) + rc(YF, YB, 8450, TOP) + rc(YB - 60, YB, 7002, TOP), -6, 6) - [xcyl(11, -9, 9, y, z) for y, z in JB], 'gasket', [Pos(x, 0, 0) for x in JOINTS]); K.bolts([along(x + 18, y, z) for x in JOINTS for y, z in JB], 20, 36, True, 'engine', 'steel_zinc', 'module joint')
    es = yz(rc(YF, YB, 7700, TOP) + rc(-2626, YB, 7002, 7702), 0, 5) - [xcyl(od / 2 + 2, -5, 9, y, z) for _, y, z, od, _, _ in PIPES] - [xcyl(5.2, -5, 9, y + 170 * math.cos(math.radians(45 * i)), z + 170 * math.sin(math.radians(45 * i))) for y, z in ((FY, FZ), (SY, SZ)) for i in range(8)] - [xcyl(10.5, -5, 9, y, z) for y, z in JB]
    K.add('rail box end sheet', es, G, [Pos(x if s_ > 0 else x - 5, 0, 0) for x, s_ in ENDS]); K.bolts([along(x + 5 * s_, y, z, s_) for x, s_ in ENDS for y, z in JB], 20, 17, True, 'engine', 'steel_zinc', 'end sheet')
    for y, z in ((FY, FZ), (SY, SZ)): q = [along(x + 5 * s_, y, z, s_) for x, s_ in ENDS]; K.add('rail end access cover', disc(188, 6, 0, [(170 * math.cos(math.radians(45 * i)), 170 * math.sin(math.radians(45 * i)), 12) for i in range(8)]), G, q); K.bolts([a * b_ * Pos(0, 0, 6) for a in q for b_ in ring(8, 170)], 10, 11, False, 'engine', 'steel_zinc', 'access cover'); K.add('access cover handle', bow(110, 34, 10), 'steel_bright', [a * Pos(0, 0, 6) for a in q])
    # the short bays at the gear end of both halves
    for x0, x1, s_ in ((ENDS[1][0] - EXT + 12, ENDS[1][0], 1), (ENDS[2][0], ENDS[2][0] + EXT - 12, -1)):
        for n, sk in longs(): K.add(n + ', gear bay', yz(sk, x0 if s_ > 0 else x0 + 12, x1 - 12 if s_ > 0 else x1), G)
        K.add('rail box end frame, gear bay', yz(portal(), 0, 12), G, [Pos(x1 - 12 if s_ > 0 else x0, 0, 0)], fine=.8); m = (x0 + x1) / 2; w = x1 - x0 - 16
        fs = plate(w, 770, 4, 8, [(a, b, 11) for a in (-w / 2 + 18, w / 2 - 18) for b in (-360, -120, 120, 360)]); f = Location(Plane(origin=(m, YF, 8087), x_dir=(1, 0, 0), z_dir=(0, -1, 0))); K.add('front sheet, gear bay', fs, G, f); K.bolts([f * Pos(a, b, 4) for a in (-w / 2 + 18, w / 2 - 18) for b in (-360, -120, 120, 360)], 10, 12, False, 'engine', 'steel_zinc', 'front sheet')
        K.add('lid panel, gear bay', tread(x0 + 2, x1, -2816, -1214, [(a, b, 12) for a in (x0 + 24, x1 - 24) for b in (-2790, -2300, -1740, -1240)]), BK, Pos(0, 0, LID)); K.add('lid screw', cap_bolt(10, 20), 'steel_zinc', [Pos(a, b, LID - 8) for a in (x0 + 24, x1 - 24) for b in (-2790, -2300, -1740, -1240)], fast=True)

LV = dict(n=10, z0=-250, dz=54, xs=(-190, 190), w=300)
@memo
def louvre(w):
    """One pressed hood, open below."""
    s = lift([(0, 44), (-4, 44), (-19, 8), (-19, 2), (-17, 2), (-17, 8), (-3, 40), (0, 40)], -w / 2, w / 2); t = lift([(0, 42), (-4, 42), (-18, 8), (-18, 2), (0, 2)], 0, 2)
    return s + Pos(-w / 2, 0, 0) * t + Pos(w / 2 - 2, 0, 0) * t
@memo
def bow(l, h, d):
    """Bow handle: round bar, two feet; stands on z = 0, long way along y."""
    return pipe_solid([(0, -l / 2, 0), (0, -l / 2, h), (0, l / 2, h), (0, l / 2, 0)], d, d * 1.6) + cyl(d * 1.1, 0, 4, 0, -l / 2) + cyl(d * 1.1, 0, 4, 0, l / 2)
@memo
def star_knob(r=24, d=12):
    s = rev([(0, 10), (r - 3, 10), (r, 13), (r, 23), (r - 3, 26), (0, 26)]) - [Rot(0, 0, 60 * i) * cyl(r * .33, 5, 30, r * 1.12) for i in range(6)]
    return s + cyl(d * .95, 0, 11)
def doors(K):
    W, H, zc = 818, 776, 8090; sk = RectangleRounded(W, H, 14); sl = [Pos(x, LV['z0'] + i * LV['dz']) * Rectangle(LV['w'] - 24, 26) for x in LV['xs'] for i in range(LV['n'])]; xs = (-416, 416); F = [out(x, YF - 24, zc) for x in xs]; hd = louvre(LV['w'])
    d = extrude(sk - sl, 3) + extrude(sk - RectangleRounded(W - 6, H - 6, 11), -22) + [Pos(q, 0, 2.8) * Rot(-90, 0, 0) * Pos(0, 0, LV['z0'] + i * LV['dz'] - 22) * hd for q in LV['xs'] for i in range(LV['n'])]
    K.add('louvred door', d, G, F, fine=.6, **CYL); K.add('door seal', extrude(RectangleRounded(W - 10, H - 10, 9) - RectangleRounded(W - 50, H - 50, 5), -24), 'rubber', F, **CYL); h = bow(150, 34, 12)
    K.add('door bow handle', h, 'steel_bright', [f * Pos(x, 0, 3) for f in F for x in (-372, 372)], **CYL); K.add('door handle screw', cap_bolt(6, 14), 'steel_zinc', [f * Pos(x + a, b * 75, 7) for f in F for x in (-372, 372) for b in (1, -1) for a in (-9, 9)], fast=True, **CYL)
    at = [f * Pos(x, y, 3) for f in F for x in (-380, 380) for y in (-340, -130, 130, 340)]; K.add('door stud', cyl(6, -30, 38), 'steel_zinc', at, fast=True, **CYL); K.add('door washer', washer(12), 'steel_zinc', at, fast=True, **CYL); K.add('door thumb nut', star_knob(), BK, [a * Pos(0, 0, 2) * Rot(0, 0, 17 * i) for i, a in enumerate(at)], **CYL)
    # rear sheets above the sill, with pressed ribs
    hx = [(x, y) for x in np.linspace(-396, 396, 5) for y in (-190, 190)]; r_ = plate(W, 412, 3, 10, [(x, y, 10) for x, y in hx]); rib = Pos(0, 0, 2) * (Rot(0, 90, 0) * Cylinder(9, 560) & box(-300, 300, -10, 10, 0, 6)); r_ = r_ + [Pos(0, y, 0) * rib for y in (-120, -40, 40, 120)]
    B = [Location(Plane(origin=(x, YB, 8290), x_dir=(-1, 0, 0), z_dir=(0, 1, 0))) for x in (-415, 415)]; K.add('rail box rear sheet', r_, G, B, **CYL); K.bolts([q * Pos(x, y, 3) for q in B for x, y in hx], 8, 12, False, 'cylinder', 'steel_zinc', 'rear sheet')

def tread(x0, x1, y0, y1, holes=(), slots=()):
    """Checker plate panel, top at z = 0, with its raised pattern."""
    sk = rc(x0, x1, y0, y1)
    for x, y, d in holes: sk -= Pos(x, y) * Circle(d / 2)
    for x, y, a, b in slots: sk -= Pos(x, y) * RectangleRounded(a, b, min(a, b) * .49)
    lz = extrude(Polygon((-15, 0), (0, -5), (15, 0), (0, 5), align=None), 2.4); q = []; p = 38
    for i in range(int((x1 - x0 - 20) / p) + 1):
        for j in range(int((y1 - y0 - 20) / p) + 1):
            x, y = x0 + 16 + i * p, y0 + 16 + j * p
            if x > x1 - 16 or y > y1 - 16 or any(math.hypot(x - a, y - b) < d / 2 + 18 for a, b, d in holes) or any(abs(x - a) < w / 2 + 17 and abs(y - b) < h / 2 + 17 for a, b, w, h in slots): continue
            q.append(Pos(x, y, -.2) * Rot(0, 0, 45 if (i + j) % 2 else -45) * lz)
    return Compound([extrude(sk, -8)] + q)
def lid(K):
    y0, y1 = -2816, -1214; pan = [(-834, -215, y0, y1), (-211, 246, y0, SY - 1), (-211, 246, SY + 1, FY - 1), (-211, 246, FY + 1, y1), (250, 834, y0, y1)]
    for i, (a, b, c, d) in enumerate(pan):
        h = [(x, FY, 74) for x in PX if i in (2, 3)] + ([(0, SY, 246)] if i in (1, 2) else []); m = (c + d) / 2; q = 24; ys = (c + q, c + (d - c) * .36, c + (d - c) * .68, d - q) if d - c > 1000 else (c + q, d - q) if i == 1 else (c + q + (12 if i == 2 else 0), m, d - q); scr = [(x, y, 12) for x in (a + q, b - q) for y in ys]
        s = tread(a, b, c, d, h + scr + ([((a + b) / 2, c + 90, 26), ((a + b) / 2, d - 90, 26)] if i in (0, 4) else [((a + b) / 2 + 150, m, 26)]), [((a + b) / 2 + 60 * j, m + (120 if i else -160), 26, 240) for j in (-2, -1, 0, 1, 2)] if i in (0, 4) else ())
        K.add('lid panel', s, BK, Pos(0, 0, LID), **CYL); K.add('lid screw', cap_bolt(10, 20), 'steel_zinc', [Pos(x, y, LID - 8) for x, y, _ in scr], fast=True, **CYL)
    K.add('collar round the valve drive', tube(118, 121.5, -14, 8) + tube(121, 146, 0, 5), 'rubber', Pos(0, SY, LID), **CYL); K.add('collar round the fuel joint', tube(27.4, 36, -10, 4) + tube(35, 46, 0, 4), 'rubber', [Pos(x, FY, LID) for x in PX], **CYL)
    for a, b in ((1, 3), (4, 7), (8, 10), (11, 14)): K.add('lid edge bar', box(L.X(a) - 834 - (EXT if a == 8 else 0), L.X(b) + 834 + (EXT if b == 7 else 0), -2822, -2816, TOP - 42, LID + 2), 'steel_painted_yellow')
    for i in range(1, L.N + 1): K.add('painted cylinder number', extrude(number(i, 38, .15), .7), 'steel_painted_black', out(L.X(i) - 700 + 9 * (i % 3), -2822, TOP - 17) * Rot(0, 0, (i * 7) % 5 - 2))

# ------------------------------------------------------------------ rails and the pipes beside them
PIPES = (('oil return', RY, RZ, 114, OL, -730), ('oil inlet', IY, IZ, 48, OL, -700), ('fuel leakage', LY, LZ, 76, OL, -760), ('control oil rail', CY, CZ, 60, 'steel_ground', None))
def rails(K):
    span = [(L.X(1) - 800, L.X(7) + 890), (L.X(8) - 890, L.X(14) + 800)]
    for nm, y, z, R, b, nb, out_ in (('fuel rail', FY, FZ, FR, 45, 10, (171, 9)), ('servo oil rail', SY, SZ, SR, 90, 12, (0, 20))):
        for a, c in span: K.add(nm, xcyl(R, a, c, y, z) - xcyl(b, a - 1, c + 1, y, z) - [cyl(out_[1], z + b * .8, z + R + 9, L.X(i) + out_[0], y) for i in range(1, L.N + 1) if a < L.X(i) < c] - [box(L.X(i) - 200, L.X(i) + 232, y - 90, y + 90, z + R - 7, z + R + 9) for i in range(1, L.N + 1) if a < L.X(i) < c and y == FY], 'steel_ground', fine=.4)
        sk_ = [q * cyl(15, 20, 50) for q in ring(nb, R - 22)] + [q * cyl(10, -5, 22) for q in ring(nb, R - 22)]; prof = [(0, 0), (R + 2, 0), (R + 2, 30), (R - 4, 36), (0, 36)]
        K.add(nm + ' blind cover', rev(prof) - sk_, BR, [along(span[0][0], y, z, -1), along(span[1][1], y, z)], fine=.4); q = [along(span[0][1], y, z), along(span[1][0], y, z, -1)]; K.add(nm + ' end flange', rev(prof[:3] + [(44, 36), (44, 170), (0, 170)]) - sk_ - cyl(24, -1, 171), BR, q, fine=.4); K.add(nm + ' cover screw', cap_bolt(20, 60), BK, [a * r_ * Pos(0, 0, 20) for a in q + [along(span[0][0], y, z, -1), along(span[1][1], y, z)] for r_ in ring(nb, R - 22)], fast=True)
    # pipes that run the length of the box, on clips at the bulkheads
    for nm, y, z, od, mat, xf in PIPES:
        w = max(4, od * .05) if od != 60 else 12; K.add(nm + (' pipe' if xf else ''), xcyl(od / 2, -840, 840, y, z) - xcyl(od / 2 - w, -841, 841, y, z), mat, **CYL)
        for x0, x1 in ((L.X(7) + 840, ENDS[1][0]), (ENDS[2][0], L.X(8) - 840)): K.add(nm + ' end length', xcyl(od / 2, x0, x1, y, z) - xcyl(od / 2 - w, x0 - 1, x1 + 1, y, z), mat)
        if xf: K.flange((xf, y, z), (1, 0, 0), od, 'cylinder', mat, name=nm)
        else: K.add(nm + ' coupling', tube(30.4, 42, -40, 40) + extrude(RegularPolygon(44, 6), 22, both=True) - cyl(30.4, -50, 50), BR, along(-600 - 90, y, z), **CYL)
        K.add(nm + ' end cap', rev([(0, 0), (od / 2 + 8, 0), (od / 2 + 8, 5), (od / 2 - 2, 12), (0, 14)]), mat, [along(x + 6 * s_, y, z, s_) for x, s_ in ENDS])
    K.add('leakage pipe hanger', box(-20, 20, LY - 46, LY + 46, LZ - 46, LZ - 38.4) + box(-20, 20, LY + 38.4, LY + 46, LZ - 46, 7300) , G, [Pos(-534, 0, 0), Pos(494, 0, 0)], **CYL); K.add('oil inlet pipe bracket', box(-18, 18, IY - 30, -2606, IZ - 32, IZ - 24.4) + box(-18, 18, -2660, -2650, IZ - 32, IZ + 26), G, [Pos(x, 0, 0) for x in BX], **CYL)
    u = swept(way([(0, -29, -34), (0, -29, 29), (0, 29, 29), (0, 29, -34)], 28.8), 4.5); K.add('oil inlet U bolt', u, 'steel_zinc', [Pos(x, IY, IZ) for x in BX], **CYL); K.add('U bolt nut', hex_nut(8), 'steel_zinc', [Pos(x, IY + s1 * 29, IZ - 39) for x in BX for s1 in (1, -1)], fast=True, **CYL)

# ------------------------------------------------------------------ injection control unit on the fuel rail (manual p086, p181, p348)
VZ = 8322
def icu(K):
    top = 8423; bot = FZ + FR - 7; b = soft(box(-320, 229, FY - 65, FY + 65, bot, top), 5); b -= xcyl(38, -330, -152, FY, U); b -= [Pos(x, FY, VZ) * Rot(90, 0, 0) * Cylinder(24, 200) for x in PX]; b -= [cyl(5, VZ, top + 1, x, FY) for x in PX]; b -= [xcyl(6, -160, 171, FY + 34, 8250), Pos(-160, FY + 17, 8278) * Rot(0, 0, 0) * bar((0, -17, 28), (0, 17, -28), 6), cyl(22, 8300, top + 1, 171, FY), cyl(10, bot - 1, 8310, 171, FY), bar((171, FY, 8250), (171, FY + 40, 8250), 6)]
    sc = [(x, y) for x in (-150, -50, 50) for y in (FY - 42, FY + 42)]; b -= [cyl(8.6, bot - 1, top + 1, x, y) for x, y in sc]; K.add('injection control block', b, BR, fine=.4, **CYL)
    K.add('block screw M16', cap_bolt(16, 280), BK, [Pos(x, y, top + 17) for x, y in sc], fast=True, **CYL)
    pl = extrude(RectangleRounded(412, 116, 16), 17) ; pl = Pos(16, FY, top) * pl - [cyl(8.6, top - 1, top + 30, x, y) for x, y in sc] - [cyl(5, top - 1, top + 30, x, FY) for x in PX] - cyl(22, top - 1, top + 30, 171, FY); K.add('outlet plate', pl, 'steel_turned', **CYL)
    P = Pos(171, FY, top + 17); K.add('shut-off plug', rev([(0, -118), (12, -118), (21.6, -106), (21.6, 0), (30, 0), (30, 9), (0, 9)]), 'steel_turned', P, **CYL); K.add('shut-off plug washer', tube(6.6, 42, 9, 13) - [q * cyl(5.5, 0, 20) for q in ring(6, 35)], 'steel_zinc', P, **CYL); K.add('shut-off plug screw', cap_bolt(10, 34), BK, [P * q * Pos(0, 0, 13) for q in ring(6, 35)] + [P * Pos(0, 0, 13)], fast=True, **CYL)
    # joint of each high-pressure pipe with its leak screw (p348, section III)
    A = [Pos(x, FY, top + 17) for x in PX]; K.add('outlet flange', extrude(RectangleRounded(88, 70, 14), 18) - cyl(14, -1, 30) if False else Pos(0, 0, 0) * (extrude(RectangleRounded(94, 62, 14), 18) - cyl(5, -1, 30)), 'steel_turned', [a * Rot(0, 0, 90) * Pos(0, 0, 0) for a in A], **CYL); K.add('outlet flange screw', cap_bolt(10, 36), BK, [a * Pos(0, s1 * 36, 18) for a in A for s1 in (1, -1)], fast=True, **CYL)
    K.add('leak joint body', rev([(14, 18), (20, 18), (20, 30), (27, 30), (27, 74), (21, 74), (21, 104), (17.3, 104), (17.3, 84), (14, 84)]) - Pos(0, -20, 52) * Rot(90, 0, 0) * Cylinder(5, 30), BR, A, **CYL); K.add('leak joint screw', hex_bolt(10, 12), 'steel_zinc', [a * Pos(0, -27, 52) * Rot(90, 0, 0) for a in A], fast=True, **CYL); K.add('pipe sealing cone', rev([(4.6, 18), (12, 18), (13.6, 28), (13.6, 62), (10.2, 62), (10.2, 30), (4.6, 24)]), 'steel_turned', A, **CYL)
    # the three injection control valves lie across the block, their housings reach toward the engine
    f = [frame((x, FY - 65, VZ), (0, 1, 0), (1, 0, 0)) for x in PX]; K.add('control valve spool', rev([(0, 6), (16, 6), (23.6, 14), (23.6, 40), (13, 46), (13, 62), (23.6, 68), (23.6, 104), (12, 110), (12, 170), (20, 176), (20, 210), (0, 210)]), 'steel_ground', f, **CYL)
    K.add('control valve housing', rev([(24.4, 130), (47, 130), (47, 352), (24.4, 352)]), 'steel_turned', f, fine=.5, **CYL); K.add('control valve spring', coil(18, 6, 130, 6), BR, [q * Pos(0, 0, 212) for q in f], **CYL)
    cp = soft(box(-152, 152, FY + 287, FY + 385, VZ - 60, VZ + 60), 6) - [Pos(x, FY + 280, VZ) * Rot(90, 0, 0) * Cylinder(22, 130) for x in PX]; K.add('control valve end block', cp, BR, **CYL); K.add('end block screw M14', cap_bolt(14, 60), BK, [frame((x + a, FY + 385, VZ + b_), (0, 1, 0), (1, 0, 0)) for x in PX for a in (-36, 36) for b_ in (-42, 42)], fast=True, **CYL)
    K.add('spring abutment', cyl(22, 344, 352) + cyl(12, 330, 346), 'steel_turned', f, **CYL)
    # quantity piston with its sensor, to the left
    P0 = along(-320, FY, U, -1); K.add('fuel quantity piston', cyl(37.6, -150, -40) - cyl(20, -151, -110) - [tube(35, 39, z, z + 4) for z in (-130, -100, -60)] + cyl(10, -45, 180), 'steel_ground', P0, **CYL); K.add('quantity piston flange', rev([(10.6, 0), (73, 0), (73, 51), (10.6, 51)]) - [q * cyl(7, -1, 60) for q in ring(8, 58)], BR, P0, **CYL); K.add('quantity flange screw', cap_bolt(12, 70), BK, [P0 * q * Pos(0, 0, 51) for q in ring(8, 58)], fast=True, **CYL)
    K.add('quantity sensor housing', rev([(10.6, 51), (42, 51), (42, 120), (26, 126), (26, 230), (42, 290), (42, 296), (34, 296), (34, 303), (42, 303), (42, 309), (34, 309), (34, 316), (42, 316), (42, 322), (34, 322), (34, 329), (42, 329), (42, 335), (34, 335), (34, 342), (42, 342), (42, 348), (34, 348), (34, 360), (0, 360), (0, 200), (10.6, 200)]), 'aluminium', P0, fine=.5, **CYL); K.add('quantity sensor plug', soft(box(-34, 34, -34, 34, 361, 408), 6) + Pos(30, 0, 385) * Rot(0, 90, 0) * Cylinder(13, 40), 'steel_painted_black', P0 * Rot(0, 0, 0), **CYL)
    # rail valve block on three distance pieces, with a double solenoid valve on each
    K.add('rail valve distance piece', Rot(90, 0, 0) * tube(8.6, 30, FY * 0 + 65, 99), 'steel_turned', [Pos(x, FY, VZ) for x in PX], **CYL); vb = soft(box(-150, 235, FY - 176, FY - 99, VZ - 60, VZ + 60), 4) - [Pos(x, FY - 130, VZ) * Rot(90, 0, 0) * Cylinder(8, 120) for x in PX] - [xcyl(8, -160, 245, FY - 138, VZ + s1 * 40) for s1 in (1, -1)]; K.add('rail valve block', vb, BR, **CYL)
    K.add('rail valve block screw', cap_bolt(12, 90), BK, [out(x, FY - 176, VZ + z) for x in (-136, -50, 50, 150, 220) for z in (-48, 48)], fast=True, **CYL); f = [out(x, FY - 176, VZ) for x in PX]
    K.add('rail valve body', soft(box(-20, 20, -56, 56, 0, 36), 4) + box(-34, 34, -14, 14, 0, 14), 'steel_turned', f, **CYL); K.add('rail valve screw', cap_bolt(6, 24), 'steel_zinc', [q * Pos(a * 27, b * 8, 14) for q in f for a in (1, -1) for b in (1, -1)], fast=True, **CYL)
    co = Pos(0, 0, 18) * Rot(-90, 0, 0) * rev([(0, 56), (17, 56), (17, 74), (15, 76), (15, 82), (17, 84), (17, 94), (14, 97), (14, 116), (9, 126), (0, 128)]); K.add('rail valve solenoid', co, 'steel_painted_black', [q * Rot(0, 0, a) for q in f for a in (0, 180)], **CYL)
    K.add('control oil elbow', swept(way([(0, 0, -14), (0, 0, 45), (45, 0, 45)], 24), 14, 9) + cyl(18, 0, 12) - cyl(9, -20, 14), 'steel_zinc', [frame((235, FY - 138, VZ + 40), (1, 0, 0), (0, -1, 0)), frame((-150, FY - 138, VZ + 40), (-1, 0, 0), (0, -1, 0))], **CYL)
    small(K, [(-300, FY + 65, 8395), (-300, FY + 330, 8395), (-300, -1244, 8395), (-300, -1244, 8160), (-300, -1244, 7650), (-300, -1470, 7650)], 12, OL, 'control unit leakage', 40, clips=(700,), to=(0, 1, 0), nuts=(True, False)); small(K, [(152, FY + 336, VZ), (236, FY + 336, VZ), (560, FY + 350, VZ), (790, FY + 350, VZ), (790, FY + 350, 7640)], 15, OL, 'control valve drain', 45, nuts=(True, False))

# ------------------------------------------------------------------ exhaust valve drive on the servo oil rail (manual p086, final p006)
def vcu(K):
    b = soft(box(-132, 132, SY - 176, SY + 176, SZ + 60, 8006), 5) - xcyl(SR + SEAT, -200, 200, SY, SZ) - cyl(20, 7900, 8010, 0, SY); K.add('valve drive seat', b, C, fine=.4, **CYL)
    st = yz((Pos(SY, SZ) * Circle(SR + 26) + rc(SY - 176, SY + 176, SZ - 30, SZ + 4)) & rc(SY - 176, SY + 176, SZ - 220, SZ + 4), -26, 26) - xcyl(SR + SEAT, -200, 200, SY, SZ); K.add('valve drive strap', st, C, [Pos(-90, 0, 0), Pos(90, 0, 0)], fine=.4, **CYL)
    at = [(a, SY + s1 * 157) for a in (-90, 90) for s1 in (1, -1)]; K.add('strap stud M20', cyl(10, SZ - 56, 8034), BR, [Pos(x, y, 0) for x, y in at], fast=True, **CYL); K.add('strap nut M20', hex_nut(20), BR, [Pos(x, y, 8007) for x, y in at] + [Pos(x, y, SZ - 46) for x, y in at], fast=True, **CYL)
    A = Pos(0, SY, 0); six = ring(6, 102, 30); K.add('valve drive cylinder', rev([(62, 8006), (127, 8006), (127, 8046), (118, 8052), (118, 8366), (127, 8374), (127, 8466), (62, 8466)]) - [q * cyl(24, 8045, 8112) for q in six], 'steel_turned', A, fine=.5, **CYL); K.add('valve drive foot nut', hex_nut(24), BR, [A * q * Pos(0, 0, 8046) for q in six], fast=True, **CYL); K.add('valve drive foot stud', cyl(12, 7970, 8076), BR, [A * q for q in six], fast=True, **CYL)
    K.add('valve drive liner', tube(45.4, 61.6, 8010, 8460) - [Rot(0, 0, a) * Pos(55, 0, 8180) * Rot(0, 90, 0) * Cylinder(9, 40) for a in range(0, 360, 45)], 'cast_iron', A, **CYL); K.add('valve drive piston', rev([(0, 8040), (45, 8040), (45, 8210), (24, 8210), (24, 8120), (0, 8120)]) - [tube(43, 47, z, z + 4) for z in (8060, 8090, 8180)], 'steel_ground', A, **CYL); K.add('valve drive damping spring', coil(35, 9, 190, 6), BR, A * Pos(0, 0, 8211), **CYL)
    K.add('valve drive head', rev([(22.5, 8466), (116, 8466), (116, 8550), (114, 8556), (114, 8570), (22.5, 8570)]) - cyl(45, 8465, 8500), 'steel_turned', A, fine=.5, **CYL); K.add('valve drive pipe flange', rev([(38, 8570), (114, 8570), (114, 8596), (108, 8600), (54, 8600), (54, 8590), (38, 8590)]), BR, A, fine=.5, **CYL); K.add('pipe flange screw M20', cap_bolt(20, 110), BK, [A * q * Pos(0, 0, 8600) for q in ring(6, 88, 30)], fast=True, **CYL)
    # control valve block to the right, rail valve beyond it, return valve in front
    vb = soft(box(119, 280, SY - 113, SY + 114, 8110, 8400), 6) - Pos(0, 0, 0) * cyl(118.6, 8000, 8500, 0, SY); K.add('drive control block', vb, BR, fine=.5, **CYL); K.add('control block cover', disc(60, 22) - cyl(12, 14, 30), 'steel_turned', Pos(196, SY, 8400), **CYL); K.add('control block cover screw', cap_bolt(12, 36), BK, [Pos(196, SY, 8422) * q for q in ring(6, 46)], fast=True, **CYL); K.add('control block screw', cap_bolt(16, 160), BK, [along(280, SY + a, z) for a in (-90, 90) for z in (8140, 8370)], fast=True, **CYL)
    v = along(280, SY, 8270); K.add('drive rail valve', soft(box(-58, 58, -50, 50, 0, 110), 5), 'steel_turned', v, **CYL); K.add('drive rail valve solenoid', soft(box(-44, 44, -40, 40, 110, 137), 5), 'steel_painted_black', v, **CYL); K.add('drive rail valve screw', cap_bolt(10, 100), BK, [v * Pos(a, b_, 137) for a in (-34, 34) for b_ in (-28, 28)], fast=True, **CYL)
    r_ = along(116, SY - 180, 8280); K.add('return valve housing', rev([(26, 0), (78, 0), (78, 14), (66, 18), (66, 144), (58, 150), (58, 196), (0, 196), (0, 150), (40, 144), (40, 60), (26, 50)]), 'steel_turned', r_, fine=.5, **CYL); K.add('return valve foot', box(150, 270, SY - 122, SY - 112, 8215, 8345), BR, **CYL); K.add('return valve cap screw', cap_bolt(10, 40), BK, [r_ * q * Pos(0, 0, 196) for q in ring(6, 44)], fast=True, **CYL); K.add('return valve disc', rev([(0, 52), (25, 52), (38, 64), (38, 84), (12, 88), (12, 130), (0, 130)]), 'steel_ground', r_, **CYL)
    K.add('valve drive return pipe', swept(way([(116, SY - 180, 8280), (-215, SY - 180, 8280), (-215, SY - 60, 8184), (-215, RY - 30, 8010), (-215, RY, 7986)], [70, 60, 40]), 26, 22), OL, **CYL); K.add('return pipe foot', cyl(30, 7980, 8000) - xcyl(57.3, -400, 400, 0, RZ), OL, Pos(-215, RY, 0), **CYL); K.add('return pipe flange', flange_disc(52, 72, 14, 6, 56, 12), OL, [frame((-160, SY - 180, 8280), (1, 0, 0), (0, 0, 1)), frame((-160, SY - 180, 8280), (-1, 0, 0), (0, 0, 1))], **CYL); K.bolts([frame((-146, SY - 180, 8280), (1, 0, 0), (0, 0, 1)) * q for q in ring(6, 56)], 12, 28, True, 'cylinder', 'steel_zinc', 'return pipe')
    # filling line from the oil inlet pipe, with its cock
    small(K, [(-95, SY - 66, 8420), (-150, SY - 105, 8420), (-262, SY - 180, 8420), (-262, IY, 8330), (-262, IY, IZ + 24)], 18, 'steel_painted_white' if False else G, 'drive filling', 40); q = Pos(-262, IY, 8060); K.add('filling cock', soft(Box(38, 34, 60), 4) - cyl(9.2, -40, 40) + Pos(0, -20, 0) * Rot(90, 0, 0) * Cylinder(9, 14), 'brass', q, **CYL); K.add('filling cock lever', box(-7, 7, -29, -25, -8, 74), 'steel_painted_red', q, **CYL)
    for i in range(1, L.N + 1): s = (out(0, -60, 8300) * extrude(number(i, 92), 90)) & tube(117.6, 118.7, 8200, 8364); K.add('painted cylinder number', s, 'steel_painted_white', Pos(L.X(i), SY, 0) * Rot(0, 0, -38 + (i * 5) % 9))

def rubber_hose(K, pts, od, name='drain', r=130, mat='rubber'):
    """Black hose with a crimped sleeve and a hexagon coupling at both ends."""
    k = dict(per='cylinder'); w = way(pts, r); l = length(w); K.add(name + ' hose', swept(w, od / 2, od * .31, 0, 10), mat, **k)
    for s0, sg in ((0, 1), (l, -1)): a, d = on(w, s0); f = frame(a, d * sg); K.add(name + ' hose coupling', tube(od * .5 + .5, od * .74, 0, od * .8) & extrude(RegularPolygon(od * .7, 6), od), 'steel_zinc', f, **k); K.add(name + ' hose sleeve', tube(od * .5 + .5, od * .62, od * .8, od * 2.2), 'steel_zinc', f, **k)
def hoses(K):
    """The two flexible pipes of the control oil and the cables."""
    a = FY - 138 - 45; z = VZ + 40; rubber_hose(K, [(280, a, z), (355, a - 0, z), (355, a - 60, z - 10), (355, CY, z - 110), (355, CY, CZ + 62)], 28, 'control oil supply', 60) if False else rubber_hose(K, [(280, a, z), (280, a - 30, z), (330, CY + 26, z - 60), (355, CY, z - 160), (355, CY, CZ + 62)], 28, 'control oil supply', 70)
    rubber_hose(K, [(-195, a, z), (-195, a - 50, z + 4), (-190, a - 150, z + 40), (-60, RY + 10, z + 52), (230, RY, z + 48), (322, RY, z - 30), (322, RY, RZ + 100)], 32, 'control oil return', 110)
    K.add('hose cock body', soft(Box(46, 40, 46), 4) - cyl(9, -60, 60) + Pos(0, 0, 0) * (cyl(16, -34, 40) - cyl(9, -60, 60)) if False else (soft(Box(44, 40, 34), 4) - cyl(9, -60, 60)), 'steel_zinc', Pos(355, CY, CZ + 45), **CYL); K.add('hose cock lever', box(-6, 6, -96, 8, 0, 4) + cyl(6, -14, 4), 'steel_painted_red', frame((355, CY - 20, CZ + 45), (0, -1, 0), (1, 0, 0)) * Pos(0, 0, 14), **CYL); K.add('hose saddle', yz(Pos(CY, CZ) * Circle(CR + 14) - Pos(CY, CZ) * Circle(CR + .4), 333, 377), BR, **CYL); K.add('return hose boss', cyl(22, RZ + 50, RZ + 100, 322, RY) - cyl(10, 7900, 8100, 322, RY) - xcyl(57.3, 200, 400, RY, RZ), OL, **CYL)
    # cable plate between the units, its feet on the bulkheads
    yp = -2010; K.add('cable plate', Location(Plane(origin=(0, yp, 8178), x_dir=(1, 0, 0), z_dir=(0, -1, 0))) * (plate(1660, 300, 3, 0, ()) - [Pos(x, y, 0) * extrude(RectangleRounded(60, 9, 4.4), 9) for x in np.linspace(-780, 780, 14) for y in (-110, 0, 110)]), 'steel_galv', **CYL); K.add('cable plate foot', box(-20, 20, yp, yp + 6, 8012, 8100) + box(-20, 20, yp, yp + 60, 8012, 8018), G, [Pos(x, 0, 0) for x in BX], **CYL); K.bolts([frame((x, yp - 3, 8070), (0, -1, 0)) for x in BX], 8, 9, True, 'cylinder', 'steel_zinc', 'cable plate')
    lay = lambda j: yp - 9 - 0 * j
    for i, x in enumerate(PX):
        for j, sg in enumerate((1, -1)):
            r_ = 2 * i + j; zz = 8300 - 20 * r_; e = x + (-1) ** i * (30 + 14 * j); lead(K, [(x, FY - 194, VZ + sg * 126), (x, FY - 194, VZ + sg * (150 + 9 * i)), (x + 6, FY - 240 - 9 * j, VZ + sg * (158 + 9 * i)), (e, -1950 + 5 * i, zz + 70 * sg + 20), (e, yp + 14, 8346 + 6 * j), (e + 4, yp - 9, 8346 + 6 * j), (e + 4, yp - 9, zz), (-700 + 14 * r_, yp - 9, zz)], 10, 'rail valve cable', r=30)
    lead(K, [(410, SY, 8310), (440, SY, 8340), (470, SY + 130, 8352), (480, yp - 60, 8300), (470, yp - 9, 8172), (-690, yp - 9, 8172)], 11, 'drive valve cable', 'cable_blue', 60); lead(K, [(-705, FY, 8256), (-705, FY, 8180), (-720, FY - 160, 8150), (-735, yp + 60, 8346), (-740, yp - 9, 8346), (-740, yp - 9, 8150)], 9, 'quantity sensor cable', 'cable', 34)
    for x in (-600, -350, 20, 300): K.add('cable strap', box(-5, 5, -17, -14.5, 8160, 8312), 'rubber', Pos(x, yp + 2, 0), fast=True, **CYL)
    lead(K, [(-745, yp - 20, 8330), (-745, yp - 20, 7700), (-745, -2300, 7690), (-745, -2560, 7690), (-745, -2600, 7560), (-745, -2600, 7004)] if False else [(-775, yp - 20, 8310), (-775, yp - 20, 7668), (-775, -2660, 7668), (-775, -2660, 7030)], 34, 'trunk conduit', 'rubber', 60); K.add('conduit gland', tube(17.2, 25, 0, 22), 'brass', [Pos(-775, yp - 20, 8290), Pos(-775, -2660, 7030)], **CYL); K.add('conduit clip', box(-26, 26, -4, 0, -10, 10) + (tube(17.2, 21, -10, 10)) if False else tube(17.2, 21, -10, 10) + box(-4, 4, 20, 39, -10, 10), 'steel_zinc', [Pos(-775, -2660, z) for z in (7150, 7500)], **CYL)

# ------------------------------------------------------------------ injectors (manual p180, p181)
ANG = L.PORTS['injector']['angles']; GX, GY = -36, 42; SEATZ = 520          # the pipe's gland beside the axis; underside of the flange
def T(a): return Rot(0, 0, a) * Pos(L.PORTS['injector']['r'][0], 0, 8679) * Rot(0, L.PORTS['injector']['tilt'], 0)
def injectors(K):
    at = [T(a) for a in ANG]; k = CYL; F = SEATZ; tp = F + 40
    tip = rev([(0, -14), (5, -11), (7, -4), (7, 30), (14, 38), (14, 52), (5, 52), (5, 6), (3, 1), (0, 0)]) - [Rot(0, 0, 25 + 32 * j) * bar((0, 0, 4), (24, 0, -5), d / 2) for j, d in enumerate((1.425, 1.375, 1.35, 1.3, 1.275))]; K.add('nozzle tip', tip, 'nimonic', at, fine=.2, **k)
    K.add('nozzle body', rev([(8, 52), (16, 52), (22, 80), (22, 172), (27, 172), (27, 196), (8, 196)]) - bar((17, 0, 200), (12, 0, 70), 2.5), 'steel_ground', at, **k); K.add('nozzle needle', rev([(0, 8), (3, 12), (4.4, 40), (4.4, 58), (7.9, 72), (7.9, 188), (5, 190), (5, 204), (0, 204)]), 'steel_ground', at, **k)
    K.add('nozzle nut', rev([(14.4, 40), (22, 46), (32, 72), (32, 236), (27.6, 236), (27.6, 170), (22.6, 170), (22.6, 78), (15, 53)]), 'steel_turned', at, **k)
    fl = make_hull([*Circle(62).edges(), *(Pos(0, 92) * Circle(30)).edges(), *(Pos(0, -92) * Circle(30)).edges(), *(Pos(GX, GY) * Circle(40)).edges()]); hold = rev([(7, 197), (27, 197), (27, 238), (31, 244), (31, 262), (44.5, 440), (44.5, F + 1), (17.4, F + 1), (17.4, 410), (7, 402)]) + soft(Pos(0, 0, F) * extrude(fl, 40), 4, lambda s: s.faces().sort_by(Axis.Z)[-1].edges()) - cyl(17.4, 405, tp + 1) - cyl(20, tp - 14, tp + 1) - [cyl(15.8, F - 1, tp + 1, 0, y) for y in (92, -92)]
    hold = hold - bar((17, 0, 190), (22, 0, 270), 3) - bar((22, 0, 268), (GX * .72 + 10, GY * .8, F - 60), 0.01) if False else hold - bar((17, 0, 190), (21, 0, 262), 3); g = (GX, GY, tp + 1); hold = hold - bar((-17 * 0 + 21, 0, 262), (21, 6, 262), 3) - cyl(3, 470, tp + 1, GX, GY) - bar((21, 2, 262), (GX * .55, GY * .72, 470), 3) - bar((GX * .55, GY * .72, 470), (GX, GY, 500), 3) if False else hold - bar((21, 0, 258), (GX, GY, tp - 6), 3) - cyl(14, tp - 10, tp + 1, GX, GY); K.add('injector holder', hold, BR, at, fine=.4, **k)
    K.add('injector push rod', cyl(5.4, 204, 412) + cyl(16.6, 412, 424), 'steel_ground', at, **k); K.add('injector spring', coil(13, 5.5, 96, 8), BR, [q * Pos(0, 0, 424) for q in at], **k); K.add('spring tensioner', cyl(17, 520, tp + 22) + cyl(12, 506, 522) + extrude(RegularPolygon(10, 6), 22) .moved(Pos(0, 0, tp + 62)) + cyl(11, tp + 20, tp + 64), 'steel_turned', at, **k)
    K.add('injector collar nut', rev([(11.4, tp + 22), (19.4, tp + 22), (19.4, tp - 12), (17.2, tp - 12)][:0] + [(11.6, tp + 23), (26, tp + 23), (26, tp + 40), (21, tp + 44), (21, tp + 56), (11.6, tp + 56)]), 'steel_turned', at, **k); K.add('injector spacer ring', tube(17.4, 24, tp, tp + 23), 'steel_turned', at, **k)
    K.add('injector O ring', oring(44.5, 5), 'rubber', [q * Pos(0, 0, z) for q in at for z in (450, 500)], **k)
    s = [q * Pos(0, y, 0) for q in at for y in (92, -92)]; K.add('injector stud M30', cyl(15, 430, tp + 66), BR, s, fast=True, **k); K.add('injector disc spring', rev([(15.5, 0), (28, 5), (28, 8), (15.5, 3)]), BR, [q * Pos(0, 0, tp + 6 * j) for q in s for j in range(4)], **k); K.add('injector nut M30', hex_nut(30), BR, [q * Pos(0, 0, tp + 27) for q in s], fast=True, **k)
    # gland of the high-pressure pipe: triangular flange with three screws
    gl = make_hull([e for a in (90, 210, 330) for e in (Rot(0, 0, a) * Pos(25, 0) * Circle(10)).edges()]); gf = extrude(gl, 20) + cyl(20, 19, 46) - cyl(10.3, -1, 60) - cyl(17.4, 20, 60) - [Rot(0, 0, a) * cyl(4.6, -1, 60, 25, 0) for a in (90, 210, 330)]; A = [q * Pos(GX, GY, tp) for q in at]; K.add('high-pressure pipe gland', gf, BK, A, **k); K.add('gland screw', cap_bolt(8, 34), BK, [q * Rot(0, 0, a) * Pos(25, 0, 20) for q in A for a in (90, 210, 330)], fast=True, **k); K.add('pipe nipple', rev([(4.6, -9), (12, -9), (13.6, 0), (10.2, 0), (4.6, -4)]), 'steel_turned', A, **k)
def gland(a, h): q = T(a) * Pos(GX, GY, SEATZ + 40 + h); return tuple(q.position)

# ------------------------------------------------------------------ high-pressure pipes as on the maker's plan (manual p181, p348, final p006)
def hp(K):
    z0 = 8462; paths = []; R = 150
    for a, s_ in ((150, -1), (30, 1)): paths.append((('left', 'right')[s_ > 0], [(s_ * 100, FY, z0), (s_ * 100, FY, 9055), (s_ * 722, -155, 9680), gland(a, 235), gland(a, -8)], [R, 135, 125]))
    paths.append(('front', [(0, FY, z0), (0, FY, 9000), (10, -736, 10236), gland(270, -8)], [R, 165])); W = {}
    for nm, p, r in paths:
        w = W[nm] = way(p, r); n = length(w); tr = lambda a, b: trim(w, a, b); K.add(f'high-pressure pipe, {nm}', swept(w, 10, 4.5, 14, 8), 'steel_ground', **CYL); K.add(f'high-pressure pipe shield, {nm}', swept(trim(w, 62, 34), 17, 12.5, 0, 10), BK, **CYL)
    # clamps of the outer pipes: one on the beam before the cover, one on the arm of the valve cage
    half = Rot(0, 90, 0) * (extrude(Circle(28) - Circle(17.2), 17, both=True) & Pos(-20, 0, 0) * Box(38.4, 90, 60)) + box(-17, 17, 26, 50, .8, 14) + box(-17, 17, -50, -26, .8, 14); half = half - [cyl(5.5, -5, 40, 0, y) for y in (38, -38)]; cl = []
    for nm, s_ in (('left', -1), ('right', 1)):
        for d in (0, 1):
            p, t = at_y(W[nm], (-985, -235)[d]); to = Vector(-s_, .25, 0) if d else Vector(-s_ * .5, .1, -1); f = frame(p, tuple(to), tuple(t)); cl += [f]
            K.bolts([f * Pos(0, y, 14.5) for y in (38, -38)], 10, 29, True, 'cylinder', 'steel_zinc', 'fuel pipe clamp'); q = f * Pos(0, 0, 38)
            if d: K.add('cage arm bracket', box(s_ * 578, s_ * 590, -112, 42, 9878, 9992) + box(s_ * 578, s_ * 590, -190, -100, 9700, 9992) , G, **CYL); m = Vector(s_ * 584, -170, 9720); K.add('clamp stem', bar(tuple((f * Pos(0, 0, 27)).position), tuple(m), 9), G, **CYL); K.add('arm bracket screw', cap_bolt(16, 40), BK, [along(s_ * 590, y, 9935, s_) for y in (-80, 10)], fast=True, **CYL)
            else: m = Vector(s_ * 318, -958, 9150); K.add('clamp stem', bar(tuple((f * Pos(0, 0, 27)).position), tuple(m), 10), G, **CYL); K.add('clamp stem foot', plate(70, 70, 10, 8, [(0, y, 11) for y in (-24, 24)][:0]), G, Pos(s_ * 318, -958, 9144), **CYL); K.bolts([Pos(s_ * 318 + a, -958 + b, 9154) for a, b in ((-24, -24), (24, 24), (-24, 24), (24, -24))], 10, 20, True, 'cylinder', 'steel_zinc', 'clamp stem')
    K.add('fuel pipe clamp half', half, G, [q for f in cl for q in (f, f * Rot(180, 0, 0))], fine=.4, **CYL)
    # the beam on the cover's edge, its two cheeks screwed into the lifting holes in the side of the cover
    K.add('pipe beam', box(-370, 370, -1023, -853, 9134, 9144) + box(-370, 370, -1023, -1013, 9074, 9135), G, **CYL); K.add('pipe beam cheek', lift([(-825, 8872), (-825, 9094), (-853, 9134), (-1013, 9134), (-1013, 9076), (-845, 8872)], -6, 6) + box(-48, 48, -845, -825, 8872, 8992), G, [Pos(-190, 0, 0), Pos(190, 0, 0)], **CYL); K.bolts([out(x, -845, 8931) * Pos(0, 0, 0) for x in (-190, 190)], 48, 60, False, 'cylinder', BR, 'pipe beam')
    # stay of the front pipe
    p, t = at_y(W['front'], -1158); f = frame(p, (1, 0, 0), tuple(t)); K.add('front pipe clamp half', half, G, [f, f * Rot(180, 0, 0)], fine=.4, **CYL); K.bolts([f * Pos(0, y, 14.5) for y in (38, -38)], 10, 29, True, 'cylinder', 'steel_zinc', 'front pipe clamp')
    u = Vector(0, 200, -512).normalized(); K.add('front pipe stay', bar((p.X - 34, p.Y + 6, p.Z - 6), (-34, -962, 9150), 11) if False else lift([(p.Y - 34, p.Z + 22), (p.Y + 34, p.Z + 42), (-925, 9144), (-1003, 9144)], -42, -30) + box(-42, 58, -1006, -922, 9144, 9156) + box(-42, -28, p.Y - 26, p.Y + 26, p.Z - 26, p.Z + 26), G, **CYL); K.bolts([Pos(x, y, 9156) for x in (0, 40) for y in (-985, -944)], 12, 22, True, 'cylinder', 'steel_zinc', 'front pipe stay')
def trim(w, a, b):
    """A way without its first a and last b millimetres (both ends must be straight there)."""
    w = list(w); e = w[0]; w[0] = ('L', e[1] + (e[2] - e[1]).normalized() * a, e[2]); e = w[-1]; w[-1] = ('L', e[1], e[2] - (e[2] - e[1]).normalized() * b); return w
def at_y(w, y):
    """First point of a way that reaches this y."""
    n = length(w); lo = 0
    for s in np.linspace(0, n, 900):
        p, d = on(w, s)
        if p.Y >= y: return p, d
# ------------------------------------------------------------------ leak fuel from the injectors to the collecting piece in front (manual p181: 13, 14)
def leak(K):
    z = 9190; M = Pos(28, -782, 0); K.add('collecting piece', soft(box(-76, 76, -30, 30, 9101, 9150), 3), 'steel_turned', M, **CYL); K.add('collecting piece screw', cap_bolt(10, 60), BK, [M * Pos(a, 14, 9150) for a in (-20, 20)], fast=True, **CYL)
    def la(a): q = T(a); return [tuple((q * Pos(x, 0, SEATZ + 22)).position) for x in (62, 105)]
    for nm, a, s_, xe in (('left', 150, -1, -21), ('right', 30, 1, 80)):
        arc = [(s_ * 690 * math.cos(math.radians(b)), 690 * math.sin(math.radians(b)), 9215 if b > -20 else 9185 if b > -50 else 9150) for b in (12, -8, -26, -44, -62, -76)]; arc = [(x, y, z_) for x, y, z_ in arc if not (nm == 'right' and False)]
        small(K, la(a) + arc + [(xe, -690, 9130), (xe, -752, 9130)], 12, G, f'leak-off, {nm}', 60)
    small(K, la(270) + [(40, -662, 9168), (30, -690, 9130), (30, -752, 9130)], 12, G, 'leak-off, front', 18)
    small(K, [(-48, -782, 9126), (-150, -782, 9126), (-150, -1060, 9120), (-150, -1150, 9060), (-150, -1150, 7850)], 20, G, 'leak-off drain', 50, clips=(900, 1400), to=(0, -1, 0), nuts=(True, False)); K.add('injector leakage main', xcyl(30, -840, 840, -1150, 7820) - xcyl(26, -841, 841, -1150, 7820), OL, **CYL); K.add('leakage main clip', yz(Pos(-1150, 7820) * Circle(35) - Pos(-1150, 7820) * Circle(30.3), -14, 14) + box(-14, 14, YB, -1184, 7806, 7834), 'steel_zinc', [Pos(-410, 0, 0), Pos(410, 0, 0)], **CYL)
    for x0, x1 in ((L.X(7) + 840, L.X(8) - 840),): K.add('injector leakage main', xcyl(30, x0, x1, -1150, 7820) - xcyl(26, x0 - 1, x1 + 1, -1150, 7820), OL)
    K.add('leakage main cap', disc(33, 8), OL, [along(L.X(1) - 840, -1150, 7820, -1), along(L.X(14) + 840, -1150, 7820)])

# ------------------------------------------------------------------ the arch (final p006): flat in the plane of the cylinder's axis
ARCH = way([(0, SY, 8570), (0, SY, END[2]), END], 1700)
def arch(K):
    w = ARCH; ln = length(w); K.add('actuator pipe', swept(w, 37.5, 22.5), 'steel_turned', fine=.5, **CYL); K.add('actuator pipe sleeve', swept(trim(w, 190, 78), 51.6, 38.2), 'lagging_cloth', fine=.8, **CYL); K.add('actuator pipe braid', swept(trim(w, 176, 64), 59, 52), 'braid', fine=.5, **CYL)
    K.add('arch shield tube', tube(45, 53.4, 8592, 8700), 'steel_turned', Pos(0, SY, 0), **CYL); K.add('arch lower ferrule', tube(53.8, 62, 8676, 8746) + tube(59.4, 64, 8745, 8790), 'steel_zinc', Pos(0, SY, 0), **CYL); e = frame(END, (0, -1, 0), (1, 0, 0)); K.add('arch end collar', rev([(37.8, 0), (60, 0), (60, 20), (37.8, 20)]), BR, e, **CYL); K.add('arch upper ferrule', rev([(37.8, 20.4), (56, 20.4), (62, 28), (62, 110), (59.4, 110), (59.4, 63.6), (37.8, 63.6)]), 'steel_zinc', e, **CYL)
    sc = 543 + 20 + 1700 * math.radians(59.4); K.add('braid band', tube(59.2, 62, -8, 8) + box(60, 69, -9, 9, -6, 6), 'steel_zinc', [frame(*on(w, s)) * Rot(0, 0, (37 * i) % 90) for i, s in enumerate(np.arange(520, ln - 200, 300)) if abs(s - sc) > 60], **CYL)
    q, d = on(w, sc); f = frame(q, d, (1, 0, 0)); half = box(-150, 150, .8, 86, -14, 14) - cyl(59.2, -20, 20) - [Pos(x, 0, 0) * Rot(90, 0, 0) * cyl(9, -95, 95) for x in (-84, 84)] - Pos(0, 43, 0) * Rot(0, 90, 0) * (cyl(13, -200, -104) + cyl(13, 104, 200)); K.add('arch clamp plate', half, G, [f, f * Rot(0, 0, 180)], fine=.5, **CYL)
    K.bolts([f * Pos(x, 86, 0) * Rot(-90, 0, 0) for x in (-84, 84)], 16, 172, True, 'cylinder', 'steel_zinc', 'arch clamp'); u = (f * Pos(0, 43, 0)).position
    for i in range(1, L.N):
        a0, a1 = L.X(i) + 104, L.X(i + 1) - 104; m = (a0 + a1) / 2; K.add('arch tie rod', xcyl(12, a0, m - 30, u.Y, u.Z), 'steel_zinc'); K.add('arch tie rod', xcyl(12, m + 30, a1, u.Y, u.Z), 'steel_zinc'); K.add('tie rod turnbuckle', extrude(RegularPolygon(20, 6), 90, both=True) - cyl(12.2, -100, -30) - cyl(12.2, 30, 100), 'steel_zinc', along(m, u.Y, u.Z)); K.add('arch tie rod nut', hex_nut(24), 'steel_zinc', [along(a0 + 47, u.Y, u.Z), along(a1 - 47, u.Y, u.Z, -1), along(m - 109, u.Y, u.Z), along(m + 109, u.Y, u.Z, -1)], fast=True)

def handrail(K):
    """Rail along the front edge of the lid with the cable bundle tied inside it."""
    k = CYL; Y, Z0, Z1 = -2770, LID + 2, 9550; at = [Pos(x, Y, 0) for x in (-420, 420)]; y = 'steel_painted_yellow'
    K.add('lid handrail', xcyl(21, -840, 840, Y, Z1), y, **k); K.add('lid knee rail', xcyl(13.5, -840, -436, Y, 9050) , y, **k); K.add('lid knee rail', xcyl(13.5, -404, 404, Y, 9050), y, **k); K.add('lid knee rail', xcyl(13.5, 436, 840, Y, 9050), y, **k); K.add('lid stanchion', cyl(17, Z0 + 10, Z1 - 19), y, at, **k); K.add('lid stanchion foot', plate(110, 66, 10, 8), y, [q * Pos(0, 0, Z0) for q in at], **k); K.bolts([q * Pos(s1 * 40, 0, Z0 + 10) for q in at for s1 in (1, -1)], 12, 28, True, 'cylinder', 'steel_zinc', 'lid stanchion')
    e = [Pos(x + s1 * -26, Y, 0) for x, s1 in ENDS]; K.add('lid end stanchion', cyl(17, Z0, Z1 - 19), y, e); K.add('handrail end cap', Pos(0, 0, 0) * cyl(21.5, 0, 6), y, [along(x + 6 * s1, Y, Z1, s1) for x, s1 in ENDS] ); K.add('lid end stanchion shoe', tube(17.2, 26, 0, 60), y, [q * Pos(0, 0, Z0) for q in e])
    for j, (d, m, sag) in enumerate(((17, 'cable', 16), (13, 'cable', 34), (13, 'cable_blue', 8), (21, 'cable', 22), (9, 'cable', 46))):
        a, b = Y + 32 + 9 * (j % 3), Z1 - 6 - 13 * (j // 2) - (j % 2) * 9; pts = [(-840, a, b - sag * .3), (-420, a, b)] + [(-210, a + 5, b - sag), (0, a, b), (190, a + 4, b - sag * 1.2), (420, a, b), (840, a, b - sag * .3)]; lead(K, pts, d, 'rail cable', m, 500)
    t = extrude(SlotCenterToCenter(36, 62) - SlotCenterToCenter(36, 57), 5); K.add('cable tie', t, 'rubber', [frame((x, Y + 15, Z1 - 9), (1, 0, 0), (0, .8, -.6)) for x in (-420 + 24, 0, 420 - 24)], **k)
def ends(K):
    """Gear bay ends of the rails: a valve block on each, the supply unit's pipe coming up into it and the pipe that joins the two halves."""
    for nm, y, z, hy, hz, yr, yj, od, zj, oj in (('fuel', FY, FZ, 116, 75, FY - 68, FY + 50, 64, 7210, 56), ('servo oil', SY, SZ, 156, 153, SY + 80, SY - 89, 89, 7130, 70)):
        for x, s_ in ((L.X(7) + 1115, 1), (L.X(8) - 1115, -1)):
            b = soft(box(x - 58, x + 58, y - hy, y + hy, z - hz, z + hz), 5) - xcyl(24, x - 70 if s_ > 0 else x - 20, x + 20 if s_ > 0 else x + 70, y, z) - [bar((x, yy, z), (x, yy, z - hz - 5), od_ / 2 - 9) for yy, od_ in ((yr, od), (yj, oj))] - bar((x, min(yr, yj), z), (x, max(yr, yj), z), 20); K.add(nm + ' rail end block', b, BR, fine=.5); K.add(nm + ' end block screw', cap_bolt(20, 80), BK, [along(x + s_ * 58, y + a, z + c, s_) for a in (-hy + 34, hy - 34) for c in (-hz + 26, hz - 26)], fast=True)
            t = Pos(x, 0, z - hz); K.add(nm + ' pipe socket', tube(od / 2 + .4, od / 2 + 18, -56, 0), 'steel_turned', t * Pos(0, yr, 0)); K.add(nm + ' pipe socket, joining pipe', tube(oj / 2 + .4, oj / 2 + 18, -56, 0), 'steel_turned', t * Pos(0, yj, 0)); K.add(nm + ' riser pipe', cyl(od / 2, 6892, z - hz, x, yr) - cyl(od / 2 - 9, 6800, z, x, yr), BK if od == 64 else G); half_flange(K, nm + ' riser flange', (x, yr, 6880), (0, 0, -1), od, BK if od == 64 else G)
            v = Pos(x, y, z + hz); K.add(nm + ' stop valve bonnet', rev([(9, 0), (34, 0), (34, 14), (24, 20), (24, 58), (9, 58)]), BR, [v * Pos(0, yy - y, 0) for yy in (yr, yj)]); K.add(nm + ' stop valve spindle', cyl(8.6, -20, 96) + Pos(0, 0, 78) * Box(15, 15, 34), 'steel_ground', [v * Pos(0, yy - y, 0) for yy in (yr, yj)]); K.add(nm + ' stop valve gland', hex_nut(18, 14), BR, [v * Pos(0, yy - y, 58) for yy in (yr, yj)], fast=True)
        xa, xb = L.X(7) + 1115, L.X(8) - 1115; K.add(nm + ' joining pipe', swept(way([(xa, yj, z - hz), (xa, yj, zj), (xb, yj, zj), (xb, yj, z - hz)], 110), oj / 2, oj / 2 - 9), BK if od == 64 else G)
    for x, s_ in ((L.X(7) + 1160, 1), (L.X(8) - 1160, -1)): K.add('control oil riser', swept(way([(x, CY, CZ - 30), (x, CY, 6892)], 60), 21, 17), 'steel_ground'); K.add('control oil riser boss', yz(Pos(CY, CZ) * Circle(44) - Pos(CY, CZ) * Circle(30.4), x - 30, x + 30) + cyl(30, CZ - 70, CZ - 38, x, CY) - cyl(21.2, CZ - 90, CZ - 20, x, CY) - xcyl(30.4, x - 50, x + 50, CY, CZ), BR); half_flange(K, 'control oil riser flange', (x, CY, 6880), (0, 0, -1), 42, 'steel_ground')
    for x in (L.X(1) - 700, L.X(14) + 700): K.add('oil return outlet', cyl(50, 6892, RZ - 50, x, RY) - cyl(45, 6800, RZ - 40, x, RY) - xcyl(57.2, x - 90, x + 90, RY, RZ), OL); half_flange(K, 'oil return outlet flange', (x, RY, 6880), (0, 0, -1), 100, OL); K.add('fuel leakage outlet', cyl(30, 6892, LZ - 32, x + 90, LY) - cyl(26, 6800, LZ - 20, x + 90, LY) - xcyl(38.2, x, x + 200, LY, LZ), OL); half_flange(K, 'fuel leakage outlet flange', (x + 90, LY, 6880), (0, 0, -1), 60, OL)

def build(K):
    for f in (box_frame, doors, lid, rails, icu, vcu, hoses, injectors, hp, leak, arch, handrail, ends): f(K)
    for q in K.rows.values():                                                    # screws are seen small: a coarser round is enough
        if q['fast'] and q['fine'] is None: q['fine'] = .4

SHOTS = {
 'close': dict(eye=(-2600, -5600, 10700), at=(250, -1700, 9150), fov=36, ratio=1.0),
 'inside': dict(eye=(-300, -5600, 8700), at=(0, -2100, 8050), fov=24, ratio=.7, cut=(-836, 836, -2830, -2745, 7000, 8440)),
 'cut': dict(eye=(-4200, -4600, 9300), at=(0, -1950, 7950), fov=24, ratio=1.0, cut=(-900, 0, -2900, 800, 6900, 11200)),
 'plan': dict(eye=(0, -1300, 14500), at=(0, -1200, 8000), fov=22, ratio=1.25, cut=(-836, 836, -2830, -1200, 8480, 8530)),
 'top': dict(eye=(-2300, -2600, 11300), at=(0, -500, 9450), fov=36, ratio=.85),
 'back_side': dict(eye=(-1900, 900, 9500), at=(-100, -1500, 8100), fov=32, ratio=.9),
 'gear': dict(eye=(9800, -5800, 9500), at=(11375, -2000, 7900), fov=30, ratio=.8, cut=(10900, 11850, -2830, -2700, 7600, 8600)),
 'injector': dict(eye=(-1500, -1100, 9500), at=(0, -540, 9050), fov=26, ratio=1.1, cut=(-900, 0, -800, -300, 7000, 11200))}
