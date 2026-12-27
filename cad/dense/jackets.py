"""Assumed: every size not in engine.json: wall 58 to 64, bolt pitch about 4.5 diameters, tie rod nut 276 over 140 high (gives the 49 kg of the maker's list), screw sizes by spanner room, the lubricator's inside.
Cylinder jackets, liners, support rings, tie rods and cylinder lubrication. The liner, its ports, bores and the support ring follow the checked sizes in engine.json."""
from cad.dense.kit import *
from cad.dense import layout as L
Q = L.v; P = L.PORTS
J0, J1, HY, HX = L.Z['jacket0'], L.Z['jacket1'], 1155, 839.5                       # jacket foot, deck, half width, half length
B, ZT = L.BORE / 2, L.Z['liner1']; ZC = L.Z['liner_collar']                       # bore radius, liner top, collar seat
RO, RL, RC = Q('liner.outer_radius'), Q('liner.lower_radius'), Q('liner.collar_radius'); RI, RS = Q('support_ring.inner_radius'), Q('support_ring.outer_radius')
P0, P1, ZB = L.Z['port0'], L.Z['port1'], L.Z['liner0']; ZQ = P['cylinder_oil']['quills_z']
TY = P['tie_rod']['y'][1]; STUD = [q * 90 + a for q in range(4) for a in (27, 63)]; QUILL = [18 + 36 * k for k in range(10)]
G, PAINT = 'cast_painted_green', 'steel_painted_green'

# ------------------------------------------------------------------ shapes of my own
def outline(pts, to3):
    """Closed outline from (a, b[, r]) corners, r rounds the corner with a true arc."""
    n = len(pts); segs = []; V = lambda p: np.array(p[:2], float)
    for i, p in enumerate(pts):
        c, r = V(p), (p[2] if len(p) > 2 else 0)
        if r <= 0: segs.append((c, None, c)); continue
        a, b = V(pts[i - 1]) - c, V(pts[(i + 1) % n]) - c; la, lb = np.linalg.norm(a), np.linalg.norm(b); a, b = a / la, b / lb; ang = math.acos(max(-1, min(1, float(a @ b))))
        if ang > math.pi - 1e-3: segs.append((c, None, c)); continue
        t = min(r / math.tan(ang / 2), .49 * la, .49 * lb); r = t * math.tan(ang / 2); m = (a + b) / np.linalg.norm(a + b); ctr = c + m * (r / math.sin(ang / 2)); segs.append((c + a * t, ctr - m * r, c + b * t))
    E = []
    for i, (s0, mid, s1) in enumerate(segs):
        if mid is not None: E.append(ThreePointArc(to3(*s0), to3(*mid), to3(*s1)))
        nx = segs[(i + 1) % n][0]
        if np.linalg.norm(nx - s1) > 1e-6: E.append(Line(to3(*s1), to3(*nx)))
    return Wire(E)
def turn(pts): return revolve(make_face(outline([(max(p[0], 0), *p[1:]) for p in pts], lambda a, b: (a, 0, b))), Axis.Z)
def yz(pts, x0, x1): return extrude(make_face(outline(pts, lambda a, b: (x0, a, b))), amount=x1 - x0, dir=(1, 0, 0))
def xz(pts, y0, y1): return extrude(make_face(outline(pts, lambda a, b: (a, y0, b))), amount=y1 - y0, dir=(0, 1, 0))
def xy(pts, z0, z1): return extrude(make_face(outline(pts, lambda a, b: (a, b, z0))), amount=z1 - z0, dir=(0, 0, 1))
def rect(a0, a1, b0, b1, r=0): return [(a0, b0, r), (a1, b0, r), (a1, b1, r), (a0, b1, r)]
def ycyl(r, y0, y1, x=0, z=0): return Pos(x, (y0 + y1) / 2, z) * Rot(90, 0, 0) * Cylinder(r, abs(y1 - y0))
def xcyl(r, x0, x1, y=0, z=0): return Pos((x0 + x1) / 2, y, z) * Rot(0, 90, 0) * Cylinder(r, abs(x1 - x0))
def at(a, r=0, z=0): return Rot(0, 0, a) * Pos(r, 0, z)                            # a place at angle a, radius r, height z
def out(a, r, z): return Rot(0, 0, a) * Pos(r, 0, z) * Rot(0, 90, 0)               # the same, looking outward along its Z
def route(pts, r):
    """Pipe centre line: corners rounded, each with its own radius when a point has a fourth number."""
    v = [Vector(*p[:3]) for p in pts]; rr = [p[3] if len(p) > 3 else r for p in pts]; E = []; last = v[0]
    for i in range(1, len(v) - 1):
        a, b = v[i] - v[i - 1], v[i + 1] - v[i]; la, lb = a.length, b.length; a, b = a / la, b / lb; th = math.acos(max(-1, min(1, a.dot(b))))
        if th < .003: continue
        t = min(rr[i] * math.tan(th / 2), la * .497, lb * .497); q = t / math.tan(th / 2); p0, p1 = v[i] - a * t, v[i] + b * t; m = v[i] + (b - a).normalized() * (math.hypot(q, t) - q)
        if (p0 - last).length > 1e-3: E.append(Line(last, p0))
        E.append(ThreePointArc(p0, m, p1)); last = p1
    if (v[-1] - last).length > 1e-3: E.append(Line(last, v[-1]))
    return Wire(E) if len(E) > 1 else E[0]
def hosepipe(pts, od, r): return sweep(Plane(origin=tuple(pts[0][:3]), z_dir=tuple(Vector(*pts[1][:3]) - Vector(*pts[0][:3]))) * Circle(od / 2), route(pts, r))
def arc(r, a0, a1, z, step=15):
    """Corner points of a pipe that runs round the liner at radius r; the bends then make the true circle."""
    n = max(1, round(abs(a1 - a0) / step)); s = (a1 - a0) / n; k = r / math.cos(math.radians(s / 2)); return [(r * math.cos(math.radians(a0)), r * math.sin(math.radians(a0)), z)] + [(k * math.cos(math.radians(a0 + s * (i + .5))), k * math.sin(math.radians(a0 + s * (i + .5))), z, r) for i in range(n)] + [(r * math.cos(math.radians(a1)), r * math.sin(math.radians(a1)), z)]

def rounded(s, r, pick):
    """Round the picked edges; when the modeller cannot take all at once, one after another and leave out what fails."""
    e = pick(s)
    if not e: return s
    try:
        q = s.fillet(r, e) if isinstance(s, Solid) else fillet(e, r)
        if q.is_valid: return q
    except Exception: pass
    for c in [q.center() for q in e]:
        k = [q for q in s.edges() if (q.center() - c).length < .5]
        if not k: continue
        try:
            q = fillet(k[0], r)
            if q.is_valid and q.volume > 0: s = q
        except Exception: pass
    return s
import time
def polar(a, r, z=0): return (r * math.cos(math.radians(a)), r * math.sin(math.radians(a)), z)

# ------------------------------------------------------------------ the casting
DOOR = (0, 5570, 760, 480)                                                        # scavenge space door on the fuel side: middle x, z, clear width, height
EYE = [(-265, 6200), (265, 6200)]                                                 # round covers to look at the rings through the ports
FOOT = {-1: (-728, -525, -315, -105, 105, 315, 483, 728), 1: (-728, -525, -315, -105, 105, 315, 525, 728)}
JOINT = {-1: (6694, 6556, 6421, 6151, 5750, 5355, 4975), 1: (6556, 6421, 6151, 5750, 5400, 4975)}; YJ = 1095     # few big bolts, as in the maker's cross section; on the exhaust side the pads for the receiver's brackets take two places
DRAIN = {'gland drain': (P['gland_drain'], 62, 47, 12, 25), 'scavenge drain': (P['scav_drain'], 73, 54.6, 16, 40)}                                  # port, flange radius, bolt ring, bolt, neck radius
def pocket(x0, x1, z0, z1, y, sy, r=26): return soft(box(x0, x1, *sorted((sy * y, sy * 1500)), z0, z1), r)
def ngon(p, q, r, n=8):
    """Small bore as a prism with n sides: looks round, costs few triangles."""
    d = Vector(*q) - Vector(*p); return frame(p, tuple(d)) * extrude(RegularPolygon(r, n), d.length)
def posts(e=0): return [box(*sorted((sx * (700 + e), sx * 900)), *sorted((sy * (770 + e), sy * 1060)), 4900, 6900) for sx in (1, -1) for sy in (1, -1)]
WI = 880
def cavity(e=0):
    """The scavenge space under the cone; e makes it bigger all round, for the painted inner skin."""
    s = turn([(614 + .608 * e, 6605 + e), (1000 + 1.1 * e, 5860 + .5 * e, 90), (1300 + e, 5660 + e), (1300 + e, 4968 - e), (0, 4968 - e), (0, 6605 + e)]) & soft(box(-777 - e, 777 + e, -WI - e, WI + e, 4968 - e, 6900), 60 + e, lambda q: q.edges().filter_by(Axis.Z) + q.faces().sort_by(Axis.Z)[0].edges())
    return s - posts(e)
def casting():
    x, z, w, h = DOOR; s = box(-HX, HX, -HY, HY, J0, J1)
    # fuel side: deck pockets, end channels for the joint bolts, the belt with the ring inspection covers, beside the door, the foot
    f = [(-575, -275, 6430, 6800, 885), (-245, 245, 6430, 6800, 885), (275, 575, 6430, 6800, 885), (-575, 575, 6008, 6394, 980), (-455, -165, 4885, 5235, 940), (-135, 135, 4885, 5235, 940), (165, 345, 4885, 5235, 940)] + [(*sorted((sx * 480, sx * 640)), 5130, 5845, 940) for sx in (1, -1)] + [(*sorted((sx * 575, sx * 775)), 5130, 5845, 1036) for sx in (1, -1)] + [(-640, -480, 4885, 5095, 940), (365, 640, 4885, 5095, 940)] + [(*sorted((sx * 575, sx * 775)), 4885, 5095, 1036) for sx in (1, -1)]
    f += [(*sorted((sx * 605, sx * 775)), 6030, 6800, 1036) for sx in (1, -1)]
    g = [(-660, -20, 6612, 6800, 885), (20, 660, 6612, 6800, 885)] + [(*sorted((sx * a, sx * b)), 4885, 5190, 940) for sx in (1, -1) for a, b in ((15, 330), (360, 660))] + [(*sorted((sx * 690, sx * 775)), 4885, 5034, 1036) for sx in (1, -1)] + [(*sorted((sx * 612, sx * 775)), 5305, 6618, 1036) for sx in (1, -1)]
    p = [pocket(*q, -1) for q in f] + [pocket(*q, 1) for q in g] + [soft(box(-468, 468, -1300, -1085, 5243, 5892), 22)]
    eyes = [ycyl(188, -1085, -900, a, b) for a, b in EYE]; p[3] -= eyes; p[12] -= [ycyl(n, -HY + 12, -900, q['p'][0], q['p'][2]) for q, r, rb, d, n in DRAIN.values()]; p[14 - 1] -= ycyl(40, -HY + 12, -900, 560, 4930)
    t = p + [cavity(), turn([(0, J1 + 5), (618, J1 + 5), (618, J1), (578.5, 6835), (578.5, 6500), (0, 6500)]), tube(577, 585.5, 6702, 6716), tube(577, 585.5, 6742, 6756)]
    s = s - t; s += cyl(440, 4900, 5046.2) + [Rot(0, 0, a) * yz([(0, 4960), (640, 4960), (640, 4975), (450, 5036), (0, 5036)], -14, 14) for a in (15, 75, 105, 165, 255, 285)]
    t = [cyl(348, J0 - 5, 5100), xz(rect(x - w / 2, x + w / 2, z - h / 2, z + h / 2, 110), -1100, -800)] + [ycyl(142, -1100, -560, a, b) for a, b in EYE]
    t += [xz(rect(-450, 450, 5350, 6450, 200), 640, HY + 5)]
    t += [bar((420, -HY - 5, 4930), (220, -310, 4942), 16), ycyl(34, -HY - 5, -700, 560, 4930), cyl(70, 4925, 4975, 560, -700)]
    t += [Pos(sx * HX, 0, 0) * soft(box(-20, 20, -720, 720, 5020, 6700), 18, lambda q: q.edges().filter_by(Axis.X)) for sx in (1, -1)]
    t += [cyl(51, 6750, J1 + 5, *polar(a, 795)[:2]) for a in STUD] + [cyl(93, J0 - 5, J1 + 5, sx * 840, sy * TY) for sx in (1, -1) for sy in (1, -1)] + [cyl(174, J1 - 4, J1 + 5, sx * 840, sy * TY) for sx in (1, -1) for sy in (1, -1)]
    t += [cyl(23, J0 - 5, J0 + 100, x, sy * 1100) for sy in (1, -1) for x in FOOT[sy]] + [xcyl(41.5, sx * 740, sx * 900, sy * YJ, z) for sx in (1, -1) for sy in (1, -1) for z in JOINT[sy]]
    t += [ycyl(r + 5, -HY - 5, -HY + 45, q['p'][0], q['p'][2]) for q, r, rb, d, n in DRAIN.values()] + [ngon((330, -HY - 5, 6905), (330, -480, 6728), 7)]
    t += [cyl(8.5, 4980, 5050, *polar(a, 371)[:2]) for a in (40, 140, 220, 320)] + [cyl(13, 6900, J1 + 5, *polar(45 * k, 745)[:2]) for k in range(8)]
    t += [soft(box(x0, x1, *sorted((sy * 470, sy * 860)), J0 - 5, 4872), 40, lambda q: q.edges().filter_by(Axis.Z)) for sy in (1, -1) for x0, x1 in ((-690, -380), (-340, 340), (380, 690))] + [box(*sorted((sx * 480, sx * 690)), -400, 400, J0 - 5, 4872) for sx in (1, -1)]
    s = s - t; skin = cavity(6); face = box(-600, 600, HY - 4, HY + 5, 5219, 6590)
    return s - skin - face, s & skin, s & face

# ------------------------------------------------------------------ liner and what sits round it
def bores():
    p, q = np.array((652., 0, ZC - 8)), np.array((516., 0, ZT - 38)); e = (q - p) / np.linalg.norm(q - p); return p, q, e
def liner():
    """Body and, as a layer of 4 mm, the honed running surface with its oil grooves."""
    z = lambda d: ZT - d; ah, at_, st = Q('liner.apr_height'), Q('liner.apr_thickness'), Q('liner.apr_step'); zw = J1 - 30; b = B + 4.6
    s = turn([(b, ZB + 14), (b, ZT - ah - .01), (B + at_ - st, ZT - ah - .01), (B + at_ - st, ZT), (B + 72, ZT), (B + 74, ZT + 3), (B + 104, ZT + 3), (B + 106, ZT), (RC - 34, ZT, 6), (RC - 34, ZT - 128, 8), (RC, ZT - 128, 6), (RC, ZC, 5), (RC - 82, ZC, 4), (RO + 14, ZC - 14, 40), (RO, ZC - 150, 60), (RO, z(1010), 10), (RO + 9, z(1030), 10), (RO + 9, z(1290), 10), (RO - 8, z(1330), 10),
              (RO - 8, zw, 10), (RO - 5, zw - 40, 10), (RO - 5, P1 + 30, 10), (RO, P1 + 22), (RO, P0 - 30, 20), (RL, P0 - 150, 60), (RL, ZB + 80, 10), (RL - 22, ZB, 6), (B + 12, ZB)])
    n = 30; w = 2 * math.pi * B / n * .56; slot = extrude(Plane.YZ * SlotOverall(170, w, rotation=90), amount=260); one = Pos(B + 40, 0, (P0 + P1) / 2) * Rot(0, 0, 20) * Pos(-110, 0, 0) * slot; ports = [Rot(0, 0, 360 / n * k) * one for k in range(n)]
    p, q, e = bores(); b1, b2 = ngon(tuple(p), tuple(q + e * 6), 10.4), ngon((520, 0, z(46)), (RC, 0, z(78)), 8.3); o6 = xcyl(6, B - 5, 501, 0, ZQ); sip = o6 + Pos(0, 0, ZQ) * Rot(0, 90, 0) * turn([(0, 500), (6, 500), (12, 504), (12, 562), (34, 562), (34, 660), (0, 660)])
    s = s - ports - [Rot(0, 0, 360 / 54 * (k + .5)) * x for k in range(54) for x in (b1, b2)] - [Rot(0, 0, a) * sip for a in QUILL] - [Rot(0, 0, a) * xcyl(4, 520, 640, 0, 8000) for a in SENSE]
    belt = lambda z0, z1: tube(B, B + 4, z0, z1); g0, g1 = ZQ - 40, ZQ + 100; run = 2 * B * math.sin(math.radians(9)); sl = math.degrees(math.atan2(60, run)); low = belt(ZB + 14, P1 + 60) - ports; mid = belt(g0, g1) - [Rot(0, 0, a) * o6 for a in QUILL]
    slab = [cyl(B + 3, g0 - 5, g1 + 5) & Rot(0, 0, 18 * (k + .5)) * Pos(B, 0, ZQ + 30) * Rot(sl if k % 2 else -sl, 0, 0) * Box(40, math.hypot(run, 60) + 5, 8) for k in range(20)]
    for q in slab: mid = mid - q
    return s, (low, belt(P1 + 60, g0), mid, belt(g1, ZT - ah - .01))
SENSE = (144, 324)                                                                # two thermocouples a liner, as on the maker's cooling water sheet
WZ = P['water_in']['stub']['p'][2]; DRN = 100                                        # height of the water inlet, angle of the water space drain
def oring(r, w, n=6): return turn([(r + w / 2 * math.cos(2 * math.pi * (k + .5) / n), w / 2 * math.sin(2 * math.pi * (k + .5) / n)) for k in range(n)])
def oring_groove(r, z): return tube(r - 5, r + 4, z - 6, z + 6)
def support_ring():
    z = lambda d: ZT - d
    s = turn([(RI, J1), (RI, z(1390)), (RO + 11, z(1375)), (RO + 11, z(1310)), (RI, z(1295)), (RI, ZC - 90, 30), (664, ZC - 34, 20), (664, ZC - .4), (RS + 48, ZC - .4, 6), (RS + 48, ZC - 72, 8), (RS, ZC - 78, 10), (RS, J1 + 130, 8), (RS + 58, J1 + 116, 10), (RS + 58, J1 + 14, 6), (RS, J1 + 8), (RS, J1)])
    s += [Rot(0, 0, a) * xcyl(30, 690, 722, 0, 8000) for a in SENSE] + [ycyl(104, 690, 742, 0, WZ), Rot(0, 0, DRN) * xcyl(30, 690, 726, 0, 7325)] + [Rot(0, 0, a) * box(705, 713.6, -2.5, 2.5, J1 + 134, ZC - 84) for a in (45, 225)]      # bosses and the parting line of the mould
    sip = Rot(0, 90, 0) * turn([(0, 560), (34.5, 560), (34.5, 634), (60, 634), (60, 760), (0, 760)]); t = [Rot(0, 0, a) * Pos(0, 0, ZQ) * sip for a in QUILL] + [Rot(0, 0, a) * cyl(56, J1 - 5, ZC + 5, 795, 0) for a in STUD] + [Rot(0, 0, 45 * k) * cyl(14, J1 - 5, J1 + 130, 745, 0) for k in range(8)] + [ycyl(45, 560, 900, 0, WZ), oring_groove(590, z(1325)), oring_groove(590, z(1350))]
    t += [Rot(0, 0, a) * xcyl(12, 560, 800, 0, 8000) for a in SENSE] + [Rot(0, 0, a) * cyl(9, ZC - 80, ZC + 5, 742, 0) for a in range(0, 360, 45)] + [Rot(0, 0, DRN) * xcyl(9, 560, 800, 0, 7325)] + [q * cyl(8, 700, 760) for q in [Pos(0, 0, WZ) * Rot(-90, 0, 0) * a for a in ring(8, 74.6, 22.5)]]
    return s - t

# ------------------------------------------------------------------ build
C = dict(per='cylinder')
def build(K):
    t0 = time.time(); body, inner, face = casting()
    if DEBUG: print('casting', round(time.time() - t0, 1), end=' ', flush=True)
    K.add('cylinder jacket casting', body, G, **C); K.add('scavenge space wall, painted inner face', inner, 'cast_painted_cream', **C); K.add('air flange, machined face', face, 'cast_iron', **C)
    K.bolts([Pos(x, sy * 1100, 4885) * Rot(0, 0, 13 * i) for sy in (1, -1) for i, x in enumerate(FOOT[sy])], 42, 85, False, 'cylinder', PAINT, 'jacket foot')
    joint_bolts(K, [(sy, z) for sy in (1, -1) for z in JOINT[sy]], 'bearing', Pos(0, 0, 0))
    K.add('jacket joint seal', box(-.5, .5, -HY + 6, HY - 6, J0, J1 - 2) - box(-5, 5, -760, 760, 4980, 6740) - [cyl(175, J0 - 5, J1 + 5, 0, sy * TY) for sy in (1, -1)], 'gasket', per='bearing')
    for n, (q, r, rb, d, neck) in DRAIN.items(): K.add(n + ' flange', flange_disc(q['od'] * .985, r, 12, 4, rb, d), G, frame(q['p'], q['axis']) * Pos(0, 0, -12), **C)
    for f in (liners, tie_rods, doors, water, inside, oiling, numbers, ends):
        t0 = time.time(); f(K)
        if DEBUG: print(f.__name__, round(time.time() - t0, 1), end=' ', flush=True)
    for r in K.rows.values():                                                      # small parts coarse enough for 14 cylinders
        if r['fine'] is None: d = r['solid'].bounding_box().diagonal; r['fine'] = round(max(.35, min(2.5, d * .01)), 2)
    if DEBUG: debug(K)
DEBUG = 0
def joint_bolts(K, at_, per, o):
    """M80 across the joint of two jackets, a flat turned to the wall."""
    n = [o * Pos(64.5, sy * YJ, z) * Rot(0, 90, 0) * Rot(0, 0, 0) for sy, z in at_]; w = tube(41, 58, 0, 9); K.add('jacket joint bolt M80', hex_bolt(80, 129 + 118), PAINT, [q * Pos(0, 0, 9) for q in n], per, fast=True); K.add('jacket joint washer', w, PAINT, n, per, fast=True); m = [o * Pos(-64.5, sy * YJ, z) * Rot(0, -90, 0) for sy, z in at_]; K.add('jacket joint washer', w, PAINT, m, per, fast=True); K.add('jacket joint nut M80', hex_nut(80), PAINT, [q * Pos(0, 0, 9) for q in m], per, fast=True)
def debug(K):
    from cad.dense.run import mesh, COUNT
    t = []
    for r in K.rows.values(): q = len(mesh(r['solid'], r['fine'])[1]) * len(r['at']) * COUNT[r['per']]; t.append((q, r['name'], r['solid'].is_valid))
    t.sort(key=lambda q: -q[0]); print('TRI', sum(q[0] for q in t) // 1000, [(q[1], q[0] // 1000) for q in t[:28]])
def liners(K):
    z = lambda d: ZT - d; body, hone = liner(); K.add('cylinder liner', body, 'cast_iron', fine=.6, **C); [K.add('cylinder liner, honed running surface, ' + n, q, 'steel_ground', fine=.15, **C) for n, q in zip(('port belt', 'middle', 'oil groove belt', 'top'), hone)]
    ah, at_, st = 165, 12, 1.5; K.add('anti-polishing ring', turn([(B - st, z(ah)), (B - st, z(ah - 55)), (B - .3, z(ah - 56)), (B - .3, z(56)), (B - st, z(55)), (B - st, z(1)), (B + at_ - st - .7, z(1)), (B + at_ - st - .7, z(ah))]), 'steel_hot', fine=.1, **C)
    K.add('liner support ring', support_ring(), G, fine=1.8, **C); K.add('liner seat joint', tube(666, 705, ZC - .4, ZC), 'copper', **C)
    K.bolts([Rot(0, 0, 45 * k) * Pos(745, 0, J1 + 116) * Rot(0, 0, 11 * k) for k in range(8)], 24, 116, False, 'cylinder', PAINT, 'support ring')
    K.add('liner water O ring', oring(589.6, 9), 'rubber', [Pos(0, 0, z(d)) for d in (1325, 1350)], **C); K.add('liner jacket O ring', oring(577.4, 14), 'rubber', [Pos(0, 0, d) for d in (6709, 6749)], **C)
    p, q, e = bores(); K.add('cooling bore insulating tube', extrude(RegularPolygon(9.9, 8) - RegularPolygon(7, 8), 170), 'plate_white', [Rot(0, 0, 360 / 54 * (k + .5)) * frame(tuple(p + e * 14), tuple(e)) for k in range(54)], **C)
    half = (turn([(594, 7318), (598, 7318), (598, 8040), (594, 8040)]) & box(-700, 700, 2, 700, 7000, 8200)) + [box(*sorted((sx * 594, sx * 610)), 2, 7, a, a + 60) for sx in (1, -1) for a in (7420, 7660, 7900)]
    half -= [Rot(0, 0, a) * xcyl(37, 560, 640, 0, ZQ) for a in QUILL] + [Rot(0, 0, a) * xcyl(16, 560, 640, 0, 8000) for a in SENSE]
    K.add('water guide jacket, half', half, 'stainless', [Pos(0, 0, 0), Rot(0, 0, 180)], **C); K.bolts([Pos(sx * 603.5, 7, a + 30) * Rot(-90, 0, 0) for sx in (1, -1) for a in (7420, 7660, 7900)], 8, 14, True, 'cylinder', 'stainless', 'water guide jacket clamp')
    K.add('water guide jacket distance piece', cyl(7, 577.2, 593.9), 'brass', [out(a + 9, 0, h) for a in range(0, 360, 60) for h in (7640, 7980)], **C); K.add('water guide jacket outer stop', cyl(7, 598.1, 611.8), 'brass', [out(a + 9, 0, h) for a in range(0, 360, 60) for h in (7640, 7980)], **C)
    low = turn([(684, ZT - 126), (675, ZT - 114), (675, ZT - 106), (704, ZT - 100, 6), (704, ZT - 46, 6), (675, ZT - 40), (675, ZT + 2.8), (738, ZT + 2.8, 4), (738, ZT - 126, 4)]) + [Rot(0, 0, 45 * k) * box(730, 764, -20, 20, ZT - 126, ZT - 100) for k in range(8)]
    low -= [Rot(0, 0, 15 * k) * ngon((690, 0, ZT - 60), (690, 0, ZT + 10), 7) for k in range(24)] + [Rot(0, 0, 45 * k) * (cyl(8.5, ZT - 140, ZT - 90, 742, 0) + cyl(15.5, ZT - 100, ZT - 74, 742, 0)) for k in range(8)]
    K.add('water transfer ring', low, G, **C); K.add('water transfer ring O ring', oring(674.4, 6), 'rubber', [Pos(0, 0, ZT - 116), Pos(0, 0, ZT - 24)], **C)
    a8 = [Rot(0, 0, 45 * k) * Pos(742, 0, 0) for k in range(8)]; K.add('water transfer ring tie bolt', cyl(8, ZC - 20, ZT - 78), 'steel_zinc', a8, **C); K.add('nut M16', pnut(16, 12.8), 'steel_zinc', [a * Pos(0, 0, h) for a in a8 for h in (ZC + .5, ZT - 100, ZT - 126 - 12.9)], **C)
def tie_rods(K):
    AT = [Pos(0, sy * TY, 0) for sy in (1, -1)]; zs = 2600; T = dict(per='bearing')
    th = lambda a, b, r=70, p=14: [q for i in range(int((b - a) / p)) for q in ((r, a + i * p), (r - 3.4, a + i * p + 2.7), (r - 3.4, a + i * p + 3.3))]
    K.add('tie rod, upper half', turn([(0, zs + 1), (66, zs + 1), (70, zs + 6), (70, 7274)] + th(7276, 7470) + [(70, 7472), (62, 7480), (0, 7480)]) - cyl(12, 7440, 7490), 'steel_turned', AT, **T)
    K.add('tie rod, lower half', turn([(0, -2020), (62, -2020), (70, -2010), (70, zs - 6), (66, zs - 1), (0, zs - 1)]), 'steel_turned', AT, **T)
    K.add('tie rod coupling sleeve', turn([(70, zs - 180), (86, zs - 180, 6), (90, zs - 160), (90, zs + 160), (86, zs + 180, 6), (70, zs + 180)]), 'steel_forged', AT, **T); K.add('coupling sleeve lock screw', cap_bolt(12, 16), 'steel_black', [a * Pos(0, 0, zs + s * 120) * Rot(0, 90, 0) * Pos(0, 0, 80) for a in AT for s in (1, -1)], fast=True, **T)
    K.add('tie rod centring bush', tube(70, 92.5, 0, 90) - box(-100, 0, -1.5, 1.5, -1, 91), 'bronze', [a * Pos(0, 0, h) for a in AT for h in (700, 3900, 6300)], **T)
    K.add('tie rod foot ring', turn([(94, J1 - 4), (171, J1 - 4), (171, 7055, 4), (94, 7059)]), 'steel_turned', AT, **T); K.add('tie rod seating ring', turn([(72, 7059), (141, 7059, 3), (141, 7132, 3), (72, 7132)]) - xcyl(9, 80, 160, 0, 7095), 'steel_ground', AT, **T)
    K.add('tie rod nut', ring_nut(140, 138, 140, 8), 'steel_black', [a * Pos(0, 0, 7132) * Rot(0, 0, 9 + 31 * i) for i, a in enumerate(AT)], **T)
    K.add('tie rod hood', turn([(141.3, 7118), (163, 7118, 3), (166, 7128, 2), (166, 7537, 10), (15, 7537), (15, 7523), (154, 7523, 8), (154, 7134), (141.3, 7131)]) - [xcyl(7, s * 140, s * 180, 0, 7170) for s in (1, -1)], G, AT, **T)
    K.add('tie rod hood distance piece', tube(13, 28, 7480, 7523), 'steel_turned', AT, **T)
    K.add('tie rod hood bolt', hex_bolt(24, 90), 'steel_zinc', [a * Pos(0, 0, 7541) for a in AT], fast=True, **T); K.add('tie rod hood washer', washer(24), 'steel_zinc', [a * Pos(0, 0, 7537) for a in AT], fast=True, **T)
def handle(K, f, l=130, name='', proud=36, per='cylinder', mat='steel_painted_green'):
    """Bow handle on a flat face: f looks out along Z, the bow runs along X."""
    K.add(name + ' bow handle', pipe_solid([(-l / 2, 0, 0), (-l / 2, 0, proud), (l / 2, 0, proud), (l / 2, 0, 0)], 13, 18), mat, f, per); K.add(name + ' handle foot', tube(6.6, 13, 0, 5), mat, [f * Pos(s * l / 2, 0, 0) for s in (1, -1)], per)
def rim(s):
    f = s.faces().sort_by(Axis.Z)[-1]; return f.outer_wire().edges()
def doors(K):
    x, z, w, h = DOOR; f = Pos(x, -1088, z) * Rot(90, 0, 0); W, H = w + 130, h + 130; top = rim
    n = [(a, s * (H / 2 - 28)) for s in (1, -1) for a in np.linspace(-W / 2 + 120, W / 2 - 120, 6)] + [(s * (W / 2 - 28), b) for s in (1, -1) for b in np.linspace(-H / 2 + 120, H / 2 - 120, 6)]
    d = soft(plate(W, H, 22, 130, holes=[(a, b, 22) for a, b in n]), 3, top) + soft(Pos(0, 0, 18) * plate(w - 90, h - 90, 16, 90), 6, top); K.add('scavenge space door', d, G, f, **C)
    K.add('scavenge space door gasket', plate(W, H, 3, 130, [(a, b, 24) for a, b in n], (w, h, 110)), 'gasket', f * Pos(0, 0, -3), **C)
    K.bolts([f * Pos(a, b, 22) * Rot(0, 0, 19 * i) for i, (a, b) in enumerate(n)], 20, 25, False, 'cylinder', PAINT, 'scavenge space door'); K.add('door jacking screw', hex_bolt(16, 30), 'steel_zinc', [f * Pos(s * (W / 2 - 70), s * (H / 2 - 62), 22) for s in (1, -1)], fast=True, **C)
    for s in (1, -1): handle(K, f * Pos(s * 200, 60, 34) * Rot(0, 0, 90), 150, 'scavenge space door', 30)
    K.add('door lifting eye', eye_bolt(12), 'steel_zinc', f * Pos(0, H / 2 - 28, 22), fast=True, **C)
    for a, b in EYE:
        g = Pos(a, -1088, b) * Rot(90, 0, 0); m = ring(12, 164, 15); K.add('ring inspection cover', soft(disc(185, 18, 0, [(q.position.X, q.position.Y, 18) for q in m]), 3, top) + soft(Pos(0, 0, 14) * disc(130, 14), 5, top), G, g, **C); K.add('ring inspection cover gasket', disc(185, 3, 143, [(q.position.X, q.position.Y, 20) for q in m]), 'gasket', g * Pos(0, 0, -3), **C)
        K.bolts([g * q * Pos(0, 0, 18) * Rot(0, 0, 23 * i) for i, q in enumerate(m)], 16, 21, False, 'cylinder', PAINT, 'ring inspection cover'); K.add('cover jacking screw', hex_bolt(12, 24), 'steel_zinc', [g * q * Pos(0, 0, 18) for q in ring(2, 164, 0)], fast=True, **C); handle(K, g * Pos(0, 0, 28), 120, 'ring inspection cover', 34)
def water(K):
    """Water comes in high on the exhaust side: a short stub from the support ring to the port, bolted to the ring. Low down the water space has its drain cock."""
    q = P['water_in']['stub']; y1 = q['p'][1]; f = Pos(0, 0, WZ) * Rot(-90, 0, 0); m = 'cooling water inlet '
    K.add(m + 'gasket', tube(46, 60, 742, 743.5), 'gasket', f, **C); K.add(m + 'stub', turn([(46, 743.5), (93, 743.5), (93, 757, 2), (66, 760), (57, 768, 4), (57, y1 - 12), (93, y1 - 12), (93, y1), (46, y1)]) - [a * cyl(8.8, 740, 758) for a in ring(8, 74.6, 22.5)] - [a * cyl(8.8, y1 - 20, y1 + 5) for a in ring(8, 74.6, 0)], G, f, **C)
    K.bolts([f * a * Pos(0, 0, 757) for a in ring(8, 74.6, 22.5)], 16, 16, False, 'cylinder', PAINT, 'cooling water inlet')
    d = Rot(0, 0, DRN); a = lambda r: tuple(np.array(polar(DRN, r, 7325)))
    K.add('water drain nipple', bar(a(725.5), a(788), 13.5), PAINT, **C); c = Pos(*a(820)) * Rot(0, 0, DRN); K.add('water drain ball valve', Rot(0, 90, 0) * (cyl(18, -34, 34) + Pos(0, 0, -34) * extrude(RegularPolygon(23, 6), 15) + Pos(0, 0, 19) * extrude(RegularPolygon(23, 6), 15)) + Sphere(27) + cyl(8, 20, 40), 'brass', c, **C); K.add('water drain cock lever', box(-9, 9, -12, 105, 40, 45), 'plastic_red', c * Rot(0, 0, 70), **C)
    K.add('water drain pipe', rope([a(850), (*a(925)[:2], 7325, 40), (-262, 985, 7325, 40), (-262, 1265, 7325, 40), (-262, 1265, 7051)], 27, 40), PAINT, **C)
def inside(K):
    K.add('scavenge drain grid', disc(92, 6, 0, [(a, b, 16) for a in range(-60, 61, 24) for b in range(-60, 61, 24) if a * a + b * b < 4200]), 'stainless', Pos(560, -700, 4968), **C); K.add('drain grid screw', cap_bolt(8, 16), 'stainless', [Pos(560, -700, 4974) * q for q in ring(4, 82, 45)], fast=True, **C)
    K.add('scavenge space rung', rope([(0, 0, 0), (0, 70, 0), (290, 70, 0), (290, 0, 0)], 22, 30), 'steel_painted_cream', [Pos(-690, -881, z) for z in (5120, 5400, 5680)] , **C)

# ------------------------------------------------------------------ cylinder oil, after the maker's manual: two solenoid distributors A and B a cylinder on the exhaust side, five injection valves each
VALVE = [126 + 36 * k for k in range(10)]                                          # valve 1 to 10, 10 in the middle of the exhaust side; distributor A feeds the odd ones, B the even ones, so either alone still reaches all round
XD, YM, ZM, ZR = 94, 1195, 7085, 7030                                              # half distance of the distributors; pressure main and return main
def pcap(d, l): return rev([(0, -l), (d * .5, -l), (d * .5, 0), (d * .75, 0), (d * .75, d), (d * .4, d), (d * .4, d * .5), (0, d * .5)])
def pnut(d, h, af=None): return extrude(RegularPolygon((af or across(d)) / 2, 6, major_radius=False) - Circle(d / 2), h)
def rope(pts, od, r, n=10):
    """A pipe with n flat sides: for thin lines, where nobody can tell."""
    w = route(pts, r); return sweep(Plane(origin=tuple(pts[0][:3]), z_dir=tuple(Vector(*pts[1][:3]) - Vector(*pts[0][:3]))) * RegularPolygon(od / 2 * 1.02, n), w)
def coil(r, wire, l, turns, n=9):
    """Coil spring of straight pieces, cheap to draw."""
    m = int(turns * n); p = [(r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n), wire / 2 + (l - wire) * i / m) for i in range(m + 1)]
    return sweep(Plane(origin=p[0], z_dir=tuple(Vector(*p[1]) - Vector(*p[0]))) * Rectangle(wire * .9, wire * .9), Polyline(*p), transition=Transition.RIGHT)
def hang(pts, od, n=8): w = Spline(*[Vector(*p) for p in pts]); return sweep(Plane(origin=w @ 0, z_dir=w % 0) * RegularPolygon(od / 2 * 1.03, n), w)
def oiling(K):
    injection_valves(K); lines(K); distributor(K); mains(K); sensors(K)
def injection_valves(K):
    """Drawn after the manual's section: valve, bush through the water space, flange, press plate, two long screws into the liner, six short ones into the ring, O rings, conical shim."""
    q = [out(a, 0, ZQ) for a in VALVE]; A = lambda n, s, m, at_=q, **k: K.add('oil injection valve ' + n, s, m, at_, **C, **k)
    A('body', turn([(1.5, 486), (4.5, 486), (4.5, 499), (11.5, 505), (11.5, 655), (19.5, 658), (19.5, 700), (15, 704), (1.5, 704)]), 'stainless'); A('conical shim', turn([(5, 499.4), (6.2, 500.2), (11.8, 504), (11.8, 505), (5, 500.6)]), 'copper'); A('bush', tube(12, 33.4, 562, 652) - [a * cyl(5.4, 550, 660) for a in ring(2, 24, 40)], 'steel_turned')
    A('O ring', oring(33, 4.8, 4), 'rubber', [a * Pos(0, 0, z) for a in q for z in (573, 643)]); A('gasket', tube(35, 59, 634, 634.8), 'gasket'); s6 = ring(6, 46, 10); A('flange', tube(33.8, 58, 634.8, 652), 'steel_forged'); A('flange screw', pcap(8, 34), 'steel_black', [a * b * Pos(0, 0, 652) for a in q for b in s6], fast=True)
    A('press plate', tube(20, 36, 652, 661) - [a * cyl(5.4, 640, 670) for a in ring(2, 24, 40)], 'steel_forged'); A('long screw', pcap(10, 122), 'steel_black', [a * b * Pos(0, 0, 661) for a in q for b in ring(2, 28, 40)], fast=True); A('coupling', extrude(RegularPolygon(14.5, 6), 14) + cyl(8, 14, 34) - cyl(3, -1, 40), 'steel_zinc', [a * Pos(0, 0, 704) for a in q]); A('union nut', pnut(9, 15, 17), 'steel_zinc', [a * Pos(0, 0, 733) for a in q], fast=True)
def lines(K):
    order = {126: -94, 198: -111, 270: -128, 54: -60, 342: -77, 90: 60, 162: 94, 234: 77, 306: 111, 18: 128}                  # valve angle -> x of its outlet on the distributors
    lift = {126: 8, 162: 6, 198: 4, 234: 2, 270: 0, 54: 7, 18: 5, 342: 3, 306: 1}                                                # height step round the liner: the first to leave runs on top
    for a, xo in order.items():
        end = lambda zl: [(*polar(a, 724, zl), 9), (*polar(a, 724, 7282), 14), (*polar(a, 782, 7318), 18), (*polar(a, 782, ZQ), 14), polar(a, 746, ZQ)]
        if a == 90: w = [(xo, 1104, 7183), (xo, 1080, 7183, 20), (xo, 1000, 7276, 30), (xo, 850, 7276, 40), (0, 785, 7276, 12), (0, 782, ZQ, 14), (0, 746, ZQ)]
        else:
            zl = 7172 + 10.5 * lift[a]; th = math.degrees(math.acos(xo / 724)); to = {54: 54, 18: 18, 342: -18, 306: -54}.get(a, a); w = [(xo, 1104, 7183), (xo, 1078, 7183, 30), (xo, 1000, zl, 30), (*polar(th, 724, zl), 46)] + arc(724, th, to, zl)[1:-1] + end(zl)
        K.add('cylinder oil line', rope(w, 8, 20), 'stainless', **C)
    cl = (108, 144, 180, 216, 252, 72, 36, 0, -36); K.add('oil line comb', box(711.5, 731, -8, 8, 7160, 7168) + box(711.5, 731, -8, 8, 7262, 7270) + box(728.5, 731, -8, 8, 7160, 7270), 'steel_zinc', [Rot(0, 0, a) for a in cl], **C); K.add('oil line comb screw', pcap(6, 26), 'steel_zinc', [out(a, 731, z) for a in cl for z in (7164, 7266)], fast=True, **C)
def distributor(K):
    N = lambda n, s, m, at_=None, **k: K.add('oil distributor ' + n, s, m, at_, **C, **k); up = lambda q: q.edges().filter_by(Axis.Z); two = [Pos(-XD, 0, 0), Pos(XD, 0, 0)]; T = 7164
    N('bracket', soft(box(-190, 190, 1036, 1150, J1, J1 + 14), 10, up) + box(-195, 195, 1056, 1228, T - 14, T) + [yz([(1060, J1 + 13), (1140, J1 + 13), (1158, 7100), (1222, T - 13), (1060, T - 13)], x, x + 12) - xcyl(26, x - 5, x + 20, 1100, 7085) for x in (-176, 164)] - cyl(11.6, T - 20, T + 5, 0, 1195) - cyl(7, T - 20, T + 5, 24, 1212), PAINT); K.bolts([Pos(x, y, J1 + 14) for x in (-120, 0, 120) for y in (1062, 1124)], 16, 15, False, 'cylinder', PAINT, 'oil distributor bracket')
    base = soft(box(-46, 46, 1122, 1226, T, 7352), 5) - [cyl(12, 7290, 7360, sx * 24, 1150) for sx in (1, -1)] - cyl(11, T - 5, 7300, 0, 1195) - xcyl(16, -50, -6, 1172, 7240) - xcyl(16, 6, 50, 1172, 7240) - xcyl(5, -20, 20, 1172, 7240) - bar((0, 1195, 7240), (0, 1172, 7240), 6); N('base', base, 'steel_turned'); K.bolts([Pos(x, y, 7352) for x in (-34, 34) for y in (1134, 1214)], 10, 40, False, 'cylinder', 'steel_black', 'oil distributor base')
    N('flow limiter piston', Rot(0, 90, 0) * turn([(5, -14), (12, -14), (12, 4), (15.6, 4), (15.6, 10), (5, 10)]), 'brass', [Pos(-26, 1172, 7240), Pos(26, 1172, 7240)]); N('flow limiter spring', Rot(0, 90, 0) * coil(13.6, 2, 16, 3), 'steel_bright', [Pos(-40, 1172, 7240), Pos(24, 1172, 7240)])
    N('shut-off valve', cyl(11.8, 7294, 7352) + Pos(0, 0, 7352) * extrude(RegularPolygon(17, 6), 16) + cyl(8, 7368, 7384) + box(-5.5, 5.5, -5.5, 5.5, 7384, 7398), 'steel_zinc', [Pos(sx * 24, 1150, 0) for sx in (1, -1)]); N('blind plug', hex_nut(36, 20) + cyl(18.5, -2, 17), 'steel_black', Pos(0, 1226, 7300) * Rot(-90, 0, 0), fast=True)
    N('valve block', soft(box(-46, 46, 1126, 1220, 7202, 7344), 4) - cyl(15, 7196, 7350, 0, 1172) - [cyl(4.5, 7190, 7350, sx * 38, y) for sx in (1, -1) for y in (1136, 1210)], 'aluminium', two); N('spool', turn([(0, 7214), (14.8, 7214), (14.8, 7236), (8, 7238), (8, 7256), (14.8, 7258), (14.8, 7282), (6, 7284), (6, 7343.8), (0, 7343.8)]), 'steel_ground', [t * Pos(0, 1172, 0) for t in two]); N('spool spring', coil(11, 2.4, 61, 6), 'steel_bright', [t * Pos(0, 1172, 7282.5) for t in two])
    N('distributing piece', soft(box(-46, 46, 1118, 1224, T + .5, 7201), 3) - [ycyl(3, 1110, 1172, 17 * j - 34, 7183) for j in range(5)], 'steel_turned', two)
    K.bolts([t * Pos(sx * 38, y, 7344) for t in two for sx in (1, -1) for y in (1136, 1210)], 8, 146, False, 'cylinder', 'steel_black', 'oil distributor valve block')
    N('solenoid housing', turn([(29, 7344), (34, 7344)] + [q for i in range(6) for q in ((34, 7352 + 14 * i), (36.5, 7352 + 14 * i), (36.5, 7358 + 14 * i), (34, 7358 + 14 * i))] + [(34, 7436), (29, 7436)]), 'steel_painted_black', [t * Pos(0, 1172, 0) for t in two]); N('solenoid coil', tube(11, 28.8, 7352, 7430), 'copper', [t * Pos(0, 1172, 0) for t in two]); N('solenoid armature', turn([(0, 7344), (28.8, 7344), (28.8, 7351.8), (10.6, 7351.8), (10.6, 7386), (0, 7386)]), 'steel_turned', [t * Pos(0, 1172, 0) for t in two]); N('solenoid core', cyl(10.6, 7392, 7436), 'steel_forged', [t * Pos(0, 1172, 0) for t in two]); N('solenoid cap', turn([(0, 7436), (36, 7436), (36, 7446, 3), (13, 7448), (13, 7456), (0, 7456)]), 'steel_zinc', [t * Pos(0, 1172, 0) for t in two]); N('solenoid plug', soft(box(-15, 15, 1206, 1238, 7392, 7424), 4), 'steel_painted_black', two); N('green lamp', cyl(3.4, 0, 4), 'steel_painted_green', [t * Pos(8, 1230, 7424) for t in two])
    N('outlet union', Rot(90, 0, 0) * (hex_nut(8, 14)), 'steel_zinc', [Pos(x, 1118, 7183) for sx in (1, -1) for x in (60 * sx, 77 * sx, 94 * sx, 111 * sx, 128 * sx)], fast=True)
    # pressure transmitters on their own posts
    pt = [Pos(sx * 166, 0, 0) for sx in (1, -1)]; N('transmitter post', box(-16, 16, 1147, 1153, T, 7560) + box(-16, 16, 1147, 1181, T, T + 6), PAINT, pt); K.bolts([t * Pos(0, 1168, T + 6) for t in pt], 8, 6, False, 'cylinder', 'steel_zinc', 'transmitter post')
    N('pressure transmitter', turn([(0, 7432), (8, 7432), (8, 7448), (13, 7450), (13, 7466), (26, 7470, 3), (26, 7532, 3), (0, 7532)]), 'stainless', [t * Pos(0, 1120, 0) for t in pt]); N('transmitter strap', box(-30, 30, 1146.2, 1147, 7494, 7512) + tube(26, 29, 7494, 7512).moved(Location((0, 1120, 0))), 'steel_zinc', pt); N('transmitter cable gland', hex_nut(16, 10) + tube(4, 9, 10, 20), 'brass', [t * Pos(0, 1120, 7532) for t in pt], fast=True)
    for sx, t in zip((1, -1), pt): K.tube_run([(sx * 166, 1120, 7432), (sx * 166, 1120, 7330), (sx * 166, 1185, 7270), (sx * 166, 1185, 7183), (sx * 141, 1185, 7183)], 6, 'stainless', 'cylinder', 'transmitter', r=16)
    # orifice under the base to the return main, and the three-way cocks of the two valve blocks
    K.tube_run([(24, 1212, T - 14), (24, 1232, 7125), (24, 1232, ZR + 6), (24, YM + 13, ZR)], 10, 'copper', 'cylinder', 'orifice return', r=16); N('orifice', hex_nut(16, 20), 'steel_zinc', Pos(24, 1212, T - 34), fast=True)
    for sx in (1, -1):
        x = sx * 94; N('three-way cock', soft(box(-13, 13, 1220, 1246, 7206, 7232), 4) + cyl(5, 7232, 7250, 0, 1233), 'brass', Pos(x, 0, 0)); N('three-way cock lever', box(-5, 5, 1226, 1290, 7250, 7254), 'plastic_red', Pos(x, 0, 0) * Pos(0, 1233, 0) * Rot(0, 0, 25 * sx) * Pos(0, -1233, 0)); K.tube_run([(x, 1236, 7206), (x, 1236, ZR + 8), (x, YM + 13, ZR)], 8, 'copper', 'cylinder', 'distributor drain', r=16)
    K.plate((0, 1226.2, 7250), (0, 1, 0), 60, 34, 'cylinder', 'oil distributor')
def mains(K):
    """Pressure main, low pressure return and the liner water drain along the deck edge, 1.68 m a piece with unions at the girders."""
    e = L.CYL_X[-1]; end = e + 1070; hung = [box(-6, 6, 1150, 1290, 7008, 7150) - xcyl(24.2, -20, 20, YM, ZM) - xcyl(13.7, -20, 20, YM, ZR) - xcyl(17.2, -20, 20, 1265, 7035)][0]
    K.add('oil main hanger', hung, PAINT, [Pos(sx * 150, 0, 0) for sx in (1, -1)], **C)
    far = box(-6, 6, 1060, 1290, J1 + 10, 7118) - xcyl(24.2, -20, 20, YM, ZM) - xcyl(13.7, -20, 20, YM, ZR) - xcyl(17.2, -20, 20, 1265, 7035) + box(-6, 60, 1060, 1150, J1, J1 + 10); K.add('oil main bracket', far, PAINT, [Pos(660, 0, 0)], **C); K.bolts([Pos(694, y, J1 + 10) for y in (1084, 1126)], 12, 11, False, 'cylinder', PAINT, 'oil main bracket')
    for n, od, y, z, m in (('cylinder oil pressure main', 48, YM, ZM, PAINT), ('cylinder oil return main', 27, YM, ZR, PAINT), ('liner water drain main', 34, 1265, 7035, PAINT)):
        r = od / 2; run = lambda a, b: xcyl(r, a, b, y, z); K.add(n, run(-838, 838), m, **C); K.add(n + ' union', Rot(0, 90, 0) * (extrude(RegularPolygon(r * 1.62, 6), 26) + cyl(r * 1.35, -22, 48)), 'steel_zinc', Pos(-13, y, z), 'bearing'); K.add(n + ', gear bay length', run(L.GEAR_X - 453, L.GEAR_X + 453), m); K.add(n + ', free end piece', run(e + 842, end - 12), m); K.add(n + ' flange', flange_disc(od * .985, 62 if od > 40 else 50, 12, 4, 47 if od > 40 else 36, 12), m, Pos(end - 12, y, z) * Rot(0, 90, 0))
    K.add('oil distributor feed', tube(5, 11, ZM + 23.6, 7164) + Pos(0, 0, 7126) * extrude(RegularPolygon(17, 6) - Circle(5), 14), 'steel_zinc', Pos(0, YM, 0), **C)
    # driving end: the pressure retaining valve lets the main down into the return
    x = -1010; K.add('oil main driving end piece', xcyl(24, -960, -842, YM, ZM), PAINT); K.add('return main driving end piece', rope([(-842, YM, ZR), (x, YM, ZR, 20), (x, YM, ZM - 34)], 27, 20, 12), PAINT); K.add('pressure retaining valve', soft(box(x - 34, x + 50, YM - 32, YM + 32, ZM - 34, ZM + 34), 7) + cyl(24, ZM + 30, ZM + 96, x, YM) + Pos(x, YM, ZM + 96) * extrude(RegularPolygon(18, 6), 16) + cyl(7, ZM + 110, ZM + 136, x, YM), 'steel_painted_grey')
    K.add('drain main end cap', xcyl(20, -870, -838.5, 1265, 7035), PAINT); o = Pos(L.GEAR_X - 25, 0, 0); K.add('oil main bracket, gear bay', far, PAINT, o); K.bolts([o * Pos(34, y, J1 + 10) for y in (1084, 1126)], 12, 11, False, 'engine', PAINT, 'oil main bracket'); K.add('valve holder', box(x - 34, x + 34, 1100, 1170, J1, J1 + 8) + box(x - 34, x + 34, 1148, 1164, J1, ZM + 20), PAINT)
def sensors(K):
    """Two liner thermocouples, and one terminal box a cylinder that also takes the solenoids and the pressure transmitters."""
    f = [out(a, 0, 8000) for a in SENSE]; A = lambda n, s, m, at_=f, **k: K.add('liner thermocouple' + n, s, m, at_, **C, **k)
    A('', turn([(0, 522), (3, 522), (3, 700), (7, 702), (7, 742), (0, 742)]), 'stainless'); A(' pocket nut', hex_nut(24, 14) + tube(7.1, 12, -20, 0), 'brass', [q * Pos(0, 0, 722) for q in f], fast=True); A(' head', turn([(0, 742), (16, 742), (16, 768, 3), (6, 772), (0, 772)]), 'steel_zinc'); A(' elbow', cyl(8, 14, 34), 'brass', [q * Pos(0, 0, 757) * Rot(0, 90, 0) for q in f])
    X0, X1, Y0, Y1, Z0, Z1 = 262, 452, 1040, 1136, 7040, 7150; K.add('cylinder terminal box', soft(box(X0, X1, Y0, Y1, Z0, Z1), 7), 'steel_painted_grey', **C); K.add('terminal box lid', soft(box(X0 - 3, X1 + 3, Y0 - 3, Y1 + 3, Z1, Z1 + 12), 3), 'steel_painted_grey', **C); K.add('terminal box lid screw', cap_bolt(6, 14), 'steel_zinc', [Pos(x, y, Z1 + 12) for x in (X0 + 9, X1 - 9) for y in (Y0 + 9, Y1 - 9)], fast=True, **C)
    K.add('terminal box foot', box(-15, 15, Y0 - 24, Y1 + 12, J1, J1 + 6) + box(-15, 15, Y0 + 8, Y1 - 8, J1, Z0), PAINT, [Pos(x, 0, 0) for x in (X0 + 30, X1 - 30)], **C); K.bolts([Pos(x, y, J1 + 6) for x in (X0 + 30, X1 - 30) for y in (Y0 - 12,)], 8, 7, False, 'cylinder', 'steel_zinc', 'terminal box')
    gl = [Pos(X0 + 27 + 34 * i, Y0, 7100) * Rot(90, 0, 0) for i in range(5)] + [Pos(X0, y, 7100) * Rot(0, -90, 0) for y in (1064, 1110)] + [Pos(X1, y, 7100) * Rot(0, 90, 0) for y in (1064, 1110)]; K.add('terminal box gland', pnut(8.4, 11, 21) + tube(4.2, 9.5, 11, 22), 'brass', gl, fast=True, **C); K.add('spare gland plug', cyl(9, 21, 27), 'plastic_red', [gl[4], gl[7]], fast=True, **C)
    ends = [(X0 + 27 + 34 * i, Y0 - 22, 7100) for i in range(4)]
    for a, to, z, g in ((144, 60, 7345, 0), (-36, 48, 7354, 1)):
        r = 716.5; w = [polar(a, 757, 7966), (*polar(a, 757, 7900), 30), (*polar(a, r, 7800), 60), (*polar(a, r, z), 40)] + arc(r, a, to, z)[1:]; K.add('thermocouple cable', rope(w, 8, 40, 8), 'cable', **C); e = w[-1]; u = np.array(e[:2]) / r; b = ends[g]
        K.add('thermocouple cable tail', hang([e, (e[0] + 40 - 20 * g, e[1] + 26 + 14 * g, z - 6), (e[0] * .3 + b[0] * .7 + 14, e[1] * .55 + b[1] * .45, 7150 + 12 * g), (b[0] + 3, b[1] - 60, 7092), b], 8), 'cable', **C)
    cc = [Rot(0, 0, a) * Pos(0, 0, h) for a in SENSE for h in (7760, 7600)]; K.add('cable clip', box(711.5, 713, -14, 14, 0, 14) + box(720.8, 722.2, -5, 5, 0, 14) + box(712, 722, 4.3, 5.7, 0, 14) + box(712, 722, -5.7, -4.3, 0, 14), 'steel_zinc', cc, **C); K.add('cable rest', box(711.5, 724, -7, 7, -8, -4.2) + box(721, 724, -7, 7, -8, 18), 'steel_zinc', [Rot(0, 0, a) * Pos(0, 0, 7345) for a in (144, 108, 72, 36, 0, -34)], **C)
    for sx, t in ((-1, 1), (1, 0)):                                                # from solenoid plugs and transmitters down behind the unit to the box
        K.add('solenoid cable', hang([(sx * 94, 1238, 7408), (sx * 94 + 26, 1262, 7396), (sx * 94 + 60, 1240, 7290 + 20 * t), (214, 1200 + 14 * t, 7190 + 18 * t), (238, 1110 if not t else 1150, 7130 + 22 * t), (226, 1064 + 46 * t, 7112), (X0 - 22, 1064 + 46 * t, 7100)], 8), 'cable', **C)
        K.add('transmitter cable', hang([(sx * 166, 1120, 7550), (sx * 166 + 6, 1112, 7582), (sx * 166 + 34, 1086, 7560), (sx * 130 + 96, 1052 - 10 * t, 7330), (ends[2 + t][0] - 16, 1000, 7150 - 10 * t), (ends[2 + t][0], ends[2 + t][1] - 30, 7092), ends[2 + t]], 8), 'cable_blue', **C)
def numbers(K):
    for i, x in enumerate(L.CYL_X, 1):
        P1_, P2_ = Pos(x + 5, -HY, 6915) * Rot(90, 0, 0), Pos(x - 430, HY, 6920) * Rot(-90, 0, 0) * Rot(0, 0, 180); K.add('cylinder number plate', plate(230, 130, 3, 10), 'steel_painted_white', [P1_, P2_]); K.add('cylinder number', extrude(Text(str(i), 120), 1.2), 'steel_painted_black', [q * Pos(0, 0, 3) for q in (P1_, P2_)]); K.add('number plate screw', pcap(8, 12), 'steel_zinc', [q * Pos(sx * 102, sy * 52, 3) for q in (P1_, P2_) for sx in (1, -1) for sy in (1, -1)], fast=True)
    K.add('check bore fitting', hex_nut(16, 12) + cyl(8, -14, 0) + cyl(9, 12, 20), 'brass', Pos(330, -HY, 6905) * Rot(90, 0, 0), fast=True, **C)
    K.add('lifting eye bolt M48', cyl(24, -70, 4) + turn([(0, 0), (48, 0), (48, 14, 3), (30, 20), (0, 20)]) + Pos(0, 0, 70) * Rot(90, 0, 0) * oring(46, 34, 10), PAINT, [Pos(x, y, J1) for x, y in ((-300, -1070), (300, -1070))], fast=True, **C)
    S = Pos(-560, -940, 5500) * Rot(90, 0, 0)                                      # temperature sensor of the scavenge space (the manual asks for its alarm)
    K.add('piston underside temperature sensor', turn([(0, -200), (5, -200), (5, 0), (9, 0), (9, 40), (0, 40)]), 'stainless', S, **C); K.add('sensor boss nut', pnut(18, 16, 36), 'brass', S, fast=True, **C); K.add('sensor head', turn([(0, 40), (22, 40), (22, 74, 5), (0, 78)]) + Pos(0, -26, 56) * Rot(90, 0, 0) * (cyl(9, -8, 16) + extrude(RegularPolygon(11, 6), 8)), 'steel_painted_grey', S, **C)
def ends(K):
    """The narrow middle piece at the gear bay and the two end pieces that take the outer half of the last tie rods."""
    hx = (L.GEAR_X - L.CYL_X[6]) - 840.5; s = box(-hx, hx, -HY, HY, J0, J1); jz = {-1: JOINT[-1], 1: JOINT[1]}
    for sy in (1, -1): s -= [pocket(sx * hx - sx * 64.5 - sx * 170 if sx > 0 else -hx + 64.5, hx - 64.5 if sx > 0 else -hx + 64.5 + 170, a, b, 1036, sy) for sx in (1, -1) for a, b in ((4885, 5190), (5230, 6000), (6040, 6800))] + [pocket(-205, 205, 4885, 5090, 940, sy), pocket(-205, 205, 6410, 6800, 900, sy)] + [soft(box(-210, 210, *sorted((sy * 1085, sy * 1300)), 5130, 6370), 12)]
    core = soft(box(-hx + 60, hx - 60, -WI, WI, 4968, 6380), 50) - [box(*sorted((sx * 318, sx * 500)), *sorted((sy * 770, sy * 1060)), 4900, 6400) for sx in (1, -1) for sy in (1, -1)] - [box(-500, 500, y - 20, y + 20, 4900, 6400) - ycyl(260, y - 30, y + 30, 0, 5700) for y in (-380, 380)]
    top = soft(box(-hx + 60, hx - 60, -740, 740, 6440, 6860), 40) - [box(-500, 500, y - 18, y + 18, 6400, 6900) for y in (-380, 380)]; win = xz(rect(-140, 140, 5240, 6260, 70), -1300, 1300)
    s = s - core - win - top - cyl(230, 6840, J1 + 5) - cyl(200, 6300, 6500) - [cyl(93, J0 - 5, J1 + 5, sx * (hx + .5), sy * TY) for sx in (1, -1) for sy in (1, -1)] - [cyl(174, J1 - 4, J1 + 5, sx * (hx + .5), sy * TY) for sx in (1, -1) for sy in (1, -1)] - [xcyl(41.5, sx * 360, sx * 500, sy * YJ, z) for sx in (1, -1) for sy in (1, -1) for z in jz[sy]] - [cyl(23, J0 - 5, J0 + 100, x, sy * 1100) for x in (-300, -100, 100, 300) for sy in (1, -1)]
    at_ = Pos(L.GEAR_X, 0, 0); K.add('gear bay jacket casting', s, G, at_); n = [(a, sz * 580) for sz in (1, -1) for a in (-130, -45, 45, 130)] + [(sx * 178, b) for sx in (1, -1) for b in np.linspace(-500, 500, 9)]
    for sy in (1, -1):
        g = at_ * Pos(0, sy * 1085, 5750) * Rot(-90 * sy, 0, 0); K.add('gear bay cover', soft(plate(412, 1222, 22, 50, [(a, b, 26) for a, b in n]), 3, rim) + soft(Pos(0, 0, 18) * plate(280, 1000, 14, 50), 5, rim), G, g * Pos(0, 0, 3)); K.add('gear bay cover gasket', plate(412, 1222, 3, 50, [(a, b, 26) for a, b in n], (290, 1030, 72)), 'gasket', g)
        K.bolts([g * Pos(a, b, 25) * Rot(0, 0, 17 * i) for i, (a, b) in enumerate(n)], 24, 25, False, 'engine', PAINT, 'gear bay cover'); K.add('eye bolt', eye_bolt(16), 'steel_zinc', [g * Pos(sx * 90, 611, 14) * Rot(-90, 0, 0) for sx in (1, -1)], fast=True)
        for sx in (1, -1): handle(K, g * Pos(sx * 90, 0, 35) * Rot(0, 0, 90), 150, 'gear bay cover', 30, 'engine')
    K.bolts([at_ * Pos(x, sy * 1100, 4885) for x in (-300, -100, 100, 300) for sy in (1, -1)], 42, 85, False, 'engine', PAINT, 'jacket foot')
    m = ring(12, 262, 15); K.add('gear bay deck cover', disc(290, 14, 0, [(q.position.X, q.position.Y, 22) for q in m]) + box(-150, 150, -8, 8, 13, 19) + box(-8, 8, -150, 150, 13, 19), G, at_ * Pos(0, 0, J1 + 2)); K.add('gear bay deck cover gasket', disc(290, 2, 232, [(q.position.X, q.position.Y, 22) for q in m]), 'gasket', at_ * Pos(0, 0, J1)); K.bolts([at_ * q * Pos(0, 0, J1 + 16) for q in m], 20, 16, False, 'engine', PAINT, 'gear bay deck cover')
    K.add('gear bay rung', rope([(-150, 0, 0), (-150, 80, 0), (150, 80, 0), (150, 0, 0)], 22, 30), 'steel_painted_cream', [at_ * Pos(395, 0, z) * Rot(0, 0, 90) for z in range(5100, 6350, 300)])
    e = box(-219.5, 0, -HY, HY, J0, J1); ys = [(-770, -270), (-240, 240), (270, 770)]; zs = [(4885, 5500), (5530, 6170), (6200, 6850)]
    e -= [soft(box(-400, -70, a, b, c, d), 26) for a, b in ys for c, d in zs] + [soft(box(-400, -64.5, *sorted((sy * 1036, sy * 1400)), c, d), 24) for sy in (1, -1) for c, d in ((4885, 5530), (5570, 6250), (6290, 6800))]
    e = e - [cyl(93, J0 - 5, J1 + 5, .5, sy * TY) for sy in (1, -1)] - [cyl(174, J1 - 4, J1 + 5, .5, sy * TY) for sy in (1, -1)] - [xcyl(41.5, -100, 20, sy * YJ, z) for sy in (1, -1) for z in jz[sy]] - [cyl(23, J0 - 5, J0 + 100, -145, y) for y in (-1100, -650, -400, -120, 120, 400, 650, 1100)]
    e2 = mirror(e, Plane.YZ); last = L.CYL_X[-1] + 840.5; K.add('jacket end piece, driving end', e, G, Pos(-840.5, 0, 0)); K.add('jacket end piece, free end', e2, G, Pos(last, 0, 0)); K.bolts([Pos(x, y, 4885) for x in (-985.5, last + 145) for y in (-1100, -650, -400, -120, 120, 400, 650, 1100)], 42, 85, False, 'engine', PAINT, 'jacket foot')
SHOTS = {'gear': dict(eye=(9300, -5600, 9000), at=(11300, -900, 6200), fov=34), 'gearcut': dict(eye=(9900, -4600, 8300), at=(11375, 0, 5900), fov=36, cut=(9000, 11375, -3000, 100, 4000, 9000)), 'freeend': dict(eye=(26800, 3600, 8500), at=(23700, 300, 6500), fov=34), 'drive': dict(eye=(-3400, 3600, 8300), at=(-800, 700, 6500), fov=34),
 'joint': dict(eye=(-2700, 0, 7600), at=(0, 0, 6900), fov=40, cut=(-3000, -400, -1300, 1300, 6930, 9000)), 'oil': dict(eye=(900, 2700, 8300), at=(20, 1060, 7300), fov=26), 'close': dict(eye=(-2600, -4200, 8600), at=(0, -900, 6400), fov=34), 'fuel': dict(eye=(-300, -5200, 6100), at=(0, -1000, 6200), fov=36), 'top': dict(eye=(-1500, -1900, 9800), at=(100, -300, 7300), fov=36),
 'cut': dict(eye=(-1700, -5600, 8200), at=(0, 0, 6600), fov=36, ratio=1, cut=(-3000, 0, -3000, 0, 4000, 9000)), 'air': dict(eye=(900, 4300, 6700), at=(0, 1000, 6100), fov=36), 'collar': dict(eye=(-1500, -2600, 8300), at=(-250, 0, 8050), fov=26, cut=(-3000, 0, -3000, 0, 4000, 9000)),
 'sip': dict(eye=(-900, -1500, 7750), at=(-560, -190, 7420), fov=16, cut=(-3000, 3000, -3000, -199, 6900, 9000)), 'unit': dict(eye=(-700, 2300, 7650), at=(0, 1150, 7270), fov=24, cut=(-3000, 3000, 1172, 4000, 7168, 8000))}
