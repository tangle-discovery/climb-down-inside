"""Scavenge air receiver, charging modules (hood, heater, cooler, water separator), suction boxes and auxiliary blowers, after the maker's sheets: FD11 PDF 5 and 6 (outline, cross section), 34 (drains), 40 (water separator),
217 (cooler), operating manual PDF 271 (receiver, flaps, suction box), 278 (blower), 281 (charging module). Air comes down from the turbocharger through hood, heater and cooler into the lower casing, turns through the
separator, rises into the pre-space, lifts the hinged flaps of the longitudinal wall into the receiver and goes to the cylinders. The blowers suck out of the pre-space through the flaps of the suction box and blow into the receiver.
Assumed: plate 10 to 28 mm, tubes 22 mm at 45 x 42, fins drawn every 18 mm (the real pitch is finer), blower wheel 880, motor 550 across, bolt sizes; read off the sheets to about 20 mm: everything else."""
from cad.dense.kit import *
G, CG, CR, GY, ZN, SS, RAW, BK = 'steel_painted_green', 'cast_painted_green', 'steel_painted_cream', 'steel_painted_grey', 'steel_zinc', 'stainless', 'steel_plate_raw', 'steel_painted_black'
P = L.PORTS; TX, CX, GX = L.TURBO_X, L.CYL_X, L.BEARING_X; SX = [x for x in P['suction_box']['x'] if x < CX[-1]]; SIDE = [P['cooler_water']['side'][i % 4] for i in range(len(TX))]
YJ, YB, YD, TOP, HM, HB = 1155, 1188, 1960, P['scav_receiver']['top'], 1230, P['suction_box']['half']          # jacket face, inside of the back plate, the division's receiver side, top, half length of a module and of a suction box
HALF = ((CX[0] - 1180, L.GEAR_X - 415), (L.GEAR_X + 415, CX[-1] + 1180)); DUCT = (2701, 4975, 450)                   # the round duct that joins the pre-spaces: y, z, radius
def regions(a, b):
    """The receiver's stretches from a to b: plain ('rc'), charging module ('mod'), room under a suction box ('box')."""
    out, x = [], a
    for u, v, k in sorted([(t - HM, t + HM, 'mod') for t in TX if a < t < b] + [(q - HB, q + HB, 'box') for q in SX if a < q < b]):
        if u > x + 1: out.append((x, u, 'rc'))
        out.append((u, v, k)); x = v
    return out + ([(x, b, 'rc')] if b > x + 1 else [])
REG = [r for h in HALF for r in regions(*h)]
FX = lambda x, y=0, z=0: frame((x, y, z), (1, 0, 0), (0, 1, 0))      # drawn (u, v, w) -> (Y, Z, +X)
FXm = lambda x, y=0, z=0: frame((x, y, z), (-1, 0, 0), (0, -1, 0))   # (-Y, Z, -X)
FY = lambda x, y, z: frame((x, y, z), (0, 1, 0), (-1, 0, 0))         # (-X, Z, +Y)
FYm = lambda x, y, z: frame((x, y, z), (0, -1, 0), (1, 0, 0))        # (X, Z, -Y)

# ------------------------------------------------------------------ own shapes
def rr(w, h, r, n):
    """n places evenly along a rounded rectangle."""
    r = max(r, .01); a, b = w - 2 * r, h - 2 * r; q = math.pi * r / 2; per = 2 * (a + b) + 4 * q; out = []
    for i in range(n):
        s = (i + .5) * per / n
        for k, (l, c) in enumerate(((a, (w / 2 - r, h / 2 - r)), (b, (-w / 2 + r, h / 2 - r)), (a, (-w / 2 + r, -h / 2 + r)), (b, (w / 2 - r, -h / 2 + r)))):
            d = ((-1, 0), (0, -1), (1, 0), (0, 1))[k]; o = ((0, 1), (-1, 0), (0, -1), (1, 0))[k]
            if s < l: st = ((w / 2 - r, h / 2 - r), (-w / 2 + r, h / 2 - r), (-w / 2 + r, -h / 2 + r), (w / 2 - r, -h / 2 + r))[k]; out.append((st[0] + d[0] * s + o[0] * r, st[1] + d[1] * s + o[1] * r)); break
            s -= l
            if s < q: t = s / r; e = ((-w / 2 + r, h / 2 - r), (-w / 2 + r, -h / 2 + r), (w / 2 - r, -h / 2 + r), (w / 2 - r, h / 2 - r))[k]; out.append((e[0] + r * (o[0] * math.cos(t) + d[0] * math.sin(t)), e[1] + r * (o[1] * math.cos(t) + d[1] * math.sin(t)))); break
            s -= q
    return out
def ngon(x, y, r, n): return [(x + r * math.cos(2 * math.pi * (i + .5) / n), y + r * math.sin(2 * math.pi * (i + .5) / n)) for i in range(n)]
def rect(x, y, w, h): return [(x - w / 2, y - h / 2), (x + w / 2, y - h / 2), (x + w / 2, y + h / 2), (x - w / 2, y + h / 2)]
def rrect(x, y, w, h, r, n=5):
    out = []
    for cx, cy, a0 in ((w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, 90), (-w / 2 + r, -h / 2 + r, 180), (w / 2 - r, -h / 2 + r, 270)): out += [(x + cx + r * math.cos(math.radians(a0 + 90 * i / n)), y + cy + r * math.sin(math.radians(a0 + 90 * i / n))) for i in range(n + 1)]
    return out
def drilled(w, h, pts, r, t): return extrude(Face(Wire.make_polygon([Vector(a, b, 0) for a, b in rect(0, 0, w, h)], close=True), [Wire.make_circle(r, Plane(origin=(x, y, 0))) for x, y in pts]), t)
def holed(outer, holes, t):
    """Plate from an outline with many holes, all as point lists: quick even with hundreds."""
    w = lambda p: Wire.make_polygon([Vector(a, b, 0) for a, b in p], close=True); return extrude(Face(w(outer), [w(h) for h in holes]), t)
@memo
def scr(d, l):
    """Light hexagon screw for places with thousands."""
    return extrude(RegularPolygon(across(d) / 2, 6, major_radius=False), d * .65) + cyl(d / 2, -l, .5)
@memo
def head(d, h, rim=0):
    """Hexagon with a chamfer, light: there are thousands of them."""
    a = across(d) / 2; s = extrude(RegularPolygon(a, 6, major_radius=False), h * .74 + rim) + Pos(0, 0, h * .74 + rim) * extrude(RegularPolygon(a, 6, major_radius=False), h * .26, taper=38); return s + extrude(RegularPolygon(d, 14), rim) if rim else s
@memo
def hbolt(d, l): return head(d, d * .65, d * .16) + extrude(RegularPolygon(d / 2, 10), -l)
@memo
def tail(d, l): return extrude(RegularPolygon(d / 2, 10), l) + Pos(0, 0, l) * extrude(RegularPolygon(d / 2, 10), d * .14, taper=40)
def bolts(K, at, d, grip, nut=True, per='engine', mat='steel_bright', name=''):
    K.add(name + f' bolt M{d}', hbolt(d, grip + d * 1.25 if nut else grip + d), mat, at, per, fast=True)
    if nut: K.add(name + f' nut M{d}', head(d, d * .8, d * .16), mat, [a * Pos(0, 0, -grip) * Rot(180, 0, 13) for a in at], per, fast=True)
def studs(K, at, d, out, per='engine', mat='steel_bright', name=''):
    K.add(name + f' stud M{d}', tail(d, out + d * .8), mat, [a * Pos(0, 0, -d * .8) for a in at], per, fast=True); K.add(name + f' nut M{d}', head(d, d * .8, d * .16), mat, at, per, fast=True)
def ybox(cx, cz, w, h, y0, y1): return box(cx - w / 2, cx + w / 2, y0, y1, cz - h / 2, cz + h / 2)
def yframe(cx, cz, w, h, ww, wh, y0, y1): return ybox(cx, cz, w, h, y0, y1) - ybox(cx, cz, ww, wh, y0 - 5, y1 + 5)
def ycyl(r, y0, y1, x, z): return Pos(x, (y0 + y1) / 2, z) * Rot(90, 0, 0) * Cylinder(r, abs(y1 - y0))
def xcyl(r, x0, x1, y, z): return Pos((x0 + x1) / 2, y, z) * Rot(0, 90, 0) * Cylinder(r, abs(x1 - x0))
@memo
def bow(w, h, d):
    """Bow handle standing on z = 0, feet w apart along x."""
    return pipe_solid([(-w / 2, 0, -1), (-w / 2, 0, h), (w / 2, 0, h), (w / 2, 0, -1)], d, d * 2) + Pos(-w / 2, 0, 2) * Cylinder(d * 1.2, 4) + Pos(w / 2, 0, 2) * Cylinder(d * 1.2, 4)
@memo
def bellow(ri, h, pitch, n):
    """Folded expansion piece along z from 0 to n * pitch, 2.5 mm wall."""
    o, i = [], []
    for k in range(n):
        z = k * pitch; q = [(0, 0), (0, .12), (.5, .22), (1, .34), (1, .66), (.5, .78), (0, .88)]; o += [(ri + 2.5 + h * a, z + pitch * b) for a, b in q]; i += [(ri + h * a - (0 if a < .9 else 0), z + pitch * (b + (.05 if b < .5 else -.05) * (a > 0))) for a, b in q]
    return rev([(ri, 0)] + o[1:] + [(ri + 2.5, n * pitch), (ri, n * pitch)] + i[1:][::-1])
@memo
def number(s, h=120): return extrude(Text(s, h, align=(Align.CENTER, Align.CENTER)), .8)
def cock(K, f, d, name, per='engine', lever='plastic_red', turn=0):
    """Small ball cock on frame f, its bore along z."""
    K.add(name + ' cock body', cyl(d * .8, 0, d * 3.2) + Pos(0, 0, d * 1.6) * Sphere(d * 1.05) + extrude(RegularPolygon(d, 6), d * .7) + Pos(0, 0, d * 2.5) * extrude(RegularPolygon(d, 6), d * .7) + Pos(d * 1.1, 0, d * 1.6) * Rot(0, 90, 0) * Cylinder(d * .35, d * .9), 'brass', f, per); K.add(name + ' cock lever', Pos(d * 1.5, 0, d * 1.6) * Rot(turn, 0, 0) * (box(0, 4, -d * .5, d * .5, -d * .5, d * 3.4) + box(0, d * .5, -d * .4, d * .4, d * 2.4, d * 3.6)), lever, f, per)
def cable(K, pts, d=12, name='sensor', per='engine', mat='cable', r=60): K.add(name + ' cable', pipe_solid(pts, d, r), mat, None, per)
def cover(K, f, d, name, n=12, bolt=20, per='engine', mat=G, dogs=False, handles=True, t=16):
    """Round cover on a pad ring: seal, studs with nuts or swing dogs, two bow handles, two jacking screws."""
    R = d / 2; K.add(name + ' cover ring', tube(R, R + 70, 0, 22), mat, f, per); K.add(name + ' cover seal', tube(R + 6, R + 26, 22, 26), 'rubber', f, per)
    K.add(name + ' cover', rev([(0, 26), (R + 66, 26), (R + 66, 26 + t), (R * .82, 26 + t), (R * .7, 38 + t), (0, 38 + t)]) if not dogs else rev([(0, 26), (R + 34, 26), (R + 34, 26 + t), (R * .82, 26 + t), (R * .7, 40 + t), (0, 40 + t)]), mat, f, per); at = [f * a for a in ring(n, R + 46, 7)]
    if dogs:
        K.add(name + ' swing dog', box(-13, 13, -60, 22, 26 + t, 40 + t) + box(-13, 13, 4, 22, 22, 26 + t), 'steel_painted_black', [a * Rot(0, 0, -90) for a in at], per); K.add(name + ' dog stud', stud(16, 78), ZN, at, per, 'fixed', True); K.add(name + ' dog wing nut', hex_nut(16, 16) + [Rot(0, 0, 0) * Pos(s * 20, 0, 12) * Rot(0, s * 25, 0) * Box(24, 5, 16) for s in (1, -1)], 'brass', [a * Rot(0, 0, 31 * i) * Pos(0, 0, 40 + t) for i, a in enumerate(at)], per, 'fixed', True)
    else: studs(K, [a * Pos(0, 0, 26 + t) for a in at], bolt, bolt * 1.7, per, ZN, name); K.add(name + ' jacking screw', scr(12, 30), ZN, [f * a * Pos(0, 0, 26 + t) for a in ring(2, R + 46, 7 + 180 / n)], per, 'fixed', True)
    if handles: K.add(name + ' bow handle', bow(130, 45, 14), 'steel_painted_black', [f * Pos(0, s * R * .38, 38 + t + 2 * dogs) for s in (1, -1)], per)

def mir(s): return mirror(s, Plane.YZ)
def yz(outer, holes, x0, x1):
    """Plate across the engine from x0 to x1: outline and holes as (y, z)."""
    return FX(min(x0, x1)) * holed(outer, holes, abs(x1 - x0))
def path(pr, x):
    """Edges through a list of (y, z) points; ('a', mid, end) is an arc."""
    q = lambda p: (x, p[0], p[1]); e, last = [], pr[0]
    for p in pr[1:]:
        if p[0] == 'a': e.append(ThreePointArc(q(last), q(p[1]), q(p[2]))); last = p[2]
        else: e.append(Line(q(last), q(p))); last = p
    return e, last
def back(pr):
    pts = [p[2] if p[0] == 'a' else p for p in pr]; out = [pts[-1]]
    for i in range(len(pr) - 1, 0, -1): out.append(('a', pr[i][1], pts[i - 1]) if pr[i][0] == 'a' else pts[i - 1])
    return out
def strip(prof, d0, d1, x0, x1):
    """Bent plate between two offsets of a profile, from x0 to x1."""
    a, b = prof(d0), back(prof(d1)); e, l = path(a, x0); f, m = path(b, x0); q = lambda p: (x0, p[0], p[1]); return extrude(make_face(Wire(e + [Line(q(l), q(b[0]))] + f + [Line(q(m), q(a[0]))])), amount=x1 - x0, dir=(1, 0, 0))
def full(pr, x0, x1): e, l = path(pr, x0); return extrude(make_face(Wire(e + [Line((x0, *l), (x0, *pr[0]))])), amount=x1 - x0, dir=(1, 0, 0))
def flat(pr, n=8):
    """The profile as plain points."""
    out = [pr[0]]
    for p in pr[1:]:
        if p[0] != 'a': out.append(p); continue
        (ax, ay), (bx, by), (cx, cy) = out[-1], p[1], p[2]; d = 2 * (ax * (by - cy) + bx * (cy - ay) + cx * (ay - by)); ux = ((ax * ax + ay * ay) * (by - cy) + (bx * bx + by * by) * (cy - ay) + (cx * cx + cy * cy) * (ay - by)) / d; uy = ((ax * ax + ay * ay) * (cx - bx) + (bx * bx + by * by) * (ax - cx) + (cx * cx + cy * cy) * (bx - ax)) / d
        a0, a1, a2 = (math.atan2(q[1] - uy, q[0] - ux) for q in (out[-1], p[1], p[2])); r = math.hypot(ax - ux, ay - uy); t = (a2 - a0 + math.pi) % (2 * math.pi) - math.pi; out += [(ux + r * math.cos(a0 + t * i / n), uy + r * math.sin(a0 + t * i / n)) for i in range(1, n + 1)]
    return out
S57, C57 = math.sin(math.radians(57)), math.cos(math.radians(57))
def rcp(d, y0=YB, zt=None):
    """The receiver's skin between the modules (manual PDF 271, view III), d inside its outer face: flat bottom, round belly, slope, straight wall."""
    r = 800 - d; c = lambda t: (1415 + r * math.sin(math.radians(t)), 5624 - r * math.cos(math.radians(t))); e = c(57); t = (2595 - d - e[0]) / C57; return [(y0, 4824 + d), (1415, 4824 + d), ('a', c(28.5), e), (2595 - d, e[1] + t * S57), (2595 - d, zt or TOP - 26)]
def low(d):
    """The lower casing's skin (FD11 PDF 6), d inside its outer face."""
    a, b = 1412 - d, 965 - d; q = math.sqrt(.5); return [(5312 - d, 4376), (5312 - d, 3602), ('a', (3900 + a * q, 3602 - a * q), (3900, 2190 + d)), (3180, 2190 + d), ('a', (3180 - b * q, 3155 - b * q), (2215 + d, 3155)), (2215 + d, 4222 + d * .6), (1975 + d * 1.5, 4376)]
def hood(d):
    r = 705 - d; q = math.sqrt(.5); return [(4180 - r, 5384), (4180 - r, 5392), ('a', (4180 - r * q, 5390 + r * q), (4180 + d * .1, 6095 - d)), (5110 - d * .3, 5930 - d), (5312 - d, 5790 - d * .5), (5312 - d, 5384)]
WEB = [(1940, 4376), (1940, 4330), (2165, 4245), (2165, 3150), (2270, 2560), (2560, 2119), (4420, 2119), (4960, 2560), (5260, 3100), (5330, 3560), (5330, 4376)]
def oval(K, f, w, h, name, per='engine', n=14, mat=G, ports=False, hinge=1, wall=20):
    """Oval cover on two hinges with a ring of studs, two bow handles and a grab nut, as on the module's side (manual items 6, 15 and 15a)."""
    r = min(w, h) / 2 - 1; K.add(name + ' frame', plate(w + 130, h + 130, 16, r + 60, window=(w, h, r)), mat, f, per); K.add(name + ' seal', plate(w + 40, h + 40, 5, r + 18, window=(w + 4, h + 4, r)), 'rubber', f * Pos(0, 0, 16), per)
    K.add(name, soft(plate(w + 120, h + 120, 16, r + 55, holes=[(0, s * h * .22, 150) for s in (1, -1)] if ports else ()), 2) + (Compound([plate(12, h * .8, 14), Pos(0, 0, 0) * plate(w * .8, 12, 14)]).moved(Pos(0, 0, 15)) if not ports else Pos(0, 0, 0) * box(-w * .4, w * .4, -5, 5, 15, 30)), mat, f * Pos(0, 0, 21), per)
    at = [f * Pos(x, y, 37) for x, y in rr(w + 92, h + 92, r + 44, n)]; studs(K, at, 16, 26, per, ZN, name)
    if ports:
        for s in (1, -1): K.add(name + ' blank', rev([(0, 0), (102, 0), (102, 14), (70, 14), (60, 20), (0, 20)]), mat, f * Pos(0, s * h * .22, 37), per); K.add(name + ' blank screw', scr(12, 26), ZN, [f * Pos(0, s * h * .22, 51) * a for a in ring(8, 86)], per, 'fixed', True)
    u = hinge * (w / 2 + 88); K.add(name + ' hinge', box(-hinge * 0 - 40, 40, -28, 28, 16, 30) + Pos(0, 0, 42) * Rot(90, 0, 0) * Cylinder(13, 90) + box(-(60 if hinge > 0 else -10), (-10 if hinge > 0 else 60), -14, 14, 37, 48), GY, [f * Pos(u, s * h * .27, 0) for s in (1, -1)], per); K.add(name + ' hinge pin', Rot(90, 0, 0) * Cylinder(8, 118), 'steel_bright', [f * Pos(u, s * h * .27, 42) for s in (1, -1)], per)
    K.add(name + ' bow handle', bow(150, 50, 15), BK, [f * Pos(-hinge * w * (.3 if not ports else .42), 0, 37) * Rot(0, 0, 90)], per); K.add(name + ' jacking screw', scr(16, 34), ZN, [f * Pos(0, s * (h / 2 + 46), 37) for s in (1, -1)], per, 'fixed', True)
def elbow(p0, p1, p2, r, w=None):
    """Two straight pieces of pipe welded on a mitre; w: wall, else solid."""
    a, b, c = (Vector(*p) for p in (p0, p1, p2)); d1, d2 = (b - a).normalized(), (c - b).normalized(); n = (d1 + d2).normalized(); T = lambda l: tube(r - w, r, 0, l) if w else cyl(r, 0, l); half = frame(p1, tuple(n)) * box(-4000, 4000, -4000, 4000, -8000, 0); one = frame(p0, tuple(d1)) * T((b - a).length + r * 1.2) & half
    two = frame(tuple(c), tuple(-d2)) * T((c - b).length + r * 1.2) - half; return one + two
def seam(K, at, l, name='weld bead', mat=G, r=6): K.add(name, Rot(0, 90, 0) * Cylinder(r, l), mat, at)

# ------------------------------------------------------------------ the receiver
PADS = [x for x in GX if min(abs(x - v) for v in (840, 9240 + L.MID * 0, 13510 + L.MID, 21910 + L.FREE)) < 5]
def receiver(K):
    pad = [box(x - 221, x + 221, 1959, 2592, 6870, 6960) for x in PADS]; bx = [(x + s * 1270, s) for x in SX for s in (-1, 1)]
    out1 = [box(x - 262, x + 262, 1262, 1826, 6900, 6960) for x, s in bx]
    for a, b in HALF:
        cyls = [x for x in CX if a < x < b]; m, w = (a + b) / 2, b - a; hz = (4824 + TOP - 26) / 2; h = TOP - 26 - 4824; ho = [rrect(x - m, 5900 - hz, 900, 1100, 200) for x in cyls]
        K.add('receiver back plate', holed(rect(0, 0, w, h), ho, 30), G, FYm(m, YB, hz)); K.add('receiver back plate coating', holed(rect(0, 0, w - 40, h - 40), ho, .8), CR, FYm(m, YB + .8, hz))
        K.add('cylinder opening gasket', holed(rrect(0, 0, 1080, 1280, 250), [rrect(0, 0, 900, 1100, 200)], 3), 'gasket', [FYm(x, YJ + 3, 5900) for x in cyls]); at = [FY(x + u, YB, 5900 + v) for x in cyls for u, v in rr(1020, 1220, 255, 22)]
        K.add('opening stud M30', stud(30, 138), 'steel_bright', [q * Pos(0, 0, -73) for q in at], fast=True); K.add('opening washer 30', washer(30), 'steel_bright', at, fast=True); K.add('opening nut M30', head(30, 24), 'steel_bright', [q * Pos(0, 0, 5) * Rot(0, 0, 37 * i) for i, q in enumerate(at)], fast=True)
        gb = [x for x in GX if a + 100 < x < b - 100]; bolts(K, [FY(x + s * 110, YB, z) for x in gb for s in (1, -1) for z in (5090, 5225, 6665, 6805) if not any(abs(x + s * 110 - e) < 40 for r in REG for e in r[:2])], 30, 33, False, name='receiver to jacket')
        K.add('receiver lifting eye', extrude(Pos(0, 60) * Circle(60) + Pos(0, 10) * Rectangle(150, 60) - Pos(0, 62) * Circle(24), 25), G, [FY(x, YB + 14, TOP + 18) for x in gb[::2]])
    # top plate, one length per stretch, with the holes for exhaust pads, blower outlets and suction boxes; ribs under it
    for x0, x1, k in REG:
        y1 = 2595 if k == 'rc' else 5060 if k == 'mod' else 3330; s = box(x0 + .5, x1 - .5, YB - 30, y1, TOP - 26, TOP)
        for q in pad + out1: s -= q
        if k == 'box': s -= box((x0 + x1) / 2 - 700, (x0 + x1) / 2 + 700, 1600, 2535, 6900, 6960)
        if k == 'mod': s -= Pos((x0 + x1) / 2 + 900, 4020, 6930) * Cylinder(527, 60)
        K.add('receiver top plate', s, G); n = max(1, round((x1 - x0) / 620))
        if k != 'box': K.add('top plate rib', lift([(1240, TOP - 26), (1240, 6860), (1500, 6780), (2300 if k == 'rc' else 2560, 6780), (2560 if k == 'rc' else 2700, 6880 if k == 'rc' else 6815), (2560 if k == 'rc' else 2742, TOP - 26)], -6, 6) - [Pos(0, y, 6852) * Rot(0, 90, 0) * Cylinder(32, 40) for y in (1700, 2000, 2300)], CR, [Pos(x0 + (i + .5) * (x1 - x0) / n, 0, 0) for i in range(n) if not any(abs(x0 + (i + .5) * (x1 - x0) / n - x) < 290 for x, _ in bx)])
        if x0 not in (HALF[0][0], HALF[1][0]): K.add('top plate weld', box(-7, 7, YB, 2590, 0, 3), G, Pos(x0, 0, TOP))
    for x in PADS: K.add('exhaust foot pad', box(-220, 220, 1960, 2590, 6880, 6950) - [Pos(sx * 165, 2275 + y, 6900) * Cylinder(16, 200) for sx in (1, -1) for y in (-270, -92, 92, 270)], G, Pos(x, 0, 0)); K.add('exhaust pad web', lift([(1970, 6880), (2578, 6880), (2578, 6700), (2300, 6560), (1970, 6700)], -8, 8), CR, [Pos(x + s, 0, 0) for s in (-150, 0, 150)])
    # plain stretches: bent skin, coating, inner rings, splice welds
    for x0, x1, k in REG:
        if k != 'rc': continue
        K.add('receiver skin', strip(rcp, 0, 16, x0 + .5, x1 - .5), G, fine=1.2); K.add('receiver inside coating', strip(lambda d: rcp(d, YB + 1, TOP - 28), 16, 16.8, x0 + .5, x1 - .5), CR, fine=1.2); n = max(1, round((x1 - x0) / 700)); ringp = lambda d: rcp(d, YB + 60, TOP - 30)
        K.add('receiver ring frame', strip(ringp, 16.8, 106, -7, 7), CR, [Pos(x0 + (i + .5) * (x1 - x0) / n, 0, 0) for i in range(n)], fine=1.2); K.add('ring frame flange', strip(ringp, 106, 116, -40, 40), CR, [Pos(x0 + (i + .5) * (x1 - x0) / n, 0, 0) for i in range(n)], fine=1.2)
        seam(K, [Pos((x0 + x1) / 2, YB, 4826), Pos((x0 + x1) / 2, 2593, TOP - 24)], x1 - x0, 'receiver seam weld')
    # lengthwise wall, receiver floor and lean plate of the stretches with a pre-space
    for x0, x1, k in REG:
        if k == 'rc': continue
        c = (x0 + x1) / 2; fl = FLAPS if k == 'mod' else []; a, b = x0 + 20, x1 - 20
        K.add('receiver floor plate', lift([(YB, 4824), (1593, 4824), (YD, 4716), (YD, 4732), (1597, 4840), (YB, 4840)], a, b), G); K.add('receiver floor coating', lift([(YB, 4840.8), (1597, 4840.8), (YD, 4732.8), (YD, 4732), (1597, 4840), (YB, 4840)], a, b), CR)
        K.add('longitudinal wall', holed([(a, 4430), (b, 4430), (b, 5935), (a, 5935)], [rrect(c + u + q, z - 78, 300, 122, 22, 3) for u in FCOL for z in FROW for q in (-165, 165)] if k == 'mod' else [], 16), CR, FYm(0, YD + 16, 0))
        yt = 2760 if k == 'mod' else 1467; K.add('leaning wall', lift([(YD, 5935), (YD + 16, 5935), (yt + (16 if k == 'mod' else 16), TOP - 26), (yt, TOP - 26)], a, b), CR); seam(K, [Pos(c, YD + 8, 5936)], b - a, 'wall knee weld', CR, 8)
        K.add('longitudinal wall post', box(-7, 7, YD + 16, YD + 96, 4436, 5920), CR, [Pos(c + u, 0, 0) for u in ((-1140, -380, 380, 1140) if k == 'mod' else (-560, 0, 560))])
    # floor to walk on, lamps, conduit
    for x0, x1, k in REG:
        n = max(1, round((x1 - x0 - 60) / 1160)); w = (x1 - x0 - 60) / n; pn = panel(round(w - 8)); at = [Pos(x0 + 30 + (i + .5) * w, 1440, 5000) for i in range(n)]; K.add('walkway checker plate', pn, 'checker', at) if 'checker' in MATERIALS else K.add('walkway checker plate', pn, RAW, at)
        K.add('walkway screw', scr(10, 20), ZN, [q * Pos(sx * (w / 2 - 60), sy * 160, 0) for q in at for sx in (1, -1) for sy in (1, -1)], fast=True); K.add('walkway bearer', box(-5, 5, 1230, 1650, 4950, 4994) + box(-5, 5, 1240, 1290, 4840, 4952) + box(-5, 5, 1560, 1600, 4836, 4952), CR, [q * Pos(sx * (w / 2 - 60), -1440, -5000) for q in at for sx in (1, -1)])
    for x in CX: K.lamp((x + 620, 1330, 6640), (0, 1, -.6), 600, name='receiver'); K.add('receiver lamp cable', pipe_solid([(x + 280, 1300, 6680), (x + 180, 1250, 6740), (x + 150, 1206, 6860)], 11, 30), 'cable')
    for a, b in HALF: K.add('receiver lamp conduit', bar((a + 40, 1206, 6870), (b - 40, 1206, 6870), 11), 'steel_galv'); K.add('conduit saddle', box(-10, 10, 1188, 1192, 6845, 6895) + (xcyl(14, -10, 10, 1206, 6870) - xcyl(11.1, -20, 20, 1206, 6870)), ZN, [Pos(x, 0, 0) for x in range(round(a) + 200, round(b), 700)])
    for i, x in enumerate(CX):
        r = next(r for r in REG if r[0] < x < r[1]); K.add('painted number', number(str(i + 1), 150), CR if r[2] != 'rc' else 'steel_painted_white', FY(x, 2595, 6350) if r[2] == 'rc' else FYm(x, YB + 1, 6640) * Rot(0, 180, 0))
@memo
def panel(w): return Compound([box(-w / 2, w / 2, -200, 200, -6, 0)] + [Pos(-w / 2 + 24 + 46 * i, -176 + 46 * j, .6) * Rot(0, 0, 45 if (i + j) % 2 else -45) * Box(30, 6, 2.4) for i in range(int((w - 30) / 46)) for j in range(8)])

# ------------------------------------------------------------------ hinged flaps: six rows of three on the wall of each module, on the slopes of the suction box
FCOL, FROW = (-760, 0, 760), [5868 - 183 * i for i in range(6)]
@memo
def flap(w):
    """One flap drawn at its hinge: seat face w = 0, hinge line at height 0; it hangs and lifts toward +z."""
    return extrude(make_face(Polyline((-w / 2, -148, 1), (-w / 2, -26, 1), (-w / 2, -6, 14), (-w / 2, 6, 14), (-w / 2, 6, 19), (-w / 2, -8, 19), (-w / 2, -28, 5), (-w / 2, -148, 5), close=True)), amount=w, dir=(1, 0, 0)) + Pos(0, 0, 18) * Rot(0, 90, 0) * (Cylinder(14, w - 4) - Cylinder(8.3, w + 9))
def hang(K, at, w, name, seed=3):
    """Flaps with rod, two bearing blocks, two stop bars, block screws at the places `at` (u along the hinge, v up, w off the wall)."""
    sw = [(0, 0, 2.5, 0, 0, 7, 0, 1.5, 0, 0, 4, 0, 0)[(i * 5 + seed) % 13] for i in range(len(at))]
    K.add(name, flap(w), 'steel_plate_raw', [a * Pos(0, 0, 18) * Rot(-q, 0, 0) * Pos(0, 0, -18) for a, q in zip(at, sw)]); K.add(name + ' hinge rod', Rot(0, 90, 0) * Cylinder(8, w + 76), 'steel_bright', [a * Pos(0, 0, 18) for a in at])
    bl = [a * Pos(s * (w / 2 + 22), 0, 0) for a in at for s in (1, -1)]; K.add(name + ' bearing block', soft(box(-17, 17, -34, 30, 0, 64), 3) - Pos(0, 0, 18) * Rot(0, 90, 0) * Cylinder(8.2, 60) - Pos(0, 14, 50) * Rot(0, 90, 0) * Cylinder(7.2, 60), 'cast_iron', bl); K.add(name + ' block screw', cap_bolt(10, 90), 'steel_black', [b * Pos(0, v, 64) for b in bl for v in (-24, 22 - 38 + 14)], fast=True)
    K.add(name + ' stop bar', Rot(0, 90, 0) * (Cylinder(7, 130) + Pos(0, 0, -40) * Cylinder(11, 70)), ZN, [a * Pos(s * (w / 2 - 25), 14, 50) * Rot(0, 0, 0 if s > 0 else 180) for a in at for s in (1, -1)])
FLAPS = [(u, z) for z in FROW for u in FCOL]
def flaps(K):
    hang(K, [FYm(t + u, YD, z) for t in TX for u, z in FLAPS], 672, 'air flap')

# ------------------------------------------------------------------ webs of the charging modules and the rooms under the suction boxes, ends, bellows
HOLE = [(YB, 5100)] + [(1870 - 240 + 240 * math.cos(math.radians(t)), 5340 + 240 * math.sin(math.radians(t))) for t in range(-90, 1, 15)] + [(1870 - 240 + 240 * math.cos(math.radians(t)), 6270 + 240 * math.sin(math.radians(t))) for t in range(0, 91, 15)] + [(YB, 6510)]
def webs(K):
    dy, dz, dr = DUCT; joints = []
    for x0, x1, k in REG:
        if k == 'rc': continue
        for x, o in ((x0, 1), (x1, -1)):
            join = any(abs(r[0] - x) < 1 or abs(r[1] - x) < 1 for r in REG if r[:2] != (x0, x1)); inn = min(TX[0], *SX) < x < max(TX[-1], *SX)
            outl = [(YB, 5100), HOLE[0], (YB, 4824), (1593, 4824), (YD - 10, 4716), (YD - 10, 4430), (3330, 4430), (3330, TOP - 26), (YB, TOP - 26)] ; body = holed([p for p in [(YB, 4824), (1593, 4824), (YD, 4716), (YD, 4430), (3330, 4430), (3330, TOP - 26), (YB, TOP - 26)]] + HOLE[::-1], [ngon(dy, dz, dr + 1, 40)] if inn else [], 20); w = FX(x if o > 0 else x - 20) * body
            for p in PADS:
                if abs(p - x) < 260: w -= box(p - 221, p + 221, 1959, 2592, 6870, 6960)
            K.add('module end web' if k == 'mod' else 'suction room end web', w, G); K.add('web hole collar', lift(HOLE_IN(18) + HOLE[::-1], x - 30, x + 30), CR); K.add('web cable gland', tube(9, 17, -14, 34) + extrude(RegularPolygon(20, 6), 12), 'brass', FX(x + (20 if o > 0 else 0), 1206 + 700, 6720))
        c = (x0 + x1) / 2; K.add('pre-space outer wall', box(x0 + 20, x1 - 20, 3310, 3330, 4430, TOP - 26), G); K.add('pre-space coating', box(x0 + 20, x1 - 20, 3309.2, 3310, 4431, TOP - 27), CR)
        if k == 'box': K.add('suction room floor', box(x0, x1, YD, 3330, 4404, 4430) - [Pos(c + 300, 2700, 4415) * Cylinder(38, 60)], G); K.add('suction room stiffener', box(-7, 7, 3330, 3410, 4430, TOP - 26), G, [Pos(c + u, 0, 0) for u in (-560, 0, 560)]); K.add('suction room band', box(x0, x1, 3330, 3380, 5690, 5704), G); oval(K, FY(c + 285, 3330, 5250), 440, 600, 'suction room cover', hinge=1); K.add('room drain socket', tube(30, 38, 4330, 4432), G, Pos(c + 300, 2700, 0)); K.flange((c + 300, 2700, 4326), (0, 0, 1), 76, mat=G, name='room drain', blank=True)
    # the round duct from pre-space to pre-space, with one bellows in each length
    pl = [r for r in REG if r[2] != 'rc']
    for r, q in zip(pl, pl[1:]):
        a, b = r[1], q[0]; l = b - a; bl = 420 if l > 2000 else 260; m = (a + b) / 2 if l > 2000 else a + 150 + 120; n = 10 if bl > 300 else 6; e0, e1 = m - bl / 2, m + bl / 2; F = lambda x: FX(x, dy, dz); fl = flange_disc(2 * dr, dr + 62, 22, 24, dr + 38, 20)
        K.add('pre-space duct', tube(dr - 10, dr, -18, e0 - 24 - a), G, F(a), fine=1); K.add('pre-space duct', tube(dr - 10, dr, 0, b + 18 - e1 - 24), G, F(e1 + 24), fine=1); K.add('duct flange', fl, G, [F(e0 - 25), F(e1 + 25) * Rot(180, 0, 0)]); K.add('duct bellows flange', fl, SS, [F(e0) , F(e1) * Rot(180, 0, 0)]); K.add('duct gasket', tube(dr, dr + 24, 0, 3), 'gasket', [F(e0 - 3), F(e1)])
        K.add('duct bellows', bellow(dr, 34, (bl - 44) / n, n), SS, F(e0 + 22), fine=1); bolts(K, [F(e0 + 22) * t for t in ring(24, dr + 38)] + [F(e1 - 22) * Rot(180, 0, 0) * t for t in ring(24, dr + 38)], 20, 47, True, mat=ZN, name='duct')
        if l > 1100: K.add('duct seam weld', tube(dr - 1, dr + 4, -5, 5), G, [F(e1 + 24 + (b - e1 - 24) * .52)]); K.add('duct saddle', holed(ngon(dy, dz, dr + 40, 28)[14:27] + [(dy + 330, 4404), (dy - 330, 4404)], [], 14) if False else yz([(dy + (dr + 1) * math.cos(math.radians(t)), dz + (dr + 1) * math.sin(math.radians(t))) for t in range(-150, -29, 10)] + [(dy + 430, 4470), (dy - 430, 4470)], [], 0, 14) if False else tube(dr, dr + 14, -40, 40), G, F(b - 160))
    # end walls: hinged cover, relief valve, beam bracket (view III); the two in the gear bay carry the neck
    for x, o in ((HALF[0][0], -1), (HALF[0][1], 1), (HALF[1][0], -1), (HALF[1][1], 1)):
        mid = abs(x - L.GEAR_X) < 500; f = (FX if o > 0 else FXm); yy = (lambda y: y) if o > 0 else (lambda y: -y); lo = x if o > 0 else x - 20; fx = x + 20 * o; out = flat(rcp(0), 14)
        K.add('receiver end wall', yz([(YB - 30, 4824)] + out[1:] + [(YB - 30, TOP - 26)], [ngon(1700, 5800, 390, 40)] if mid else [rrect(1500, 5606, 440, 700, 90), ngon(1500, 6430, 130, 28)], lo, lo + 20), G); K.add('end wall inside coating', yz([(YB + 1, 4842)] + flat(rcp(18), 14)[1:-1] + [(2576, 6920), (YB + 1, 6920)], [ngon(1700, 5800, 392, 40)] if mid else [rrect(1500, 5606, 442, 702, 90), ngon(1500, 6430, 132, 28)], x - .8 * (o > 0), x + .8 * (o < 0)), CR)
        K.add('end wall stiffener', box(*sorted((fx, fx + 70 * o)), -6, 6, 0, 1) if False else box(*sorted((fx, fx + 70 * o)), 2094, 2106, 5260, 6920), G); K.add('end wall stiffener', box(*sorted((fx, fx + 60 * o)), 1200, 2560, 6590, 6602) if not mid else box(*sorted((fx, fx + 60 * o)), 1200, 2560, 6420, 6432), G); K.add('end wall stiffener', box(*sorted((fx, fx + 60 * o)), 1200, 2010, 5140, 5152) if not mid else box(*sorted((fx, fx + 60 * o)), 1200, 2020, 5170, 5182), G)
        K.add('beam bracket plate', box(*sorted((fx, fx + 18 * o)), 2330, 2590, 6540, 6840), G); bolts(K, [f(fx + 18 * o, y, z) for y in (2390, 2530) for z in (6600, 6690, 6780)], 24, 38, True, name='beam bracket')
        if mid: continue
        oval(K, f(fx, 1500, 5606), 440, 700, 'receiver door', hinge=yy(1)); K.add('receiver step', bow(300, 70, 20), CR, frame((x, 1500, 5170), (-o, 0, 0), (0, 1, 0)))
        relief(K, f(fx, 1500, 6430)); K.gauge((fx + 60 * o, 2330, 6300), (o, 0, 0), 160, name='scavenge air pressure'); K.add('gauge stand', box(-30, 30, -18, 18, 0, 18), GY, f(fx, 2330, 6300)); K.plate((fx, 1900, 6250), (o, 0, 0), 180, 90, name='receiver')
    r, y, z = 390, 1700, 5800; X0, X1 = HALF[0][1] + 20, HALF[1][0] - 20; F = lambda q: FX(q, y, z); rb = r + 38; fl = flange_disc(2 * r, r + 62, 22, 24, rb, 20); K.add('receiver neck', tube(r, r + 10, -20, 80), G, [F(X0), F(X1) * Rot(180, 0, 0)]); K.add('neck flange', fl, G, [F(X0 + 82) * Rot(180, 0, 0), F(X1 - 82)]); K.add('neck gasket', tube(r, rb - 14, 0, 3), 'gasket', [F(X0 + 82), F(X1 - 85)]); K.add('bellows flange', fl, SS, [F(X0 + 85), F(X1 - 85) * Rot(180, 0, 0)])
    lb = X1 - X0 - 2 * 85 - 44; K.add('receiver bellows', bellow(r, 38, lb / 12, 12), SS, F(X0 + 107), fine=1); K.add('bellows inner sleeve', tube(r - 12, r - 9, 0, lb - 40) + tube(r - 12, r + 1, 0, 6), SS, F(X0 + 100)); bolts(K, [F(X0 + 107) * t for t in ring(24, rb)] + [F(X1 - 107) * Rot(180, 0, 0) * t for t in ring(24, rb)], 20, 47, True, mat=ZN, name='bellows')
def HOLE_IN(d): return [(YB, 5100 + d)] + [(1630 + (240 - d) * math.cos(math.radians(t)), 5340 + (240 - d) * math.sin(math.radians(t))) for t in range(-90, 1, 15)] + [(1630 + (240 - d) * math.cos(math.radians(t)), 6270 + (240 - d) * math.sin(math.radians(t))) for t in range(0, 91, 15)] + [(YB, 6510 - d)]
def relief(K, f):
    """Relief valve on the end wall (manual item 16): seat, disc on a spindle, spring, bridge with six posts, weather hood."""
    K.add('relief valve seat', tube(130, 172, 0, 30) + tube(130, 142, 30, 44), CG, f); bolts(K, [f * a * Pos(0, 0, 30) for a in ring(12, 157, 10)], 12, 30, False, mat=ZN, name='relief valve'); K.add('relief valve disc', rev([(0, 44), (150, 44), (154, 56), (60, 66), (40, 84), (0, 84)]), 'aluminium', f); K.add('relief valve spring', spring(34, 9, 126, 6), 'steel_bright', f * Pos(0, 0, 66)); K.add('relief valve post', stud(12, 190), ZN, [f * a * Pos(0, 0, 30) for a in ring(3, 142 + 20, 25)], fast=True)
    K.add('relief valve bridge', extrude(Circle(46) - Circle(9) + [Rot(0, 0, 25 + 120 * i) * (Pos(96, 0) * Rectangle(130, 30) + Pos(162, 0) * Circle(20)) for i in range(3)], 12), CG, f * Pos(0, 0, 192)); K.add('relief valve post nut', hex_nut(12), ZN, [f * a * Pos(0, 0, 204) for a in ring(3, 162, 25)], fast=True); K.add('relief valve spindle', cyl(8.5, 84, 236), 'steel_ground', f); K.add('relief valve lock nut', hex_nut(16), ZN, f * Pos(0, 0, 204), fast=True)

# ------------------------------------------------------------------ the charging module's upper half, x = 0 at the turbocharger's middle
YC, NY, ZT = 4394, 39, [4488 + 42 * j + 145 * i for i in range(4) for j in range(3)]      # cooler: middle, tubes across, tube heights in four passes of three rows
TY = [YC + 45 * (i - (NY - 1) / 2) for i in range(NY)]; ZH = [5160, 5202, 5244, 5286]
def finpack(ys, zs, y0, y1, z0, z1, t, h=24, e=.17):
    """One fin plate as strips round square collars: cheap, and in a cut it shows as the real thing does."""
    q = [z0] + [v for z in zs for v in (z - h / 2, z + h / 2)] + [z1]; p = [y0] + [v for y in ys for v in (y - h / 2, y + h / 2)] + [y1]; return Compound([box(0, t, y0, y1, q[i], q[i + 1]) for i in range(0, len(q), 2)] + [box(e, t - e, p[i], p[i + 1], z0, z1) for i in range(0, len(p), 2)])
def module(K):
    T_ = 'turbo'; add = lambda n, s, m, at=None, **k: K.add(n, s, m, at, T_, **k)
    # carrier of the turbocharger: four gussets from the wall, front lip, cross ribs
    gu = [(3330, TOP - 26), (5040, TOP - 26), (5040, 6700), (4700, 6620), (4560, 6330), (3500, 5960), (3330, 5700)]; tri = [(3420, 6120), (4000, 6330), (4060, 6420), (4000, 6560), (3480, 6560), (3420, 6500)]
    for x in (-1220, -440, 330): add('turbocharger carrier gusset', yz(gu, [tri], x - 10, x + 10), G)
    e = yz(gu, [], 1210, 1230) - Pos(900, 4020, 6400) * Cylinder(490, 1400); add('turbocharger carrier gusset', e, G); add('carrier front lip', box(-1230, 1230, 5040, 5060, 6700, TOP - 26), G); add('carrier cross rib', box(-1210, 1210 - 850, -8, 8, 6760, TOP - 26), G, [Pos(0, y, 0) for y in (3560, 4200, 4720)]); add('carrier cross rib', box(1210 - 390 + 200, 1210, -8, 8, 6760, TOP - 26), G, [Pos(0, 4720, 0)])
    # inlet duct: flange, bellows, slanting pipe into the hood
    D = lambda z: Pos(900, 4020, z); add('air inlet flange', flange_disc(900, 525, 30, 24, 490, 24), G, D(6920)); add('air inlet stub', tube(450, 460, 6790, 6922), G, D(0), fine=1.2); fl = flange_disc(920, 520, 20, 24, 496, 16); add('inlet bellows flange', fl, G, D(6770)); add('inlet bellows flange', fl, SS, [D(6747), D(6560)]); add('inlet bellows flange', fl, G, D(6537)); add('inlet bellows gasket', tube(460, 482, 0, 3), 'gasket', [D(6767), D(6557)])
    add('inlet bellows', bellow(450, 36, (6747 - 6580) / 5, 5), SS, D(6580), fine=1.2); bolts(K, [D(6790) * a for a in ring(24, 496, 7.5)] + [D(6537) * a * Rot(180, 0, 0) for a in ring(24, 496, 7.5)], 16, 43, True, T_, name='inlet bellows', mat=ZN)
    pd = lambda od, w=None, e=0: elbow((900, 4020, 6536 + e), (900, 4020, 6380), (700, 4230, 5700 - e), od / 2, w); duct = pd(920, 10) - full(hood(-1), -1230, 1230); add('air inlet pipe', max(duct.solids(), key=lambda s: s.bounding_box().max.Z), G, fine=1.2); cutter = pd(921, None, 10)
    hs = strip(hood, 0, 12, -1230, 1230) - cutter; add('hood plate', hs, G, fine=1.2); add('hood inside coating', strip(hood, 12, 12.8, -1216, 1216) - cutter, 'steel_hot', fine=1.2)
    add('hood collar', (pd(980, 28) & strip(hood, -40, 0, -1230, 1230)), G)
    lag = strip(lambda d: hood(d)[1:-1] + [(5312 - d, 5440)], -46, -44, -1190, 1190) - pd(1010); add('hood lagging sheet', lag, 'lagging', fine=1.2); wool = strip(lambda d: hood(d)[1:-1] + [(5312 - d, 5440)], -44, -.5, -1188, 1188) - pd(1008); add('hood lagging wool', wool, 'lagging_cloth', fine=1.6); add('hood lagging strap', strip(lambda d: hood(d)[1:-1] + [(5312 - d, 5440)], -48.5, -46, -20, 20), SS, [Pos(x, 0, 0) for x in (-1130, -640, -250)])
    he = [(3474, 5384)] + [q for q in flat(hood(0), 14)[1:]]; add('hood end plate', yz(he, [], 1216, 1230), G); add('hood end plate', yz(he, [], -1230, -1216), G); add('hood flange', box(-1290, 1290, 3440, 5374, 5357, 5384) - box(-1200, 1200, 3500, 5290, 5340, 5400), G)
    va = lambda R, b=0: [(math.cos(math.radians(t)) * R, -math.sin(math.radians(t)) * R) for t in (range(0, 76, 15) if not b else range(75, -1, -15))]
    for i, u in enumerate((430, 90, -240)): c = (u - 330, 5890 - 60 * i); add('air guide vane', extrude(make_face(Polyline(*[(c[0] + p, 3800, c[1] + q) for p, q in va(330) + va(325, 1)], close=True)), amount=1260, dir=(0, 1, 0)) - [xcyl(9.2, -1200, 1200, y, 5700) for y in (3900, 4600)], ZN)
    add('guide vane rod', bar((-1216, 0, 5700), (1216, 0, 5700), 9), ZN, [Pos(0, y, 0) for y in (3900, 4600)]); hc = frame((-300, 4720, 6046), (0, .176, .984), (1, 0, 0)); K.add('hood cover pipe', tube(200, 210, -60, 0), G, hc, T_); cover(K, hc, 420, 'hood cover', 12, 16, T_)
    # washing: six spray pipes across the hood, their nozzles
    sy = [3640 + 300 * i for i in range(6)]; add('spray pipe', bar((-1300, 0, 5520), (1210, 0, 5520), 15), SS, [Pos(0, y, 0) for y in sy]); add('spray nozzle', cyl(7, -26, -12) + Pos(0, 0, -24) * extrude(RegularPolygon(10, 6), -14), 'brass', [Pos(x, y, 5520) for y in sy for x in range(-1080, 1081, 240)]); add('spray pipe gland', extrude(RegularPolygon(28, 6), 22) + tube(15.2, 24, 0, 34), 'brass', [FXm(-1230, y, 5520) for y in sy] + [FX(1230 - 20, y, 5520) for y in sy]); add('spray header', bar((-1300, 3600, 5520), (-1300, 5420, 5520), 24), SS)
    add('spray header elbow', pipe_solid([(-1300, 5410, 5520), (-1300, 5500, 5520), (-1300, 5500, 5640)], 48, 60), SS); K.valve((-1300, 5500, 5790), (0, 0, 1), 48, (-1, 0, 0), T_, name='washing'); K.pipe([(-1300, 5500, 5905), (-1300, 5500, 6020), (-1300, 5420, 6150)], 48, 'stainless', per=T_, name='washing inlet', ends=(False, True)); add('spray header clip', box(-1334, -1328, -14, 14, 5490, 5550) + box(-1334, -1230, -14, 14, 5478, 5492), GY, [Pos(0, y, 0) for y in (3780, 4700, 5290)])
    # heater and cooler: two bundles in their own frames, tubes along the engine, tube plates at both ends
    pk = []
    for nm, zs, z0, z1, pitch in (('cooler', ZT, 4431, 5094, 18), ('heater', ZH, 5098, 5354, 24)):
        zc = (z0 + z1) / 2; h = z1 - z0; holes = [(y - YC, z - zc) for y in TY for z in zs]; tp = finpack(TY, zs, YC - 945, YC + 945, z0, z1, 30, 22.3, .3); add(nm + ' tube plate', tp, 'brass', [Pos(1200, 0, 0), Pos(-1230, 0, 0)]); add(nm + ' tube', Rot(0, 90, 0) * extrude(RegularPolygon(11.1, 14) - RegularPolygon(9.4, 14), 2470, both=False), 'copper' if nm == 'heater' else 'brass', [Pos(-1235, y, z) for y in TY for z in zs])
        fp = finpack(TY, zs, 3498, 5290, zs[0] - 30, zs[-1] + 30, 1.4); n = int(2340 / pitch); add(nm + ' fin plate', fp, 'copper' if nm == 'cooler' else 'aluminium', [Pos(-n * pitch / 2 + pitch * i, 0, 0) for i in range(n + 1)]); add(nm + ' tube support plate', finpack(TY, zs, 3490, 5298, zs[0] - 36, zs[-1] + 36, 8), 'steel_galv', [Pos(-n * pitch / 2 + pitch * (i + .4), 0, 0) for i in (n // 4, n // 2, 3 * n // 4)])
        add(nm + ' side plate', box(-1200, 1200, 5300, 5314, z0, z1), G); add(nm + ' side plate', box(-1200, 1200, 3474, 3488, z0, z1), G); add(nm + ' side rail', lift([(5314, z1 - 12), (5374, z1 - 12), (5374, z1), (5314, z1)], -1290, 1290), G); add(nm + ' side rail', lift([(5314, z0), (5374, z0), (5374, z0 + 12), (5314, z0 + 12)], -1290, 1290), G)
        add(nm + ' side rib', box(-7, 7, 5314, 5368, z0 + 12, z1 - 12), G, [Pos(x, 0, 0) for x in (-640, -202, 214, 618)]); bolts(K, [Pos(x, 5346, z1 + (30 if nm == 'heater' else 16)) for x in [-1180 + 118 * i for i in range(21)] if min(abs(x - v) for v in (-640, -202, 214, 618)) > 30], 20, 45 if nm == 'heater' else 28, True, T_, name=nm + ' joint')
        add(nm + ' bundle gasket', box(-1290, 1290, 5300, 5374, z1, z1 + (3 if nm == 'heater' else 4)) + box(-1290, 1290, 3440, 3488, z1, z1 + (3 if nm == 'heater' else 4)), 'gasket')
    add('cooler side band', box(-1200, 1200, 5314, 5350, 4756, 4770), G); add('bundle lifting eye plate', yz([(5374, 4500), (5374, 5290), (5394, 5290), (5394, 4500)], [], -40, 40) + Pos(0, 5384, 5290) * Rot(90, 0, 0) * (Cylinder(40, 20) - Cylinder(17, 40)), G, [Pos(x, 0, 0) for x in (-960, 960)]); bolts(K, [FY(x + u, 5394, z) for x in (-960, 960) for u in (-20, 20) for z in (4560, 5200)], 20, 20, False, T_, name='eye plate')
    # joint plate between upper module and lower casing
    jo = [rect(0, 2640 - 3639, 2380, 1290), rect(0, 4394 - 3639, 2380, 1800)]
    for z, nm in ((4403, 'module upper joint flange'), (4376, 'module lower joint flange')): add(nm, holed(rect(0, 0, 2580, 3470), jo, 27 if z == 4403 else 24), G, Pos(0, 3639, z))
    add('module joint gasket', holed(rect(0, 0, 2580, 3470), jo, 3), 'gasket', Pos(0, 3639, 4400)); bolts(K, [Pos(u, 3639 + v, 4430) for u, v in rr(2524, 3414, 10, 84) if not (3400 < 3639 + v and abs(u) > 1195 or v > 1600)], 24, 54, True, T_, name='module joint'); bolts(K, [Pos(u, 5346, 4443) for u in range(-1160, 1161, 145) if min(abs(u - v) for v in (-640, -202, 214, 618)) > 40], 24, 67, True, T_, name='module joint')
    headers(K, holes)
def header(z0, z1, inlet, heater=False):
    """Cast water box on the +x end, after FD11 PDF 217: flange, box with rounded shoulders, five ribs, four recessed fields, partitions inside. Returns the solid with the nozzle bores open."""
    h = z1 - z0; zc = (z0 + z1) / 2; d = 90 if heater else 128; b = FX(1233) * plate(1890, h, 26, 14); b = b.moved(Pos(0, YC, zc)); bx = soft(box(1240, 1233 + d, YC - 860, YC + 860, z0 + 44, z1 - 44), 22 if heater else 34); s = b + bx
    s += [box(1240, 1233 + d + 22, YC + u - 11, YC + u + 11, z0 + 12, z1 - 12) for u in ((-780, -260, 0, 260, 780) if not heater else (-520, 0, 520))]
    if not heater: s += [box(1240, 1233 + d + 18, YC - 850, YC + 850, z - 9, z + 9) for z in (z0 + 60, z1 - 60)]
    s -= box(1200, 1233 + d - 16, YC - 842, YC + 842, z0 + 60 - (12 if heater else 0), z1 - 60 + (12 if heater else 0)); hs = [ZT[3 * i + 2] + 30.5 for i in (0, 1, 2)] if not heater else [5223]
    pr = hs if not heater and not inlet else hs[1:2] if False else hs; s += [box(1230, 1233 + d - 10, YC - 850, YC + 850, z - 7, z + 7) for z in (pr[0:1] + pr[2:3] if not heater and not inlet else pr)]
    return s
def headers(K, holes):
    ip, op = P['cooler_water']['inlet'], P['cooler_water']['outlet']; od = P['cooler_water']['od']; r, d, t = od * .5 + od * .32, 24, od * .1; n = 12; rn = od / 2
    wet = header(4431, 5094, True); wet -= [xcyl(rn - 10, 1300, 1500, y, z) for _, y, z in (ip, op)]; dry = header(4431, 5094, False); hw = header(5098, 5354, True, True); hw -= [xcyl(32, 1290, 1400, y, 5232) for y in (3642, 5143)]; hd = header(5098, 5354, False, True)
    noz = tube(rn - 10, rn, 0, 1420 - t - 1345); fl = flange_disc(od * .985, r, t, n, r - d * 1.15, d); hz = tube(32, 38, 0, 1370 - 12 - 1300); hf = flange_disc(75, 62, 12, 4, 48, 12)
    for side in (1, -1):
        xs = [t_ for t_, s in zip(TX, SIDE) if s == side]; xo = [t_ for t_, s in zip(TX, SIDE) if s == -side]; M = (lambda s: s) if side > 0 else mir; at = [Pos(x, 0, 0) for x in xs]; ao = [Pos(x, 0, 0) for x in xo]
        if at:
            K.add('cooler water box', M(wet), CG, at); K.add('heater water box', M(hw), CG, at)
            f = lambda x, y, z: FX(x, y, z) if side > 0 else frame((-x, y, z), (-1, 0, 0), (0, 1, 0)); K.add('cooler nozzle', noz, CG, [a * f(1345, y, z) for a in at for _, y, z in (ip, op)]); K.add('cooler nozzle flange', fl, CG, [a * frame((side * (1420 - t), y, z), (side, 0, 0)) for a in at for _, y, z in (ip, op)]); K.add('heater nozzle', hz, CG, [a * f(1300, y, 5232) for a in at for y in (3642, 5143)]); K.add('heater nozzle flange', hf, CG, [a * frame((side * 1358, y, 5232), (side, 0, 0)) for a in at for y in (3642, 5143)])
            for x in xs:
                for y, l in ((3560, 'inlet'), (5230, 'outlet')): K.gauge((x + side * 1412, y, 4980), (side, 0, 0), 100, name='cooler water temperature'); K.add('dial stand', box(-16, 16, -16, 16, 0, 12), CG, f(x * side + 1358, y, 4980))
                for y in (3700, 5060): cock(K, f(side * x + 1290, y, 5088) * Rot(-90, 0, 0) * Rot(0, 0, 0), 13, 'water box vent'); cock(K, Pos(x + side * 1290, y - 100, 4437) * Rot(180, 0, 0) if False else f(side * x + 1345, y - 240, 4500), 13, 'water box drain')
                K.add('maker plate back', box(-90, 90, -55, 55, 0, 4), GY, frame((x + side * 1361, 4524, 4860 - 40), (side, 0, 0))); K.plate((x + side * 1365, 4524, 4820), (side, 0, 0), 170, 100, name='cooler data')
        if ao: K.add('cooler return water box', M(dry), CG, ao); K.add('heater return water box', M(hd), CG, ao)
        F = (lambda x, y, z: FX(x, y, z)) if side > 0 else (lambda x, y, z: frame((x - 2 * (x - round(x / 1e6) * 1e6) if False else x, y, z), (-1, 0, 0), (0, 1, 0)))
        allx = [Pos(x, 0, 0) for x in TX]; K.add('water box gasket', FX(1230 if side > 0 else -1233) * Pos(YC, 4762.5) * holed(rect(0, 0, 1890, 663), [rect(0, 0, 1684, 543)], 3), 'gasket', allx); K.add('water box gasket', FX(1230 if side > 0 else -1233) * Pos(YC, 5226) * holed(rect(0, 0, 1890, 256), [rect(0, 0, 1684, 160)], 3), 'gasket', allx)
        studs(K, [Pos(x, 0, 0) * f_(side, 1259, YC + u, 4762.5 + v) for x in TX for u, v in rr(1826, 603, 6, 46) if abs(v) > 290 or abs(u) > 900], 20, 34, mat=ZN, name='cooler water box'); studs(K, [Pos(x, 0, 0) * f_(side, 1259, YC + u, 5226 + v) for x in TX for u, v in rr(1826, 212, 6, 38)], 16, 28, mat=ZN, name='heater water box')
        K.add('stay bolt nut', hex_nut(24, 26) + cyl(12, -3, 38), ZN, [Pos(x, 0, 0) * f_(side, 1361 - 2, YC + u, z) for x in TX for u in (-520, -130, 130, 520) for z in (4640, 4930) if not (min(abs(YC + u - 4200), abs(YC + u - 4603)) < 190)], fast=True)
def f_(side, x, y, z): return FX(x, y, z) if side > 0 else FXm(-x, y, z)

# ------------------------------------------------------------------ lower casing with the water separator
SEPY, SEPZ = P['cooler']['separator'][2:4], P['cooler']['separator'][4:6]
def casing(K):
    T_ = 'turbo'; add = lambda n, s, m, at=None, **k: K.add(n, s, m, at, T_, **k); y0, y1 = SEPY; z0, z1 = SEPZ
    sh = strip(low, 0, 12, -1210, 1210); co = strip(low, 12, 12.8, -1209, 1209); dr = [(-1075, 3730), (877, 3730), (-830, 3336), (623, 3336), (-577, 3190)]; sh -= [Pos(x, y, 2190) * Cylinder(32, 80) for x, y in dr]; add('lower casing skin', sh, G, fine=1.2); add('lower casing coating', co - [Pos(x, y, 2190) * Cylinder(32, 80) for x, y in dr], CR, fine=1.2)
    man = [rrect(2815, 3416, 440, 600, 219, 7), rrect(4050, 3416, 440, 600, 219, 7)]; slot = rect((y0 + y1) / 2, (z0 + z1) / 2, y1 - y0 + 4, z1 - z0 + 4); wa, wb = yz(WEB, man + [slot], 1210, 1230), yz(WEB, man, 1210, 1230)
    for side in (1, -1):
        M = (lambda s: s) if side > 0 else mir; at = [Pos(x, 0, 0) for x, s in zip(TX, SIDE) if s == side]; ao = [Pos(x, 0, 0) for x, s in zip(TX, SIDE) if s != side]; ff = lambda y, z: f_(side, 1230, y, z)
        if at:
            K.add('lower casing end web', M(wa), G, at); cv = plate(y1 - y0 + 116, z1 - z0 + 116, 18, 10); q = f_(side, 1230, (y0 + y1) / 2, (z0 + z1) / 2); K.add('separator cover', cv, G, [a * q * Pos(0, 0, 3) for a in at]); K.add('separator cover gasket', holed(rect(0, 0, y1 - y0 + 116, z1 - z0 + 116), [rect(0, 0, y1 - y0 - 10, z1 - z0 - 10)], 3), 'gasket', [a * q for a in at]); bolts(K, [a * q * Pos(u, v, 21) for a in at for u, v in rr(y1 - y0 + 64, z1 - z0 + 64, 4, 42)], 16, 30, False, name='separator cover', mat=ZN)
            K.add('separator cover rib', box(-8, 8, -(z1 - z0) / 2 + 60, (z1 - z0) / 2 - 330, 21, 60), G, [a * q for a in at]); K.add('separator cover handle', bow(150, 50, 15), BK, [a * q * Pos(u, v, 21) for a in at for u in (-110, 110) for v in (-600, 500)])
        if ao: K.add('lower casing end web', M(wb), G, ao); K.add('end web stiffener', M(box(1230, 1290, 3412, 3428, 2300, 4300)), G, ao)
        g = f_(side, 1230, 2815, 3416); oval(K, g, 440, 600, 'module cover with blanks', T_, 14, ports=True, hinge=side); oval(K, f_(side, 1230, 4050, 3416), 440, 600, 'module cover', T_, 14, hinge=-side)
        K.add('gallery beam plate', plate(130, 190, 16, 8), G, [f_(side, 1230, y, 4030) for y in (3080, 3760, 5180)], T_); bolts(K, [f_(side, 1230, y + u, 4030 + v) * Pos(0, 0, 16) for y in (3080, 3760, 5180) for u in (-40, 40) for v in (-65, 0, 65)], 16, 16, False, T_, name='gallery beam plate')
        add('casing lifting lug', M(extrude(Circle(48) + Pos(-40, 0) * Rectangle(80, 96) - Circle(20), 20)) if False else yz([(5260, 2650), (5370, 2650), (5400, 2700), (5370, 2760), (5290, 2760)], [ngon(5360, 2704, 19, 14)], side * 1210, side * 1230) if False else M(yz([(5230, 3060), (5330, 3060), (5385, 3110), (5385, 3150), (5330, 3200), (5270, 3200)], [ngon(5342, 3130, 20, 14)], 1210, 1230)), G)
    # inner frames of the skin, sloping guide plate, separator's seat and head
    fr = holed(flat([low(12.8)[0]] + low(12.8)[1:], 10), [[(5150, 4290), (5150, 3640)] + [(3900 + 1230 * math.cos(math.radians(t)), 3602 - 1230 * math.sin(math.radians(t))) for t in range(10, 86, 10)] + [(3700, 2372), (3700, 4290)], [(3130, 4290), (3130, 2372), (3180, 2360)] + [(3180 - 800 * math.sin(math.radians(t)), 3155 - 800 * math.cos(math.radians(t))) for t in range(10, 91, 10)] + [(2380, 4240), (2420, 4290)]], 14)
    slotb = box(-900, 900, y0 - 2, y1 + 2, z0 - 60, z1 + 4); f1 = FX(-7) * fr - slotb; add('casing inner frame', f1, CR, [Pos(x, 0, 0) for x in (-410, 410)]); add('frame tie rod', bar((-1210, 2520, 3700), (1210, 2520, 3700), 21), CR); add('frame tie rod', bar((-1210, 4470, 3950), (1210, 4470, 3950), 21), CR)
    add('separator head plate', box(-1210, 1210, y1 + 2, y1 + 14, z1 - 60, 4376), CR); add('separator head plate', box(-1210, 1210, y0 - 14, y0 - 2, z1 - 60, 4376), CR); add('separator head tie', box(-6, 6, y0 - 2, y1 + 2, z1 + 40, 4360), CR, [Pos(x, 0, 0) for x in (-800, -300, 300, 800)]); add('separator seat', box(-1210, 1210, y0 - 14, y1 + 14, z0 - 14, z0 - 1), CR); add('separator seat web', box(-1210, 1210, -5, 5, 2202, z0 - 14) - [Pos(x, 0, 2208) * Box(110, 40, 30) for x in range(-900, 901, 300)], CR, [Pos(0, y, 0) for y in (y0 + 20, y1 - 20)]); add('separator runner', box(-1210, 1210, -20, 20, z0 - 1, z0), 'bronze', [Pos(0, y, 0) for y in (y0 + 40, y1 - 40)])
    # separator (FD11 PDF 40): frame 2460 x 366 x 1915, three rows of 94 eliminators at 25, five bars a side, drip pan
    ym = (y0 + y1) / 2; add('separator side post', box(-1200, -1188, y0, y1, z0, z1) + box(-1188, -1148, y0, y0 + 16, z0, z1) + box(-1188, -1148, y1 - 16, y1, z0, z1), 'steel_galv'); add('separator side post', box(1188, 1200, y0, y1, z0, z1) + box(1148, 1188, y0, y0 + 16, z0, z1) + box(1148, 1188, y1 - 16, y1, z0, z1), 'steel_galv')
    add('separator top plate', box(-1188, 1188, y0, y1, z1 - 6, z1) + box(-1188, 1188, y0, y0 + 6, z1 - 60, z1 - 6) + box(-1188, 1188, y1 - 6, y1, z1 - 60, z1 - 6), 'steel_galv'); add('separator drip pan', box(-1188, 1188, y0, y1, z0, z0 + 6) + box(-1188, 1188, y0, y0 + 6, z0 + 6, z0 + 160) + box(-1188, 1188, y1 - 6, y1, z0 + 6, z0 + 160) - [Pos(x, ym, z0) * Cylinder(34, 40) for x in (-830, 623)], 'steel_galv')
    add('separator bar', box(-1188, 1188, 0, 5, -20, 20), 'steel_galv', [Pos(0, y, z) for y in (y0 + 28, y1 - 33) for z in (2505, 2765, 3105, 3445, 3785)]); add('separator comb', box(-1188, 1188, -46, 46, -2, 2), 'steel_galv', [Pos(0, ym + v, z) for v in (-94, 0, 94) for z in (2410, 3105, 3785, 4094)])
    p = [(0, -44.5), (24, -8), (27, 0), (24, 8), (0, 44.5)]; el = poly(p + [(x + 2, y) for x, y in p[::-1]], 1690); hk = Pos(31, 6, 845) * Rot(0, 0, 20) * Box(2, 16, 1690); hk2 = Pos(5, 46, 845) * Rot(0, 0, 60) * Box(2, 9, 1690); van = Compound([el, hk, hk2]); add('separator vane', van, SS, [Pos(-1176 + 25 * i, ym + v, 2412) for v in (-94, 94) for i in range(94)] + [Pos(1176 - 25 * i, ym, 2412) * Rot(0, 0, 180) for i in range(94)])
    for x, y in dr: add('casing drain stub', tube(32, 38, 2078, 2202), G, Pos(x, y, 0)); K.add('casing drain flange', flange_disc(75, 62, 14, 4, 48, 12), G, Pos(x, y, 2060) * Pos(0, 0, 14) * Rot(180, 0, 0), T_)
    add('web foot weld', Rot(0, 90, 0) * Cylinder(6, 2420), G, [Pos(0, 5313, 3602), Pos(0, 3900, 2189), Pos(0, 3180, 2189)])
    add('hand rung', bow(320, 70, 22), G, [FY(-900, 5312, z) for z in (3700, 4000, 4270)]); add('casing outer rib', strip(lambda d: low(d)[:3], -44, 0, -6, 6), G, [Pos(x, 0, 0) for x in (-600, 0, 600)], fine=1.2)
    # what is read here: draught loss over the cooler, air temperature before and after it
    add('instrument board', plate(520, 620, 6, 10), GY, FY(300, 5400, 3780) * Pos(0, 0, 0)); add('board stay', box(-15, 15, 5312, 5400, -4, 4), GY, [Pos(300 + u, 0, 3780 + v) for u in (-200, 200) for v in (-260, 260)]); K.gauge((190, 5450, 3960), (0, 1, 0), 160, T_, 'air pressure drop', [(190, 5440, 3560), (190, 5330, 3500)]); K.gauge((420, 5450, 3960), (0, 1, 0), 160, T_, 'air temperature'); add('gauge stand', box(-16, 16, -16, 16, 0, 4), GY, [FY(x, 5406, 3960) for x in (190, 420)]); K.plate((300, 5406, 3560), (0, 1, 0), 220, 60, T_, 'cooler number')
    K.junction((-300, 5312, 4000), (0, 1, 0), 220, 160, per=T_, name='module', cables=2, length=30); add('module sensor cable', pipe_solid([(-327, 5355, 3895), (-340, 5370, 3700), (-250, 5390, 3560), (60, 5400, 3560), (150, 5420, 3700), (170, 5440, 3870)], 12, 80), 'cable'); add('module sensor cable', pipe_solid([(-263, 5355, 3895), (-240, 5380, 3750), (-560, 5400, 3680), (-640, 5390, 3900), (-660, 5360, 4090)], 12, 80), 'cable'); add('level switch', cyl(24, 0, 70) + extrude(RegularPolygon(24, 6), 14) + Pos(0, 0, 70) * Cylinder(30, 24), 'aluminium', FY(-660, 5310, 4100))

# ------------------------------------------------------------------ suction boxes on the receiver's top; they carry the exhaust drum
def suction(K):
    z0, z1 = P['suction_box']['z']; y0, y1 = P['suction_box']['y']; ym, zb, zm = (y0 + y1) / 2, 7545, 7904; at = [Pos(x, 0, 0) for x in SX]; add = lambda n, s, m, q=None, **k: K.add(n, s, m, [a * b for a in at for b in (q or [Pos(0, 0, 0)])], **k)
    side = yz([(y0, z0 + 28), (y1, z0 + 28), (y1, z1 - 30), (y0, z1 - 30)], [ngon(2174, zb, 252, 36)], 0, 14); add('suction box side', side, G, [Pos(-HB, 0, 0), Pos(HB - 14, 0, 0)]); fr = holed(rect(0, 0, 2 * HB - 28, z1 - z0 - 58), [], 14); dw = holed(rect(0, 0, 2 * HB - 28, z1 - z0 - 58), [rrect(0, 7750 - (z0 + z1 - 2) / 2, 520, 560, 60)], 14); add('suction box wall', dw, G, [FYm(0, y0 + 14, (z0 + z1 - 2) / 2)]); add('suction box wall', fr, G, [FYm(0, y1, (z0 + z1 - 2) / 2)])
    add('suction box foot flange', holed(rect(0, 0, 1720, y1 - y0 + 50), [rect(0, 0, 1560, 935)], 28), G, [Pos(0, ym, z0)]); bolts(K, [Pos(x + u, ym + v, z0 + 28) for x in SX for u, v in rr(1672, y1 - y0 + 6, 4, 0 + 34) if abs(v) > 540], 24, 54, False, name='suction box foot')
    tb = [(u, v) for u in (-760, 760) for v in range(-400, 401, 200)] + [(u, v) for v in (-500, 500) for u in range(-700, 701, 200)]; add('suction box top flange', holed(rect(0, 0, 1700, 1150), [rect(0, 0, 1200, 700)] + [ngon(u, v, 16, 14) for u, v in tb], 30), G, [Pos(0, ym, z1 - 30)])
    add('suction box middle plate', box(-HB + 14, HB - 14, y0 + 14, y1 - 14, zm, zm + 14), G); add('suction box post', box(-8, 8, y0 + 14, y1 - 14, zm + 14, z1 - 30) - [Pos(0, ym, z) * Rot(0, 90, 0) * extrude(SlotOverall(520, 260), 20, both=True) for z in (8330,)], G, [Pos(x, 0, 0) for x in (-420, 0, 420)])
    # the two leaning flap plates, open below to the pre-space
    a = math.atan2(462, 840); l = math.hypot(462, 840)
    for s in (1, -1):
        f = frame((s * 231, ym, zm - 420), (s * math.cos(a), 0, math.sin(a)), (0, s, 0)); K.add('suction flap plate', holed(rect(0, 0, y1 - y0 - 28, l), [rrect(u, 356 - 172 * i - 72, 330, 116, 20, 3) for u in (-195, 195) for i in range(5)], 12), CR, [q * f * Pos(0, 0, -12) for q in at]); hang(K, [q * f * Pos(u, 356 - 172 * i, 0) for q in at for u in (-207, 207) for i in range(5)], 356, 'suction flap', 7)
        add('suction box sill', box(*sorted((s * 458, s * (HB - 14))), y0 + 14, y1 - 14, 7058, 7070), CR)
    add('suction box rib', box(-7, 7, y1, y1 + 60, z0 + 28, z1 - 30), G, [Pos(x, 0, 0) for x in (-420, 0, 420)]); add('suction box rib', box(-HB + 1, HB - 1, y1, y1 + 50, zm - 6, zm + 8), G); add('suction box rib', box(-7, 7, y0 - 55, y0, z0 + 28, z1 - 30), G, [Pos(x, 0, 0) for x in (-520, 520)])
    for x in SX: oval(K, FYm(x, y0, 7750), 460, 500, 'flap inspection cover', hinge=1); oval(K, FY(x + 210, y1, 8330), 260, 420, 'suction box hand hole cover', n=10); K.plate((x + 300, y1, 7500), (0, 1, 0), 180, 90, name='suction box')

# ------------------------------------------------------------------ the auxiliary blowers, drawn with the motor toward +x
def blowers(K):
    YA, ZA = 2174, 7545; B = [(x + s * 1270, s) for x in SX for s in (1, -1)]; rr_ = lambda t, d: (520 + 410 * (t + 125) / 305) - d; pt = lambda t, d: (rr_(t, d) * math.cos(math.radians(t)), rr_(t, d) * math.sin(math.radians(t))); zb = TOP + 24 - ZA
    def vol(d, x0, x1, dz=0): p = [pt(t, d) for t in range(-125, 181, 15)]; p[-1] = pt(180, d); q = lambda y, z: (x0, y, z); o = p[-1][0]; i = p[0][0] - d; e = [Spline(*[Vector(*q(*c)) for c in p]), Line(q(*p[-1]), q(o, zb - dz)), Line(q(o, zb - dz), q(i, zb - dz)), Line(q(i, zb - dz), q(i, p[0][1]))] + ([Line(q(i, p[0][1]), q(*p[0]))] if d else []); return extrude(make_face(Wire(e)), amount=x1 - x0, dir=(1, 0, 0))
    XR = Rot(0, 90, 0); case = vol(0, -250, 250) - vol(10, -240, 240, 20) - xcyl(252, -300, -200, 0, 0) - xcyl(300, 200, 300, 0, 0); bl = []
    a = [(232 + 200 * j / 6, 50 * math.sin(math.pi * j / 12) * 1.6) for j in range(7)]; blade = extrude(make_face(Polyline(*[(-90, y, z) for y, z in a + [(y, z + 5) for y, z in a[::-1]]], close=True)), amount=190, dir=(1, 0, 0))
    mot = XR * (cyl(262, 352, 1080) + [Rot(0, 0, 10 * i) * box(255, 288, -3, 3, 380, 1060) for i in range(36) if i not in (0, 1, 35, 9, 8, 10)]) ; mot -= XR * cyl(238, 372, 1060); o1, o2 = pt(180, 0)[0], pt(-125, 0)[0]
    parts = [('blower casing', case, CG), ('blower casing plate', XR * (tube(120, 360, 250, 264) - [q * cyl(9, 200, 300) for q in ring(16, 335)]), CG), ('blower wheel back plate', XR * rev([(46, 98), (440, 98), (440, 104), (130, 108), (92, 160), (46, 160)]), 'aluminium'), ('blower wheel shroud', XR * rev([(236, -128), (241, -128), (250, -102), (440, -92), (440, -87), (252, -87), (236, -110)]), 'aluminium'), ('blower wheel blade', blade, 'aluminium'), ('blower shaft', XR * cyl(45, 84, 372), 'steel_ground'), ('wheel nut', XR * Pos(0, 0, 54) * hex_nut(48, 30), ZN), ('shaft seal', XR * tube(46, 118, 252, 272), 'bronze'),
        ('motor body', mot, CG), ('motor stator', XR * (tube(150, 237, 470, 940)), 'steel_black'), ('motor winding', XR * tube(160, 215, 400, 1010) , 'copper'), ('motor rotor', XR * cyl(146, 470, 940), 'steel_turned'), ('motor shaft', XR * cyl(42, 372, 1130), 'steel_ground'), ('motor lantern', XR * (tube(262, 330, 264, 290) + tube(250, 276, 290, 352) + tube(240, 330, 340, 356)), CG), ('motor end shield', XR * rev([(45, 1080), (268, 1080), (268, 1100), (140, 1118), (45, 1118)]), CG), ('motor bearing', XR * tube(42, 90, 1062, 1086), 'steel_bright'), ('motor bearing', XR * tube(42, 90, 356, 380), 'steel_bright'), ('motor fan', XR * (tube(42, 60, 1122, 1160) + [Rot(0, 0, 45 * i) * box(55, 215, -4, 4, 1124, 1158) for i in range(8)]), 'aluminium'),
        ('motor fan cowl', XR * (rev([(278, 1070), (282, 1070), (282, 1200), (268, 1222), (226, 1222), (226, 1218), (266, 1218), (278, 1198)]) + [tube(r, r + 5, 1216, 1221) for r in (55, 90, 125, 160, 195)] + [Rot(0, 0, 60 * i) * box(52, 230, -3, 3, 1217, 1222) for i in range(6)]), G), ('motor terminal box', soft(box(520, 740, 250, 410, -120, 120), 10) - box(530, 730, 285, 420, -110, 110), GY), ('motor terminal box lid', soft(box(516, 744, 410, 424, -124, 124), 3), GY), ('motor terminal block', box(560, 700, 285, 330, -60, 60), 'plate_white'),
        ('motor foot', box(470, 960, -250, -140, -345, -315) + [box(x, x + 20, -235, -150, -320, -170) for x in (490, 920)], CG), ('motor foot', box(470, 960, 140, 250, -345, -315) + [box(x, x + 20, 150, 235, -320, -170) for x in (490, 920)], CG), ('motor lifting eye', Pos(715, 0, 268) * Rot(0, 0, 90) * eye_bolt(24), ZN), ('motor pedestal', box(430, 1000, -300, 300, -365, -345) + [box(430, 1000, y - 7, y + 7, TOP + 14 - ZA, -365) for y in (-285, 285)] + [box(x, x + 14, -280, 280, TOP + 14 - ZA, -365) for x in (430, 986)] - [Pos(715, 0, -480) * Rot(90, 0, 0) * extrude(SlotOverall(360, 130), 400, both=True)], G), ('motor pedestal foot', box(400, 1030, -340, 340, TOP - ZA, TOP + 14 - ZA) - box(460, 970, -250, 250, TOP - 5 - ZA, TOP + 20 - ZA), G),
        ('blower outlet flange', box(-262, 262, o1 - 28, o2 + 50, TOP + 3 - ZA, TOP + 25 - ZA) - box(-240, 240, o1 + 10, o2 - 10, TOP - 10 - ZA, TOP + 40 - ZA), CG), ('blower outlet gasket', box(-262, 262, o1 - 28, o2 + 50, TOP - ZA, TOP + 3 - ZA) - box(-240, 240, o1 + 10, o2 - 10, TOP - 10 - ZA, TOP + 40 - ZA), 'gasket'), ('blower casing foot', box(-262, 262, 330, 500, TOP - ZA, TOP + 16 - ZA) + [box(x - 7, x + 7, 350, 480, TOP + 10 - ZA, -360) for x in (-235, 235)] - xcyl(rr_(-45, 2), -240, 240, 0, 0), CG), ('blower casing rib', box(250, 290, 362, 518, -6, 6), CG), ('blower lifting eye', yz(rrect(0, 0, 100, 100, 48), [ngon(0, 10, 20, 14)], -10, 10).moved(Pos(0, 520, 520)), CG),
        ('blower inlet cone', XR * (rev([(238, -262), (300, -262), (300, -248), (252, -248), (246, -200), (240, -130), (236, -130), (238, -200)])), CG), ('suction rubber joint', XR * rev([(244, -424), (300, -424), (300, -412), (262, -406), (282, -370), (282, -320), (262, -282), (300, -276), (300, -264), (244, -264), (244, -284), (268, -322), (268, -368), (244, -404)]), 'rubber'), ('rubber joint ring', XR * (tube(258, 306, -412, -402) + tube(258, 306, -286, -276)), ZN), ('suction pad ring', XR * tube(252, 330, -440, -425), G)]
    for n, s, m in parts:
        for side in (1, -1):
            at = [Pos(x, YA, ZA) for x, q in B if q == side]; K.add(n, s if side > 0 else mir(s), m, [a * Rot(30 * i, 0, 0) for a in at for i in range(12)] if n == 'blower wheel blade' else [a * Rot(60 * i + 15, 0, 0) for a in at for i in range(6)] if n == 'blower casing rib' else at, fine=1.2 if n == 'blower casing' else None)
    for x, q in B:
        o = lambda a, b, c: (x + q * a, YA + b, ZA + c); fr = lambda a, b, c, *z: frame(o(a, b, c), (q * z[0], z[1], z[2])); W = lambda n, s=0: np.radians([s + 360 / n * i for i in range(n)])
        bolts(K, [fr(264, 335 * math.cos(w), 335 * math.sin(w), 1, 0, 0) for w in W(16)], 16, 14, False, mat=ZN, name='casing plate'); bolts(K, [fr(290, 312 * math.cos(w), 312 * math.sin(w), 1, 0, 0) for w in W(8, 22)], 20, 40, False, mat=ZN, name='motor'); bolts(K, [fr(-402, 286 * math.cos(w), 286 * math.sin(w), 1, 0, 0) for w in W(12, 15)] + [fr(-286, 286 * math.cos(w), 286 * math.sin(w), -1, 0, 0) for w in W(12, 15)], 16, 30, False, mat=ZN, name='rubber joint')
        bolts(K, [Pos(*o(a, b, TOP + 25 - ZA)) for a in (-252 + 12, -120, 0, 120, 240) for b in (o1 - 14, o2 + 30)], 16, 50, False, mat=ZN, name='blower outlet') ; bolts(K, [Pos(*o(a, b, -315)) for a in (505 + 40, 885) for b in (-195, 195)], 24, 50, False, mat=ZN, name='motor foot'); bolts(K, [Pos(*o(a, b, TOP + 14 - ZA)) for a in (430, 620, 810, 1000) for b in (-320, 320)], 20, 40, False, mat=ZN, name='motor pedestal'); bolts(K, [Pos(*o(a, 440, TOP + 16 - ZA)) for a in (-160, 160)], 20, 40, False, mat=ZN, name='casing foot')
        K.add('terminal box screw', scr(8, 14), ZN, [frame(o(a, 424, c), (0, 1, 0)) for a in (532, 728) for c in (-110, 110)], fast=True); K.add('motor cable gland', hex_nut(32, 22) + tube(16, 22, 22, 40), 'brass', [frame(o(a, 340, -120), (0, 0, -1)) for a in (580, 680)], fast=True); cable(K, [o(580, 340, -110), o(580, 345, -330), o(700, 380, -540), o(1060, 400, -580), o(1150, 380, -582)], 30, 'motor', r=120); cable(K, [o(680, 340, -110), o(685, 350, -290), o(780, 372, -500), o(1070, 430, -585), o(1150, 420, -586)], 16, 'motor heater', r=100); K.plate(o(890, 293, 60), (0, 1, 0), 130, 80, name='motor data'); K.add('data plate back', box(-70, 70, -45, 45, -14, 0), CG, FY(*o(890, 293, 60)))
        K.add('motor switch box', soft(box(-90, 90, -130, 130, 0, 110), 8), 'steel_painted_cream', FY(*o(1240, 330, -260))); K.add('switch box stand', box(-30, 30, -20, 20, 0, 12) + box(-50, 50, 0, 30, -80, 0) if False else box(-30, 30, -335, 130, -12, 0), GY, FY(*o(1240, 330, -260))); K.add('switch box knob', cyl(26, 0, 14) + box(-8, 8, -30, 30, 14, 26), 'plastic_red', FY(*o(1240, 440, -230))); cable(K, [o(1150, 380, -582), o(1225, 382, -580), o(1235, 384, -380)], 30, 'motor', r=40); cable(K, [o(1150, 420, -586), o(1262, 420, -582), o(1262, 400, -385)], 16, 'motor heater', r=40)

# ------------------------------------------------------------------ drains of the receiver (FD11 PDF 34: points A and A', an 80 mm header)
def drains(K):
    for a, b in HALF:
        cyls = [x for x in CX if a < x < b]; y, z = 1700, 4640; xs = [x for x in cyls if min(abs(x - t) for t in TX) > 500 or True]; ends_ = (cyls[0] - 500, cyls[-1] + 500); K.add('receiver drain header', bar((ends_[0], y, z), (ends_[1], y, z), 44), G)
        for x, o in zip(ends_, (-1, 1)): K.flange((x, y, z), (o, 0, 0), 88, mat=G, name='drain header end', blank=True)
        for x in cyls:
            K.add('receiver drain socket', tube(23, 30, 4752, 4830), G, Pos(x + 260, 1280, 0)); K.flange((x + 260, 1280, 4748), (0, 0, 1), 60, mat=G, name='receiver drain'); K.add('receiver drain branch', pipe_solid([(x + 260, 1280, 4744), (x + 260, 1280, 4690), (x + 260, 1420, z), (x + 260, y - 30, z)], 60, 70), G); K.add('drain hanger', box(-4, 4, y - 14, y + 14, z + 40, 4800) + xcyl(56, -10, 10, y, z) - xcyl(44.3, -20, 20, y, z), GY, Pos(x - 330, 0, 0)); cock(K, Pos(x + 500, y, z - 44) * Rot(180, 0, 0), 12, 'drain header')
SHOTS = {'close': dict(eye=(6100, 8600, 5700), at=(2900, 4300, 4700), fov=40), 'cut': dict(eye=(7600, 5200, 6300), at=(2300, 3300, 5000), fov=44, ratio=1.0, cut=(2300, 30000, 0, 8000, 0, 12000)), 'flaps': dict(eye=(1080, 1330, 5900), at=(2300, 1960, 5380), fov=62, cut=(-1300, 1010, 0, 8000, 0, 9000)),
         'blower': dict(eye=(3400, 6300, 9300), at=(5000, 2150, 7700), fov=40), 'blowercut': dict(eye=(4400, 7000, 8300), at=(4800, 2100, 7300), fov=44, cut=(3000, 7800, 2174, 8000, 4000, 9000)), 'under': dict(eye=(-1700, 7200, 1700), at=(2000, 3400, 3700), fov=44), 'separator': dict(eye=(1700, 6500, 3500), at=(2200, 3420, 3200), fov=36, cut=(1000, 2300, 3700, 8000, 1800, 4300)), 'core': dict(eye=(3300, 6300, 5400), at=(2560, 5000, 4800), fov=24, cut=(2300, 30000, 0, 8000, 0, 12000))}
def build(K):
    receiver(K); flaps(K); webs(K); module(K); casing(K); suction(K); blowers(K); drains(K)
