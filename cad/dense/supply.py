"""The supply unit in front of the gear bay: eight fuel pumps in a V, six servo oil pumps, drive wheel and camshaft in a leaning cast case, collector, regulating linkage, automatic filter, control oil pumps, local panel.
From the maker's drawings: shaft y -2400 z 3750, wheel 53 teeth m 20 face 280, banks 30 degrees out and 20 degrees in, case 2055 one way and 820 the other from the gear plane, pump and case sections (operation manual 5551, 5552, 5556, 5571, 5801).
Assumed: servo wheel 100 teeth and pinions 26 teeth m 10, all bolt sizes, wall thickness, filter, panel and motor sizes, pipe sizes of fuel and oil lines."""
from cad.dense.kit import *
GX = L.GEAR_X; Y0, Z0 = L.ENV['supply']['gear_axis']; GREEN, SG = 'cast_painted_green', 'steel_painted_green'
S30, C30, S20, C20 = math.sin(math.radians(30)), math.cos(math.radians(30)), math.sin(math.radians(20)), math.cos(math.radians(20))
PU = (590, 930, 1375, 1715)                                             # pump places from the gear plane toward the free end
SP = [(632 * math.cos(math.radians(a)), 632 * math.sin(math.radians(a))) for a in range(0, 360, 60)]   # the six servo pump axes (v, w)
ACC = (-124, 1700)                                                      # collector's axis
RISE = dict(fuel=((11195, -1703), (11555, -1703)), servo=((11195, -2380), (11555, -2380)), control=((11510, -1926), (11240, -1926)))      # where the six risers meet the pipes that come down from the rails, all at z 6880
RZ_ = 6330                                                                # height of the frame that holds the risers, above the gear bay's cover
FLOOR = 3990; FX = 15150                                                # top of the filter's tray, filter's middle
def A(u=0, v=0, w=0): return Pos(GX + u, Y0 + v, Z0 + w)
def P3(u, v, w): return (GX + u, Y0 + v, Z0 + w)
BANK = [[A(u) * Rot(30, 0, 0) for u in PU], [A(u) * Rot(-20, 0, 0) * Rot(0, 0, 180) for u in PU]]; PUMPS = BANK[0] + BANK[1]
ALX = Rot(0, 90, 0)                                                     # turns a part made round Z so that it lies along X
def wall_y(z): return -L.col_y(z)

# ------------------------------------------------------------------ outlines with round corners
def _round(pts):
    n = len(pts); out = []
    for i, q in enumerate(pts):
        p = np.array(q[:2], float); r = q[2] if len(q) > 2 else 0; a = np.array(pts[i - 1][:2], float); b = np.array(pts[(i + 1) % n][:2], float)
        if r <= 0: out.append((p, None, p)); continue
        da, db = a - p, b - p; la, lb = np.linalg.norm(da), np.linalg.norm(db); da /= la; db /= lb; half = math.acos(max(-1, min(1, float(da @ db)))) / 2
        if half > 1.55: out.append((p, None, p)); continue
        t = min(r / math.tan(half), la * .48, lb * .48); rr = t * math.tan(half)
        bis = (da + db) / np.linalg.norm(da + db); out.append((p + da * t, p + bis * (math.hypot(t, rr) - rr), p + db * t))
    return out
def outline(pts, to3):
    q = _round(pts); e = []
    for i, (s, m, t) in enumerate(q):
        if m is not None: e.append(ThreePointArc(to3(*s), to3(*m), to3(*t)))
        n = q[(i + 1) % len(q)][0]
        if np.linalg.norm(n - t) > 1e-4: e.append(Line(to3(*t), to3(*n)))
    return Face(Wire(e))
def yz(pts, x0, x1): return extrude(outline(pts, lambda a, b: (x0, a, b)), amount=x1 - x0, dir=(1, 0, 0))
def xy(pts, t, z=0): return Pos(0, 0, z) * extrude(outline(pts, lambda a, b: (a, b, 0)), amount=t, dir=(0, 0, 1))
def fuse(ss):
    s = ss[0]
    return s.fuse(*ss[1:]) if len(ss) > 1 else s
def cutall(s, tools): return s.cut(*tools)
def one(s): return s if not isinstance(s, (list, ShapeList)) else Compound(list(s))

# ------------------------------------------------------------------ small things used often
def gear(z, m, b, bore, web=None, holes=0, hr=0, hd=0, hub=None):
    """Spur wheel with a tooth gap on +Y, centred on its width."""
    rp = z * m / 2; ra, rf = rp + m, rp - 1.25 * m; pts = []; inv = lambda r: math.sqrt(max((r / (rp * .9397)) ** 2 - 1, 0)); f = lambda r: inv(r) - math.atan(inv(r)); half = math.pi / 2 / z - .25 / rp
    for i in range(z):
        c = math.pi / 2 + (2 * math.pi / z) * (i + .5); rs = [max(rf + .25 * m, rp * .9397 + .1), rp, ra]
        h = [half + f(rp) - f(r) for r in rs]; w0 = min(h[0] + .02 * 53 / z, math.pi / z - .002); pts += [(rf, c - w0)] + [(r, c - q) for r, q in zip(rs, h)] + [(r, c - (-q)) for r, q in zip(rs[::-1], h[::-1])] + [(rf, c + w0)]
    fc = make_face(Polyline(*[(r * math.cos(a), r * math.sin(a), 0) for r, a in pts], close=True)); hub = hub or bore + 60
    if web: rim = rf - 2.6 * m; s = extrude(fc - Circle(rim), b / 2, both=True); w = rev([(bore, -b / 2), (hub, -b / 2), (hub, -web), (rim + 4, -web), (rim + 4, web), (hub, web), (hub, b / 2), (bore, b / 2)]); s = s + w
    else: s = extrude(fc - Circle(bore), b / 2, both=True)
    return cutall(s, [q * Cylinder(hd / 2, b * 2) for q in ring(holes, hr)]) if holes else s
@memo
def bow(w=120, h=48, d=14): return pipe_solid([(-w / 2, 0, 0), (-w / 2, 0, h), (w / 2, 0, h), (w / 2, 0, 0)], d, 20) + cyl(d * .95, 0, 5, -w / 2) + cyl(d * .95, 0, 5, w / 2)
@memo
def oring(r, d=6): return Torus(r, d / 2)
def port(K, p, axis, od, name, mat=SG, bolted=False):
    """One flange with its face at p looking along axis: here a neighbour's pipe begins. bolted: gasket and bolts are ours, the mating flange (t thick) is his."""
    r = od * .5 + max(22, od * .32); d = 12 if od < 60 else 16 if od < 160 else 20; n = 4 if od < 100 else 8; t = max(12, min(32, od * .1)); rb = r - d * 1.15; f = frame(p, axis); K.add(name + ' port flange', flange_disc(od * .985, r, t, n, rb, d), mat, f * Pos(0, 0, -t))
    if bolted: K.add(name + ' gasket', tube(od * .5, rb - d * .7, -1.5, 1.5), 'gasket', f); K.bolts([f * q * Pos(0, 0, t + 1.5) for q in ring(n, rb)], d, 2 * t + 3, True, mat='steel_zinc', name=name)
def cap(K, at, d, l, name, mat='steel_black'): K.add(f'{name} socket screw M{d}', cap_bolt(d, l), mat, at, 'engine', 'fixed', True)
def rimpts(w, h, nx, ny, e): return [(-w / 2 + e + (w - 2 * e) * i / (nx - 1), s * (h / 2 - e)) for i in range(nx) for s in (1, -1)] + [(s * (w / 2 - e), -h / 2 + e + (h - 2 * e) * (j + 1) / (ny + 1)) for j in range(ny) for s in (1, -1)]
def cover(K, at, w, h, nx, ny, name, d=10, t=14, handle=True, mat=GREEN):
    """Flat cover on a machined pad: joint, plate, screws all round, two jacking screws, a bow handle."""
    p = rimpts(w, h, nx, ny, d * 1.5); K.add(name + ' joint', plate(w, h, 2, 10, [(x, y, d * 1.1) for x, y in p]), 'gasket', at); K.add(name, soft(plate(w, h, t, 10), 2.5, lambda s: s.faces().sort_by(Axis.Z)[-1].edges()), mat, [a * Pos(0, 0, 2) for a in at])
    cap(K, [a * Pos(x, y, t + 2) for a in at for x, y in p], d, t + 16, name); K.add(name + ' jacking screw', hex_bolt(10, t + 1), 'steel_bright', [a * Pos(s * (w / 2 - d * 1.6), (d * 3.2) * s, t + 2) for a in at for s in (1, -1)], 'engine', 'fixed', True)
    if handle: K.add('bow handle', bow(min(120, w * .55)), 'steel_painted_green', [a * Pos(0, 0, t + 2) * Rot(0, 0, 90) for a in at])
@memo
def sae(d):
    """Split flange half: two of them hold a hose head."""
    w = d * 1.9; h = d * 1.55; s = box(-w / 2, w / 2, 1, h / 2 + 8, 0, d * .42) - cyl(d * .5, -1, d); return soft(s, 5, lambda q: q.edges().filter_by(Axis.Z))
def saeflange(K, at, d, name, scr=14):
    K.add(name + ' split flange half', sae(d), 'steel_black', [a * r for a in at for r in (Pos(), Rot(0, 0, 180))]); K.add(name + ' seal head', tube(d * .3, d * .5, .5, d * .75), 'steel_zinc', at); cap(K, [a * Pos(sx * d * .72, sy * d * .48, d * .42) for a in at for sx in (1, -1) for sy in (1, -1)], scr, d * .42 + 22, name)
def hang(p, t0=None, t1=None, n=9):
    """A free curve through p, as a hose or a cable hangs: a spline laid down again in arcs that touch each other, which costs far fewer triangles."""
    v = [Vector(*q) for q in p]; a = Vector(*t0) if t0 else v[1] - v[0]; b = Vector(*t1) if t1 else v[-1] - v[-2]; s = Spline(*v, tangents=(a.normalized(), b.normalized())); n = max(n, 4 * len(p) + 1); q = [s @ (i / (n - 1)) for i in range(n)]
    d0, d1 = s % 0, s % 1; e = (q[1] - q[0]).length * .5; f = (q[-1] - q[-2]).length * .5; q = [q[0], q[0] + d0 * e] + q[1:-1] + [q[-1] - d1 * f, q[-1]]; out = []; last = q[0]
    for i in range(1, len(q) - 1):
        u, w = q[i] - q[i - 1], q[i + 1] - q[i]; t = min(u.length, w.length) * .4999; u, w = u.normalized(), w.normalized(); c = max(-1, min(1, u.dot(w)))
        if c > .99995: continue
        th = math.acos(c); r = t / math.tan(th / 2); p0, p1 = q[i] - u * t, q[i] + w * t; m = q[i] + (w - u).normalized() * (math.hypot(r, t) - r)
        if (p0 - last).length > .05: out.append(Line(last, p0))
        else: p0 = last
        out.append(ThreePointArc(p0, m, p1)); last = p1
    if (q[-1] - last).length > .05: out.append(Line(last, q[-1]))
    return Wire(out) if len(out) > 1 else out[0]
def along(w, d): return sweep(Plane(origin=w @ 0, z_dir=w % 0) * Circle(d / 2), w)
@memo
def ferrule(d): return rev([(d * .5, -d * .3), (d * .42 + d * .22, -d * .3), (d * .42 + d * .22, d * .9), (d * .5 + d * .1, d * 1.5), (d * .5, d * 1.5)])
def bhose(K, p, d, name, t0=None, t1=None):
    """Black high pressure hose in one free curve, with steel ferrules at both ends."""
    a, b = Vector(*t0).normalized(), Vector(*t1).normalized(); st, en = Vector(*p[0]), Vector(*p[-1]); c = hang([st + a * d * 1.7, *p[1:-1], en - b * d * 1.7], t0, t1); w = Wire([Line(st, c @ 0), *c.edges(), Line(c @ 1, en)]); K.add(name + ' hose', along(w, d), 'rubber')
    for s, q in ((0, 1), (1, -1)): K.add(name + ' hose ferrule', ferrule(d), 'steel_zinc', frame(w @ s, tuple((w % s) * q)))
    return w
def those(K, p, d, name, t0=None, t1=None):
    """Thin hose with a screwed union at both ends."""
    w = hang(p, t0, t1); K.add(name + ' hose', along(w, d), 'rubber')
    for s, q in ((0, 1), (1, -1)): f = frame(w @ s, tuple((w % s) * q)); K.add(name + ' hose end', tube(d * .5, d * .66, 0, d * 1.8), 'steel_zinc', f); K.add(name + ' union nut', hex_nut(round(d * .9), d * .9), 'steel_zinc', f * Pos(0, 0, -d * .9), 'engine', 'fixed', True)
def wire(K, p, d=9, name='sensor', mat='cable', r=60, t0=None, t1=None): K.add(name + ' cable', along(hang(p, t0, t1), d), mat)
def lever(l, r0, r1, t, b0, b1):
    """Forged lever in the XY plane from the origin (hub r0, bore b0) to (0, l) (eye r1, bore b1), t thick; hub twice as thick."""
    s = fuse([extrude(outline([(-r0 * .8, 0), (r0 * .8, 0), (r1 * .8, l), (-r1 * .8, l)], lambda a, b: (a, b, 0)), t / 2, both=True), Cylinder(r0, t * 2.1), Pos(0, l) * Cylinder(r1, t * 1.25)]); return cutall(s, [Cylinder(b0, t * 9), Pos(0, l) * Cylinder(b1, t * 9)])
def label(K, at, txt, size, mat='steel_painted_black', name='painted mark'):
    K.add(name, extrude(Text(txt, font_size=size), .8), mat, at, 'engine', 'fixed', True)

# ------------------------------------------------------------------ the case: pump block, wheel case, lower wheel case
BLK = [(-63, 725, 20), (-590, 421, 14), (-640, 385, 25), (-640, 120, 40), (-597, 60, 20), (-190, -645, 40), (-120, -749, 30), (470, -749, 40), (470, 190, 60), (610, 420, 30), (610, 480, 14)]
BLKIN = [(-33, 372, 20), (-575, 60, 40), (-560, 30, 30), (-150, -680, 40), (-100, -704, 30), (425, -704, 40), (425, 206, 40)]
WHL = [(-770, 742, 25), (-862, 610, 30), (-760, 440, 30), (-760, 330, 30), (-891, 205, 40), (-891, 15, 60), (-440, -765, 50), (-100, -765, 20), (670, -765, 20), (670, 742, 20)]
WHLIN = [(-745, 700, 40), (-812, 605, 30), (-712, 440, 30), (-712, 318, 40), (-845, 185, 40), (-845, 30, 60), (-412, -720, 50)]
BULGE = [(500, -330, 40), (792, -240, 60), (792, 240, 60), (500, 330, 40)]                          # room for the sixth pinion on the engine side
def case(K):
    # leaning face of the pump block: from (-597, 60) to (-190, -645); n is its outward normal
    p, q = np.array((-597., 60.)), np.array((-190., -645.)); d = (q - p) / np.linalg.norm(q - p); n = np.array((d[1], -d[0])); n = n if n[0] < 0 else -n; mid = (p + q) / 2; ln = float(np.linalg.norm(q - p))
    lean = lambda u, s=0., o=0.: frame(P3(u, *(mid + d * s + n * o)), (0, *n), (-1, 0, 0))          # local x toward the driving end, y up the slope, z outward
    s = soft(yz(BLK, 370, 2055), 9, lambda q: q.faces().sort_by(Axis.X)[-1].edges()); cuts = [yz(BLKIN, 440, 1071), yz(BLKIN, 1227, 1865), ALX * Cylinder(172, 6000)]
    for b in BANK: cuts += [Pos(-GX, -Y0, -Z0) * t * cyl(124, 200, 900) for t in b]
    for t in [Pos(-GX, -Y0, -Z0) * t for t in PUMPS]: cuts += [t * box(-168, 168, -172, 172, 661, 760)]
    cuts += [Pos(-GX, -Y0, -Z0) * lean(1235, 10, -40) * Box(1440, 560, 120)] + [ALX * Pos(-w, v, 1200) * Cylinder(16, 3000) for v, w in ((-420, 300), (380, 330), (-60, 560))]
    cuts += [Pos(2055, 0, 0) * ALX * Cylinder(300, 24)]
    rib = yz(BLKIN, -13, 13) - yz([(-30, 330, 30), (-700, 40), (-700, -100), (-250, -560), (-60, -640, 60), (355, -640, 80), (355, 190, 60)], -99, 99); blk = one(cutall(s, cuts)); blk = blk.fuse(*[Pos(u, 0, 0) * rib for u in (640, 855, 1430, 1660)]); K.add('pump block', one(blk), GREEN, A())
    for a, b in ((440, 1071), (1227, 1865)): K.add('cam spray pipe', pipe_solid([P3(a, 330, -120), P3(b, 330, -120)], 34), 'steel_painted_cream'); K.add('spray pipe clip', box(-12, 12, 306, 425, -124, -118) + ALX * Pos(120, 330, 0) * (Cylinder(21, 24) - Cylinder(17, 50)), 'steel_zinc', [A(q) for q in (a + 60, b - 60)]); K.bolts([frame(P3(q + e, 418, -118), (0, 0, 1)) for q in (a + 60, b - 60) for e in (0,)], 8, 6, True, name='spray pipe clip')
    K.add('cam spray nozzle', rev([(0, 0), (9, 0), (11, 8), (11, 30), (5, 40), (0, 40)]), 'brass', [frame(P3(u, 315, -112), (0, -.86, .5)) for u in PU])
    # feet under the block
    foot = soft(box(-105, 105, -60, 440, -765, -749), 4); K.add('block foot', foot, GREEN, [A(1855), A(690)])
    # wheel case with its two chambers, open toward the engine
    e = soft(yz(WHL, -816, 370), 10, lambda q: q.faces().sort_by(Axis.X)[0].edges() + q.faces().sort_by(Axis.X)[-1].edges()) + yz(BULGE, -816, -418); c = [yz([(500, -190), (748, -180, 40), (748, 180, 40), (500, 190)], -688, -438)] + [yz(WHLIN + [(900, -720), (900, 700)], -289, 283), yz(WHLIN + [(610, -720, 40), (610, 700, 40)], -688, -438), ALX * Cylinder(172, 6000), yz([(-60, -900), (600, -900), (600, -700), (-60, -700)], -250, 244)]
    c += [Pos(-363, v, w) * ALX * Cylinder(78, 300) for v, w in SP] + [Pos(-750, v, w) * ALX * Cylinder(125, 300) for v, w in SP] + [Pos(-760, 0, 0) * ALX * Cylinder(190, 200)]
    c += [Pos(-GX, -Y0, -Z0) * wlean(u, 60, -30) * Box(w, 260, 120) for u, w in ((80, 230), (-420, 170))]
    c69 = Pos(0, 1156.24, -407.67) * ALX * Cylinder(728, 340)                                     # room for the crankshaft's 69 tooth wheel
    K.add('wheel case', one(cutall(e, c + [c69])), GREEN, A())
    # mounting flange to the engine's landing face at y -1680
    f = yz([(672.5, -1385), (720, -1385), (720, 720), (672.5, 720)], -420, 410) + yz([(670, -760), (720, -760), (720, 742), (670, 742)], -816, 372) - yz(BULGE, -900, -418); f = f - Pos(-3, 690, -260) * Box(572, 200, 1800); K.add('mounting flange', f - c69, GREEN, A())
    bz = [(u, w) for u in (-385, 376) for w in np.linspace(-1340, -830, 5)] + [(u, w) for u in (-770, -640) for w in (-700, -540, -390, 400, 540, 690)] + [(u, 690) for u in (-480, -300, -100, 100, 330)] + [(u, -1355) for u in (-250, -80, 80, 250)]
    K.bolts([frame(P3(u, 670, w), (0, -1, 0)) for u, w in bz], 36, 50, False, name='mounting flange')
    # lower case round the intermediate wheel
    LOW = [(-60, -765), (672, -765), (672, -1385), (230, -1310, 60), (190, -1290, 60), (-60, -800, 30)]; LIN = [(-20, -700), (900, -700), (900, -1345), (672, -1345), (250, -1270, 60), (225, -1255, 50), (-20, -790, 30)]
    K.add('lower wheel case', one(yz(LOW, -340, 335) - yz(LIN, -295, 290) - c69), GREEN, A()); K.add('lower case flange', yz([(-95, -805), (672, -805), (672, -766), (-95, -766)], -385, 376) - Pos(0, 300, -780) * Box(596, 700, 200) - c69, GREEN, A())
    K.bolts([frame(P3(u, v, -805), (0, 0, -1)) for u in (-362, 354) for v in np.linspace(-70, 640, 7)] + [frame(P3(u, -78, -805), (0, 0, -1)) for u in (-250, -80, 80, 250)], 24, 40, False, name='lower case')
    # flange bolts between pump block and wheel case
    bb = [(-560, 380), (-600, 200), (-560, 60), (-470, -100), (-360, -290), (-250, -480), (-140, -660), (60, -705), (250, -705), (430, -690), (430, -480), (430, -260), (430, -40), (450, 160), (560, 400)]
    K.add('block to case bolt M30', hex_bolt(30, 110), 'steel_bright', [frame(P3(283, v * .985, w * .985), (-1, 0, 0)) for v, w in bb], 'engine', 'fixed', True)
    # leaning cover panel with four small doors, two more on the wheel case
    pan = plate(1610, 700, 22, 25, window=None); wins = [Pos(GX * 0 - (u - 1235), 40, 0) * extrude(RectangleRounded(150, 250, 20), 60, both=True) for u in PU]
    K.add('leaning panel joint', plate(1610, 700, 3, 25, window=(1440, 560, 40)), 'gasket', lean(1235)); K.add('leaning panel', one(cutall(pan, wins)), GREEN, lean(1235, 0, 3))
    K.bolts([lean(1235, 0, 25) * Pos(x, y, 0) for x, y in rimpts(1610, 700, 13, 4, 30)], 20, 25, False, name='leaning panel'); cover(K, [lean(u, 0, 25) * Pos(0, 40, 0) for u in PU], 200, 310, 3, 4, 'cam inspection cover', 10)
    cover(K, [wlean(80, 60)], 320, 350, 4, 4, 'wheel inspection cover', 12); cover(K, [wlean(-420, 60)], 240, 350, 3, 4, 'servo wheel inspection cover', 12)
    K.add('sight glass ring', tube(38, 62, 0, 20), 'steel_bright', wlean(-170, 60)); K.add('sight glass', cyl(38, 4, 14), 'glass', wlean(-170, 60)); cap(K, [wlean(-170, 60) * q for q in ring(6, 51, z=20)], 8, 30, 'sight glass')
    # big blind plugs in the strip under the pumps (seat of the cutting out tool) and screws of the strip
    K.add('cut-out device flange', disc(62, 16), 'steel_bright', [frame(P3(u, -640, 250), (0, -1, 0)) for u in PU]); cap(K, [frame(P3(u, -656, 250), (0, -1, 0)) * q for u in PU for q in ring(6, 46, 15)], 12, 40, 'cut-out device'); K.add('blind plug', hex_nut(20, 14) + cyl(18, 0, 8), 'steel_bright', [frame(P3(u, -656, 250), (0, -1, 0)) for u in PU])
    # end cover at the pump end
    oc = [(300 * 1.42 * math.cos(math.radians(a)), 300 * 1.42 * math.sin(math.radians(a))) for a in range(-15, 345, 30)]; oct_ = extrude(make_face(Polyline(*[(a, b, 0) for a, b in [(400 * math.cos(math.radians(t)), 400 * math.sin(math.radians(t))) for t in np.arange(0, 360, 45) + 22.5]], close=True)), 28)
    E = frame(P3(2055, 0, 0), (1, 0, 0), (0, 1, 0)); K.add('camshaft end cover', oct_ - cyl(150, -5, 60) , GREEN, E * Pos(0, 0, 2)); K.add('camshaft end cover joint', disc(360, 2, 160), 'gasket', E); K.bolts([E * q * Pos(0, 0, 30) for q in ring(16, 345, 11)], 20, 30, False, name='camshaft end cover')
    K.add('round cover', soft(disc(195, 18), 3), GREEN, E * Pos(0, 0, 32)); K.add('round cover joint', disc(195, 2, 150), 'gasket', E * Pos(0, 0, 30)); cap(K, [E * q * Pos(0, 0, 50) for q in ring(10, 175)], 12, 45, 'round cover'); K.add('bow handle', bow(130), 'steel_painted_green', E * Pos(0, 0, 49.6))
    # screwed plugs of the drilled oil ways, oil inlet flanges
    K.add('oil way plug', cyl(24, 0, 8) + hex_bolt(24, 26), 'steel_bright', [E * Pos(v, w, 0) for v, w in ((-60, 560),)]); K.add('eye bolt', eye_bolt(36), 'steel_zinc', [A(u, v, w) * Rot(0, 0, r) for u, v, w, r in ((-400, -690, 742, 20), (250, 600, 742, 70), (-700, 600, 742, 5), (250, -700, 742, 50))], 'engine', 'fixed', True)
    K.add('jacking screw', hex_bolt(30, 60), 'steel_bright', [frame(P3(u, -816, 672), (0, -.82, .57)) for u in (-730, -420, -110, 200)], 'engine', 'fixed', True); K.add('spot faced plug', cyl(34, 0, 10) + Pos(0, 0, 10) * hex_nut(24, 16) + cyl(12, 0, 26), 'steel_bright', [frame(P3(u, -891, 110), (0, -1, 0)) for u in (-700, -250, 300)] + [frame(P3(u, -760, 385), (0, -1, 0)) for u in (-600, 0)])
    return lean
def wlean(u, s=0., o=0.):
    p, q = np.array((-891., 15.)), np.array((-440., -765.)); d = (q - p) / np.linalg.norm(q - p); n = np.array((d[1], -d[0])); n = n if n[0] < 0 else -n; m = (p + q) / 2 + d * s + n * o
    return frame(P3(u, *m), (0, *n), (-1, 0, 0))

# ------------------------------------------------------------------ drive wheel, camshaft, bearings, cams
CAM = [(244 + 40 * (.5 - .5 * math.cos(3 * t)), t) for t in np.linspace(0, 2 * math.pi, 1440, endpoint=False)]
def lift_of(cam, side):
    """How far this pump's roller (radius 78) is lifted now: 30 degrees out or 20 in from the top, each cam 30 degrees behind the one before."""
    a = math.radians((30 if side == 0 else -20) + 30 * cam); return max(r * math.cos(t - a) + math.sqrt(max(0, 78.2 ** 2 - (r * math.sin(t - a)) ** 2)) for r, t in CAM if math.cos(t - a) > .5 and abs(r * math.sin(t - a)) < 78) - 322
def cam_solid():
    n = 72; return extrude(make_face(Spline(*[((244 + 40 * (.5 - .5 * math.cos(3 * t))) * math.cos(t), (244 + 40 * (.5 - .5 * math.cos(3 * t))) * math.sin(t), 0) for t in np.linspace(0, 2 * math.pi, n, endpoint=False)], periodic=True)), 62, both=True) - Cylinder(150, 400) - Rot(0, 0, 60) * box(139, 156.2, -18.2, 18.2, -90, 90)
def drive(K):
    # agreed with the crankshaft: the middle of a tooth stands 6.216 degrees from +y toward +z, then it meshes with the 69 tooth wheel at y -1243.76, z 3342.33
    g = gear(53, 20, 280, 205, web=28, holes=8, hr=372, hd=90, hub=300); face = lambda u: A(u) * Rot(6.216 - 180 / 53, 0, 0) * frame((0, 0, 0), (1, 0, 0), (0, 0, -1))
    K.add('drive wheel 53 teeth', g, 'steel_turned', face(0)); K.add('camshaft', cutall(fuse([cyl(150, 0, 1755), cyl(285, 0, 60)]), [cyl(28, -10, 1800)] + [Rot(0, 0, 150 - 30 * i) * box(139.8, 160, -18.2, 18.2, u - 266, u - 144) for i, u in enumerate(PU)]), 'steel_ground', frame(P3(205, 0, 0), (1, 0, 0))); K.add('wheel shaft', fuse([cyl(149.5, 0, 850), cyl(204.5, 470, 795), cyl(255, 420, 480)]) - cyl(28, 520, 900) - box(-18.2, 18.2, 137.8, 170, 49, 131), 'steel_ground', frame(P3(-650, 0, 0), (1, 0, 0)))
    b = [frame(P3(0, 0, 0), (1, 0, 0)) * Rot(0, 0, 15) * q for q in ring(12, 245)]; K.add('fitted wheel bolt M36', cyl(17.8, -190, 330), 'steel_turned', b, 'engine', 'fixed', True); K.add('round wheel nut', ring_nut(36, 32, 42), 'steel_black', [q * Pos(0, 0, 265) for q in b] + [q * Pos(0, 0, -182) for q in b], 'engine', 'fixed', True)
    K.add('fuel cam', cam_solid(), 'steel_ground', [A(u) * Rot(-30 * i, 0, 0) * frame((0, 0, 0), (1, 0, 0), (0, 0, 1)) for i, u in enumerate(PU)]); K.add('cam key', box(-60, 60, -18, 18, 140, 156), 'steel_bright', [A(u) * Rot(-30 * i + 60, 0, 0) for i, u in enumerate(PU)])
    half = rev([(150.5, -70), (171.5, -70), (171.5, 70), (150.5, 70)], 180); K.add('camshaft bearing half', half, 'bronze', [A(u) * r * frame((0, 0, 0), (1, 0, 0), (0, 0, 1)) for u in (1960, 1149, 405) for r in (Pos(), Rot(180, 0, 0))])
    K.add('wheel shaft bearing half', half, 'bronze', [A(-363) * r * frame((0, 0, 0), (1, 0, 0), (0, 0, 1)) for r in (Pos(), Rot(180, 0, 0))]); K.add('thrust ring half', rev([(152, 0), (205, 0), (205, 12), (152, 12)], 180), 'bronze', [A(u) * r * frame((0, 0, 0), (1, 0, 0), (0, 0, 1)) for u in (-300, -451) for r in (Pos(), Rot(180, 0, 0))])
    K.add('bearing keep screw M20', cap_bolt(20, 60), 'steel_black', [A(u, v, 60) for u in (1960, 1149) for v in (-190, 190)], 'engine', 'fixed', True)
    # servo pump wheel and six pinions
    w = gear(100, 10, 84, 150, web=16, holes=6, hr=320, hd=110, hub=205) - box(140, 162.2, -18.2, 18.2, -60, 60); K.add('servo pump drive wheel', w, 'steel_turned', A(-560) * frame((0, 0, 0), (1, 0, 0), (0, 0, 1))); K.add('wheel key', box(-40, 40, -18, 18, 138, 162), 'steel_bright', A(-560)); K.add('wheel end plate', disc(190, 24), 'steel_bright', frame(P3(-650, 0, 0), (-1, 0, 0))); K.bolts([frame(P3(-674, 0, 0), (-1, 0, 0)) * q for q in ring(6, 110)], 30, 24, False, name='wheel end plate')
    pg = gear(26, 10, 96, 40); at = [A(-560, v, w) * frame((0, 0, 0), (1, 0, 0), (0, 0, 1)) for v, w in SP]; K.add('servo pump pinion 26 teeth', pg, 'steel_turned', at); K.add('pinion sleeve', tube(40, 60, 49, 270) + tube(40, 60, -120, -49), 'steel_ground', at); K.add('pinion bush', tube(60.3, 77.5, 125, 260) , 'bronze', at); K.add('outer pinion bush', tube(60.3, 76, -118, -62), 'bronze', at)
    K.add('splined shear shaft', rev([(0, -300), (30, -300), (30, -230), (17, -215), (17, -205), (32, -190), (32, 60), (39.9, 80), (39.9, 200), (0, 200)]), 'steel_ground', at)
    K.add('pinion bearing sleeve', rev([(76.5, -118), (100, -118), (124, -135), (124, -256), (100, -256), (100, -140), (76.5, -128)]), 'cast_iron', at); cap(K, [q * r * Pos(0, 0, -256) * Rot(180, 0, 0) for q in at for r in ring(6, 112, 30)], 12, 40, 'bearing sleeve')
    # oil spray pipe over the mesh, siphon
    K.pipe([P3(255, 300, 700), P3(255, 300, 560), P3(100, 420, 480), P3(-240, 420, 480)], 34, 'steel_painted_cream', name='wheel oil spray', ends=(False, False)); K.add('oil spray nozzle', rev([(0, 0), (10, 0), (12, 10), (12, 34), (0, 34)]), 'brass', [frame(P3(u, 410, 455), (0, .4, .9)) for u in (-120, -40, 40, 100)])

# ------------------------------------------------------------------ fuel pumps, opened they are complete
def pumps(K):
    T = PUMPS; lifts = [lift_of(i, s) for s in (0, 1) for i in range(4)]; up = [t * Pos(0, 0, h) for t, h in zip(T, lifts)]
    b16 = ring(16, 111); cov = rev([(13, 1548), (22, 1553), (128, 1553), (133, 1548), (133, 1273), (90, 1273), (90, 1326), (74, 1364), (42, 1364), (42, 1376), (61, 1440), (61, 1478), (42, 1500), (13, 1512)]); cov = cutall(cov, [q * cyl(12.6, 1260, 1600) for q in b16])
    K.add('fuel pump cover', cov, 'steel_ground', T); K.add('pump cover bolt M24', hex_bolt(24, 320, 24), 'steel_black', [t * q * Pos(0, 0, 1557) for t in T for q in b16], 'engine', 'fixed', True); K.add('pump cover washer', washer(24, 4), 'steel_black', [t * q * Pos(0, 0, 1553) for t in T for q in b16], 'engine', 'fixed', True); K.add('pump parting ring', tube(126, 131.5, 1269, 1273), 'steel_black', T)
    K.add('valve body', rev([(11, 1330), (62, 1330), (62, 1352), (56, 1363.5), (11, 1363.5)]), 'steel_ground', T); K.add('valve block', rev([(9, 1243), (88, 1243), (88, 1290), (72, 1329.5), (15, 1329.5), (15, 1286), (9, 1276)]), 'steel_turned', T); K.add('valve spring', spring(11, 3, 40, 6), 'steel_bright', [t * Pos(0, 0, 1290) for t in T]); K.add('valve cone', rev([(0, 1277), (8, 1277), (14, 1287), (14, 1291), (0, 1291)]), 'steel_ground', T)
    K.add('cover O ring', oring(88.5, 5), 'rubber', [t * Pos(0, 0, z) for t in T for z in (1262, 1300)])
    uh = rev([(90, 1272), (128, 1272), (131, 1268), (131, 1000), (127, 985), (127, 880), (153, 862), (153, 731), (97, 731), (97, 1012), (60, 1012), (60, 1128), (95, 1128), (95, 1242), (90, 1242)])
    uh = fuse([uh, box(-95, 95, -150, -110, 1035, 1112), box(-95, 95, 110, 150, 1035, 1112), box(-150, 150, 60, 146, 1138, 1220) & cyl(158, 1100, 1300)]) - rev([(0, 1128), (95, 1128), (95, 1242), (0, 1242)]) - cyl(60, 1000, 1130) - cyl(97, 700, 1012); uh = cutall(uh, [Pos(62, 0, 1073) * Rot(90, 0, 0) * Cylinder(15.5, 400)] + [Pos(x, 120, 1178) * Rot(90, 0, 0) * Cylinder(17, 120) for x in (-52, 52)])
    K.add('upper pump housing', one(uh), GREEN, T); K.add('pump cylinder', rev([(22.4, 980), (47, 980), (47, 1129), (71, 1129), (71, 1242), (22.4, 1242)]) - Pos(0, 0, 1178) * Rot(90, 0, 0) * Cylinder(6, 300), 'steel_ground', T)
    K.add('pump plunger', rev([(0, 852), (30, 852), (30, 868), (14, 872), (14, 905), (22, 912)] + [q for z in range(985, 1155, 24) for q in ((22, z), (20.5, z), (20.5, z + 3), (22, z + 3))] + [(22, 1190), (0, 1190)]) - box(8, 40, -6, 6, 1135, 1200), 'steel_ground', up)
    sl = gear(28, 4, 40, 47.6); K.add('regulating sleeve', fuse([Pos(0, 0, 1073) * sl, tube(47.6, 58, 890, 1054)]) - box(-9, 9, -80, 80, 880, 960), 'steel_turned', T); K.add('plunger driver', box(-8.5, 8.5, -56, 56, 884, 900), 'steel_ground', [t * Pos(0, 0, h - 0) for t, h in zip(T, lifts)])
    rk = Pos(66, 0, 1073) * (Rot(90, 0, 0) * Cylinder(14, 430) - Pos(-14, 0, 0) * Compound([box(-3, 3, y - 3, y + 3, -20, 20) for y in range(-60, 61, 13)])) ; K.add('toothed regulating rack', one(rk), 'steel_ground', T); K.add('rack guide flange', Pos(66, 0, 1073) * (Rot(90, 0, 0) * (cyl(36, 151, 163) - cyl(14.5, 140, 170))), 'steel_bright', T); K.add('rack guide flange', Pos(66, 0, 1073) * (Rot(-90, 0, 0) * (cyl(36, 151, 163) - cyl(14.5, 140, 170))), 'steel_bright', T)
    cap(K, [t * Pos(66, 0, 1073) * Rot(s * 90, 0, 0) * q * Pos(0, 0, 163) for t in T for s in (1, -1) for q in ring(4, 26, 45)], 6, 20, 'rack guide')
    K.add('upper spring carrier', rev([(60.5, 993), (94, 993), (94, 1011), (60.5, 1011)]), 'steel_turned', T); K.add('lower spring carrier', rev([(37, 668), (95, 668), (95, 690), (60, 690), (44, 712), (44, 760), (37, 760)]), 'steel_turned', up)
    for t, h in zip(T, lifts): K.add('pump spring', spring(78, 20, 993 - 690 - h, 6), 'steel_bright', t * Pos(0, 0, 690 + h))
    gp = rev([(0, 290), (85, 290), (85, 520), (72, 530), (60, 470), (46, 450), (36, 470), (36, 838), (30, 846), (9, 846), (9, 420), (0, 420)]) - Pos(0, 0, 322) * ALX * Cylinder(82, 106) - Pos(0, 0, 322) * ALX * Cylinder(36.4, 400) - box(-53, 53, -90, 90, 200, 322); K.add('guide piston', one(gp), 'steel_ground', up)
    K.add('cam roller', Pos(0, 0, 322) * ALX * (Cylinder(78, 100) - Cylinder(43, 200)), 'steel_ground', up); K.add('floating bush', Pos(0, 0, 322) * ALX * (Cylinder(42.8, 98) - Cylinder(36.4, 200)), 'bronze', up); K.add('roller pin', Pos(0, 0, 322) * ALX * (Cylinder(36, 160) - Cylinder(9, 300)), 'steel_ground', up)
    lh = fuse([rev([(87, 303), (118, 303), (123, 310), (123, 668), (87, 668)]), box(-160, 160, -165, 165, 661.5, 730)]); lh = soft(lh, 14, lambda s: s.edges().filter_by(Axis.Z).filter_by(lambda e: abs(e.center().X) > 150)) ; lh = lh - cyl(87, 290, 560) - cyl(47, 500, 760) - cyl(97, 655, 760)
    c4 = [(sx * 132, sy * 138) for sx in (1, -1) for sy in (1, -1)]; K.add('lower pump housing', one(cutall(lh, [Pos(x, y, 700) * Cylinder(19, 200) for x, y in c4])), 'steel_turned', T); K.add('guide bush', tube(36.5, 47, 560, 640), 'bronze', T); K.bolts([t * Pos(x, y, 730) for t in T for x, y in c4], 36, 69, False, name='pump foot')
    cap(K, [t * q * Pos(0, 0, 862) for t in T for q in ring(12, 141, 15)], 14, 150, 'upper housing'); K.add('housing O ring', oring(123, 6), 'rubber', [t * Pos(0, 0, z) for t in T for z in (360, 480, 610)])
    # small fittings on the outside
    K.add('leak-off plug', hex_bolt(20, 30, 14), 'steel_bright', [t * Rot(0, 0, r) * Pos(0, -132, 1310) * Rot(90, 0, 0) for t in T for r in (0, 90)], 'engine', 'fixed', True); K.add('lube bore plug', hex_bolt(16, 24, 8), 'steel_bright', [t * Rot(0, 0, r) * Pos(0, -130, z) * Rot(90, 0, 0) for t in T for r, z in ((-35, 1230), (35, 950), (-120, 950))], 'engine', 'fixed', True)
    sk = tube(132.9, 133.5, 1300, 1500)                                                          # the marks lie on the round barrel
    for i, t in enumerate(T): K.add('pump mark', one(Pos(0, 0, 1385) * Rot(90, 0, 0) * extrude(Text('AB'[i // 4] + str(i % 4 + 1), font_size=54), 200) & sk), 'steel_painted_black', t * Rot(0, 0, 22))

# ------------------------------------------------------------------ delivery pipes, collector and its valves, pipes up to the fuel rail
def collector(K):
    va, wa = ACC; r = 110; X0_, X1_ = 462, 2013; body = ALX * Pos(0, 0, (X0_ + X1_) / 2) * (Cylinder(r, X1_ - X0_) - Cylinder(37, 5000)); body = body & box(0, 3000, -200, 200, -92, 200); body = cutall(body, [Pos(u, 0, 0) * Rot(90, 0, 0) * Cylinder(9, 400) for u in (*PU, 1150)]); at = A(0, va, wa)
    K.add('fuel collector', one(body), 'steel_turned', at); hd = ALX * Pos(0, 0, 393) * (Cylinder(150, 138)); hd = Pos(0, 0, 16) * hd - Pos(462, 0, 0) * ALX * Cylinder(30, 80); K.add('collector end block', one(hd), 'steel_turned', at)
    Q = frame(P3(324, va, wa + 16), (-1, 0, 0)); K.add('collector end bolt M27', cap_bolt(27, 180), 'steel_bright', [Q * q for q in ring(18, 124)], 'engine', 'fixed', True)
    E = frame(P3(2013, va, wa), (1, 0, 0)); K.add('collector end flange', disc(135, 44, 0, [(112 * math.cos(math.radians(30 * i)), 112 * math.sin(math.radians(30 * i)), 21) for i in range(12)]), 'steel_turned', E); cap(K, [E * q * Pos(0, 0, 74) for q in ring(12, 112)], 20, 130, 'collector end flange')
    sv = [Q * Pos(s * 55, -8, 0) for s in (1, -1)]; K.add('stop valve body', cyl(42, 0, 22) + cyl(24, 0, 44) + Pos(0, 0, 44) * extrude(RegularPolygon(13, 6, major_radius=False), 18), 'steel_bright', sv); cap(K, [q * k * Pos(0, 0, 22) for q in sv for k in ring(6, 34)], 8, 40, 'stop valve')
    # goosenecks: along the pump's axis, over in one bend, into the collector's side
    for b, (sn, cs, sg) in enumerate(((-S30, C30, -1), (S20, C20, 1))):
        top = (sn * 1553, cs * 1553); t = (wa - top[1]) / cs; k = (top[0] + sn * t, wa); end = (va + sg * (r + 78), wa); pts = [(0, *top), (0, *k), (0, *end)]
        K.add('fuel delivery pipe', pipe_solid(pts, 48, 135), 'steel_black', [A(u) for u in PU]); ax = (0, sn, cs)
        F = [frame(P3(u, *top), ax, (1, 0, 0)) for u in PU]; K.add('delivery pipe flange', rev([(24.5, 0), (74, 0), (74, 30), (56, 44), (36, 62), (24.5, 62)]), 'steel_black', F); K.bolts([f * q * Pos(0, 0, 30) for f in F for q in ring(4, 57, 45)], 16, 30, False, mat='steel_black', name='delivery pipe')
        G = [frame(P3(u, va + sg * (r - 6), wa), (0, sg, 0), (1, 0, 0)) for u in PU]; K.add('collector inlet flange', rev([(9, 0), (45, 0), (45, 14), (72, 14), (72, 52), (40, 56), (40, 84), (24.5, 84), (24.5, 62), (9, 62)]), 'steel_turned', G); cap(K, [g * q * Pos(0, 0, 52) for g in G for q in ring(6, 57)], 14, 60, 'collector inlet flange', 'steel_bright'); K.add('non-return valve', rev([(4, 16), (8.8, 16), (8.8, 58), (4, 58)]), 'steel_ground', G)
    # overpressure safety valves and the blind filling flange
    for sg, u in ((-1, 1150), (1, 1150), (-1, 760)):
        g = frame(P3(u, va + sg * (r - 6), wa), (0, sg, 0), (1, 0, 0)); K.add('collector valve flange', rev([(0, 0), (45, 0), (45, 14), (72, 14), (72, 56), (0, 56)]), 'steel_turned', g); cap(K, [g * q * Pos(0, 0, 56) for q in ring(6, 57)], 14, 60, 'collector valve flange', 'steel_bright')
        if u == 1150: K.add('fuel safety valve', rev([(0, 56), (34, 56), (34, 96), (28, 104), (28, 150), (18, 158), (0, 158)]), 'steel_turned', g); K.add('safety valve lock nut', hex_nut(56, 20), 'steel_bright', g * Pos(0, 0, 106)); K.add('safety valve cap', hex_nut(30, 26) + cyl(15, 0, 24), 'brass', g * Pos(0, 0, 156))
        else: K.add('filling plug', hex_bolt(36, 40), 'steel_bright', g * Pos(0, 0, 56))
    K.add('leak screw plug', cap_bolt(12, 20), 'steel_bright', [A(u, va + s * 78, wa - 78) * Rot(s * -135, 0, 0) for u in PU for s in (1, -1)], 'engine', 'fixed', True)
    # brackets that carry it: tapered box tower at the wheel case, plate at the free end
    tw = lambda a, b, h, t: xy([(-a, 0), (a, 0), (b, h), (-b, h)], t)
    K.add('collector tower cheek', Rot(90, 0, 0) * Pos(0, 0, -10) * tw(88, 70, 818, 20), GREEN, [A(393, va + sgn * 160, 767) * Rot(sgn * 5.2, 0, 0) for sgn in (1, -1)])
    K.add('collector tower web', yz([(-150, 25), (150, 25), (76, 838), (-76, 838)], -9, 9) - Pos(0, 0, 330) * ALX * Cylinder(62, 99), GREEN, [A(393 + q, va, 742) for q in (-52, 52)]); K.add('collector tower foot', plate(190, 362, 25, 12), GREEN, A(393, va, 742)); K.bolts([A(393 + x, va + y, 767) for x in (-76, 76) for y in (-105, 105)], 20, 25, False, name='collector tower'); K.add('collector saddle', yz([(-150, 0), (150, 0), (150, 60), (-150, 60)], -60, 60) - Pos(0, 0, 160) * ALX * Cylinder(150, 400), GREEN, A(393, va, 1571 - 4))
    pl = yz([(-300, -150), (300, -150), (300, 0), (118, 1075), (-118, 1075), (-300, 0)], 0, 30) + Pos(15, 0, 1140) * ALX * Cylinder(135, 30) - Pos(0, 0, 640) * ALX * Cylinder(90, 200) - Pos(0, 0, 350) * ALX * Cylinder(110, 200); K.add('collector end plate', one(pl), GREEN, A(2057, va, 560)); K.bolts([frame(P3(2087, va + v, 450), (1, 0, 0)) for v in (-250, -90, 90, 250)], 24, 30, False, name='collector end plate')
    # pressure control valve on the free end: block, piston cover, knurled screw, pilot solenoid
    V = A(2087, va, wa); K.add('pressure control valve block', soft(box(0, 160, -85, 85, -88, 110), 5), 'steel_turned', V); K.add('pressure control valve cover', soft(box(8, 122, -75, 75, 110, 150), 4), 'steel_turned', V); K.add('pressure control valve cylinder', box(30, 90, -32, 32, 150, 215), 'steel_turned', V)
    cap(K, [V * Pos(x, y, 150) for x in (22, 108) for y in (-60, 60)], 14, 70, 'control valve cover', 'steel_bright'); cap(K, [V * Pos(x, y, 215) for x in (40, 80) for y in (-22, 22)], 8, 40, 'control valve cylinder', 'steel_bright'); cap(K, [frame(P3(2247, va + y, wa + z), (1, 0, 0)) for y in (-62, 62) for z in (-70, 60)], 20, 180, 'control valve block', 'steel_bright')
    K.add('adjusting screw', cyl(16, 0, 40) + cyl(9, 40, 62) + Pos(0, 0, 62) * extrude(RegularPolygon(24, 24), 14), 'brass', V * Pos(140, 0, 110)); K.add('shut-down pilot solenoid', soft(box(-32, 32, -28, 28, 0, 90), 6), 'steel_painted_black', V * Pos(70, -85, 40) * Rot(90, 0, 0)); K.add('solenoid cap', cyl(20, 90, 118), 'steel_bright', V * Pos(70, -85, 40) * Rot(90, 0, 0)); K.add('solenoid plug', soft(box(-18, 18, -18, 18, 0, 30), 3), 'steel_painted_black', V * Pos(70, -140, 68)); wire(K, [P3(2157, va - 140, wa + 98), P3(2157, va - 140, wa + 170), P3(2120, va - 60, wa + 190), P3(2050, va + 100, wa - 150), P3(1990, va + 60, 1470), P3(1972, va + 74, 1404)], 11, 'solenoid', r=70)
    # two double-walled pipes up to the two halves of the fuel rail
    for s, (xe, ye) in zip((-1, 1), RISE['fuel']):
        y0 = va + s * 58; ue, ve = xe - GX, ye - Y0; g = A(393, y0, wa + 160); K.add('rising pipe connection', cyl(46, -30, 40) + Pos(0, 0, 40) * cyl(38, 0, 60), 'steel_turned', g); K.add('rising pipe nut', hex_nut(64, 40), 'steel_bright', g * Pos(0, 0, 95))
        pts = [P3(393, y0, wa + 200), P3(393, y0, 2120), P3(393, ve, 2120), P3(ue, ve, 2190), (xe, ye, 6880)] if s > 0 else [P3(393, y0, wa + 200), P3(393, y0, 2270), P3(393, ve - 120, 2270), P3(ue, ve - 120, 2270), P3(ue, ve, 2460), (xe, ye, 6880)]
        K.pipe(pts, 64, SG, 110, name='rising fuel', ends=(False, False)); port(K, pts[-1], (0, 0, 1), 64, 'rising fuel', bolted=True); w = bend(pts, 110)
        K.clamp((xe, ye, RZ_), (0, 0, 1), 64, (0, 1, 0), 60, name='rising fuel')

def riser_frame(K):
    """Two arms on the narrow strips beside the gear bay's cover and three rails between them: the cover below comes off without touching a pipe."""
    for s, x in ((1, 10953), (-1, 11797)):
        K.add('riser frame arm', box(-30, 30, -2320, -1167, -40, 40) - box(*sorted((-31 * s, 24 * s)), -2400, -1100, -33, 33), SG, Pos(x, 0, RZ_)); K.add('riser frame foot', plate(62, 310, 12, 6), SG, Pos(x, -1155, RZ_ - 65) * Rot(90, 0, 0)); K.add('riser frame brace', yz([(-1167, -190), (-1167, -120), (-1500, -40), (-1600, -40)], -6, 6), SG, Pos(x, 0, RZ_))
        K.bolts([frame((x + a, -1167, RZ_ + b), (0, -1, 0)) for a, b in ((-14, 66), (14, 66), (-17, -205), (17, -205))], 16, 12, False, name='riser frame')
    for a, b in ((-1643, -1583), (-1968, -1884), (-2310, -2250)): K.add('riser frame rail', box(10983, 11767, a, b, -40, 40) - box(10900, 11900, a + 6, b - 6, -34, 34), SG, Pos(0, 0, RZ_))

# ------------------------------------------------------------------ fuel supply and return pipes lying in the V
@memo
def foil():
    """Crumpled foil that closes the lagging."""
    a = np.linspace(0, 2 * math.pi, 26, endpoint=False); o = [((67 + 4 * math.sin(5 * t) + 2.5 * math.sin(11 * t + 1)) * math.cos(t), (67 + 4 * math.sin(5 * t) + 2.5 * math.sin(11 * t + 1)) * math.sin(t), 0) for t in a]; return ALX * (extrude(make_face(Polyline(*o, close=True)), 70) - cyl(54.2, -9, 99))
def headers(K):
    for (v, w, nm, x, zp, u1) in ((-76, 895, 'fuel supply', -52, 1178, 2120), (-105, 1152, 'fuel return', 52, 1178, 2120)):
        K.add(nm + ' header', pipe_solid([P3(484, v, w), P3(u1, v, w)], 108, 100, 7), 'steel_painted_grey'); lag = ALX * (Cylinder(70, 276) - Cylinder(54.2, 999)); K.add('cloth lagging of ' + nm, lag, 'lagging_cloth', [A(q, v, w) for q in (716, 994, 1272, 1550, 1828)]); K.add('foil lagging end', foil(), 'lagging', [A(q, v, w) for q in (507, 1968)]); K.add('lagging band', ALX * (Cylinder(71.5, 16) - Cylinder(70, 99)), 'steel_zinc', [A(q, v, w) for q in np.arange(588, 1960, 139)]); port(K, P3(u1, v, w), (1, 0, 0), 108, nm, 'steel_painted_cream'); K.add(nm + ' header end', cyl(70, -20, 0), 'steel_painted_cream', frame(P3(484, v, w), (-1, 0, 0))); K.bolts([frame(P3(484, v, w), (-1, 0, 0)) * q for q in ring(6, 58)], 10, 16, False, name=nm)
        for b, (sn, cs) in enumerate(((-S30, C30), (S20, C20))):
            sg = -1 if b == 0 else 1; dx = x if b == 0 else -x; pin = (sn * zp + (C30 if b == 0 else -C20) * 146, cs * zp + (S30 if b == 0 else S20) * 146); ax = (0, C30 if b == 0 else -C20, S30 if b == 0 else S20)
            out = (pin[0] + ax[1] * 95, pin[1] + ax[2] * 95); hd = (v + sg * 52, w); pts = [(dx, *pin), (dx, *out), (dx + 95 * (1 if dx > 0 else -1) * .55, (out[0] + hd[0]) / 2, out[1] * .5 + w * .5), (dx * 1.3, hd[0] + sg * 40, w), (dx * 1.3, *hd)]
            K.add(nm + ' branch', pipe_solid(pts, 38, 60), 'lagging_cloth', [A(u) for u in PU]); F = [frame(P3(u + dx, *pin), ax, (1, 0, 0)) for u in PU]; K.add(nm + ' branch flange', soft(plate(74, 74, 16, 10), 2), 'steel_bright', F); cap(K, [f * Pos(a * 26, c * 26, 16) for f in F for a in (1, -1) for c in (1, -1)], 10, 36, nm + ' branch', 'steel_bright')
        for u in (760, 1545): K.clamp(P3(u, v, w), (1, 0, 0), 140, (0, 0, -1), w - 725 + 12 if nm == 'fuel supply' else 150, name=nm)
    for b in BANK:
        for i, t in enumerate(b): K.thermometer((t * Pos(-110, 80, 1225)).position, tuple((t * Pos(-110, 80, 1300)).position - (t * Pos(-110, 80, 1225)).position), 150, name='fuel outlet') if i % 2 == 0 else None

# ------------------------------------------------------------------ regulating linkage on both rows, actuators
def linkage(K):
    LY, LZ = -284, 968; sup = yz([(-292, 679), (-185, 679), (-185, 700), (-225, 720), (-262, 950, 20), (-262, 985, 18), (-306, 985, 18), (-306, 950, 20), (-292, 740)], -12, 12); sup = one((sup + Pos(0, LY, LZ) * ALX * Cylinder(30, 50)) - Pos(0, LY, LZ) * ALX * Cylinder(17.5, 200)); foot = box(-45, 45, -292, -185, 661, 679)
    fork = lever(118, 27, 14, 14, 17.3, 7); lim = lever(70, 26, 10, 10, 17.3, 5); lev = lever(150, 28, 16, 14, 17.3, 8)
    for b, f in enumerate(BANK):
        base = (lambda u: A(u) * Rot(30, 0, 0)) if b == 0 else (lambda u: A(u) * Rot(-20, 0, 0) * Rot(0, 0, 180)); so = [base(u) for u in (415, 1150, 1895)]
        K.add('regulating shaft support', sup, GREEN, so); K.add('support foot', foot, GREEN, so); K.bolts([q * Pos(x, -238 if x < 0 else -212, 679) for q in so for x in (-30, 30)], 16, 18, False, name='support foot')
        c = base(1155); K.add('regulating shaft', Pos(0, LY, LZ) * ALX * Cylinder(17, 1540), 'steel_painted_red' if 0 else 'steel_ground', c); K.add('shaft collar', Pos(0, LY, LZ) * ALX * (Cylinder(28, 16) - Cylinder(17.2, 99)), 'steel_painted_red', [base(u + s * 34) for u in (415, 1150, 1895) for s in (1, -1)])
        pl = [t for t in f]; sgx = 1; LV = Pos(66, LY, LZ) * Rot(0, 90, 0) * Rot(0, 0, 90) * Rot(0, 0, 0)
        up = [t * Pos(66, LY, LZ) * frame((0, 0, 0), (1, 0, 0), (0, -1, 0) if 0 else (0, 1, 0)) for t in pl]                                       # lever's Y goes up along the pump
        K.add('forked rack lever', fork, 'steel_bright', [q * Rot(0, 0, -8) for q in up]); K.add('limit lever', lim, 'steel_painted_red', [q * Pos(0, 0, s * 34) * Rot(0, 0, s * 25 - 8) for q in up for s in (1, -1)]); K.add('limit screw', hex_bolt(10, 46), 'steel_zinc', [q * Pos(0, 0, s * 34) * Rot(0, 0, s * 25 - 8) * Pos(-20, 68, 0) * Rot(0, -90, 0) for q in up for s in (1, -1)], 'engine', 'fixed', True)
        K.add('torsion spring', Compound([Pos(0, 0, 3 + 7.2 * i) * Rot(5, 0, 0) * Torus(24, 3) for i in range(7)] + [Pos(24, 0, 25) * Cylinder(2.5, 50)]), 'steel_black', [t * Pos(66 + s, LY, LZ) * ALX for t in pl for s in (44, -94)]); K.add('spring collar', Pos(0, LY, LZ) * ALX * (Cylinder(30, 14) - Cylinder(17.2, 99)), 'steel_painted_red', [t * Pos(66 + s, 0, 0) for t in pl for s in (104, -104)])
        lk = Rot(90, 0, 0) * (Cylinder(7, 60)); eye = (Cylinder(15, 14) - Cylinder(7, 40)) + Pos(0, -20, 0) * Rot(90, 0, 0) * Cylinder(8, 24); K.add('rack end fork', Pos(66, -228, 1073) * box(-18, 18, -26, 14, -16, 16) - Pos(66, -240, 1073) * box(-8, 8, -20, 20, -30, 30), 'steel_bright', pl); K.add('rack link pin', Pos(66, -246, 1080) * ALX * Cylinder(6.8, 52), 'steel_ground', pl); K.add('split pin', Pos(66 + 23, -246, 1080) * Cylinder(1.8, 22), 'steel_zinc', pl, 'engine', 'fixed', True)
    # four actuators on the wheel case inside the V, each with lever, limit plate, link rod with two rod ends to the shafts
    for i, v in enumerate((330, 130, -330, -520)):
        a = A(190 - 40 * (i % 2), v, 742); K.add('fuel pump actuator', soft(box(-105, 105, -72, 72, 14, 200), 8), 'steel_painted_grey', a); K.add('actuator lid', soft(box(-98, 98, -65, 65, 200, 222), 6), 'steel_painted_black', a); K.add('actuator foot', plate(250, 170, 14, 8), 'steel_bright', a); K.bolts([a * Pos(sx * 112, sy * 70, 14) for sx in (1, -1) for sy in (1, -1)], 12, 14, False, name='actuator'); cap(K, [a * Pos(sx * 84, sy * 52, 222) for sx in (1, -1) for sy in (1, -1)], 6, 22, 'actuator lid', 'steel_zinc')
        K.add('actuator spindle', ALX * cyl(14, 100, 175), 'steel_ground', a * Pos(0, 0, 120)); K.add('actuator lever', lever(105, 26, 13, 14, 14.2, 7), 'steel_bright', a * Pos(150, 0, 120) * frame((0, 0, 0), (1, 0, 0), (0, 1, 0)) * Rot(0, 0, 12 if v > 0 else -12)); K.add('actuator limit plate', yz([(-60, 0), (60, 0), (60, 60), (30, 95), (-30, 95), (-60, 60)], 0, 10) - Pos(0, 0, 110) * ALX * Cylinder(34, 99), 'steel_painted_red', a * Pos(118, 0, 14))
        K.junction(tuple((a * Pos(-105, 0, 150)).position), (-1, 0, 0), 70, 60, 45, name='actuator', cables=1, length=40); q = (a * Pos(-125, 0, 80)).position; wire(K, [tuple(q), (q.X, q.Y, q.Z - 45), (q.X - 80, q.Y + 60, 750 + Z0), (GX - 60, Y0 + 640, 750 + Z0), (GX - 60, Y0 + 700, 640 + Z0)], 12, 'actuator', r=30)
        sgn = 1 if v > 0 else -1; bank = 1 if v > 0 else 0; s = A(150 + 40 * (i % 2) + 150 - 40 * (i % 2) * 2) ; tip = (a * Pos(150, -sgn * -22, 120 + 103)).position; tgt = (A() * (Rot(30, 0, 0) if bank == 0 else Rot(-20, 0, 0) * Rot(0, 0, 180)) * Pos(0, LY, LZ)).position; e = Vector(tip.X, tgt.Y - sgn * 10, tgt.Z + 125)
        K.add('link rod', bar(tuple(tip), tuple(e), 9), 'steel_bright'); K.add('rod end', ALX * (Cylinder(19, 18)), 'steel_zinc', [Pos(*tip), Pos(*e)]); K.add('rod end lock nut', hex_nut(18, 12), 'steel_zinc', [frame(tuple(p + (r - p).normalized() * 34), tuple(r - p)) for p, r in ((tip, e), (e, tip))], 'engine', 'fixed', True)
        K.add('regulating shaft lever', lever(125, 28, 14, 14, 17.3, 8), 'steel_bright', Pos(tip.X, tgt.Y, tgt.Z) * frame((0, 0, 0), (1, 0, 0), (0, 1, 0)) * Rot(0, 0, 4 * sgn)); K.add('regulating shaft end', ALX * cyl(17, tip.X - 30, GX + 420), 'steel_ground', Pos(0, tgt.Y, tgt.Z))

# ------------------------------------------------------------------ servo oil pumps, their hoses, the distributor block, suction pipe
@memo
def BOSS(): return tube(30, 44, -14, 29.4) - Pos(0, 0, -62) * ALX * Cylinder(70.1, 200)
@memo
def SADDLE(): return cyl(52, -26, 1) - Pos(0, 0, -162) * ALX * Cylinder(160.1, 400)
@memo
def SOCK(): return cyl(22, -20, 0) - Pos(0, 0, -176) * ALX * Cylinder(168.1, 400)
def servo(K):
    at = [frame(P3(-816, v, w), (-1, 0, 0), (0, 1, 0)) for v, w in SP]; roll = (20, -15, 35, -30, 10, -50)                     # z away from the case, x toward the engine, y down-up
    at = [frame(P3(-816, v, w), (-1, 0, 0), (0, -1, 0)) for v, w in SP]; c4 = [(sx * 150, sy * 150) for sx in (1, -1) for sy in (1, -1)]
    K.add('servo pump adapter', soft(plate(390, 390, 34, 70, window=(1, 1, 0) if 0 else None) - cyl(60, -5, 90), 5, lambda s: s.faces().sort_by(Axis.Z)[-1].edges()), 'steel_black', at); K.bolts([q * Pos(x, y, 34) for q in at for x, y in c4], 24, 34, False, mat='steel_black', name='servo pump adapter')
    body = rev([(55, 34), (176, 34), (176, 62), (160, 72), (160, 300), (168, 306), (168, 440), (160, 452), (45, 452), (45, 380), (60, 340), (60, 90), (55, 80)]); K.add('servo pump body', body, 'cast_iron', at); K.add('servo pump end cover', soft(disc(150, 26, 34), 4), 'steel_black', [q * Pos(0, 0, 452) for q in at]); cap(K, [q * k * Pos(0, 0, 478) for q in at for k in ring(8, 128)], 14, 60, 'servo pump end cover')
    K.add('pump tie bolt', cyl(10, 60, 306) + Pos(0, 0, 62) * hex_nut(20, 16) + cyl(10, 60, 80), 'steel_zinc', [q * k for q in at for k in ring(4, 176, 45)]); K.add('swash barrel', cutall(rev([(32, 110), (58, 110), (58, 330), (32, 330)]), [q * cyl(9.1, 118, 400) for q in ring(7, 45)]), 'steel_ground', at); K.add('servo pump shaft', cyl(31.9, 44.5, 402), 'steel_ground', at); K.add('pump shaft bearing', tube(32, 59.8, 68, 92), 'steel_bright', at); K.add('pump shaft bearing', tube(32, 45, 384, 402), 'steel_bright', at)
    K.add('servo pump piston', cyl(9, 120, 325), 'bronze', [q * k for q in at for k in ring(7, 45)])
    # regulating valve block on the back shoulder with its solenoid, sight tube, sensor, yellow plugs
    B = [q * Rot(0, 0, r) * Pos(0, 160, 370) * Rot(-90, 0, 0) for q, r in zip(at, (0, 0, 0, 0, 0, 0))]; B = [q * Rot(0, 0, r) * frame((0, 160, 372), (0, 1, 0), (1, 0, 0)) for q, r in zip(at, (60, 60, -60, -60, 160, 200))]
    K.add('pump regulating block', soft(box(-58, 58, -46, 46, -12, 78), 5) - Pos(0, 0, -160) * Rot(90, 0, 0) * Cylinder(168.2, 400), 'steel_black', B); cap(K, [b * Pos(x, y, 78) for b in B for x in (-44, 44) for y in (-32, 32)], 10, 90, 'regulating block'); K.add('regulating solenoid', cyl(24, 58, 130) + Pos(0, 0, 0) * cyl(16, 130, 142), 'steel_painted_black', [b * Pos(0, 0, 38) * ALX for b in B]); K.add('regulating pilot screw', cyl(10, 58, 96) + Pos(0, 0, 70) * hex_nut(20, 10), 'steel_zinc', [b * Pos(0, 0, 38) * Rot(0, -90, 0) for b in B]); K.add('yellow transport plug', rev([(0, 0), (15, 0), (15, 16), (11, 20), (0, 20)]), 'steel_painted_yellow', [b * Pos(x, y, 78) for b in B for x, y in ((-12, 22), (18, -20))]); K.add('solenoid plug', soft(box(-16, 16, -16, 16, 0, 28), 3), 'steel_painted_black', [b * Pos(95, 0, 60) for b in B])
    K.add('pump data plate', plate(90, 50, 1.5, 3), 'plate_brass', [q * Rot(0, 0, r) * frame((0, -160, 190), (0, -1, 0), (0, 0, 1)) for q, r in zip(at, (120, 200, 160, 200, -20, 30))]); K.add('oval inspection cover', extrude(SlotOverall(120, 60), 14), 'steel_black', [q * Rot(0, 0, r) * frame((0, -161, 190), (0, -1, 0), (0, 0, 1)) for q, r in zip(at, (-60, 90, 0, 90, 150, 170))])
    # distributor block over the wheel case, on a stand with a round hole
    BU, BW = -640, 1060; K.add('servo oil distributor block', soft(box(-125, 125, -810, 510, 0, 236), 6), 'steel_turned', A(BU, 0, BW)); st = yz([(-700, 0), (400, 0), (470, 298), (-770, 298)], -12, 12) - Pos(0, -430, 150) * ALX * Cylinder(85, 99) - Pos(0, 130, 150) * ALX * Cylinder(85, 99); K.add('block stand plate', st, GREEN, [A(BU + s * 95, 0, 762) for s in (1, -1)])
    K.add('block stand foot', plate(290, 1200, 20, 10), GREEN, A(BU, -150, 742)); K.add('block stand end', box(-83, 83, -10, 10, 0, 298), GREEN, [A(BU, v, 762) for v in (-690, -150, 390)]); K.bolts([A(BU + x, v, 762) for x in (-125, 125) for v in (-660, -400, -150, 100, 360)], 24, 20, False, name='block stand'); cap(K, [A(BU + x, v, BW + 236) for x in (-90, 90) for v in (-760, -560, -310, -80, 140, 260, 460)], 24, 260, 'distributor block', 'steel_black')
    K.add('block bore plug', cyl(34, 0, 10) + Pos(0, 0, 10) * hex_nut(30, 20) + cyl(15, 0, 28), 'steel_bright', [frame(P3(BU, v, BW + z), (0, s, 0)) for v, s in ((-810, -1), (510, 1)) for z in (70, 166)])
    hosed = 62; res = {0: (330, 60), 1: (220, 176), 2: (-400, 176), 3: (-560, 60), 4: (-720, 176), 5: (440, 176)}; F0, F1 = [], []; pu = -816 - 250     # where each hose lands on the block (v, height)
    ANG = {0: 82, 1: 100, 2: 80, 3: 120, 4: 155, 5: 25}; VIA = {0: [(-1010, 530, 660)], 1: [], 2: [], 3: [(-1010, -610, 640)], 4: [(-1000, -760, 760), (-1120, -885, 190), (-1110, -800, -270)], 5: [(-1000, 640, 800), (-1120, 875, 190), (-1110, 790, -280)]}
    for i, (v, w) in enumerate(SP):
        pv, pz = res[i]; F0.append(frame(P3(BU - 125, pv, BW + pz), (-1, 0, 0), (0, 1, 0))); dv, dw = math.cos(math.radians(ANG[i])), math.sin(math.radians(ANG[i])); F1.append(frame(P3(pu, v + dv * 162, w + dw * 162), (0, dv, dw), (1, 0, 0)))
        st_, en = P3(BU - 171, pv, BW + pz), P3(pu, v + dv * 208, w + dw * 208); via = [P3(*q) for q in VIA[i]] or [P3(-1010, (pv + v) / 2, BW + pz - 60)]; hw = bhose(K, [st_, *via, en], hosed, 'servo oil', (-1, 0, 0), (0, -dv, -dw))
        if i in (3, 4, 5, 0): c = min((hw @ (.02 * k) for k in range(20, 80)), key=lambda c: abs(c.Z - Z0 - (560 if i in (0, 3) else 330)) + (1e4 if abs(c.Y - Y0) > 800 else 0)); k = min(range(101), key=lambda k: (hw @ (.01 * k) - c).length); K.clamp(c, hw % (.01 * k), hosed, (1, 0, 0), GX - 816 - c.X, name='servo hose')
        K.add('hose saddle', SADDLE(), 'steel_black', F1[-1])
        # drain hose of the pump body back into the case
        aa = math.radians(ANG[i] + (75 if v > 0 else -75) * (1 if w > -100 else -1)); sv, sw = math.cos(aa), math.sin(aa); a = P3(-1160, v + sv * 176, w + sw * 176); b = P3(-846, v + sv * 262, w + sw * 262); those(K, [a, P3(-1130, v + sv * 285, w + sw * 285), b], 30, 'pump drain', (0, sv, sw), (1, 0, 0)); K.add('drain elbow boss', cyl(26, -30, -27), 'steel_black', frame(P3(-846, v + sv * 262, w + sw * 262), (-1, 0, 0))); K.add('drain socket', SOCK(), 'steel_black', frame(a, (0, sv, sw)))
    saeflange(K, F0 + F1, hosed, 'servo hose')
    # pipe up to the servo oil rail, two of them for the two halves
    for s, (xe, ye) in zip((-1, 1), RISE['servo']):
        ue, ve = xe - GX, ye - Y0; v0 = ve if s < 0 else ve - 200; K.add('servo riser flange', soft(plate(150, 150, 34, 18), 4), 'steel_black', A(BU, v0, BW + 236)); cap(K, [A(BU + x, v0 + y, BW + 270) for x in (-54, 54) for y in (-54, 54)], 20, 70, 'servo riser', 'steel_bright')
        pts = [P3(BU, v0, BW + 270), P3(BU, v0, 1720), P3(ue, v0, 1720), (xe, ye, 6880)] if s < 0 else [P3(BU, v0, BW + 270), P3(BU, v0, 1975), P3(ue, v0, 1975), P3(ue, v0, 2230), P3(ue, ve, 2480), (xe, ye, 6880)]
        K.pipe(pts, 89, SG, 150, name='servo riser', ends=(False, False)); port(K, pts[-1], (0, 0, 1), 89, 'servo riser', bolted=True)
    for x, y in RISE['servo']: K.clamp((x, y, RZ_), (0, 0, 1), 89, (0, 1, 0), 70, name='servo riser')
    # suction: distributing pipe up the middle of the end face, a U pipe into the back of each pump
    DU = -1240; top, bot = 760, -905; K.pipe([P3(DU, 0, top - 15.6), P3(DU, 0, bot), P3(DU, -230, bot - 60 if 0 else bot), P3(-700, -230, bot)], 140, GREEN if 0 else SG, 140, name='servo suction', ends=(False, True)); K.flange(P3(DU, 0, top), (0, 0, 1), 140, mat=SG, name='suction top', blank=True); K.clamp(P3(DU, 0, 420), (0, 0, 1), 140, (1, 0, 0), 424, name='servo suction'); K.clamp(P3(DU, 0, -420), (0, 0, 1), 140, (1, 0, 0), 424, name='servo suction')
    ends = []
    for i, (v, w) in enumerate(SP):
        zc = w + {0: 60, 1: -60, 2: 40, 3: -60, 4: 40, 5: -60}[i]; sg = 1 if v > 0 else -1; a0 = P3(-1300, v, w); b0 = P3(DU - 66, 0, zc); K.add('pump suction neck', tube(30, 44, 0, 8.4), 'steel_black', frame(P3(-1294, v, w), (-1, 0, 0))); K.add('suction boss', BOSS(), SG, frame(P3(DU - 62, 0, zc), (-1, 0, 0), (0, 0, 1)))
        K.flange(P3(-1316, v, w), (1, 0, 0), 60, mat=SG, name='pump inlet'); K.flange(P3(-1345, 0, zc), (1, 0, 0), 60, mat=SG, name='pump inlet'); K.add('pump inlet pipe', pipe_solid([P3(-1330, v, w), P3(-1434, v, w), P3(-1434, 0, zc), P3(-1359, 0, zc)], 60, 50), SG)
        m = P3(-1434, v * .55, w + (zc - w) * .45); f = frame(m, (0, 0, 1)); K.add('flow sensor socket', hex_nut(30, 22) + cyl(15, -5, 20), 'brass', f * Pos(0, 0, 28)); K.add('flow sensor', cyl(17, 48, 120) + Pos(0, 0, 120) * cyl(11, 0, 22), 'steel_zinc', f); ends.append((tuple((f * Pos(0, 0, 140)).position), (0, 0, 1), i))
    # thin pilot hoses from the regulating blocks up to the distributor block
    PV = {0: 262, 1: 150, 2: -480, 3: -625, 4: -785, 5: 375}
    for i, b in enumerate(B):
        a = b * Pos(-38, 0, 78); t = (b * Pos(-38, 0, 79)).position - a.position; v, w = SP[i]; o = 1 if v > 0 else -1; p0 = a * Pos(0, 0, 14); e = P3(BU - 139, PV[i], BW + 118); K.add('pilot hose socket', hex_nut(17, 14), 'steel_zinc', [a, frame(P3(BU - 125, PV[i], BW + 118), (-1, 0, 0))], 'engine', 'fixed', True)
        via = {0: [P3(-1190, 560, 600)], 1: [P3(-1130, 330, 960)], 2: [P3(-1130, -350, 960)], 3: [P3(-1190, -575, 640)], 4: [P3(-1240, -560, 130), P3(-1200, -720, 720)], 5: [P3(-1240, 560, 130), P3(-1200, 600, 720)]}[i]; those(K, [tuple(p0.position), *via, e], 17, 'servo pilot', tuple(t), (1, 0, 0))
    # pressure transmitters on the distributor block, with cables to the boxes' upper glands
    for j, v in enumerate((330, 430, -560, -660)):
        q = A(BU + 30, v, BW + 236); K.add('pressure transmitter', hex_nut(27, 18) + cyl(10, -4, 40) + cyl(20, 34, 96) + cyl(12, 96, 118), 'stainless', q); g = P3(-860, (300 if v > 0 else -300) + (60 if j % 2 else -60), 310); sg = 1 if v > 0 else -1
        wire(K, [tuple((q * Pos(0, 0, 118)).position), tuple((q * Pos(0, 0, 200)).position), P3(BU - 170, v + 30 * sg, BW + 200), P3(-800 - 24 * j, (v + g[1] - Y0) / 2 + 40 * sg, 700), (g[0] - 10, g[1], g[2] + 100), g], 9, 'transmitter', ('plate_white', 'cable')[j % 2], t0=(0, 0, 1), t1=(0, 0, -1))
    # cables of flow sensors and regulating solenoids hang to the two terminal boxes on the case, each ends in a gland
    for i, b in enumerate(B): d = (b * Pos(95, 0, 88)).position; e = (b * Pos(95, 0, 89)).position; ends.append((tuple(d), tuple(e - d), i + 6))
    BX = {1: (300, 205), 0: (-300, 205)}
    for k, (bv, bw) in BX.items():
        q = frame(P3(-816, bv, bw), (-1, 0, 0), (0, -1, 0)); K.add('servo pump terminal box', soft(box(-120, 120, -75, 75, 0, 82), 8), 'steel_painted_grey', q); K.add('terminal box lid', soft(plate(244, 154, 9, 8), 2), 'steel_painted_grey', q * Pos(0, 0, 84)); K.add('terminal box seal', plate(232, 142, 3, 6), 'rubber', q * Pos(0, 0, 81.5)); cap(K, [q * Pos(a * 108, c * 63, 93) for a in (1, -1) for c in (1, -1)], 6, 16, 'terminal box', 'steel_zinc')
        mine = [e for e in ends if (e[0][1] - Y0 > 0) == (bv > 0)]
        for j, (a, t, i) in enumerate(mine):
            g = P3(-816 - 26 - 30 * (j % 2), bv - 90 + 180 * j / max(1, len(mine) - 1), bw - 75); K.add('cable gland', hex_nut(18, 12) + tube(7, 13, 12, 24), 'brass', frame(g, (0, 0, -1)), 'engine', 'fixed', True); e = (g[0], g[1], g[2] - 20); mid = Vector(*a) * .45 + Vector(*e) * .55 + Vector(-20 - 12 * j, 25 * (-1) ** j, -190 - 35 * (j % 3)); a2 = Vector(*a) + Vector(*t) * 75
            wire(K, [a, tuple(a2), tuple(mid), (e[0] - 14, e[1], e[2] - 90), e], 9 + j % 3, 'servo pump', ('plate_white', 'cable', 'steel_painted_grey')[j % 3], t0=t, t1=(0, 0, 1))
        for x in (-60, 60): K.add('cable gland', hex_nut(24, 14) + tube(9, 16, 14, 28), 'brass', frame(P3(-860, bv + x, bw + 75), (0, 0, 1)), 'engine', 'fixed', True)
    K.add('servo end round cover', soft(disc(215, 20), 3), GREEN, frame(P3(-816, 0, 0), (-1, 0, 0))); cap(K, [frame(P3(-836, 0, 0), (-1, 0, 0)) * q for q in ring(12, 198)], 14, 50, 'servo end cover'); K.add('case dowel', cyl(12, 0, 14), 'steel_bright', [frame(P3(-816, v, w), (-1, 0, 0)) for v, w in ((-420, 280), (440, -230), (-440, -230), (440, 280), (0, 640), (0, -640))])

# ------------------------------------------------------------------ console on the engine's frame, foundation bolts, landing frame of the wheel case
def console(K):
    z1 = Z0 - 780; zt = z1 - 40; t = plate(1520, abs(wall_y(zt) - (Y0 - 90)), 40, 12); K.add('console top plate', t, SG, Pos(GX + 1275, (wall_y(zt) + Y0 - 90) / 2, zt)); yo = Y0 - 60
    zb = zt - 720; yg = yo + 101; g = [(yg, zt), (wall_y(zt) - 2, zt), (wall_y(zb) - 2, zb), (wall_y(zb) - 90, zb, 20), (wall_y(zb) - 170, zt - 330, 260), (yg, zt - 170, 30)]; s = yz(g, -12, 12) - Pos(0, wall_y(zt) - 280, zt - 230) * ALX * Cylinder(90, 99); K.add('console gusset', s, SG, [Pos(GX + u, 0, 0) for u in (560, 820, 1720, 1990)])
    K.add('console front plate', Rot(90, 0, 0) * xy([(-730, 0), (730, 0), (730, -420), (540, -420, 20), (380, -190, 120), (-380, -190, 120), (-540, -420, 20), (-730, -420)], 16), SG, Pos(GX + 1275, yo + 100, zt)); K.add('console weld', bead([(0, 0, 0), (0, wall_y(zt) - yg - 20, 0)], 7), 'steel_painted_green', [Pos(GX + u + s * 13, yg + 10, zt - 2) for u in (560, 820, 1720, 1990) for s in (1, -1)])
    ft = [(u + x, y) for u in (690, 1855) for x in (-80, 80) for y in (-20, 200, 400)]; K.add('packing piece', plate(60, 60, 15, 4, [(0, 0, 38)]), 'steel_bright', [A(u, v, -780) for u, v in ft]); K.add('distance sleeve', tube(19, 32, -120, 0), 'steel_bright', [A(u, v, -820) for u, v in ft]); K.add('foundation bolt M36', hex_bolt(36, 230), 'steel_bright', [frame(P3(u, v, -940), (0, 0, -1)) for u, v in ft], 'engine', 'fixed', True); K.add('foundation washer 36', washer(36), 'steel_bright', [frame(P3(u, v, -940), (0, 0, -1)) for u, v in ft], 'engine', 'fixed', True)
    # landing frame between the leaning engine wall and the unit's flange at y -1680
    zl, zh = Z0 - 1385, 4400; side = yz([(-1680, zl), (wall_y(zl), zl), (wall_y(zh), zh), (-1680, zh)], -15, 15); K.add('landing frame side', side, SG, [Pos(GX + u, 0, 0) for u in (-405, 395)] + []); K.add('landing frame plate', box(-420, 410, -1680, wall_y(zh) - 1, zh - 30, zh), SG, Pos(GX, 0, 0)); K.add('landing frame plate', box(-420, 410, -1680, wall_y(zl) - 1, zl, zl + 30), SG, Pos(GX, 0, 0)); K.add('landing frame end', yz([(-1680, zh - 300), (wall_y(zh - 300), zh - 300), (wall_y(zh), zh), (-1680, zh)], -12, 12), SG, Pos(GX - 800, 0, 0))

# ------------------------------------------------------------------ automatic filter on its tray, control oil pumps
def filt(K):
    zf = FLOOR; yc = -2380; F = Pos(FX, yc, zf); I = 'cast_painted_cream'
    tray = box(-680, 760, -560, 460, 0, 12) + box(-680, 760, -560, -548, 0, 120) + box(-680, 760, 448, 460, 0, 120) + box(-680, -668, -560, 460, 0, 120) + box(748, 760, -560, 460, 0, 120); K.add('drip tray', tray, SG, F); beam = yz([(-60, 0), (60, 0), (60, 14), (7, 14), (7, 166), (60, 166), (60, 180), (-60, 180), (-60, 166), (-7, 166), (-7, 14), (-60, 14)], -1650, 1500); K.add('tray beam', beam, SG, [F * Pos(0, y, -180) for y in (-460, 90)]); K.add('tray beam', beam & box(-1345, 2000, -99, 99, -9, 999), SG, F * Pos(0, 400, -180)); [K.add('cross beam', Rot(0, 0, 90) * yz([(-50, 0), (50, 0), (50, 10), (6, 10), (6, 130), (50, 130), (50, 140), (-50, 140), (-50, 130), (-6, 130), (-6, 10), (-50, 10)], a, b), SG, [F * Pos(x, 0, -160) for x in (-1280, -560, 0, 600, 1300)]) for a, b in ((-453, 83), (97, 393))]
    K.add('beam bracket', Pos(0, 0, 0) * yz([(-2905, zf - 330), (-2905, zf - 181), (wall_y(zf - 181), zf - 181), (wall_y(zf - 900), zf - 900), (wall_y(zf - 900) - 80, zf - 900)], -10, 10) - Pos(0, -1790, zf - 400) * ALX * Cylinder(105, 99) - Pos(0, -2240, zf - 330) * ALX * Cylinder(65, 99), SG, [Pos(FX + x, 0, 0) for x in (-1325, 0, 1450)]); K.bolts([F * Pos(x, y + s * 35, 12) for x in (-600, -150, 300, 700) for y in (-460, 400) for s in (1, -1)], 16, 26, True, name='tray')
    bowl = rev([(0, 250), (150, 250), (170, 262), (250, 330), (430, 560), (445, 600), (445, 720), (480, 720), (480, 752), (430, 752), (430, 730), (420, 600), (235, 352), (150, 285), (0, 280)]); OUT = rev([(0, 250), (150, 250), (170, 262), (250, 330), (430, 560), (445, 600), (445, 720), (480, 720), (480, 752), (0, 752)]); NK = ((-140, 640, 'filter outlet'), (60, 430, 'filter inlet')); XF = -520
    bowl = cutall(bowl, [Pos(-300, yy, zz) * ALX * Cylinder(62, 500) for yy, zz, nm in NK] + [Pos(-60, -240, 330) * Rot(90, 0, 0) * Cylinder(26, 180)]); K.add('filter bowl', one(bowl), I, F); K.add('filter leg', one(rev([(30, 12), (75, 12), (75, 30), (42, 40), (42, 460), (30, 460)]) - Pos(-280, 0, 0) * OUT), I, [F * q for q in ring(3, 280, 30)]); K.bolts([F * q * k * Pos(0, 0, 30) for q in ring(3, 280, 30) for k in ring(3, 58, 60)], 14, 30, True, name='filter leg')
    K.add('filter deck', disc(480, 34, 0, [(300 * math.cos(math.radians(60 * i)), 300 * math.sin(math.radians(60 * i)), 180) for i in range(6)]), I, F * Pos(0, 0, 755)); K.add('filter deck joint', disc(478, 3, 432), 'gasket', F * Pos(0, 0, 752)); K.bolts([F * q * Pos(0, 0, 789) for q in ring(24, 457, 5)], 20, 69, True, name='filter deck')
    pot = rev([(90, 0), (142, 0), (142, 24), (128, 34), (124, 400), (112, 440), (60, 470), (30, 474), (0, 474), (0, 462), (55, 458), (102, 432), (113, 398), (117, 40), (90, 30)]); P = [F * q * Pos(0, 0, 789) for q in ring(6, 300)]; K.add('filter pot', pot, I, P); K.bolts([p * q * Pos(0, 0, 24) for p in P for q in ring(6, 128, 15)], 12, 40, False, name='filter pot'); K.add('pot lifting lug', (Pos(0, 0, 0) * box(-30, 30, -9, 9, 0, 55) - Pos(0, 0, 32) * Rot(90, 0, 0) * Cylinder(13, 60)), I, [p * Pos(0, 0, 470) * Rot(0, 0, 25 * i) for i, p in enumerate(P)]); K.add('vent screw', hex_bolt(12, 18), 'brass', [p * Pos(60, 0, 468) for p in P], 'engine', 'fixed', True)
    can = tube(20, 24, 48, 436); K.add('filter candle', can, 'steel_bright', [p * q for p in P for q in ring(5, 62)] + [p * Pos() for p in P]); K.add('candle plate', disc(112, 10, 0), 'steel_bright', [p * Pos(0, 0, 38.2) for p in P])
    K.add('filter motor flange', rev([(0, 0), (90, 0), (90, 20), (62, 30), (62, 420), (85, 430), (85, 446), (0, 446)]), I, F * Pos(0, 0, 789)); motor(K, F * Pos(0, 0, 1235), 78, 230, I, 'filter motor', feet=False)
    for yy, zz, nm in NK: K.add(nm + ' neck', Pos(0, yy, zz) * ALX * tube(62, 70, XF + 15.5, -150) - OUT, I, F); K.flange((FX + XF, yc + yy, zf + zz), (-1, 0, 0), 140, mat=I, name=nm)
    # the outlet loops down in front of the tray's end, runs under the pump block before the console and joins the servo suction flange
    y7 = Y0 - 230; zq = Z0 - 905; ps = [(FX + XF - 15.5, yc - 140, zf + 640), (FX - 760, yc - 140, zf + 640), (FX - 760, yc - 140, 3650), (FX - 760, -2690, 3400), (FX - 760, -2690, zq), (FX - 1000, y7, zq), (GX - 696, y7, zq)]; K.pipe(ps, 140, SG, 130, name='servo supply', ends=(False, False), flanges=(.12, .62))
    for u in (630, 1300, 1900): K.clamp(P3(u, -230, -905), (1, 0, 0), 140, (0, 1, 0), 254, name='servo supply')
    zv = zf; pi = [(FX + XF - 15.5, yc + 60, zf + 430), (FX - 760, yc + 60, zf + 430), (FX - 760, -1800, zf + 430), (FX - 760, -1800, zv + 236.5)]; K.add('filter supply pipe', pipe_solid(pi, 140, 130, 8), SG); K.add('filter supply pipe', tube(62, 70, 3714, zv - 236.5), SG, Pos(FX - 760, -1800, 0)); port(K, (FX - 760, -1800, 3700), (0, 0, -1), 140, 'filter supply'); K.valve((FX - 760, -1800, zv), (0, 0, 1), 140, (1, 0, 0), name='filter stop')
    K.add('tray drain pipe', cyl(30, -216, 0) - cyl(26, -300, 9), SG, F * Pos(650, -240, 0)); port(K, (FX + 650, yc - 240, 3760), (0, 0, -1), 60, 'tray drain'); K.add('tray strainer', disc(60, 5, 0, [(20 * i, 20 * j, 11) for i in (-2, -1, 0, 1, 2) for j in (-2, -1, 0, 1, 2) if i * i + j * j < 6]), 'stainless', F * Pos(650, -240, 12))
    # dirt chamber and flush pump across the front foot of the filter
    K.add('flushing chamber', Rot(0, 90, 0) * (Cylinder(75, 420) + Pos(0, 0, 215) * Cylinder(95, 24) + Pos(0, 0, -215) * Cylinder(95, 24)), I, F * Pos(-60, -430, 160)); K.bolts([F * Pos(-60 + s * 227, -430, 160) * Rot(0, s * 90, 0) * q for s in (1, -1) for q in ring(8, 82)], 12, 24, True, name='flushing chamber'); K.add('chamber cradle', box(-20, 20, -70, 70, 12, 110) - Pos(0, 0, 160) * ALX * Cylinder(74.9, 99), SG, [F * Pos(x, -430, 0) for x in (-180, 60)]); motor(K, F * Pos(185, -430, 160) * Rot(0, 90, 0), 70, 210, I, 'flushing pump motor', feet=False)
    K.add('flushing pipe', pipe_solid([(-60, -430, 222), (-60, -430, 330), (-60, -300, 330), (-60, -160, 330)], 60, 50, 4) - OUT - Pos(-60, -430, 160) * ALX * Cylinder(75, 420), I, F); K.gauge((FX - 330, yc - 470, zf + 560), (0, -1, 0), 100, name='filter pressure', pipe_to=[(FX - 330, yc - 380, zf + 380), (FX - 230, yc - 160, zf + 380)]); K.plate((FX, yc - 447, zf + 655), (0, -1, 0), 150, 90, name='filter')
    K.add('level switch', cyl(26, 0, 130) + Pos(0, 0, 130) * Box(60, 60, 50), 'steel_painted_grey', F * Pos(640, -480, 12)); wire(K, [tuple((F * Pos(640, -480, 160)).position), tuple((F * Pos(660, -480, 260)).position), (15840, -2700, 4070), (15820, -2250, 4030), (15600, -1936, 4042), (15440, -1936, FLOOR + 62)], 11, 'level switch', r=50, t1=(-1, 0, 0))
def motor(K, at, r, l, mat, name, feet=True, fins=28, z0=None):
    """Electric motor along +Z from its flange: finned body, end shields, fan cowl with slots, terminal box, feet, eye bolt."""
    q = r * .2; fin = Compound([Cylinder(r, l * .62) - Cylinder(q + .1, l * 2)] + [Rot(0, 0, 360 * i / fins) * Pos(r * 1.05, 0, 0) * Box(r * .2, max(2.5, r * .035), l * .6) for i in range(fins)]); K.add(name + ' body', fin, mat, at * Pos(0, 0, l * .43)); K.add(name + ' end shield', rev([(q + .1, 0), (r * 1.12, 0), (r * 1.12, l * .07), (r * 1.02, l * .12), (q + .1, l * .12)]), mat, at)
    K.add(name + ' fan cowl', rev([(r * 1.148, l * .70), (r * 1.19, l * .70), (r * 1.19, l * .97), (r * 1.05, l), (0, l), (0, l - 4), (r * 1.02, l - 4), (r * 1.148, l * .96)]) - Compound([Rot(0, 0, 45 * i) * Pos(r * .6, 0, l) * Box(r * .55, r * .12, 30) for i in range(8)]), mat, at); K.add(name + ' fan', Compound([Cylinder(r * .3, l * .1) - Cylinder(q + .1, l)] + [Rot(0, 0, 60 * i) * Pos(r * .62, 0, 0) * Box(r * .7, 5, l * .1) for i in range(6)]), 'steel_painted_black', at * Pos(0, 0, l * .86)); K.add(name + ' shaft', cyl(r * .2, l * .1 if z0 is None else z0, l * .92), 'steel_ground', at)
    cap(K, [at * q * Pos(0, 0, l * .12) for q in ring(4, r * .9, 45)], 8, 30, name, 'steel_zinc'); K.add(name + ' terminal box', soft(box(-r * .5, r * .5, r * 1.0, r * 1.62, l * .28, l * .62), 5), mat, at); K.add(name + ' cable gland', hex_nut(20, 14) + cyl(10, 0, 26), 'brass', at * Pos(0, r * 1.3, l * .28) * Rot(180, 0, 0)); K.add(name + ' plate', plate(r * .7, r * .4, 1.5, 3), 'plate_brass', at * Rot(0, 0, 90) * frame((0, r * 1.15, l * .45), (0, 1, 0), (0, 0, 1)))
    if feet: K.add(name + ' foot', box(-r * 1.15, -r * .6, -r * 1.35, -r * .55, l * .2, l * .34) + box(r * .6, r * 1.15, -r * 1.35, -r * .55, l * .2, l * .34), mat, [at, at * Pos(0, 0, l * .34)]); K.bolts([at * Pos(s * r * 1.0, -r * .55, l * (.27 + .34 * k)) * Rot(-90, 0, 0) for s in (1, -1) for k in (0, 1)], 12, r * .8 + 12, True, name=name)
def control_pumps(K):
    zf = FLOOR + 12; x0 = 13840; Y = (-2870, -2560)
    for i, y in enumerate(Y): motor(K, Pos(x0, y + 60, zf + 300) * Rot(0, 90, 0) * Rot(0, 0, 90), 118, 420, 'steel_painted_grey', 'control oil pump motor', feet=False, z0=-30)
    b = Pos(x0 - 330, -2655, zf); T = 490; wall_ = cutall(box(284, 300, -360, 360, 40, T), [Pos(290, y + 2715, 300) * ALX * Cylinder(60, 99) for y in Y]); K.add('control pump trough', one(fuse([box(-10, 300, -360, 360, 40, 60), box(-10, 6, -360, 360, 40, T), wall_, box(-10, 300, 344, 360, 40, T)])), SG, b); K.add('trough stand', box(20, 60, -340, 395, -12, 40), SG, [b, b * Pos(200, 0, 0)])
    K.add('trough lid', soft(box(-20, 310, -370, 370, T, T + 16), 3) - cyl(21.4, 0, 999, 160, 65), SG, b); K.add('bow handle', bow(), SG, b * Pos(150, -80, T + 16)); K.add('trough front door', plate(320, 420, 8, 8), SG, b * Pos(145, -368, 275) * Rot(90, 0, 0)); K.add('trough front plate', box(-10, 300, -368, -360, 40, T), SG, b); K.add('bow handle', bow(), SG, b * Pos(145, -376, 275) * Rot(90, 0, 0)); cap(K, [b * Pos(145 + sx * 145, -376, 275 + sz) * Rot(90, 0, 0) for sx in (1, -1) for sz in (-190, -65, 65, 190)], 10, 16, 'trough door', 'steel_zinc')
    for y in Y:
        q = Pos(x0 - 46, y + 60, zf + 300); K.add('control oil pump', rev([(0, 0), (84, 0), (84, 14), (50, 20), (48, 180), (0, 180)]), 'cast_iron', q * Rot(0, -90, 0)); K.add('motor lantern', rev([(85, 0), (138, 0), (138, 12), (100, 18), (100, 30), (85, 30)]), 'cast_iron', Pos(x0 - 30, y + 60, zf + 300) * ALX); K.add('pump coupling', cyl(40, 0, 16) + tube(23.7, 40, 16, 42), 'steel_turned', q * ALX)
        cap(K, [q * Rot(0, -90, 0) * k * Pos(0, 0, 14) for k in ring(6, 72)], 10, 28, 'control oil pump', 'steel_bright'); cap(K, [Pos(x0 - 18, y + 60, zf + 300) * ALX * k for k in ring(6, 120, 30)], 12, 26, 'motor lantern', 'steel_bright')
        K.add('pump delivery nipple', cyl(16, 340, 360, 150, y + 2715), 'steel_turned', b); K.add('pump suction pipe', cyl(15, 100, 256, 150, y + 2715), 'steel_turned', b); K.add('suction strainer', cyl(34, 66, 104, 150, y + 2715), 'stainless', b)
    K.add('control oil distributor block', soft(box(60, 200, -210, 210, 360, 470), 5), 'steel_turned', b); K.add('distributor block leg', box(100, 170, 24, 36, 60, 360), SG, [b, b * Pos(0, -60, 0)]); K.add('retaining valve', hex_nut(30, 22) + cyl(12, 0, 60), 'steel_zinc', [b * Pos(60, y, z) * Rot(0, -90, 0) for y in (-160, -90, 0, 90, 160) for z in (386, 444)])
    K.add('motor support', box(-8, 8, -2955, -2350, 4004, 4214) - Compound([Pos(0, y + 60, zf + 300) * ALX * Cylinder(135.6, 99) for y in Y]), SG, Pos(x0 + 180, 0, 0)); K.add('motor support foot', box(-45, 45, -2965, -2235, 3990, 4004), SG, Pos(x0 + 180, 0, 0)); K.bolts([Pos(x0 + 180 + s_ * 28, y, 4004) for s_ in (1, -1) for y in (-2840 - 32, -2840 + 32, -2290 - 32, -2290 + 32)], 12, 28, True, name='motor support')
    # one pipe out through the lid, over the collector on three straps, up beside the fuel pipes, a tee, then one leg to each half of the rail
    xr, yr = x0 - 170, -2590; zt, zc = 5790, RZ_ + 95; (x1, y1), (x2, y2) = RISE['control']; top = ACC[1] + Z0; K.add('lid gland', tube(21.2, 40, 0, 14), 'steel_turned', b * Pos(160, 65, T + 16)); cap(K, [b * Pos(160, 65, T + 30) * k for k in ring(4, 31, 45)], 6, 16, 'lid gland', 'steel_bright')
    K.pipe([(xr, yr, zf + 470), (xr, yr, zt), (11990, yr, zt), (11990, yr, zc), (11990, y1, zc), (x2, y2, zc), (x2, y2, 6880)], 42, SG, 100, name='control oil riser', ends=(False, False)); K.pipe([(x1, y1, zc + 20), (x1, y1, 6880)], 42, SG, 100, name='control oil riser', ends=(False, False)); K.add('control oil tee', cutall(ALX * Cylinder(29, 90) + cyl(29, 0, 62), [ALX * Cylinder(21.1, 300), cyl(21.1, 0, 99)]), 'steel_turned', Pos(x1, y1, zc))
    for x, y in RISE['control']: port(K, (x, y, 6880), (0, 0, 1), 42, 'control oil riser', bolted=True)
    K.clamp((xr, yr, 5120), (0, 0, 1), 42, (-1, 0, 0), xr - GX - 2087, name='control oil riser'); [K.clamp((x, y1, zc), (1, 0, 0), 42, (0, 0, -1), 55, name='control oil riser') for x in (11797, 11360)]
    st = one((ALX * (Cylinder(118, 44) - Cylinder(110.1, 60))) & box(-30, 30, -150, 150, -92, 150)); st = fuse([st, box(-35, 35, -130, 60, 112, 126), box(-22, 22, -118, -64, -100, -91), box(-22, 22, 64, 118, -100, -91)]); K.add('collector strap', st, SG, [A(u, *ACC) for u in (1040, 1545, 1890)]); K.add('collector strap', box(-22, 22, -118, 118, -109, -100.2) , SG, [A(u, *ACC) for u in (1040, 1545, 1890)]); K.bolts([A(u, ACC[0] + q, ACC[1] - 109) * Rot(180, 0, 0) for u in (1040, 1545, 1890) for q in (-98, 98)], 12, 17, True, name='collector strap')
    for u in (1040, 1545, 1890): K.clamp((GX + u, yr, zt), (1, 0, 0), 42, (0, 0, -1), zt - top - 126, name='control oil riser')

# ------------------------------------------------------------------ local control panel, gauge board, copper lines
def panel(K):
    z0 = FLOOR + 560; x = 16428; dz = z0 - FLOOR - 14; y = -2560; w, h, d = 520, 1200, 330; C = 'steel_painted_cream'; f = Pos(x, y, z0) * Rot(90, 0, 0)                    # local x right, y up, z toward the man
    K.add('panel cabinet', soft(box(-w / 2, w / 2, 0, h, -d, -4) - box(-w / 2 + 3, w / 2 - 3, 3, h - 3, -d + 3, 20), 1), C, f); K.add('panel door', soft(plate(w, h, 22, 10), 4), C, f * Pos(0, h / 2, 0)); K.add('panel door seal', plate(w - 30, h - 30, 4, 8, window=(w - 60, h - 60, 5)), 'rubber', f * Pos(0, h / 2, -4)); K.add('panel hood', box(-w / 2 - 9, w / 2 + 9, h, h + 6, -d - 5, 45), C, f); K.add('panel hinge', cyl(9, 0, 70), 'steel_zinc', [f * Pos(-w / 2 - 6, q, 6) * Rot(-90, 0, 0) for q in (120, 560, 1010)]); K.add('panel latch', cyl(16, 0, 8) + box(-5, 5, -14, 14, 8, 14), 'steel_painted_black', [f * Pos(w / 2 - 28, q, 22) for q in (180, 600, 1020)])
    g = f * Pos(0, 0, 22)
    def dial(cx, cy, s, nm, a): K.add(nm + ' frame', soft(plate(s, s, 14, 4), 2) - cyl(s * .43, 6, 30), 'steel_painted_black', g * Pos(cx, cy, 0)); K.add(nm + ' dial', cyl(s * .42, 6, 9), 'dial', g * Pos(cx, cy, 0)); K.add(nm + ' pointer', Rot(0, 0, a) * box(-1.6, 1.6, -s * .1, s * .34, 10, 11.5) + cyl(5, 9, 13), 'steel_painted_red', g * Pos(cx, cy, 0)); K.add(nm + ' glass', cyl(s * .42, 13, 15), 'glass', g * Pos(cx, cy, 0)); K.add(nm + ' scale mark', box(-1.2, 1.2, s * .34, s * .4, 9, 10), 'steel_painted_black', [g * Pos(cx, cy, 0) * Rot(0, 0, 135 - 27 * i) for i in range(11)])
    dial(-150, 1040, 150, 'engine speed', 60); dial(-150, 660, 170, 'fuel quantity', -40); dial(-90, 270, 290, 'shaft speed', 0); cap(K, [g * Pos(-90 + a * 132, 270 + b * 132, 14) for a in (1, -1) for b in (1, -1)], 8, 20, 'dial frame', 'steel_zinc')
    for q in (1060, 960, 860): K.add('digital display', soft(box(-62, 62, -28, 28, 0, 12), 3), 'steel_painted_black', g * Pos(90, q, 0)); K.add('display window', box(-46, 46, -15, 15, 12, 13), 'plastic_red' if q == 860 else 'cable_blue', g * Pos(90, q, 0))
    K.add('rotary switch', cyl(26, 0, 8) + cyl(18, 8, 26) + box(-5, 5, -24, 24, 26, 38), 'steel_painted_black', [g * Pos(a, 860, 0) for a in (-210, -100)]); K.add('push button collar', tube(11, 16, 0, 8), 'steel_zinc', [g * Pos(a, b, 0) for a in (30, 75, 120, 165) for b in (760, 710, 660, 610)]); K.add('push button', cyl(10.8, 0, 13), 'plate_white', [g * Pos(a, b, 0) for a in (30, 75, 120) for b in (760, 710, 660, 610)]); K.add('green push button', cyl(10.8, 0, 13), 'steel_painted_green', [g * Pos(165, b, 0) for b in (760, 710)]); K.add('red push button', cyl(10.8, 0, 13), 'plastic_red', [g * Pos(165, b, 0) for b in (660, 610)]); K.add('signal lamp', rev([(0, 0), (13, 0), (13, 8), (10, 16), (0, 20)]), 'lamp', [g * Pos(a, 500, 0) for a in (-60, -10, 40)]); K.add('alarm lamp', rev([(0, 0), (13, 0), (13, 8), (10, 16), (0, 20)]), 'plastic_red', [g * Pos(a, 500, 0) for a in (90, 140, 190)]); K.add('emergency stop base', soft(box(-34, 34, -34, 34, 0, 10), 4), 'steel_painted_yellow', g * Pos(205, 330, 0)); K.add('emergency stop button', rev([(0, 10), (14, 10), (14, 26), (26, 30), (26, 40), (20, 46), (0, 47)]), 'plastic_red', g * Pos(205, 330, 0)); K.add('speed lever quadrant', tube(36, 56, 0, 10), 'steel_painted_black', g * Pos(190, 170, 0)); K.add('speed lever', box(-6, 6, 0, 95, 10, 20) + cyl(20, 0, 24) , 'steel_bright', g * Pos(190, 170, 0) * Rot(0, 0, 25)); K.add('speed lever knob', Sphere(17), 'steel_painted_black', g * Pos(190, 170, 0) * Rot(0, 0, 25) * Pos(0, 100, 15))
    K.plate(tuple((g * Pos(190, 1150, 0)).position), (0, -1, 0), 130, 40, name='panel'); K.add('panel back plate', box(-w / 2 + 25, w / 2 - 25, 25, h - 25, -d + 12, -d + 16), 'steel_zinc', f); K.add('terminal rail', box(-w / 2 + 50, w / 2 - 50, -6, 6, -d + 16, -d + 24), 'steel_zinc', [f * Pos(0, q, 0) for q in (170, 520, 860)]); K.add('terminal', box(-4, 4, -26, 26, -d + 20, -d + 66), 'plate_white', [f * Pos(-190 + 10 * i, q, 0) for q in (170, 520) for i in range(39)]); K.add('panel relay', box(-14, 14, -36, 36, -d + 22, -d + 100), 'steel_painted_grey', [f * Pos(-190 + 34 * i, 860, 0) for i in range(12)]); K.add('cable trunking', box(-w / 2 + 40, w / 2 - 40, -22, 22, -d + 16, -d + 76), 'steel_painted_grey', [f * Pos(0, q, 0) for q in (90, 345, 690, 1020)])
    # stand of angle iron behind panel and gauge board
    xs = (x + 232, x - 262, x - 775); K.add('panel post', box(-30, 30, -6, 0, -dz, 1240) + box(-30, -24, -60, 0, -dz, 1240), SG, [Pos(q, y + d + 60, z0) for q in xs]); K.add('panel cross rail', box(x - 805, x + 262, -8, 0, 0, 50), SG, [Pos(0, y + d + 54, z0 + q) for q in (60, 700, 1190)]); K.add('post foot', plate(150, 150, 14, 8), SG, [Pos(q, y + d + 40, z0 - dz - 14) for q in xs]); K.bolts([Pos(q + a * 55, y + d + 40 + b * 55, z0 - dz) for q in xs for a in (1, -1) for b in (1, -1)], 12, 14, False, name='post foot')
    K.add('cabinet stand-off', box(-20, 20, 0, 48, -20, 20), SG, [Pos(x + a, y + d - 2, z0 + b) for a in (-220, 220) for b in (85, 725)])
    # gauge board: seven white dials in two rows on navy, cocks under it, copper lines
    gx = x - 522; bz = z0 + 600; by = y + d + 34; K.add('gauge board', soft(plate(500, 600, 8, 8), 1.5), 'steel_painted_blue', Pos(gx, by, bz + 300) * Rot(90, 0, 0)); K.bolts([Pos(gx + a * 236, by - 8, bz + 300 + b * 280) * Rot(90, 0, 0) for a in (1, -1) for b in (1, -1)], 10, 14, True, name='gauge board')
    spots = [(-183 + 122 * i, 440) for i in range(4)] + [(-122 + 122 * i, 270) for i in range(3)]
    for i, (a, b) in enumerate(spots): K.add('white gauge case', rev([(0, 0), (50, 0), (57, 6), (57, 26), (54, 30), (50, 30), (50, 22), (0, 22)]), 'steel_bright', Pos(gx + a, by - 8, bz + b) * Rot(90, 0, 0)); K.add('white gauge dial', cyl(50, 22, 24), 'dial', Pos(gx + a, by - 8, bz + b) * Rot(90, 0, 0)); K.add('white gauge pointer', box(-1.5, 1.5, -10, 42, 25, 26) + cyl(4, 24, 27), 'steel_painted_black', Pos(gx + a, by - 8, bz + b) * Rot(90, 0, 0) * Rot(0, 0, 80 - 31 * i)); K.add('white gauge glass', cyl(50, 28, 30), 'glass', Pos(gx + a, by - 8, bz + b) * Rot(90, 0, 0)); K.add('gauge scale mark', box(-1, 1, 39, 47, 24, 25), 'steel_painted_black', [Pos(gx + a, by - 8, bz + b) * Rot(90, 0, 0) * Rot(0, 0, 135 - 30 * j) for j in range(10)]); K.add('gauge label', plate(70, 16, 1.5, 2), 'plate_white', Pos(gx + a, by - 8, bz + b - 72) * Rot(90, 0, 0))
    for i in range(7):
        cx = gx - 210 + 70 * i; cz = bz + 70; K.add('gauge cock', box(-13, 13, -34, -4, -20, 26) + Pos(0, -40, 0) * Rot(90, 0, 0) * Cylinder(9, 14), 'brass', Pos(cx, by - 8, cz)); K.add('gauge cock knob', Pos(0, -60, 0) * Rot(90, 0, 0) * (cyl(15, -14, 4) + Rot(0, 0, 40 * i) * box(-4, 4, -22, 22, -10, 0)), 'brass', Pos(cx, by - 8, cz)); XD = 15655 + 20 * i; K.tube_run([(cx, by - 27, cz - 20), (cx, by - 27, cz - 130 - 18 * i), (XD, by - 27, cz - 130 - 18 * i), (XD, by - 27, 4254)], 10, 'copper', name='gauge', r=26); K.add('bulkhead union', hex_nut(12, 14), 'brass', [Pos(XD, by - 27, 4254), Pos(XD, by - 27, 4232)], 'engine', 'fixed', True)
        if i > 2: xs_ = 15505 - 20 * (i - 3); zs_ = FLOOR + 330 + (math.hypot(xs_ - FX, by - 27 + 2380) - 250) / 180 * 230; K.tube_run([(XD, by - 27, 4246), (XD, by - 27, 4146 - 14 * (i - 3)), (xs_, by - 27, 4146 - 14 * (i - 3)), (xs_, by - 27, zs_ + 3)], 10, 'copper', name='gauge', r=22); K.add('gauge line fitting', hex_nut(12, 14), 'brass', Pos(xs_, by - 27, zs_ - 15), 'engine', 'fixed', True)
    K.add('union bar', cutall(box(15624, 15800, by - 48, y + d + 54, 4246, 4254), [cyl(5.2, 4200, 4300, 15655 + 20 * i, by - 27) for i in range(7)]) + box(15624, 15800, y + d + 47, y + d + 54, 4246, 4290), SG); K.bolts([Pos(15640 + 26 * i, y + d + 47, 4274) * Rot(90, 0, 0) for i in (0, 1)], 8, 13, True, name='union bar')
    # switch box with display and a red and yellow isolator under the board; cables in white conduit out of the panel's floor
    sb = Pos(gx + 160, by - 8, bz - 190) * Rot(90, 0, 0); K.add('switch box', soft(box(-110, 110, -150, 150, 0, 130), 8), 'steel_painted_grey', sb); K.add('switch box display', box(-50, 50, 60, 110, 130, 133), 'cable_blue', sb); K.add('isolator plate', soft(box(-34, 34, -34, 34, 130, 138), 3), 'steel_painted_yellow', sb * Pos(50, -80, 0)); K.add('isolator knob', cyl(22, 138, 150) + box(-8, 8, -26, 26, 150, 166), 'plastic_red', sb * Pos(50, -80, 0) * Rot(0, 0, 30))
    for i in range(6): cx = x - 190 + 76 * i; K.add('panel gland', hex_nut(24, 16) + tube(12, 17, 16, 34), 'brass', Pos(cx, y + 180, z0) * Rot(180, 0, 0)); wire(K, [(cx, y + 180, z0 + 4), (cx - 5, y + 185, z0 - 150), (cx - 60 - 14 * i, y + 290, z0 - 390 - 14 * (i % 3)), (cx - 330 - 40 * i, y + 440 + 10 * i, z0 - 480), (15600, -2080 + 24 * i, FLOOR + 48 + 9 * (i % 2)), (15444, -2080 + 24 * i, FLOOR + 62)], 21 - 3 * (i % 3), 'panel', ('cable', 'plate_white', 'steel_painted_grey')[i % 3], t0=(0, 0, -1), t1=(-1, 0, 0))
    K.add('panel junction box', soft(box(15280, 15424, -2102, -1924, FLOOR + 12, FLOOR + 118), 6), 'steel_painted_grey'); K.add('junction box lid', soft(plate(150, 184, 8, 6), 2), 'steel_painted_grey', Pos(15352, -2013, FLOOR + 118)); cap(K, [Pos(15352 + a * 66, -2013 + b_ * 82, FLOOR + 126) for a in (1, -1) for b_ in (1, -1)], 6, 16, 'junction box', 'steel_zinc'); K.add('panel gland', hex_nut(24, 16) + tube(12, 17, 16, 34), 'brass', [Pos(15424, -2080 + 24 * i, FLOOR + 62) * ALX for i in range(7)], 'engine', 'fixed', True)
    # control air box under the panel: two regulators, small gauges, copper lines looping before it
    q = Pos(x - 40, y + 100, z0 - 460) * Rot(90, 0, 0); K.add('control air box', soft(box(-250, 250, 0, 330, -150, 0), 6), 'steel_painted_grey', q); K.add('air box foot', box(-20, 20, -96, 0, -140, -20), SG, [q * Pos(a, 0, 0) for a in (-200, 200)]); cap(K, [q * Pos(a * 236, 165 + b * 150, 0) for a in (1, -1) for b in (1, -1)], 8, 14, 'control air box', 'steel_zinc')
    for i, a in enumerate((-120, 60)): m = q * Pos(a, 215, 0); K.add('air regulator', soft(box(-32, 32, -40, 40, 0, 60), 4), 'aluminium', m); K.add('regulator knob', cyl(24, 60, 100), 'steel_painted_black', m); K.add('regulator bowl', Pos(0, -40, 30) * Rot(90, 0, 0) * cyl(22, 0, 70), 'steel_zinc', m); K.add('small gauge case', cyl(26, 0, 22), 'steel_painted_black', m * Pos(70, 30, 0)); K.add('small gauge dial', cyl(23, 22, 23), 'dial', m * Pos(70, 30, 0)); K.add('small gauge pointer', Rot(0, 0, 40 - 70 * i) * box(-1, 1, -4, 18, 23, 24), 'steel_painted_red', m * Pos(70, 30, 0))
    for i in range(4):
        P = [tuple((q * Pos(*c)).position) for c in ((-215 + 105 * i, 140, 0), (-215 + 105 * i, 140, 42 + 10 * i), (-215 + 105 * i, 60 - 12 * i, 42 + 10 * i), (-150 + 105 * i, 60 - 12 * i, 42 + 10 * i), (-150 + 105 * i, 95, 42 + 10 * i), (-150 + 105 * i, 95, 0))]; K.tube_run(P, 12, 'copper', name='control air', r=20)
    K.add('solenoid valve', soft(box(-20, 20, -28, 28, 0, 60), 3) + cyl(15, 60, 95), 'steel_painted_black', [q * Pos(-215 + 105 * i, 290, 0) for i in range(4)])
    K.grating(15925, 16650, -2935, -2290, FLOOR + 30, name='shelf'); K.plate((gx - 150, by - 8, z0 + 330), (0, -1, 0), 130, 170, name='black data', mat='steel_painted_black')
    K.plate((gx - 140, by - 8, z0 + 130), (0, -1, 0), 200, 120, name='engine', mat='plate_brass')

# ------------------------------------------------------------------ the small things that hang on it
def trims(K):
    base = [lambda u: A(u) * Rot(30, 0, 0), lambda u: A(u) * Rot(-20, 0, 0) * Rot(0, 0, 180)]
    # leak-off hairpins of bright tube over every pump, each between two small blocks
    hp = pipe_solid([(-78, -150, 1335), (-78, -150, 1455), (-30, -150, 1455), (-30, -150, 1180)], 12, 24); K.add('leak-off hairpin tube', hp, 'stainless', PUMPS); K.add('leak-off block', fuse([box(-96, -60, -166, -128, 1300, 1328), box(-48, -12, -166, -126, 1145, 1173)]) , 'steel_bright', PUMPS)
    K.add('hairpin nut', hex_nut(12, 15), 'steel_zinc', [t * Pos(x, -150, z) for t in PUMPS for x, z in ((-78, 1328), (-30, 1173))], 'engine', 'fixed', True); K.add('hairpin clip', box(-86, -22, -159, -155, 1404, 1420) + box(-60, -46, -156, -131, 1404, 1420), 'steel_zinc', PUMPS); cap(K, [t * Pos(x, -166, z) * Rot(90, 0, 0) for t in PUMPS for x, z in ((-88, 1307), (-68, 1307), (-40, 1152), (-20, 1152))], 6, 40, 'leak-off block', 'steel_zinc')
    # knurled black plugs with their ring of red primer on the pump seats, one big polished one on the wheel case
    kn = rev([(0, 0), (30, 0), (30, 12), (21, 14)] + [q for z in range(18, 58, 8) for q in ((21, z), (24, z + 2), (24, z + 5), (21, z + 7))] + [(16, 62), (0, 62)]); at = [b(u) * Pos(0, -236, 661) for b in base for u in (760, 1545)]; K.add('threaded seat plug', kn, 'steel_black', at); K.add('ring of red primer', tube(30, 44, 0, 1), 'steel_painted_red', at)
    big = rev([(0, 0), (44, 0), (44, 34), (34, 36)] + [q for z in range(40, 88, 8) for q in ((34, z), (37, z + 2), (37, z + 5), (34, z + 7))] + [(26, 98), (0, 98)]); K.add('big threaded plug', big, 'steel_turned', frame(P3(-520, -816, 676), (0, -.82, .57)))
    # on top of the wheel case: two blind covers and the oil pipe from bore to bore
    for u, v in ((-330, -470), (-330, 130)): q = A(u, v, 742); K.add('blind cover joint', disc(105, 2), 'gasket', q); K.add('blind cover', soft(disc(105, 18), 3), GREEN, q * Pos(0, 0, 2)); K.bolts([q * k * Pos(0, 0, 20) for k in ring(8, 84)], 14, 18, False, name='blind cover'); K.add('cover lifting eye', eye_bolt(12), 'steel_zinc', q * Pos(0, 0, 20))
    K.add('oil way pipe', pipe_solid([P3(-90, 560, 760), P3(-90, 560, 850), P3(-420, 560, 850), P3(-420, 560, 760)], 48, 60), SG); K.add('oil way pipe flange', soft(plate(100, 100, 18, 12), 2), SG, [A(u, 560, 742) for u in (-90, -420)]); K.bolts([A(u + a * 36, 560 + b * 36, 760) for u in (-90, -420) for a in (1, -1) for b in (1, -1)], 12, 18, False, name='oil way pipe')
    # relief valves on the rear side, siphon behind the wall
    for u in (650, 1500): q = frame(P3(u, 470, -300), (0, 1, 0)); K.add('relief valve body', rev([(80, 0), (150, 0), (150, 20), (120, 28), (120, 60), (104, 60), (104, 28), (80, 20)]), 'cast_iron', q); K.add('relief valve disc', rev([(0, 66), (112, 62), (112, 74), (0, 80)]), 'aluminium', q); K.add('relief valve spring', spring(60, 7, 40, 4), 'steel_bright', q * Pos(0, 0, 78)); K.add('relief valve cover', rev([(0, 118), (150, 118), (150, 84), (156, 84), (156, 126), (0, 126)]), GREEN, q); K.add('flame trap', tube(122, 146, 28, 83.5), 'steel_zinc', q); K.bolts([q * k * Pos(0, 0, 126) for k in ring(8, 134)], 12, 100, False, name='relief valve')
    K.add('siphon', pipe_solid([P3(438, 260, -560), P3(540, 260, -560), P3(540, 260, -400), P3(645, 260, -400), P3(645, 260, -600)], 70, 46, 5), 'cast_iron'); K.add('siphon flange', soft(plate(150, 150, 14, 10) - cyl(35, -5, 30), 2), 'cast_iron', frame(P3(440, 260, -560), (1, 0, 0))); cap(K, [frame(P3(454, 260 + a * 56, -560 + b * 56), (1, 0, 0)) for a in (1, -1) for b in (1, -1)], 12, 30, 'siphon')
    # lubricating oil in, dirty fuel out with its tundish under the pressure control valve's outlet
    for p, nm, m in (((13495, -2020, 4080), 'lubricating oil inlet', SG), ((13495, -2300, 3120), 'leak drain', SG)): K.add(nm + ' neck', tube(25, 30, 0, 13495 - 13430 - 11), m, frame((13430, p[1], p[2]), (1, 0, 0))); port(K, p, (1, 0, 0), 60, nm, m); K.add(nm + ' boss', soft(disc(56, 12, 31), 3), m, frame((13430, p[1], p[2]), (1, 0, 0)))
    va, wa = ACC; dr = [P3(2110, va - 60, wa - 88), P3(2110, va - 60, 1560), P3(2106, -440, 1430), P3(2104, -470, 1180), P3(2104, -470, 60), P3(2100, -232, -330), P3(2100, -232, -470)]; K.add('control valve outlet pipe', pipe_solid(dr, 34, 70), SG); K.add('outlet union', hex_nut(36, 30), 'steel_zinc', frame(dr[0], (0, 0, -1)), 'engine', 'fixed', True)
    for w in (300, 160): K.clamp(P3(2104, -470, w), (0, 0, 1), 34, (-1, 0, 0), 49, name='control valve outlet')
    fn = rev([(20, -100), (24, -100), (24, -70), (52, -10), (52, 0), (48, 0), (48, -8), (20, -70)]); K.add('tundish', fn, 'steel_painted_grey', A(2100, -232, -480)); K.add('tundish pipe', pipe_solid([P3(2100, -232, -575), P3(2100, -232, -630), P3(2100, 74, -630)], 38, 45), SG); K.add('tundish bracket', box(-45, 10, -56, 56, -30, -24) - cyl(43.6, -99, 99), SG, A(2100, -232, -480))
    # temperature sensors of the pumps, their pale cables lie bundled on the return pipe's lagging and end in a box on the end plate
    bx = frame(P3(2057, -150, 1330), (-1, 0, 0), (0, -1, 0)); K.add('pump sensor terminal box', soft(box(-110, 110, -60, 60, 0, 70), 7), 'steel_painted_grey', bx); K.add('terminal box lid', soft(plate(224, 124, 9, 8), 2), 'steel_painted_grey', bx * Pos(0, 0, 70)); cap(K, [bx * Pos(a * 98, b * 48, 79) for a in (1, -1) for b in (1, -1)], 6, 16, 'terminal box', 'steel_zinc')
    for j, t in enumerate(PUMPS):
        f = t * Pos(-108, 78, 1150) * frame((0, 0, 0), (-.7, .7, 0)); K.add('temperature sensor', hex_nut(24, 16) + cyl(8, 0, 60) + cyl(12, 40, 74), 'stainless', f); a = f * Pos(0, 0, 74); u = PU[j % 4]; k = (j - 3.5) * 12; g = P3(2010 - 18 * (j % 2), -150 + (j - 3.5) * 25, 1270)
        pts = [tuple(a.position), tuple((f * Pos(0, 0, 150)).position), P3(u + 120, -105 + k, 1152 + 88 - .012 * k * k)] + [P3(q, -105 + k + 5 * math.sin(q * .01 + j), 1152 + 80 - .014 * k * k) for q in range(u + 260, 1850, 230)] + [P3(1925, -120 + k * 1.4, 1200 - 6 * j), (g[0], g[1], g[2] - 14)]
        wire(K, pts, 9, 'pump sensor', ('plate_white', 'steel_painted_grey')[j % 2], t0=tuple(Vector(*pts[1]) - Vector(*pts[0])), t1=(0, 0, 1)); K.add('cable gland', hex_nut(18, 12) + tube(5, 12, 12, 24), 'brass', frame(g, (0, 0, -1)), 'engine', 'fixed', True)
    K.add('cable tie', tube(74, 82, -3, 3), 'rubber', [A(q, -105, 1163) * ALX for q in (980, 1290, 1600, 1800)], 'engine', 'fixed', True)
    # three gauge lines of copper on strip clamps under the pump seats, on to the gauge board
    for j in range(3):
        w = 134 + 17 * j; K.add('gauge line tube', pipe_solid([P3(480 + 60 * j, -640, w), P3(480 + 60 * j, -654, w), P3(2070 + 14 * j, -654, w), P3(2070 + 14 * j, -560, w - 200), P3(2070 + 14 * j, -560, 224 - 18 * j), (15000, -2954 + 0 * j, 3974 - 18 * j), (15560 + 16 * j, -2954, 3974 - 18 * j), (15560 + 16 * j, -2954, 4190), (15560 + 16 * j, -2223, 4190), (15655 + 20 * j, -2223, 4190), (15655 + 20 * j, -2223, 4246)], 10, 26), 'copper'); K.add('gauge line fitting', hex_nut(12, 14), 'brass', frame(P3(480 + 60 * j, -641, w), (0, -1, 0)), 'engine', 'fixed', True)
    K.add('strip clamp', box(-9, 9, -661, -640, 124, 178) - Compound([Pos(0, -654, 134 + 17 * j) * ALX * Cylinder(5, 60) for j in range(3)]), 'steel_zinc', [A(u) for u in np.arange(660, 2050, 170)]); cap(K, [frame(P3(u, -661, z), (0, -1, 0)) for u in np.arange(660, 2050, 170) for z in (126.5, 176)], 5, 24, 'strip clamp', 'steel_zinc')
    K.add('strip clamp', box(-9, 9, -10, 10, -46, 10), 'steel_zinc', [Pos(x, -2948, 3974) for x in (13700, 13950, 14250, 14550, 14850, 15150, 15450)]); K.add('strip clamp', box(-12, 44, -20, 6, 120, 205) - Compound([Pos(16 * j, 0, 200) * Rot(90, 0, 0) * Cylinder(5, 99) for j in range(3)]), 'steel_zinc', Pos(15560, -2940, FLOOR))

def build(K):
    for f in (case, drive, pumps, collector, riser_frame, headers, linkage, servo, console, filt, control_pumps, panel, trims): f(K)

SHOTS = {
 'close': dict(eye=(9000, -5300, 5700), at=(11700, -2450, 4350), fov=38, ratio=.8),
 'pump_end': dict(eye=(16300, -5100, 5900), at=(12700, -2450, 4500), fov=36, ratio=.75),
 'shelf': dict(eye=(17600, -5300, 5700), at=(14900, -2400, 4550), fov=42, ratio=.65),
 'vee': dict(eye=(13900, -4700, 6200), at=(12500, -2500, 4900), fov=36, ratio=.8),
 'servo_end': dict(eye=(8900, -4300, 4900), at=(10800, -2450, 4200), fov=38, ratio=.9),
 'cut': dict(eye=(15000, -3500, 4900), at=(12750, -2450, 4300), fov=48, ratio=1.0, cut=(GX + 1375, 17000, -3500, -1100, 2100, 7000)),
 'cut_long': dict(eye=(11900, -7600, 4700), at=(11900, -2400, 4200), fov=36, ratio=.72, cut=(9800, 17000, -3600, -2400, 2100, 7000))}
