"""A-frames, outer walls and crankcase doors. Everything is drawn on the fuel side and turned by 180 degrees for the exhaust side where both are alike.
Read off the maker's drawings (FD11 PDF 6 section, 7 length section, 16 fuel side, 38 exhaust side): wall slope, rungs, foot bolts outside the wall, dogs about 270 apart on a door that stands 25 off the wall, two hinges, relief valve 1145 across with a bore of about 790, about 330 off the wall, gauze rings at its rim, middle plate with its lower edge at z 1560 and three level ribs, lugs under the deck, gear bay covers.
Assumed: plate thicknesses other than wall 28, guide 88 and centre wall 56 (measured, engine.json column), M24 dogs, holes, diagonals, lamps, small covers and all screws."""
from random import Random
from cad.dense.kit import *

CO, SI = 4400 / math.hypot(4400, 855), 855 / math.hypot(4400, 855)                # slope of the outer wall
Y = L.col_y; T = 22; TH = T / CO                                                  # outer wall thickness, and the same measured level
yi = lambda z: Y(z) - TH
F = frame((0, -2010, 400), (0, -CO, SI), (1, 0, 0)); U = Rot(0, 0, 180); E = U * F; S2 = [Location(), U]; FE = [F, E]      # F, E: local x along the shaft, y up the slope, z outward
sl = lambda z: (z - 400) / CO
Z0, YB = 446, 2056                                                                # top of the foot plate, foot bolts from the middle (FD11 PDF 6: just outside the wall)
XW, TW, HB = 215, 28, 625                                                         # girder wall outer face, its thickness, half the clear bay
DECK = 4786
CREAM, GREEN = 'steel_painted_cream', 'steel_painted_green'
BX = L.BEARING_X; GX = L.GEAR_X
GB = 812                                                                         # back of the guide plate, which `running` draws from 712

def ly(pts, x0, x1): return lift([(-a, z) for a, z in pts], x0, x1)                # outline (distance from the middle, height), fuel side
def rr(w, h, r): return RectangleRounded(w, h, r)
def on(x, s, z=0, a=0): return Pos(x, s, z) * Rot(0, 0, a)
def ringbar(w, h, r, b, z0, z1): return Pos(0, 0, z0) * extrude(rr(w + 2 * b, h + 2 * b, r + b) - rr(w, h, r), z1 - z0)
def xcyl(r, x0, x1, y, z): return Pos((x0 + x1) / 2, y, z) * Rot(0, 90, 0) * Cylinder(r, x1 - x0)
def lsp(a, b, n): return [float(q) for q in np.linspace(a, b, n)]
@memo
def rung(w, h, d, rb=34):
    """Plain round bar bent twice, both ends welded straight to the plate (z = 0, height along Z), w between the legs along Y. Twelve sided, to stay light."""
    q = [(0, w / 2, -.4), (0, w / 2, h), (0, -w / 2, h), (0, -w / 2, -.4)]; return sweep(Plane(origin=q[0], z_dir=(0, 0, 1)) * RegularPolygon(d / 2, 12), bend(q, rb))
@memo
def coil(r, wire, l, turns):
    """Coil spring of eight sided wire."""
    h = Helix(pitch=(l - wire) / turns, height=l - wire, radius=r); return Pos(0, 0, wire / 2) * sweep(Plane(origin=h @ 0, z_dir=h % 0) * RegularPolygon(wire / 2, 8), h, is_frenet=True)
SPOT = lambda r0, r1, h: rev([(0, -.5), (r1, -.5), (r0, h), (0, h)])                # weld round a bar's foot
def round_rect(w, h, nx, ny):
    """Bolt places on a rectangle."""
    return [(x, s * h / 2) for x in lsp(-w / 2, w / 2, nx) for s in (1, -1)] + [(s * w / 2, y) for y in lsp(-h / 2, h / 2, ny)[1:-1] for s in (1, -1)]
def both(at): return [q * a for q in S2 for a in at]

def skin(x0, x1, d0, d1, za=Z0, zb=4800):
    """A layer of the sloping wall between depths d0 and d1 under its outside, cut level at both ends. Two layers, because the outside is green and the inside cream."""
    a, b = d0 / CO, d1 / CO; return ly([(Y(za) - a, za), (Y(zb) - a, zb), (Y(zb) - b, zb), (Y(za) - b, za)], x0, x1)

# ------------------------------------------------------------------ girder (per bearing)
ZD = [760, 1250, 1650, 2210, 2770, 3330, 3890, 4400]
def girder(K):
    P = 'bearing'
    wall = ly([(905, Z0), (yi(Z0), Z0), (yi(4754), 4754), (GB, 4754), (GB, 1320), (822, 1200)], 0, TW)
    hand = Pos(0, -1215, 1010) * Rot(0, 90, 0) * extrude(rr(400, 260, 129), 80, both=True)
    wall = wall - hand
    K.add('A-frame wall plate', wall, CREAM, both([Pos(XW - TW, 0, 0), Pos(-XW, 0, 0)]), P)
    rim = Rot(0, 90, 0) * (extrude(rr(440, 300, 149) - rr(400, 260, 129), 20))
    K.add('hand hole rim', rim, CREAM, both([Pos(XW, -1215, 1010), Pos(-XW - 20, -1215, 1010)]), P)
    # cover on one side only, so that the other shows the hollow
    cov = Rot(0, 90, 0) * extrude(rr(440, 300, 149), 10); K.add('hand hole cover', cov, CREAM, both([Pos(XW + 23, -1215, 1010)]), P); K.add('hand hole gasket', Rot(0, 90, 0) * extrude(rr(440, 300, 149) - rr(404, 264, 131), 3), 'gasket', both([Pos(XW + 20, -1215, 1010)]), P)
    ho = [Pos(XW + 33, -1215 + y, 1010 + z) * Rot(0, 90, 0) for z, y in [(0, 140), (0, -140), (210, 0), (-210, 0), (100, 140), (100, -140), (-100, 140), (-100, -140), (181, 92), (181, -92), (-181, 92), (-181, -92)]]
    K.bolts(both(ho), 12, 10, False, P, 'steel_zinc', 'hand hole')
    K.add('A-frame outer plate', skin(-240, 240, 0, T / 2), GREEN, S2, P); K.add('A-frame outer plate, inner layer', skin(-240, 240, T / 2, T), CREAM, S2, P)
    K.add('tie rod box plate', box(-187, 187, -1068, -1056, 1320, 4754), CREAM, S2, P)                      # manual p194: closes the hollow behind the tie rod
    sk = Pos(0, 0, 400) * extrude(make_face(Polyline(*[(x, -a, 0) for x, a in [(-XW, 790), (XW, 790), (XW, 1430), (240, 1455), (349, 1455), (349, 2098), (-349, 2098), (-349, 1455), (-240, 1455), (-XW, 1430)]], close=True)) - Pos(0, -912) * Circle(93) - [Pos(sx * 300, -1645) * Circle(15) for sx in (1, -1)], 46)
    K.add('A-frame foot plate', sk, CREAM, S2, P)
    K.add('A-frame head plate', ly([(GB, 4754), (yi(4754), 4754), (yi(4800), 4800), (GB, 4800)], -XW + .3, XW - .3) - cyl(93, 4700, 4900, 0, -912), CREAM, S2, P); K.add('A-frame middle head plate', box(-XW, XW, -GB + 1, GB - 1, DECK, 4800), CREAM, None, P)
    # hollow: diaphragms with rat holes, diagonals between them, rib on the outer plate
    for i, z in enumerate(ZD):
        b0 = GB + .5 if z > 1320 else 915; a = yi(z + 18) - .5; s = Pos(0, -(a + b0) / 2) * Rectangle(373, a - b0) - Pos(0, -912) * Circle(100) - [Pos(sx * 186.5, -b) * Circle(35) for sx in (1, -1) for b in (b0, a)]
        if a > 1350: w = min(520, a - 1170); s -= Pos(0, -(a + 1075) / 2) * (rr(150, w, 74) if w > 150 else Circle(74))
        if z > 1320: s -= Pos(0, -1062) * Rectangle(400, 12.4)
        K.add('A-frame diaphragm', Pos(0, 0, z) * extrude(s, 18), CREAM, S2, P)
        K.add('diaphragm weld', frame((0, -b0 - 48, 0), (0, -1, 0)) * extrude(RegularPolygon(5, 6), a - b0 - 93), CREAM, both([Pos(sx * 183.6, 0, z + dz) for sx in (1, -1) for dz in (-3.4, 21.4)]), P)
        if i + 1 < len(ZD):
            z1 = ZD[i + 1]; p, q = (1072, z + 18), (yi(z1) - 3, z1); d = ly([p, (p[0] + 20, p[1]), q, (q[0] - 20, q[1])], -150, 150); m = Vector(0, -(p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
            K.add('A-frame diagonal plate', d - frame(m, (0, -(q[1] - p[1]), -(q[0] - p[0]))) * Cylinder(85, 300), CREAM, S2, P)
    K.add('tie rod guide bush', tube(72, 99, -30, 48) + tube(72, 130, 18, 34), 'cast_iron', both([Pos(0, -912, z) for z in (2210, 3890)]), P)
    K.add('tie rod bush screw', cap_bolt(12, 30), 'steel_black', both([Pos(0, -912, z + 34) * q for z in (2210, 3890) for q in ring(4, 115, 45)]), P, 'fixed', True)
    # centre wall
    lv = (1960, 3178, 4443); wx = Rectangle(1423, 3464) - Pos(0, 487.7 - 3054) * Circle(1072.3); at = [Pos(x, 0, 0) for x in BX]; wy = lambda s: Pos(0, 0, 3054) * extrude(Plane.YZ * s, 28, both=True)
    K.add('A-frame centre wall', wy(wx), CREAM, at[:7] + at[9:]); K.add('A-frame centre wall with axle window', wy(wx - Pos(0, 2330 - 3054) * rr(502.4, 1192.4, 116)), CREAM, at[7:9]); K.add('axle window rim', Plane.YZ.location * extrude(rr(502, 1192, 116) - rr(470, 1160, 100), 50, both=True), CREAM, [a * Pos(0, 0, 2330) for a in at[7:9]])
    rb = extrude(make_face(Polyline((28.2, -460, 0), (165, -400, 0), (165, 400, 0), (28.2, 460, 0), close=True)), 20) - [cyl(22, -5, 30, 60, y) for y in (-300, 0, 300)]; K.add('centre wall rib', rb, CREAM, [a * q * Pos(0, 0, z) for i, a in enumerate(at) for q in S2 for z in lv if not (i in (7, 8) and z == 1960)])
    K.add('centre wall arch flange', (xcyl(1072.2, -80, 80, 0, 487.7) - xcyl(1052, -90, 90, 0, 487.7)) & box(-100, 100, -700, 700, 1322, 1700), CREAM, at)
    # welds one sees
    for sx in (1, -1): K.add('foot weld', bar((0, -915, 0), (0, -yi(Z0) + 5, 0), 9), CREAM, both([Pos(sx * x, 0, Z0 + 1) for x in (XW, XW - TW)]), P)
    K.add('outer foot weld', bar((-840, -Y(Z0) - 2, Z0 + 1), (840, -Y(Z0) - 2, Z0 + 1), 8), GREEN, S2, 'cylinder')
    foot_bolts(K, [(x, YB) for x in (-105, 105)] + [(sx * 300, a) for sx in (1, -1) for a in (1540, 1750)], P)
    K.add('foot dowel', rev([(0, -46), (15, -46), (15, 20), (13, 23), (0, 23)]), 'steel_ground', both([Pos(sx * 300, -1645, 446) for sx in (1, -1)]), P)
    lug = extrude(make_face(Polyline((-60, 0, 0), (60, 0, 0), (60, 30, 0), (34, 92, 0), (-34, 92, 0), (-60, 30, 0), close=True)) - Pos(0, 55) * Circle(24), 15, both=True)
    K.add('lifting lug', lug, GREEN, F * Pos(0, sl(4180), 0) * Rot(90, 0, 0) * Rot(0, 90, 0), P)

def foot_bolts(K, ps, P):
    at = both([Pos(x, -a, 446) for x, a in ps]); K.add('foot stud M48', Pos(0, 0, -110) * stud(48, 176), 'steel_bright', at, P, 'fixed', True); K.add('foot washer', tube(25, 41, 0, 7.7), 'steel_bright', at, P, 'fixed', True)
    k = [a * Pos(0, 0, 7.7) * Rot(0, 0, 23 * i % 60) for i, a in enumerate(at)]; K.add('foot nut M48', hex_nut(48), 'steel_bright', k, P, 'fixed', True)

# ------------------------------------------------------------------ guides and rail seats (halves that belong to a bay)
def guides(K):
    """Weld runs that hold the guide plate (drawn by the running gear) in the column, and the plates that close the hollow where a girder has no guide: at the gear bay and the two ends."""
    for (x, y), rad in zip([(621.5, GB + 3.5), (808.5, 708.5)], (6, 6)): K.add('guide plate weld', bar((x, y, 1330), (x, y, 4745), rad), CREAM, [Location(), U] + [Pos(0, 0, 6075) * q for q in (Rot(180, 0, 0), Rot(0, 180, 0))], 'cylinder')
    cl = box(28.2, 187, 716, 740, 1322, DECK) + box(163, 186.8, 739, GB, 1322, 4753); at = [Pos(BX[i], 0, 0) * (Location() if d > 0 else U) for i, d in ((0, -1), (7, 1), (8, -1), (15, 1))]
    K.add('column closing plate', cl, CREAM, at); K.add('column closing plate, other side', mirror(cl, Plane.XZ), CREAM, at)
@memo
def post():
    s = box(720, 740, -125, 125, 1330, DECK) + box(739, 811.8, -125, -105, 1330, DECK) + box(739, 811.8, 105, 125, 1330, DECK) + (box(739, 811.8, -106, 106, 1330, 1346) - cyl(14, 1300, 1400, 775, 60))
    for z in range(1880, 4700, 560): s += box(739, 811.8, -106, 106, z, z + 14) - cyl(25, z - 9, z + 30, 775, 0)
    return s

# ------------------------------------------------------------------ outer wall of a bay with its deck (per cylinder)
OPF, OPE = (950, 1364, 110, 908), (1040, 1364, 110, 908)                           # door openings: width, height, corner, middle up the slope
def bay(K):
    P = 'cylinder'; HW = 600
    raw, coat = skin(-HW, HW, 0, T / 2), skin(-HW, HW, T / 2, T)
    for q, op, nm in ((F, OPF, 'fuel side'), (E, OPE, 'exhaust side')):
        m = q * F.inverse(); w, h, r, c = op; hole = q * Pos(0, c, 0) * extrude(rr(w + 40, h + 40, r + 20), 100, both=True); s, k = m * raw - hole, m * coat - hole
        cuts = [q * Pos(330, sl(3560), 0) * Cylinder(14, 200), q * Pos(-300, sl(4280), 0) * Cylinder(130, 200)] if q is F else [q * Pos(0, sl(2931), 0) * extrude(rr(264.4, 400.4, 30), 100, both=True), q * Pos(0, sl(3905), 0) * extrude(rr(160, 300, 30), 100, both=True)]
        cuts += [q * Pos(x, sl(z), 0) * Cylinder(10.5, 200) for x, z in ((-390, 2670), (390, 4070)) if q is F or z < 4000]
        for x in cuts: s, k = s - x, k - x
        K.add(f'outer wall plate, {nm}', s, GREEN, None, P); K.add(f'outer wall plate, {nm}, inner layer', k, CREAM, None, P)
        # frame of the door: collar through the wall and a raised face with a groove for the seal
        fr = ringbar(w, h, r, 20, -58, 0) + ringbar(w, h, r, 44, 0, 23) - ringbar(w + 28, h + 28, r + 14, 16, 18, 30); K.add(f'door frame, {nm}', fr, GREEN, q * Pos(0, c, 0), P)
        K.add('door seal', ringbar(w + 29, h + 29, r + 14, 14, 18, 26), 'rubber', q * Pos(0, c, 0), P)
        K.add('door frame weld', ringbar(w + 86, h + 86, r + 43, 9, -1, 8), GREEN, q * Pos(0, c, 0), P)
    # stiffeners inside
    st = F * (Pos(0, 0, 0) * box(-7, 7, sl(475), sl(4250), -T - 66, -T)); st = st - [F * Pos(0, sl(z), -T) * Rot(0, 90, 0) * Cylinder(32, 60) for z in (2300, 2850, 3310, 3830)]
    K.add('wall stiffener, upright', st, CREAM, both([Pos(x, 0, 0) for x in (-556, 556)]), P)
    for z in (2300, 2850, 3830, 4530): K.add('wall stiffener, level', F * box(-548.6, 548.6, sl(z) - 7, sl(z) + 7, -T - 62, -T) - [F * Pos(x, sl(z), -T) * Rot(90, 0, 0) * Cylinder(28, 60) for x in (-549, -260, 260, 549)], CREAM, Location(), P)
    for z in (2300, 3310, 3830, 4530): K.add('wall stiffener, level', (F * box(-548.6, 548.6, sl(z) - 7, sl(z) + 7, -T - 62, -T) - [F * Pos(x, sl(z), -T) * Rot(90, 0, 0) * Cylinder(28, 60) for x in (-549, -260, 260, 549)]) - (box(-215, 215, -2000, 0, z - 100, z + 100) if 3000 < z < 4300 else box(330, 331, 0, 1, 0, 1)), CREAM, U, P)
    # welds: wall to girder, butt seams outside
    d = Vector(0, 855, 4400).normalized(); a, b = Vector(0, -yi(460), 460), Vector(0, -yi(4745), 4745); K.add('wall corner weld', bar(a, b, 9), CREAM, both([Pos(sx * (HB - 1), 2, 0) for sx in (1, -1)]), P)
    a, b = Vector(0, -Y(455) + 4, 455), Vector(0, -Y(4796) + 4, 4796); K.add('outer butt weld', bar(a, b, 7), GREEN, both([Pos(sx * HW, 0, 0) for sx in (1, -1)]), P)
    K.add('side foot plate', box(-490.5, 490.5, -2098, -1890, 400, Z0) - box(-235, 235, -1940, -1880, 390, 460), GREEN, S2, P); foot_bolts(K, [(x, YB) for x in (-525, -315, -105, 105, 315, 525)], P)
    K.add('foot weld inside', bar((-HB, -yi(Z0), Z0 + 1), (HB, -yi(Z0), Z0 + 1), 8), CREAM, S2, P)
    # deck sheet under the gland boxes
    dk = box(-HB + .3, HB - .3, -1133, 1133, DECK, 4800) - cyl(420, 4700, 4900); K.add('deck plate under the gland box', dk, CREAM, None, P); K.add('deck ring', tube(420, 474, 4754, DECK), CREAM, None, P)
    K.add('deck edge bar', ly([(1035, 4754), (yi(4754), 4754), (yi(DECK), DECK), (1035, DECK)], -HB, HB), CREAM, S2, P)
    K.add('deck rib', box(-8, 8, -1034, -760, 4700, DECK) - xcyl(28, -20, 20, -1034, 4745), CREAM, both([Pos(x, 0, 0) for x in (-420, -140, 140, 420)]), P); K.add('deck rib, inner', box(-8, 8, -1034, -474.5, 4752, DECK), CREAM, both([Pos(x, 0, 0) for x in (0,)]), P)
    lg = ly([(1030, 4754), (yi(4754) - 1, 4754), (yi(4610) - 1, 4610), (1150, 4575), (1070, 4575), (1030, 4625)], -14, 14) - xcyl(50, -30, 30, -1095, 4668); K.add('lifting lug under the deck', lg, CREAM, both([Pos(x, 0, 0) for x in (-290, 290)]), P)
    K.add('hanging lug for the crosshead', (box(-19, 19, -65, 65, 4640, DECK) - xcyl(26, -30, 30, 0, 4690)), CREAM, [Pos(x, y, 0) for x in (-343, 343) for y in (-560, 560)], P)
    sd = extrude(make_face(Polyline((-75, 0, 0), (75, 0, 0), (45, 88, 0), (20, 108, 0), (-20, 108, 0), (-45, 88, 0), close=True)) - Pos(0, 62) * Circle(26), 12, both=True); K.add('inside lifting lug', sd, CREAM, [q * Location(Plane(origin=(0, sl(2385), -T), x_dir=(0, 1, 0), z_dir=(-1, 0, 0))) for q in FE], P)
    K.add('deck screw M20', hex_bolt(20, 40), 'steel_zinc', [Pos(0, 0, 4754) * q * Rot(180, 0, 0) for q in ring(16, 447)], P, 'fixed', True)

# ------------------------------------------------------------------ doors
def top(x, hw): return 1685 - 55 * (x / hw) ** 2
def leaf_outline(hw, notches):
    p = [(-hw, 112)]
    for n in notches: p += [(n - 42, 112), (n - 42, 184), (n + 42, 184), (n + 42, 112)]
    p += [(hw, 112)]; c = hw - 60
    p += [(hw, top(hw, hw) - 60)] + [(c + 60 * math.cos(t), top(hw, hw) - 60 + 63 * math.sin(t)) for t in lsp(.2, 1.35, 6)] + [(x, top(x, hw)) for x in lsp(c, -c, 17)] + [(-c - 60 * math.cos(t), top(hw, hw) - 60 + 63 * math.sin(t)) for t in lsp(1.35, .2, 6)] + [(-hw, top(hw, hw) - 60)]
    return make_face(Polyline(*[(a, b, 0) for a, b in p], close=True))
@memo
def dog():
    b = extrude(make_face(Polyline(*[(x, y, 0) for x, y in [(-46, -17), (-40, -22), (12, -23), (46, -15), (52, -9), (52, 9), (46, 15), (12, 23), (-40, 22), (-46, 17)]], close=True)) - Circle(13.5), 22)
    return chamfer((Pos(0, 0, 62) * b).edges().group_by(Axis.Z)[-1].filter_by(GeomType.LINE), 2.5) + box(-46, -26, -17, 17, 0, 63)
NEW, BARE, WARN = (3, 11), (5, 8), ((4, 11), (7,))                                 # fuel side, exhaust side: door with a newer coat, door with two bare dogs, doors that still have a warning plate
YS = {1: lsp(235, 1560, 6), -1: (235, 440, 665, 890, 1115, 1340)}
def dogs(K, q, hw, xt, xb, P, name='door', at0=Location(), ys=YS):
    s = [(sx * (hw + 34), y, 180 if sx > 0 else 0) for sx in (1, -1) for y in ys[sx]] + [(x, top(x, hw) + 34, -90) for x in xt] + [(x, 150, 90) for x in xb]
    at = [at0 * q * on(x, y, 0, a) for x, y, a in s]; m = name + ' dog'; side = 0 if q is F else 1; coat, bare = [], []
    for c in range(1, 15):                                                             # every door was shut by hand: each dog at its own small angle
        g = Random(100 * c + side)
        for i, a in enumerate(at): (bare if c == BARE[side] and i in (3, 8) else coat).append(Pos(L.X(c), 0, 0) * a * Rot(0, 0, max(-6.5, min(6.5, g.gauss(0, 2.8)))))
    K.add(m, dog(), 'cast_painted_green', coat); K.add(m + ', paint gone', dog(), 'cast_iron', bare)
    K.add(m + ' stud M24', stud(24, 119), 'steel_zinc', at, P, 'fixed', True); K.add(m + ' stud weld', SPOT(12.5, 20, 9), GREEN, at, P, 'fixed', True)
    K.add(m + ' washer', washer(24), 'steel_zinc', [a * Pos(0, 0, 84) for a in at], P, 'fixed', True); K.add(m + ' nut M24', hex_nut(24), 'steel_zinc', [a * Pos(0, 0, 87.8) * Rot(0, 0, 17 * i % 60) for i, a in enumerate(at)], P, 'fixed', True)
def bow(K, at, P, l=180, h=62, mat='steel_painted_black', name='door'):
    K.add(name + ' bow handle', rung(l, h, 20, 24), mat, at, P); K.add(name + ' handle foot', rev([(9.9, 0), (22, 0), (22, 5), (12, 9), (9.9, 9)]), mat, [a * Pos(0, s * l / 2, 0) for a in at for s in (1, -1)], P)
def hinge(K, q, hw, P):
    for y in (330, 1480):
        a = q * Pos(-hw - 58, y, 0); lug = box(-16, 16, -8, 8, 0, 70) + Pos(0, 0, 70) * Rot(90, 0, 0) * Cylinder(16, 16) - Pos(0, 0, 70) * Rot(90, 0, 0) * Cylinder(8.2, 60)
        K.add('door hinge lug', lug, GREEN, [a * Pos(0, s * 40, 0) for s in (1, -1)], P); K.add('door hinge arm', box(0, 110, -30, 30, 62.2, 76) + Pos(0, 0, 70) * Rot(90, 0, 0) * Cylinder(15, 60) - Pos(0, 0, 70) * Rot(90, 0, 0) * Cylinder(8.2, 90), GREEN, a, P); K.add('door hinge pin', Pos(0, 0, 70) * Rot(90, 0, 0) * (cyl(8, -56, 56) + cyl(13, 56, 62)), 'steel_bright', a, P, 'fixed', True)
        K.add('door hinge screw', cap_bolt(12, 22), 'steel_black', [a * Pos(x, s * 15, 76) for x in (76, 98) for s in (1, -1)], P, 'fixed', True)
def place(q, x, y, z=0): return tuple((q * Pos(x, y, z)).position)
def leaf(hw, nt, hole=None, ribs=()):
    f = leaf_outline(hw, nt); up = f & Pos(0, 1184) * Rectangle(3000, 2000); s = Pos(0, 0, 26) * extrude(f, 14); s += Pos(0, 0, 39.5) * extrude(up - offset(up, -20, kind=Kind.INTERSECTION), 22.5)
    for y in ribs: s += box(-hw + 15, hw - 15, y - 6, y + 6, 39, 58)
    for x, y, r in hole or (): s -= Pos(x, y, 30) * Cylinder(r, 200)
    return s
def doors(K):
    P = 'cylinder'; nb = (-390, -130, 130, 390)
    def hang(lf, q, nm):
        k = 0 if q is F else 1; K.add('crankcase door, ' + nm, lf, GREEN, [Pos(L.X(c), 0, 0) * q for c in range(1, 15) if c != NEW[k]]); K.add(f'crankcase door, {nm}, newer coat', lf, 'cast_painted_green', Pos(L.X(NEW[k]), 0, 0) * q)
    hang(leaf(545, nb), F, 'fuel side'); dogs(K, F, 545, (-400, -135, 135, 400), nb, P); hinge(K, F, 545, P)
    hang(leaf(590, nb, [(0, 907, 421)]), E, 'exhaust side'); dogs(K, E, 590, (-430, -145, 145, 430), nb, P); hinge(K, E, 590, P)
    for q, w, h in ((F, 910, 1324), (E, 1000, 1324)):                                  # inner sheet, cream like the crankcase
        sh = extrude(rr(w, h, 95) - Pos(0, -1) * Circle(422), 9) if q is E else extrude(rr(w, h, 95), 9); K.add('door inner sheet', sh, CREAM, q * Pos(0, 908, 17), P)
        K.add('door inner sheet screw', cap_bolt(8, 18), 'steel_zinc', [q * Pos(x, 908 + y, 17) * Rot(180, 0, 0) for x, y in round_rect(w - 50, h - 50, 5, 6) if abs(x) < w / 2 - 60 or abs(y) < h / 2 - 60], P, 'fixed', True)
    notice(K, [Pos(L.X(c), 0, 0) * F * Pos(-290, 430, 40) for c in WARN[0]] + [Pos(L.X(c), 0, 0) * E * Pos(-425, 262, 40) for c in WARN[1]], 'engine')
    relief(K, E * Pos(0, 907, 0), P)
def notice(K, q, P):
    K.add('warning plate', plate(230, 100, 1.5, 6), 'steel_painted_yellow', q, P); K.add('warning plate screw', cap_bolt(6, 14), 'steel_zinc', [f * Pos(a * 105, b * 41, 1.5) for f in q for a in (1, -1) for b in (1, -1)], P, 'fixed', True)
    t = Pos(0, 17) * Text('HOT OIL MIST', 26) + Pos(0, -20) * Text('KEEP SHUT WHILE RUNNING', 13); K.add('warning plate lettering', extrude(t, .8), 'steel_painted_black', [f * Pos(0, 0, 1.5) for f in q], P, 'fixed', True, fine=.8)
def jack(K, at, P): K.add('jacking boss', tube(8.1, 18, 0, 16), GREEN, at, P); K.add('jacking screw', hex_bolt(16, 52), 'steel_zinc', [a * Pos(0, 0, 38) for a in at], P, 'fixed', True); K.add('jacking lock nut', hex_nut(16, 9), 'steel_zinc', [a * Pos(0, 0, 16) for a in at], P, 'fixed', True)
def relief(K, q, P):
    """Explosion relief valve, z outward from the wall plane: base on the door leaf, sprung plate on its seat, a stack of gauze rings round it through which the gas leaves, cover held by eight long bolts."""
    K.add('relief valve base', rev([(396, 12), (420, 12), (420, 43), (566, 43), (566, 62), (562, 65), (412, 65), (412, 72), (396, 72)]) + tube(15, 32, 14, 50) + [Rot(0, 0, 45 + 90 * i) * box(30, 400, -6, 6, 14, 38) for i in range(4)], 'cast_painted_green', q, P); K.add('relief valve gasket', tube(422, 562, 40, 43), 'gasket', q, P)
    K.bolts([q * a * Pos(0, 0, 65) for a in ring(24, 545)], 16, 25, False, P, 'steel_zinc', 'relief valve')
    K.add('relief valve plate', rev([(14.2, 84), (60, 84), (70, 80), (150, 78), (396, 72.3), (418, 72.3), (418, 82), (400, 86), (150, 94), (64, 100), (64, 104), (14.2, 104)]), 'aluminium', q, P); K.add('relief valve seal ring', Pos(0, 0, 72) * rev([(404 + 3.5 * math.cos(t), 3.5 * math.sin(t)) for t in np.radians(range(0, 360, 60))]), 'rubber', q, P)
    K.add('relief valve spring', Pos(0, 0, 104) * coil(92, 15, 164, 5), 'steel_painted_red', q, P); K.add('relief valve spindle', rev([(0, 6), (14, 6), (14, 322), (12, 325), (0, 325)]), 'steel_ground', q, P); K.add('relief valve spindle nut', hex_nut(28, 20), 'steel_zinc', [q * Pos(0, 0, 63.5)], P, 'fixed', True)
    at = [q * a for a in ring(8, 518, 22.5)]; K.add('flame trap gauze ring', tube(428, 505, 0, 1.8) - [Rot(0, 0, 11 + 45 * i) * box(420, 510, -4.3, 4.3, -5, 5) for i in range(8)], 'steel_black', [q * Pos(0, 0, 68 + 7 * i) for i in range(26)], P)
    K.add('flame trap bolt', cyl(12, 65, 250), 'steel_zinc', at, P); K.add('flame trap spacer', box(430, 504, -4, 4, 69.8, 249), 'steel_black', [q * Rot(0, 0, 11 + 45 * i) for i in range(8)], P)
    cv = rev([(28, 268), (300, 268), (430, 250), (560, 250), (566, 238), (572, 238), (572, 256), (560, 268), (440, 270), (300, 288), (92, 292), (80, 306), (80, 330), (28, 330)]) + [Rot(0, 0, 60 * i) * box(78, 330, -5, 5, 280, 312) for i in range(6)]
    K.add('relief valve cover', cv, GREEN, q, P); K.add('relief valve cover bolt', hex_bolt(20, 36), 'steel_painted_yellow', [a * Pos(0, 0, 268.6) for a in at], P, 'fixed', True); K.add('relief valve spindle bush', tube(14.2, 28, 262, 336), 'bronze', q, P)

# ------------------------------------------------------------------ smaller covers, stubs, what hangs inside
def covers(K):
    P = 'cylinder'
    for q, r, nm, k in ((F * Pos(-300, sl(4280), 0), 130, 'inspection cover', 8),):
        K.add(nm + ' ring', tube(r - 20, r, -T - 8, 0) + tube(r - 20, r + 45, 0, 18), GREEN, q, P); K.add(nm + ' gasket', tube(r - 16, r + 44, 18, 21), 'gasket', q, P); K.add(nm, Pos(0, 0, 21) * soft(disc(r + 45, 16), 3), GREEN, q, P); K.bolts([q * a * Pos(0, 0, 37) for a in ring(k, r + 20, 11)], 16, 36, False, P, 'steel_zinc', nm); bow(K, [q * on(0, 0, 37)], P, 120, 48, name=nm)
    # welded pocket over the top of the knee lever's swing, whose eye comes 14 past the wall's inner face there (assumed)
    q = E * Pos(0, sl(3905), 0); K.add('knee pocket', extrude(rr(184, 324, 42), 44) - Pos(0, 0, -1) * extrude(rr(160, 300, 30), 33), GREEN, q, P); K.add('knee pocket weld', ringbar(183, 323, 42, 9, -1, 7), GREEN, q, P)
    # two oil inlets for the knee lever: pad in the wall, stubs with one flange each
    pts = [(L.PORTS[k]['stub']['p'], L.PORTS[k]['stub']['od'], fr, rb) for k, fr, rb in (('oil_crosshead', 88, 68), ('oil_piston', 70, 50))]; ycyl = lambda r, y0, y1, z: Pos(0, (y0 + y1) / 2, z) * Rot(90, 0, 0) * Cylinder(r, y1 - y0)
    q = E * Pos(0, sl(2931), 0); pad = q * Pos(0, 0, -25) * extrude(rr(264, 400, 30), 14); pao = q * Pos(0, 0, -11) * extrude(rr(264, 400, 30), 11)
    for (x, y, z), od, fr, rb in pts:
        pad -= ycyl(od / 2 + .1, 1300, 1700, z); pao -= ycyl(od / 2 + .1, 1300, 1700, z); inn = U * ly([(1000, z - 90), (Y(z - 90) - 25 / CO, z - 90), (Y(z + 90) - 25 / CO, z + 90), (1000, z + 90)], -90, 90); nm = 'crosshead oil stub' if od > 80 else 'piston oil stub'
        K.add(nm, ycyl(od / 2, 1400, y, z) - ycyl(od / 2 - 5.5, 1300, y + 9, z) - inn, GREEN, None, P); K.add(nm + ' weld', ycyl(od / 2 + 9, Y(z) - 4, Y(z) + 10, z) - ycyl(od / 2 + .2, 1300, 1700, z), GREEN, None, P)
        K.add(nm + ' flange', rev([(od / 2 + .2, 0), (fr, 0), (fr, 11), (fr - 1, 12), (od / 2 + .2, 12)]) - [a * Cylinder(8.8, 60) for a in ring(4, rb, 45)], GREEN, frame((x, y, z), (0, 1, 0)) * Rot(180, 0, 0), P); K.add(nm + ' flange weld', tube(od / 2, od / 2 + 7, 0, 6), GREEN, frame((x, y - 18, z), (0, 1, 0)), P)
    K.add('oil inlet pad', pao, GREEN, None, P); K.add('oil inlet pad, inner layer', pad, CREAM, None, P); K.add('oil inlet pad gusset', U * ly([(Y(2866) + .2, 2866), (1600, 2866), (1600, 2982), (Y(2982) + .2, 2982)], -6, 6) - ycyl(20, 1400, 1700, 2925), GREEN, None, P)
    # oil mist funnel with its pipe through the fuel side wall
    a = yi(3560); K.add('oil mist funnel', rev([(9, 0), (11, 0), (11, 26), (60, 92), (60, 104), (57, 104), (57, 93), (9, 28)]), 'steel_zinc', Pos(330, -a + 130, 3500), P); K.add('oil mist pipe', pipe_solid([(330, -a + 130, 3512), (330, -a + 130, 3440), (330, -a + 60, 3440), (330, -a + 60, 3560), (330, -a - 90, 3560)], 18, 30), 'steel_zinc', None, P)
    fo = F * Pos(330, sl(3560), 0); K.add('oil mist nipple', tube(9, 22, 0, 16) , 'steel_bright', fo, P); K.add('oil mist union nut', hex_nut(18, 24), 'brass', frame((330, -a - 88, 3560), (0, -1, 0)), P, 'fixed', True); K.add('funnel bracket', ly([(yi(3508), 3508), (yi(3516), 3516), (a - 128, 3516), (a - 128, 3508)], 320, 340) - cyl(11.2, 3500, 3560, 330, -a + 130) - cyl(9.2, 3500, 3560, 330, -a + 60), 'steel_zinc', None, P)

def inside(K):
    P = 'cylinder'; step = rung(262, 72, 25)
    pl = [(1540 if i < 3 else 1498, 732 + 357 * i) for i in range(4)] + [(1060, 1443 + 358 * i) for i in range(9)]; wd = SPOT(12.6, 16.5, 4)
    K.add('ladder rung', step, CREAM, [q * Pos(-HB, s * a, z) * Rot(0, 90, 0) for q in S2 for s in (1, -1) for a, z in pl], P); K.add('step weld', wd, CREAM, [q * Pos(-HB, s * a + d, z) * Rot(0, 90, 0) for q in S2 for s in (1, -1) for a, z in pl for d in (-131, 131)], P, 'fixed', True)
    K.add('grab handle', rung(320, 72, 25), CREAM, [q * Pos(-HB, s * 1500, 2080) * Rot(0, 90, 0) * Rot(0, 0, 90) for q in S2 for s in (1, -1)], P); K.add('grab weld', wd, CREAM, [q * Pos(-HB, s * 1500, 2080 + d) * Rot(0, 90, 0) for q in S2 for s in (1, -1) for d in (-160, 160)], P, 'fixed', True)
    # oil spray guard over each door
    z = 2225; a = yi(z + 5) - .3; g = ly([(a, z), (a, z + 5), (a - 192, z - 55), (a - 220, z - 93), (a - 215, z - 95), (a - 188, z - 60)], -540, 540); K.add('oil spray guard', g, CREAM, S2, P)
    br = ly([(a, z - .4), (a - 170, z - 54.7), (a - 170, z - 59), (a, z - 90)], -5, 5); K.add('spray guard bracket', br, CREAM, both([Pos(x, 0, 0) for x in (-450, 0, 450)]), P)
    for s, q, z, xc, l, xg in ((-1, F, 2590, 0, 600, -390), (-1, F, 3990, 0, 600, 390), (1, E, 2590, 0, 600, 390), (1, E, 3990, 330, 360, None)):      # lamps, conduit, gland, box outside
        f = frame((xc, s * (yi(z) - 27), z), (0, -s * CO, -SI), (1, 0, 0)); K.lamp((xc, s * (yi(z) - 27), z), (0, -s * CO, -SI), l, P, 'crankcase'); K.add('crankcase lamp holder', box(-8, 8, -16, 16, 45, 84) - Pos(0, 0, 68) * Rot(0, 90, 0) * Cylinder(13.2, 40), 'plate_white', [f * Pos(a * (l / 2 - 34), 0, 0) for a in (1, -1)], P)
        if xg is None:
            K.tube_run([(260, yi(z - 58) - 15, z - 58), (260, yi(2650) - 15, 2650)], 12, 'steel_zinc', P, 'lamp conduit', 4, (0, CO, SI)); continue
        c = q * Pos(s * -xg, sl(z + 80), 0); K.add('lamp cable gland', hex_nut(20, 14) + tube(10, 14, 14, 26), 'brass', [c, c * Pos(0, 0, -T) * Rot(180, 0, 0)], P, 'fixed', True); yl = s * (yi(z) - 47); d = 1 if xg > 0 else -1
        K.tube_run([(xc + d * l / 2 - 4 * d, yl, z), (xg, yl, z), (xg, s * (yi(z + 80) - 47), z + 80), (xg, s * (yi(z + 80) - 20), z + 80)], 12, 'steel_zinc', P, 'lamp conduit', 0, r=16); K.add('conduit clip', box(-14, 14, -8, 8, 0, 4) + box(-5, 5, -8, 8, 3, 40), 'steel_zinc', q * Pos(s * -xg, sl(z + 45), -T) * Rot(180, 0, 0), P)
        K.junction(place(q, s * -xg, sl(z + 160), 0), (0, s * CO, SI), 140, 110, 70, P, 'lamp', cables=0)

# ------------------------------------------------------------------ one-offs along the engine
def once(K):
    for i in range(1, 15):
        for q, x, y, d in ((F, -240, 1180, 150), (E, 480, 1500, 105)):
            g = Random(7 * i + (q is E)); K.add('cylinder number', extrude(Text(str(i), d), .6), 'steel_painted_white', Pos(L.X(i), 0, 0) * q * on(x + g.uniform(-9, 9), y + g.uniform(-9, 9), 40, g.uniform(-1.6, 1.6)), fine=.8)
    gearbay(K); ends(K)
def gearbay(K):
    """The narrow bay of the gear wheels: opening for the wheel that drives the supply unit, bolted cover plates below (sizes off FD11 PDF 16 and 38)."""
    g = Pos(GX, 0, 0); w = 215; zc, h = (sl(2660) + sl(4330)) / 2, sl(4330) - sl(2660)
    for q, z0, z1, nm in ((F, 795, 1965, 'fuel side'), (E, 635, 2890, 'exhaust side')):
        m = q * F.inverse(); c, l = (sl(z0) + sl(z1)) / 2, sl(z1) - sl(z0); hole = q * Pos(0, c, 0) * extrude(rr(400, l - 220, 60), 100, both=True); gear = q * Pos(0, zc, 0) * extrude(rr(400, h, 60), 100, both=True)
        for a, b, col, t in ((0, T / 2, GREEN, ''), (T / 2, T, CREAM, ', inner layer')):
            s = m * skin(-w, w, a, b) - hole; K.add(f'gear bay wall, {nm}{t}', s - gear if q is F else s, col, g)
        bw = 760 if q is F else 730; f = g * q * Pos(0, c, 0); pts = round_rect(bw - 70, l - 70, 5, 8 if q is F else 14)
        K.add('gear bay cover frame', extrude(rr(bw, l, 40) - rr(400, l - 220, 60), 16), GREEN, f); K.add('gear bay cover gasket', Pos(0, 0, 16) * extrude(rr(bw, l, 40) - rr(410, l - 210, 60), 3), 'gasket', f)
        cv = Pos(0, 0, 19) * extrude(rr(bw, l, 40), 14) + [box(-bw / 2 + 90, bw / 2 - 90, y - 6, y + 6, 32, 58) for y in lsp(-l / 2 + 160, l / 2 - 160, 3 if q is F else 5)]; K.add('gear bay cover', cv, GREEN, f)
        K.bolts([f * Pos(x, y, 33) for x, y in pts], 20, 33, False, 'engine', 'steel_zinc', 'gear bay cover'); bow(K, [f * on(s * 230, 60, 33) for s in (1, -1)], 'engine', name='gear bay cover'); jack(K, [f * Pos(s * (bw / 2 - 90), s * (l / 2 - 90), 33) for s in (1, -1)], 'engine')
    K.add('gear opening rim', ringbar(372, h - 28, 46, 13.8, -70, 0), CREAM, g * F * Pos(0, zc, 0))
    K.add('gear bay foot plate', box(-105.5, 105.5, -2098, -1890, 400, Z0), GREEN, [g * a for a in S2]); K.add('gear bay foot weld', bar((-66, -Y(Z0) - 2, Z0 + 1), (66, -Y(Z0) - 2, Z0 + 1), 8), GREEN, [g * a for a in S2])
    a, b = Vector(0, -Y(455) + 4, 455), Vector(0, -Y(4796) + 4, 4796); K.add('gear bay butt weld', bar(a, b, 7), GREEN, [g * q * Pos(x, 0, 0) for q in S2 for x in (-w, w)])
    K.add('gear bay deck plate', box(-239.7, 239.7, -1133, 1133, DECK, 4800), CREAM, g); K.add('gear bay deck edge bar', ly([(1035, 4754), (yi(4754), 4754), (yi(DECK), DECK), (1035, DECK)], -240, 240), CREAM, [g * a for a in S2])
    at = [Pos(11760, 0, 0) * U * Pos(0, y, 0) for y in (400, -400)] + [Pos(10990, 0, 0) * Pos(0, y, 0) for y in (400, -400)]; K.add('axle seat post', post(), CREAM, at); K.add('axle seat face', box(712, 720, -115, 115, 1332, DECK - 2), 'steel_turned', at)
def ends(K):
    """Outer faces of the first and last girder: green facing on the legs, a welded middle plate with ribs, at the driving end a bolted lower plate in halves round the shaft. The free end stays open below for the detuner's drum cover."""
    for x0, m, drive in ((BX[0] - XW, U, True), (BX[-1] + XW, Location(), False)):
        q = Pos(x0, 0, 0) * m; face = ly([(905, Z0), (yi(Z0), Z0), (yi(4754), 4754), (GB, 4754), (GB, 1320), (822, 1200)], .2, 10) - Pos(0, -1215, 1010) * Rot(0, 90, 0) * extrude(rr(442, 302, 150), 40, both=True)
        K.add('end facing plate', face, GREEN, q); K.add('end facing plate, other side', mirror(face, Plane.XZ), GREEN, q)
        zs = (2250, 2900, 3550, 4200); up = box(-8, 10, -GB + .5, GB - .5, 1322, DECK - .5) + [box(9, 72, -740, 740, z - 7, z + 7) for z in zs] + [box(9, 72, y - 7, y + 7, 2030, 4640) for y in (-430, 0, 430)]; K.add('end wall plate', up, GREEN, q)
        K.add('end wall weld', bar((10, GB, 1330), (10, GB, 4745), 7), GREEN, [q, q * Pos(0, -2 * GB, 0)]); K.add('end wall weld', bar((10, -GB, 1323), (10, GB, 1323), 6), GREEN, q)
        if not drive: continue
        cov = Rot(0, 90, 0) * extrude(rr(440, 300, 149), 10); K.add('hand hole cover, end', cov, GREEN, [q * Pos(23, y, 1010) for y in (-1215, 1215)]); K.add('hand hole gasket, end', Rot(0, 90, 0) * extrude(rr(440, 300, 149) - rr(404, 264, 131), 3), 'gasket', [q * Pos(20, y, 1010) for y in (-1215, 1215)])
        K.bolts([q * Pos(33, y0 + y, 1010 + z) * Rot(0, 90, 0) for y0 in (-1215, 1215) for z, y in [(0, 140), (0, -140), (210, 0), (-210, 0), (100, 140), (100, -140), (-100, 140), (-100, -140), (181, 92), (181, -92), (-181, 92), (-181, -92)]], 12, 10, False, 'engine', 'steel_zinc', 'hand hole')
        r = 560; half = box(10.2, 26, 0, 1010, Z0, 1480) - xcyl(r, -20, 40, 0, 0) + box(25, 70, .3, 14, r + 10, 1470); K.add('end wall lower plate', half, GREEN, q); K.add('end wall lower plate, other half', mirror(half, Plane.XZ), GREEN, q)
        K.bolts([q * Pos(26, s * y, z) * Rot(0, 90, 0) for s in (1, -1) for y, z in [(970, z) for z in range(500, 1400, 150)] + [(y, 1445) for y in (90, 260, 430, 600, 770, 940)]], 20, 16, False, 'engine', 'steel_zinc', 'end wall')
        K.bolts([q * Pos(48, 14, z) * Rot(-90, 0, 0) for z in (650, 850, 1050, 1250, 1420)], 16, 28, True, 'engine', 'steel_zinc', 'end wall joint')
        K.add('shaft oil thrower ring', (xcyl(r + 40, 26.2, 46, 0, 0) - xcyl(r - 35, 0, 60, 0, 0)) & box(0, 100, -900, 900, Z0, 1000), 'aluminium', q)

TRI = 1
def tri_report(K):
    from cad.dense.run import mesh, COUNT
    c = {}; out = []
    for r in K.rows.values():
        k = id(r['solid']); c[k] = c.get(k) or len(mesh(r['solid'], r['fine'])[1]); out.append((c[k] * len(r['at']) * COUNT[r['per']], c[k], r['name']))
    out.sort(reverse=True); print(sum(o[0] for o in out) // 1000, [(o[0] // 1000, o[1], o[2]) for o in out[:40]])
def build(K):
    girder(K); guides(K); bay(K); doors(K); covers(K); inside(K); once(K)
    bad = []
    for r in K.rows.values():
        try:
            if r['solid'].volume <= 0: bad.append(r['name'])
        except Exception: bad.append(r['name'])
    if bad: raise SystemExit('empty: ' + ', '.join(bad))
    for r in K.rows.values():                                                          # small things need no finer mesh than an eye at arm's length sees
        if r['fine'] is None and r['solid'].bounding_box().diagonal < 170: r['fine'] = .3
    if TRI: tri_report(K)

TOP = 5200
SHOTS = {'row': dict(eye=(L.X(3) - 2600, -6600, 2000), at=(L.X(4) - 200, -1900, 1350), fov=40, ratio=.75), 'rungs': dict(eye=(-50, -900, 2500), at=(-625, -1250, 2350), fov=60, ratio=1.0),
 'close': dict(eye=(-1500, -4300, 1750), at=(100, -1850, 1350), fov=42, ratio=.8),
 'exhaust': dict(eye=(1500, 4300, 1850), at=(-100, 1850, 1500), fov=42, ratio=.8),
 'cut': dict(eye=(-5200, -4200, 4300), at=(300, 0, 2450), fov=42, ratio=.95, cut=(-3000, 0, -3000, 3000, 0, 5200)),
 'hollow': dict(eye=(-4600, -3600, 3000), at=(840, 0, 2500), fov=42, ratio=.95, cut=(-3000, 840, -3000, 3000, 0, 5200)),
 'inside': dict(eye=(-330, -900, 1750), at=(480, 1500, 1900), fov=75, ratio=1.0), 'up': dict(eye=(-300, -1250, 1500), at=(300, 700, 4200), fov=80, ratio=1.1), 'gear': dict(eye=(GX - 2600, -6200, 2400), at=(GX, -1500, 2300), fov=38, ratio=.9), 'end': dict(eye=(-5600, -4200, 3300), at=(-1000, 0, 2500), fov=42, ratio=1.0),
 'reliefcut': dict(eye=(-900, 3500, 1900), at=(0, 1850, 1430), fov=36, ratio=.9, cut=(-3000, 0, 1000, 3000, 0, 5200))}
