"""Crankshaft with its turning wheel, turning gear, gear drive, axial damper, torsional damper and end cover.
From the maker's drawings of an 11 cylinder sister (looked at and measured, page numbers of the two scans): final p010 (couplings, bolts, wheel, damper flange), p014 (gear train), p007 and p005 (both ends), p008 (bracket), p194 (turning gear); manual p191 (axial damper).
From cad/parts/shaft.py: web outline, bevels, recessed fillet, pin and journal 990, pin bore 395, collar, flange stations, damper radius.
Assumed (not on file): number of coupling bolts in the gear bay, inside of the spring damper, planet wheels' sizes, second intermediate shaft 184 thick, wheel guard, plate thickness of the end cover, encoder's inside, earthing brush.
The crank gear wheel is in one piece, not two halves: p010 and p014 show no joint. The big counterweights of the sister are left out: with our firing order 181 kg m at each end are enough."""
import math, time
from build123d import *
from cad.dense import layout as L
from cad.dense.kit import *

R, RJ, RP, X0, X1, W, WR = L.R, 495., 495., 202., 612., 962., 948.       # throw, journal and pin radius, web from 202 to 612, half width, belly radius
GX = L.GEAR_X; XE = -2620.; XF = 24320.                          # gear bay middle, driving end flange face, damper flange face
TEETH = L.E['layout']['gear_teeth']['v']; M = 20.; GY = L.E['layout']['gear_y']['v']; GZ = L.E['layout']['gear_z']['v']; GW = 280.

# ---------------------------------------------------------------- outlines
def outline(pts, to3):
    """Closed wire from (a, b) or (a, b, r) corners; r rounds the corner."""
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
def revx(pts, arc=360, a0=0):
    """Turned part about the shaft's axis from (r, x[, corner radius]); arc from the +y side towards +z, begun at a0 degrees."""
    s = revolve(make_face(outline([(max(p[0], 0), *p[1:]) for p in pts], lambda a, b: (b, a, 0))), Axis.X, arc); return Rot(a0, 0, 0) * s if a0 else s
def yzp(pts, x0, x1): return extrude(make_face(outline(pts, lambda a, b: (x0, a, b))), amount=x1 - x0, dir=(1, 0, 0))
def xzp(pts, y0, y1): return extrude(make_face(outline(pts, lambda a, b: (a, y0, b))), amount=y1 - y0, dir=(0, 1, 0))
def xcyl(r, x0, x1, y=0, z=0): return Pos((x0 + x1) / 2, y, z) * Rot(0, 90, 0) * Cylinder(r, abs(x1 - x0))
def ycyl(r, y0, y1, x=0, z=0): return Pos(x, (y0 + y1) / 2, z) * Rot(90, 0, 0) * Cylinder(r, abs(y1 - y0))
def ringx(n, r, x, s=1, a0=0., y=0, z=0):
    """n places round the shaft's axis on radius r at x, looking along s."""
    return [frame((x, y + r * math.cos(q), z + r * math.sin(q)), (s, 0, 0), (0, math.cos(q), math.sin(q))) for q in (math.radians(a0 + 360 * i / n) for i in range(n))]
def rad(a, r, x): q = math.radians(a); return (x, r * math.cos(q), r * math.sin(q))
def drill(s, at, d, depth=4000): return s - [a * Cylinder(d / 2, depth) for a in at]
def drills(s, *sets): return s - [a * Cylinder(d / 2, depth) for at, d, depth in sets for a in at]
def pierced(outer, holes, x0, x1):
    """Flat piece from x0 to x1 inside a closed wire drawn at x0, with round holes (y, z, d); far quicker than drilling each hole."""
    return extrude(Face(outer, [Wire(Edge.make_circle(d / 2, Plane(origin=(x0, y, z), z_dir=(1, 0, 0)))) for y, z, d in holes]), amount=x1 - x0, dir=(1, 0, 0))
def holes(at, d): return [(p.position.Y, p.position.Z, d) for p in at]
def circle(r, x): return Wire(Edge.make_circle(r, Plane(origin=(x, 0, 0), z_dir=(1, 0, 0))))
def above(r1, x, zj, r0=0, s=1):
    """Wire at x round the part of a disc (or ring from r0) over the level zj, or under it with s = -1."""
    e = lambda r: math.sqrt(r * r - zj * zj); a, b = e(r1), e(r0) if r0 else 0; o = [ThreePointArc((x, a, zj), (x, 0, s * r1), (x, -a, zj))]
    return Wire(o + ([Line((x, -a, zj), (x, -b, zj)), ThreePointArc((x, -b, zj), (x, 0, s * r0), (x, b, zj)), Line((x, b, zj), (x, a, zj))] if r0 else [Line((x, -a, zj), (x, a, zj))]))
def flanks(z, m, slack=.25, tip=1.):
    """(radius, half angle) from root to tip of one involute tooth of 20 degrees."""
    r0 = z * m / 2; ra, rf, rb = r0 + tip * m, r0 - 1.2 * m, r0 * math.cos(math.radians(20)); inv = lambda r: math.tan(math.acos(min(1, rb / r))) - math.acos(min(1, rb / r)); h0 = math.pi / (2 * z) + inv(r0) - slack / r0
    return [(rf, h0 - inv(max(rf, rb)))] + [(r, h0 - inv(max(r, rb))) for r in (max(rf + 2, r0 - .55 * m), r0, r0 + .55 * m, ra)]
def tooth_line(z, m, ph, n, slack=.25, tip=1.):
    fl = flanks(z, m, slack, tip); pts = []
    for i in range(n): c = math.radians(ph) + 2 * math.pi * i / z; pts += [(r * math.cos(c - h), r * math.sin(c - h)) for r, h in fl] + [(r * math.cos(c + h), r * math.sin(c + h)) for r, h in fl[::-1]]
    return pts
def teeth(z, m, x0, x1, ph=0., bore=0., slack=.25, tip=1.):
    """Toothed disc or ring with involute flanks, middle of a tooth at ph degrees from the +y side."""
    o = Polyline(*[(x0, a, b) for a, b in tooth_line(z, m, ph, z, slack, tip)], close=True)
    f = Face(Wire(o.edges()), [Wire(Edge.make_circle(bore, Plane(origin=(x0, 0, 0), z_dir=(1, 0, 0))))]) if bore else make_face(o)
    return extrude(f, amount=x1 - x0, dir=(1, 0, 0))
def toothed_sector(z, m, x0, x1, n, bore):
    """n teeth of a ring of z, begun in the gap at the +y side and turning towards +z."""
    p = 2 * math.pi / z; rf = z * m / 2 - 1.2 * m; pts = [(rf, 0)] + tooth_line(z, m, 180 / z, n) + [(rf * math.cos(n * p), rf * math.sin(n * p))]; q = lambda a: (x0, bore * math.cos(a), bore * math.sin(a)); o = Polyline(*[(x0, a, b) for a, b in pts])
    return extrude(make_face(Wire(list(o.edges()) + [Line((x0, *pts[-1]), q(n * p)).edge(), ThreePointArc(q(n * p), q(n * p / 2), q(0)).edge(), Line(q(0), (x0, *pts[0])).edge()])), amount=x1 - x0, dir=(1, 0, 0))
FONT = '/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf'
def text(t, h, d=1.): return extrude(Text(t, font_size=h, font_path=FONT, align=(Align.CENTER, Align.CENTER)), d)
def moved(K, f, S):
    """Let f draw into a kit of its own and set the lot down moved by S."""
    k = Kit('moved'); f(k)
    for r in k.rows.values(): K.add(r['name'], r['solid'], r['mat'], [S * a for a in r['at']], r['per'], r['move'], r['fast'], r['fine'])
def balance():
    """Angle of the first order couple of the rotating masses with throw 1 at the top, and what a weight at each end must have to take it, kg m (7001 kg a throw at 1.25 m, analysis/forces.py; 26.9 m apart on the 14)."""
    m = sum(L.X(c) * np.exp(1j * math.radians(90 - L.ANGLE[c])) for c in L.ANGLE); return math.degrees(np.angle(m)), 7001 * 1.25 * abs(m) / (L.X(L.N) + 1600 + 2544)
def weight(r0, r1, t, u):
    """Sector plate for a moment of u kg m: its half angle, held under 58 degrees as the maker's (p010)."""
    return min(58, math.degrees(math.asin(min(.85, u / (2 * 7850 * t * (r1 ** 3 - r0 ** 3) / 3 * 1e-12)))))
def phases():
    """Middle of a tooth of each wheel, degrees from the +y side, with throw 1 at the top; a tooth of one stands in a gap of the next."""
    ph = [180 / TEETH[0]]
    for k in range(3): a = math.degrees(math.atan2(GZ[k + 1] - GZ[k], GY[k + 1] - GY[k])); s = math.radians(ph[k] - a) * TEETH[k] * M / 2; ph.append((a + 180 - math.degrees((s + M * math.pi / 2) / (TEETH[k + 1] * M / 2))) % (360 / TEETH[k + 1]))
    return ph
CR = dict(move='shaft'); PTR = 147.                                      # the pointer on the guard's end, degrees from the +y side

# ---------------------------------------------------------------- the throw
def web():
    """One cheek of the forging, x 202 to 612, for the pin at the top."""
    wp, tp, zr, bb, f = 722.5, 493., 1009., 214., 62.; zt = R + tp
    prof = [(-W * .988, 190, 500), (-wp - 6, R - 20, 200), (-wp * .93, R + .42 * tp, 260), (-wp * .52, zt, 240), (wp * .52, zt, 240), (wp * .93, R + .42 * tp, 260), (wp + 6, R - 20, 200), (W * .988, 190, 500), (W, -80, 300),
            (W * .93, -WR * .42, 300), (W * .60, -WR * .84, 300), (W * .25, -WR, 400), (-W * .25, -WR, 400), (-W * .60, -WR * .84, 300), (-W * .93, -WR * .42, 300), (-W, -80, 300)]
    side = [(X0, zt + 60), (X0 + 62, zt + 60), (X0 + 62, zt - 30, 30), (X1, zr, 150), (X1, -WR * .74, 80), (X1 - 104, -WR - 20), (X0 + bb - 4, -WR - 20), (X0, -WR * .70, 80)]
    blank, bev = yzp(prof, X0, X1), xzp(side, -W - 60, W + 60); v0 = (blank & bev).volume; w = None
    for r in (40, 30, 22, 15, 0):
        try: b = blank.solids()[0]; b = b.fillet(r, [e for e in b.edges() if abs(e.bounding_box().size.X) < 1e-6]) if r else b; c = b & bev
        except Exception: continue
        if len(c.solids()) == 1 and c.is_valid and .9 * v0 < c.volume <= 1.001 * v0: w = c.solids()[0]; break
    w = w - (Pos(X0 + 14, 0, R) * Rot(0, 90, 0) * Torus(RP + f, f) & box(-5e3, 5e3, -W, W, 0, R - RP * .35)) - xcyl(197.5, 0, 700, 0, R) - xcyl(RJ + .4, 0, 700)
    w -= revx([(RJ - 2, X1 - 6), (RJ + 6, X1 + 1), (RJ - 2, X1 + 1)]) + revx([(RJ - 2, X0 + 6), (RJ + 6, X0 - 1), (RJ - 2, X0 - 1)])                    # chamfers that show the shrink line
    # broad cutter sweeps: each pass of the milling head left its own faint level
    for y, z, r, d in ((-560, -330, 430, 1.4), (560, -330, 430, .7), (-640, 280, 420, .8), (640, 280, 420, 1.5), (-420, 800, 400, 1.6), (420, 800, 400, .9), (0, -640, 420, 1.1)): w -= xcyl(r, X1 - d, X1 + 5, y, z)
    for y, z, r, d in ((-620, 100, 400, .8), (620, 100, 400, 1.4), (-660, 620, 380, 1.5), (660, 620, 380, .7), (-600, -420, 380, 1.2), (600, -420, 380, .6)): w -= xcyl(r, X0 - 5, X0 + d, y, z)
    return w
def throws(K):
    w = web(); two = [Pos(0, 0, 0), Rot(0, 0, 180)]; cy = dict(per='cylinder', move='crank')
    K.add('crank throw, web', w, 'steel_forged', two, fine=1.2, **cy)
    pin = xcyl(RP, -X0, X0, 0, R) - xcyl(197.5, -700, 700, 0, R)
    for b in (-60, 60): pin -= Pos(0, 0, R) * Rot(b, 0, 0) * (cyl(16, 190, 500) + cyl(22, RP - 44, RP + 5))
    K.add('crank throw, crankpin', pin, 'steel_ground', None, fine=.8, **cy)
    K.add('oil bore plug', cyl(21.8, RP - 42, RP - 10) - Pos(0, 0, RP - 22) * extrude(RegularPolygon(9, 6, major_radius=False), 20), 'steel_black', [Pos(0, 0, R) * Rot(b, 0, 0) for b in (-60, 60)], fast=True, **cy)
    # shrink fit reference marks on the inner face: black patch, white stripe, chisel line, half on the web and half on the journal
    for a in (70, 110, 250, 290):
        q = [frame(rad(a, 540, s * (X0 + (0 if abs(math.sin(math.radians(a)) * 540) < 600 else 0))), (-s, 0, 0), rad(a, 1, 0)) for s in (1, -1)]
        K.add('shrink fit mark, black patch', box(6, 60, -36, 36, -.1, .5), 'steel_painted_black', q, fast=True, **cy); K.add('shrink fit mark, white stripe', box(6, 56, -15, -3, .4, .9) + box(6, 56, 3, 15, .4, .9), 'steel_painted_white', q, fast=True, **cy)
    K.add('stamped mark, throw radius', text('R 1250', 44, 1.4), 'steel_painted_black', [frame((s * X1 - s * .2, -s * 330, 640), (s, 0, 0), (0, s, 0)) for s in (1, -1)], fast=True, **cy)
def journals(K):
    e = X1 - X0; fr = 840 - X1
    def end(x, s): return [(RJ - 9, x), (RJ, x + s * 9)]                                                    # chamfered end, flush inside the web
    j = revx([(0, -fr - e + 1), (RJ - 8, -fr - e + 1), (RJ, -fr - e + 9), (RJ, -fr - 1), (RJ - 5, -fr + 1), (RJ - 5, -fr + 12), (RJ, -fr + 18), (RJ, fr - 18), (RJ - 5, fr - 12), (RJ - 5, fr - 1), (RJ, fr + 1), (RJ, fr + e - 9), (RJ - 8, fr + e - 1), (0, fr + e - 1)])
    j -= xcyl(60, -fr - e, -fr - e + 90) + xcyl(60, fr + e - 90, fr + e)
    B = L.BEARING_X; at = [Pos(x, 0, 0) for x in B if x not in (B[0], L.X(L.GEAR_AFTER) + 840, L.X(L.GEAR_AFTER + 1) - 840, B[-1])]
    K.add('main journal, shrunk in', j, 'steel_ground', at, fine=.8, **CR); K.add('journal centre plug', cyl(59.8, 0, 60) - Pos(0, 0, 45) * extrude(RegularPolygon(18, 6, major_radius=False), 30), 'steel_black', [frame((x + s * (fr + e - 65), 0, 0), (s, 0, 0)) for x in B for s in (1, -1) if not (x == B[0] and s < 0 or x == L.X(L.GEAR_AFTER) + 840 and s > 0 or x == L.X(L.GEAR_AFTER + 1) - 840 and s < 0 or x == B[-1] and s > 0)], fast=True, **CR)
def nut(d, af, h, collar=0):
    """Hexagon nut for a big fine thread, with a round collar under it if asked."""
    s = (extrude(RegularPolygon(af / 2, 6, major_radius=False), h) & rev([(0, 0), (af * .5, 0), (af * .57, h * .12), (af * .57, h * .88), (af * .5, h), (0, h)])) - cyl(d / 2, -1, h + 1)
    return s + tube(d / 2, collar, 0, h * .16) if collar else s
def big_bolt(d, shank, dn, l0, l1, holes=True):
    """Turned bolt from -l0 to l1, shank d over its middle part `shank` (a, b), thread size dn at the ends, the end face with its spanner holes."""
    a, b = shank; return rev([(0, -l0), (dn / 2 - 4, -l0), (dn / 2, -l0 + 4), (dn / 2, a - 6), (dn / 2 - 3, a - 5), (dn / 2 - 3, a - 1), (d / 2, a + 3), (d / 2, b - 3), (dn / 2 - 3, b + 1), (dn / 2 - 3, b + 5), (dn / 2, b + 6), (dn / 2, l1 - 4), (dn / 2 - 4, l1), (0, l1)])

def coupling(K):
    """Final drawings p010, details E and E': two flanges of 180, fitted bolts of 95 on 1300; the gear wheel in one piece on the after flange, 80 thick web, M42 on 1900, teeth 280 wide (p014)."""
    ga = L.GEAR_AFTER; a, b = L.X(ga) + X0 + 1, L.X(ga + 1) - X0 - 1; c1, c2 = L.X(ga) + X1, L.X(ga + 1) - X1; n = 20
    h1 = revx([(0, a), (RJ - 8, a), (RJ, a + 9), (RJ, c1 - 1), (RJ - 5, c1 + 1), (RJ - 5, c1 + 12), (RJ, c1 + 18), (RJ, GX - 180, 55), (921, GX - 180, 4), (921, GX - 122), (991, GX - 122, 4), (991, GX - 40, 4), (906, GX - 40), (906, GX, 3), (0, GX)])
    h2 = revx([(0, GX), (731, GX, 3), (731, GX + 180, 6), (RJ, GX + 180, 55), (RJ, c2 - 18), (RJ - 5, c2 - 12), (RJ - 5, c2 - 1), (RJ, c2 + 1), (RJ, b - 9), (RJ - 8, b), (0, b)])
    cb, lip = ringx(n, 650, GX), ringx(40, 950, GX, 1, 4.5)
    h1 = drills(h1, (cb, 95.4, 420), (lip, 46, 400)) - xcyl(60, a - 5, a + 90) - xcyl(180, GX - 12, GX + 1); h2 = drill(h2, cb, 95.4, 420) - xcyl(60, b - 90, b + 5) - xcyl(180, GX - 1, GX + 12)
    K.add('after half shaft end with flange', h1, 'steel_turned', None, fine=1., **CR); K.add('forward half shaft end with flange', h2, 'steel_turned', None, fine=1., **CR); K.add('coupling centring disc', xcyl(179.6, GX - 11, GX + 11), 'steel_turned', None, **CR)
    K.add('fitted coupling bolt, 95', rev([(0, -240), (38, -240), (42.5, -236), (42.5, -188), (39.5, -186), (39.5, -180), (47.5, -174), (47.5, 180), (62, 180), (62, 196), (58, 200), (58, 226), (52, 232), (0, 232)]), 'steel_bright', cb, fast=True, **CR)
    K.add('coupling nut M85', nut(85, 110, 58, 64), 'steel_bright', [p * Pos(0, 0, -180) * Rot(180, 0, 17 * i) for i, p in enumerate(cb)], fast=True, **CR)
    g = drills(revx([(906.4, GX - 39.7), (1085, GX - 39.7, 22), (1129, GX - 82), (1129, GX + 82), (1085, GX + 40, 22), (906.4, GX + 40)]), (lip, 46, 400), (ringx(4, 1035, GX, 1, 5), 80, 600)); g += teeth(122, M, GX - GW / 2, GX + GW / 2, phases()[0], 1129)
    K.add('crank gear wheel, 122 teeth', g, 'steel_turned', None, fine=.8, **CR); K.add('gear wheel bolt sleeve', tube(23, 36, 0, 44), 'steel_turned', [p * Pos(0, 0, 40.1) for p in lip], fast=True, **CR)
    K.bolts([p * Pos(0, 0, -122) * Rot(180, 0, 11 * i) for i, p in enumerate(lip)], 42, 206, True, name='gear wheel', **CR)
def idlers(K):
    """Final drawing p014. The 99 wheel is a toothed ring bolted to a disc on its shaft of 346; the 69 wheel is one piece. Shafts run in bushes in brackets on the frames' faces (seat posts x 11048 / 11702, column walls x 11135 / 11615)."""
    ph = phases(); two = (Pos(0, 0, 0), Rot(0, 0, 180))
    at = Pos(GX, GY[1], GZ[1]); rb = ringx(36, 785, 0, 1)
    d = revx([(173, -125), (282, -125, 5), (292, -30, 30), (620, -30, 25), (645, -75, 8), (845, -75, 4), (845, -25), (690, -25), (690, 15, 6), (292, 15, 30), (282, 125, 5), (173, 125)]); K.add('first intermediate wheel, disc', drills(d, (rb, 31, 400), (ringx(6, 530, 0, 1), 94, 400)), 'steel_turned', at)
    r = drill(revx([(690.3, -24.8), (850, -24.8, 20), (905, -80), (905, 80), (850, 40, 20), (690.3, 40, 4)]), rb, 31, 400) + teeth(99, M, -GW / 2, GW / 2, ph[1], 905); K.add('first intermediate wheel, toothed ring of 99', r, 'steel_turned', at, fine=.8); K.bolts([at * p * Pos(0, 0, 40) for p in rb], 30, 115, True, name='first intermediate wheel')
    K.add('first intermediate shaft', revx([(20, -288), (165, -288), (172.8, -280), (172.8, 280), (165, 288), (20, 288)]) - [Rot(a, 0, 0) * cyl(8, 15, 180) for a in (45, 225)], 'steel_ground', at)
    K.add('first shaft bush', drill(revx([(173.2, 142), (252, 142, 3), (252, 262, 5), (322, 262, 3), (322, 289.6), (173.2, 289.6)]), ringx(12, 288, 280, 1, 15), 26, 60) - Rot(0, 0, 0) * cyl(6, 170, 260, 200, 0), 'bronze', [at * q for q in two]); K.bolts([at * q * p for q in two for p in ringx(12, 288, 262, -1, 15)], 24, 27, False, name='first shaft bush')
    P = [(y, z) for y in (-475, -345, 345, 475) for z in (-280, -130, 130, 280)]; br = soft(box(290, 327, -520, 520, -330, 330), 5, lambda q: q.edges().filter_by(Axis.X)) + [box(262, 291, s * 334 - 11, s * 334 + 11, -320, 320) for s in ()]
    br = drill(br, [frame((300, y, z), (1, 0, 0)) for y, z in P], 32, 200) - xcyl(176, 280, 330); br += [box(255, 291, -505, 505, s * 326 - 10 * s - 10, s * 326 - 10 * s + 10) - box(250, 291, -300, 300, 200, 230) for s in (1, -1)]
    K.add('first shaft bracket', br, 'cast_painted_cream', [at * q for q in two]); K.bolts([at * q * frame((290, y, z), (-1, 0, 0)) for q in two for y, z in P], 30, 37, False, name='first shaft bracket')
    K.add('first shaft end cover', drill(revx([(0, 327), (222, 327, 2), (222, 337, 3), (0, 337)]), ringx(10, 203, 330), 17, 60), 'steel_painted_cream', [at * q for q in two]); K.bolts([at * q * p for q in two for p in ringx(10, 203, 337)], 16, 10, False, name='first shaft end cover')
    for s in (1, -1): K.tube_run([(GX + s * 200, 0, GZ[1] + 254), (GX + s * 200, 0, GZ[1] + 292), (GX + s * 278, -40, GZ[1] + 320), (GX + s * 278, -40, GZ[1] + 420)], 14, 'steel_painted_grey', name='first shaft oil', r=25)
    # the second one: the wall ends just outside the axle, so its boss stays slim
    at = Pos(GX, GY[2], GZ[2]); ra = 92
    g = drill(revx([(ra, -125), (205, -125, 5), (214, -26, 28), (572, -26, 24), (606, -76), (606, 76), (572, 26, 24), (214, 26, 28), (205, 125, 5), (ra, 125)]), ringx(4, 477 * .87, 0, 1, 5), 158, 600) + teeth(69, M, -GW / 2, GW / 2, ph[2], 606); K.add('second intermediate wheel, 69 teeth', g, 'steel_turned', at, fine=.8)
    K.add('second intermediate shaft', revx([(16, -206), (ra - 6, -206), (ra - .2, -199), (ra - .2, 199), (ra - 6, 206), (16, 206)]), 'steel_ground', at); K.add('second shaft bush', revx([(ra + .1, 138), (127, 138, 2), (127, 146), (112, 146), (112, 207), (ra + .1, 207)]), 'bronze', [at * q for q in two])
    w = (-130, 330, -330, 330); P = [(y, z) for y in (-85, 100, 285) for z in (-280, -190, 190, 280)] + [(285, -60), (285, 60)]
    def bracket(s):
        b = soft(box(*sorted((s * 210, s * 240)), *w), 5, lambda q: q.edges().filter_by(Axis.X)) + revx([(112.2, s * 239), (130, s * 239), (130, s * 146.4), (112.2, s * 146.4)]) + revx([(0, s * 208), (113, s * 208), (113, s * 239), (0, s * 239)])
        rib = lambda q: extrude(make_face(Polyline(*[(x, y, -10) for x, y in q], close=True)), amount=20, dir=(0, 0, 1))
        for a, l in ((0, 310), (90, 310), (-90, 310)): b += Rot(a, 0, 0) * rib([(s * 211, 118), (s * 211, l), (s * 196, l), (s * 152, 129), (s * 152, 118)])
        return drill(b, [frame((s * 225, y, z), (1, 0, 0)) for y, z in P], 32, 100)
    for s, side in ((1, 'forward'), (-1, 'after')):
        K.add(f'second shaft bracket, {side}', bracket(s), 'cast_painted_cream', at); K.bolts([at * frame((s * 210, y, z), (-s, 0, 0)) for y, z in P], 30, 30, False, name='second shaft bracket')
        K.tube_run([tuple((at * Pos(s * 170, 60, 116)).position), tuple((at * Pos(s * 170, 60, 170)).position), tuple((at * Pos(s * 200, 60, 200)).position), tuple((at * Pos(s * 200, 60, 420)).position)], 12, 'steel_painted_grey', name='second shaft oil', r=25)
# ---------------------------------------------------------------- driving end
RW, TW = 2010., 199                                                       # turning wheel: tip radius and teeth; p007 shows 2094, p005 1968, the printed axis of the turning gear (y 2240, z -371) needs 2010
TY, TZ = -2240., -371.
def driving_end(K):
    """Final drawings p010 details A, C, D and p007: the wheel sits round the shaft's flange and is bolted to the lip behind it."""
    xe = -X0 - 1; a, b, rc = -1478, -1132, 995; hb, wb = ringx(20, 650, XE), ringx(24, 800, XE, 1, 7.5)
    s = revx([(0, XE), (725, XE, 4), (725, XE + 151), (883, XE + 151, 4), (883, XE + 216, 5), (RJ, XE + 216, 70), (RJ, a, 60), (rc - 10, a, 4), (rc, a + 10), (rc, b - 10), (rc - 10, b, 4), (RJ, b, 60), (RJ, -X1 - 18), (RJ - 5, -X1 - 12), (RJ - 5, -X1 - 1), (RJ, -X1 + 1), (RJ, xe - 9), (RJ - 8, xe), (0, xe)])
    K.add('thrust shaft with collar and flange', drills(s, (hb, 90.4, 600), (wb, 60.4, 400)) - xcyl(60, xe - 90, xe + 5), 'steel_turned', None, fine=1., **CR)
    x = lambda q: XE + q
    w = revx([(725.3, x(61), 3), (883, x(61), 5), (900, x(76), 14), (1765, x(76), 40), (1800, x(16), 4), (1850, x(16)), (1850, x(228)), (1800, x(228), 4), (1765, x(126), 40), (930, x(126), 25), (890, x(151), 5), (725.3, x(151))]); hl = ringx(4, 1400, XE, 1, 98)
    K.add('turning wheel, painted casting', drills(w, (wb, 60.4, 800), (hl, 330, 900)), 'cast_painted_green', None, fine=1.2, **CR); K.add('turning wheel, machined teeth', teeth(TW, M, x(16), x(228), 90 / TW, 1850.05), 'steel_turned', None, fine=.8, **CR)
    # details C and D: heads of 70 across flats outside, nuts of 85 inside
    hd = extrude(RegularPolygon(35, 6, major_radius=False), 36) & rev([(0, 0), (42, 0), (42, 27), (35, 36), (0, 36)]); K.add('turning wheel bolt', hd + rev([(0, .1), (30, .1), (30, -124), (28, -128), (28, -220), (25, -224), (0, -224)]), 'steel_bright', [p * Pos(0, 0, 61) * Rot(180, 0, 13 * i) for i, p in enumerate(wb)], fast=True, **CR); K.add('turning wheel nut', nut(56, 85, 47, 48), 'steel_bright', [p * Pos(0, 0, 216) * Rot(0, 0, 19 * i) for i, p in enumerate(wb)], fast=True, **CR)
    # intermediate shaft with its two couplings
    xp = L.X0 - 1500; pb = ringx(12, 640, xp - 110, -1)                      # the engine room's propeller shaft flange (r 780, 110 thick) ends at xp
    s = revx([(0, xp), (780, xp, 6), (780, xp + 100, 6), (540, xp + 104, 40), (430, xp + 230, 120), (430, XE - 260, 120), (545, XE - 136, 40), (725, XE - 130, 6), (725, XE, 4), (0, XE)]); K.add('intermediate shaft', drills(s, (hb, 90.4, 600), (pb, 82, 460)), 'steel_turned', None, fine=1., **CR)
    K.bolts(pb, 80, 210, True, name='propeller shaft coupling', under=False, **CR)
    K.add('fitted coupling bolt, 90', rev([(0, -212), (36, -212), (40, -208), (40, -136), (45, -130), (45, 216), (60, 216), (60, 240), (56, 262), (0, 262)]), 'steel_bright', hb, fast=True, **CR)
    K.add('coupling nut, round', ring_nut(80, 58, 62), 'steel_bright', [p * Pos(0, 0, -130) * Rot(180, 0, 17 * i) for i, p in enumerate(hb) if i % 2], fast=True, **CR); K.add('coupling nut, hexagon', nut(80, 105, 62, 60), 'steel_bright', [p * Pos(0, 0, -130) * Rot(180, 0, 23 * i) for i, p in enumerate(hb) if not i % 2], fast=True, **CR)
    # degree marks and the top dead centres of the fourteen cylinders on the rim
    q = x(16); t = [frame(rad(PTR + 5 * i, 1900, q), (-1, 0, 0), rad(PTR + 5 * i, 1, 0)) * box(-22 if i % 6 else -48, 34, -2.5, 2.5, -1, 1) for i in range(72)]; K.add('degree mark', Compound(t), 'steel_painted_white', None, fast=True, **CR)
    for c in range(1, L.N + 1): a = PTR - L.ANGLE[c]; K.add(f'top dead centre number {c}', text(str(c), 82, 2.), 'steel_painted_white', frame(rad(a + 2.9, 1862 + 38, q + 1), (-1, 0, 0), rad(a - 90, 1, 0)), fast=True, **CR); K.add('top dead centre mark', box(-60, 40, -4, 4, -1, 1.2), 'steel_painted_red', frame(rad(a, 1900, q), (-1, 0, 0), rad(a, 1, 0)), fast=True, **CR)
    # one weight here and one on the damper take the first order couple of the rotating masses; with this firing order it is small
    ba, u = balance(); h = weight(1290, 1765, 100, u); xw = x(76); at = [(r, q) for q in np.linspace(-h * .62, h * .62, max(2, 2 * round(h / 7))) for r in (1345, 1528, 1710)]
    if u > 20: K.add('balance weight, wheel', drill(revx([(1290, xw - 100, 4), (1765, xw - 100, 4), (1765, xw - .3), (1290, xw - .3)], 2 * h, ba - h), [frame(rad(ba + q, r, xw), (-1, 0, 0)) for r, q in at], 39, 400), 'steel_painted_green', None, **CR); K.bolts([frame(rad(ba + q, r, xw - 100), (-1, 0, 0)) for r, q in at], 36, 150, True, name='balance weight', **CR)
    # painted arrow and word for ahead: the crank pin leaves the top toward the exhaust side
    f = frame((xw, 0, 1580), (-1, 0, 0), (0, 1, 0)); K.add('ahead arrow, painted', f * (extrude(Rectangle(300, 34) + Pos(150, 0) * make_face(Polyline((0, -55, 0), (110, 0, 0), (0, 55, 0), close=True)), 1.2) + Pos(-10, -85, 0) * text('AHEAD', 78, 1.2)), 'steel_painted_white', None, fast=True, **CR)
def guard(K):
    x0, x1 = XE - 30, XE + 276; a0, n, da = 28, 4, 29.75; R1 = 2052
    s = revx([(R1, x0), (R1 + 4, x0), (R1 + 4, x1), (R1, x1)], da, 0) + revx([(1850, x0), (R1 + 4, x0), (R1 + 4, x0 + 4), (1850, x0 + 4)], da, 0) + revx([(1850, x1 - 4), (R1 + 4, x1 - 4), (R1 + 4, x1), (1850, x1)], da, 0)
    s += revx([(1842, x0 - 4), (1862, x0 - 4), (1862, x0), (1842, x0)], da, 0) + revx([(1842, x1), (1862, x1), (1862, x1 + 4), (1842, x1 + 4)], da, 0)
    K.add('wheel guard sheet', s, 'steel_painted_green', [Rot(a0 + i * da, 0, 0) for i in range(n)])
    j = yzp([(1820, 0), (R1 + 42, 0), (R1 + 42, 6), (1820, 6)], x0 - 18, x1 + 18) - box(x0 + 4, x1 - 4, 1700, R1, -5, 11)
    J = [Rot(a0 + i * da, 0, 0) * q for i in range(n + 1) for q in ([Pos(0, 0, 0)] if i < n else []) + ([Pos(0, 0, -6.2)] if i else [])]; K.add('wheel guard joint frame', j, 'steel_painted_green', J)
    K.bolts([Rot(a0 + i * da, 0, 0) * Pos(x, y, 6) for i in range(1, n) for x, y in ((x0 + 40, R1 + 23), (x1 - 40, R1 + 23), (x0 - 9, 1940), (x1 + 9, 1940))], 12, 12.2, True, name='guard joint', mat='steel_zinc')
    f = frame((x0 - .1, 0, 1955), (-1, 0, 0), (0, 1, 0)); K.add('ahead plate', plate(420, 120, 2, 8), 'plate_white', f); K.add('ahead plate arrow', f * Pos(0, 0, 2) * extrude(Pos(110, 0) * Rectangle(120, 22) + Pos(165, 0) * make_face(Polyline((0, -34, 0), (32, 0, 0), (0, 34, 0), close=True)), .8), 'steel_painted_red', fast=True); K.add('ahead plate word', f * Pos(-85, 0, 2) * text('AHEAD', 58, .8), 'steel_painted_black', fast=True); K.add('ahead plate rivet', rev([(0, 0), (4, 0), (3, 2.4), (0, 3)]), 'steel_bright', [f * Pos(a, b, 2) for a in (-198, 198) for b in (-48, 48)], fast=True)
    zc = math.sqrt(1945 ** 2 - 1480 ** 2); xp = -1705
    for y in (1480, -1480):
        K.add('guard arm', box(x1, xp + 40, y - 40, y + 40, zc - 6, zc + 6) + box(x1, xp + 40, y - 6, y + 6, zc - 60, zc) + box(x1, x1 + 12, y - 60, y + 60, zc - 70, zc + 70), 'steel_painted_green'); K.bolts([frame((x1 + 12, y + a, zc + b), (1, 0, 0)) for a in (-40, 40) for b in (-48, 48)], 16, 16, True, name='guard arm', mat='steel_zinc')
        K.add('guard post', box(xp - 40, xp + 40, y - 40, y + 40, 420, zc - 6) - box(xp - 32, xp + 32, y - 32, y + 32, 415, zc - 20), 'steel_painted_green'); K.add('guard post foot', Pos(xp, y, 400) * plate(180, 200, 20, 10), 'steel_painted_green'); K.bolts([Pos(xp + a, y + b, 420) for a in (-68, 68) for b in (-75, 75)], 20, 20, False, name='guard post')
        K.bolts([Pos(xp + a, y + b, zc + 6) for a in (-22, 22) for b in (-22, 22)], 12, 26, False, name='guard post head', mat='steel_zinc')
    # two pick-ups through the guard look at the wheel's teeth (manual: pickup and flywheel teeth); the pointer for the degree marks
    for k, x in enumerate((XE + 80, XE + 160)):
        f = frame(rad(47, R1 + 4, x), rad(47, 1, 0)); K.add('tooth pick-up', cyl(14.8, -42, 60) + cyl(10, 60, 78), 'stainless', f); K.add('pick-up lock nut', hex_nut(30, 12), 'steel_zinc', [f, f * Pos(0, 0, -16)], fast=True)
        K.add('pick-up cable', pipe_solid([tuple((f * Pos(0, 0, 76)).position), tuple((f * Pos(0, 0, 150)).position), (XE + 330, 1500 - 30 * k, 1660), (XE + 380, 1500 - 40 * k, 1400), (XE + 408, 1500 - 40 * k, zc + 36)], 9, 60), 'cable', None)
    K.junction((XE + 550, 1480, zc + 6), (0, 0, 1), 200, 140, 80, name='pick-up', up=(1, 0, 0), cables=2, length=30)
    f = frame(rad(a0 + n * da, 1962, x0 - 18), (-1, 0, 0), rad(a0 + n * da, 1, 0)); K.add('wheel pointer', f * (poly([(-28, 0), (28, 0), (28, 34), (5, 90), (-5, 90), (-28, 34)], 5)), 'steel_painted_red'); K.bolts([f * Pos(s * 14, 18, 5) for s in (1, -1)], 8, 12, False, name='wheel pointer', mat='steel_zinc')
def turning_gear(K):
    """Final drawings p194 (three planet stages in one case, brake motor on top, chain, long output shaft with two keys, end support), p005, p007 and p008 (fuel side, its place, the triangular bracket). Drawn round its own axis.
    Shown out of mesh, as it stands while the engine runs: the pinion waits outside the wheel."""
    c = Pos(0, TY, TZ); g = 'turning gear '; G = 'cast_painted_green'; S = 'steel_painted_green'; zb = -400.
    K.add(g + 'pinion', teeth(28, M, -2888, -2664, 0, 175) + revx([(125.3, -2950), (178, -2950, 4), (178, -2926, 3), (158, -2924), (158, -2900), (175, -2898), (175, -2662), (125.3, -2662)]) - [Rot(a, 0, 0) * box(-2960, -2600, 120, 141, -22.4, 22.4) for a in (90, 270)], 'steel_turned', c, fine=.6)
    K.add(g + 'output shaft', revx([(0, -3215), (88, -3215), (92, -3211), (92, -3070), (108, -3066), (108, -3015), (125, -3010), (125, -2468), (118, -2466), (118, -2374), (0, -2374)]) - [Rot(a, 0, 0) * box(-2960, -2540, 105, 141, -22.2, 22.2) for a in (90, 270)], 'steel_ground', c); K.add(g + 'shaft key', box(-2958, -2542, 105.2, 140.5, -22, 22), 'steel_bright', [c * Rot(a, 0, 0) for a in (90, 270)], fast=True); K.add('key screw', cap_bolt(16, 30), 'steel_black', [c * Rot(a, 0, 0) * frame((x, 124, 0), (0, 1, 0)) for a in (90, 270) for x in (-2930, -2750, -2570)], fast=True)
    # case and its covers
    K.add(g + 'front bearing cover', drill(revx([(126, -2500, 2), (222, -2500, 6), (222, -2470.2), (126, -2470.2)]), ringx(10, 208, -2500), 18, 200), G, c); K.bolts([c * p for p in ringx(10, 208, -2500, -1)], 16, 28, False, name='turning gear front cover')
    K.add(g + 'front bearing', revx([(118.3, -2436), (190, -2436), (190, -2384), (118.3, -2384)]), 'steel_turned', c)
    case = revx([(0, -2470), (226, -2470, 6), (240, -2400, 20), (300, -2384, 10), (300, -2034, 4), (0, -2034)]) + box(-2381, -2039, -322, 322, zb + 30, 25) + box(-2440, -2030, -330, 330, zb, zb + 40) - box(-2350, -2222, -400, 400, zb + 40, -310) - box(-2198, -2070, -400, 400, zb + 40, -310)
    case = case - revx([(0, -2500), (118.5, -2500), (118.5, -2440.5), (191, -2440.5), (191, -2374), (262, -2374), (262, -2000), (0, -2000)])
    K.add(g + 'case', case, G, c); K.bolts([c * Pos(x, s * 285, zb + 40) for s in (1, -1) for x in (-2415, -2300, -2130)], 30, 75, True, name='turning gear foot')
    K.add(g + 'rear cover', drill(revx([(62, -2010, 3), (120, -2010, 5), (126, -2018), (300, -2018, 4), (300, -2033.8), (62, -2033.8)]), ringx(16, 281, -2018), 18, 200), G, c); K.bolts([c * p for p in ringx(16, 281, -2018, 1, 11)], 16, 16, False, name='turning gear rear cover')
    # three stages: sun, three planets on a carrier, inner toothed ring
    for k, (m, xa, xb) in enumerate(((8, -2350, -2262), (7.4, -2235, -2170), (6.8, -2146, -2098))):
        nm = ('third', 'second', 'first')[k] + ' stage '; rc = 39 * m / 2; t = [c * Rot(120 * i, 0, 0) for i in range(3)]
        K.add(nm + 'ring gear', xcyl(261.6, xa, xb) - teeth(60, m, xa - 1, xb + 1, 0, slack=-.35), 'steel_turned', c); K.add(nm + 'sun wheel', teeth(18, m, xa + 3, xb - 3, 0, 24.3, .4, .9), 'steel_turned', c); K.add(nm + 'planet wheel', teeth(21, m, xa + 3, xb - 3, 0, 5 * m, .4, .9), 'steel_turned', [q * Pos(0, rc, 0) for q in t]); K.add(nm + 'needle bearing', revx([(3.6 * m, xa + 5), (5 * m - .1, xa + 5), (5 * m - .1, xb - 5), (3.6 * m, xb - 5)]), 'steel_bright', [q * Pos(0, rc, 0) for q in t])
        K.add(nm + 'planet pin', xcyl(3.6 * m - .1, xa - 18, xb + 2), 'steel_ground', [q * Pos(0, rc, 0) for q in t], fast=True); K.add(nm + 'planet carrier', revx([(0 if k == 0 else 24.4, xa - 20), (28 * m, xa - 20, 3), (28 * m, xa - 2, 3), (0 if k == 0 else 24.4, xa - 2)]) - [Rot(120 * i, 0, 0) * xcyl(3.6 * m, xa - 40, xb, rc) for i in range(3)], 'steel_turned', c)
    K.add(g + 'input shaft', revx([(0, -2348), (24, -2348), (24, -2100), (30, -2098), (30, -2040), (40, -2038), (40, -1946), (0, -1946)]), 'steel_ground', c); K.add(g + 'input bearing', revx([(40.2, -2032), (61.8, -2032), (61.8, -2014), (40.2, -2014)]), 'steel_bright', c)
    # brake motor on its bed, chain to the input shaft
    my, mz = -300., 620.; mo = c * Pos(0, my, mz)
    K.add(g + 'motor bed', box(-2420, -2060, my - 170, my + 170, mz - 232, mz - 208) + box(-2400, -2376, -330, my + 150, 180, mz - 230) + box(-2104, -2080, -330, my + 150, 180, mz - 230) + box(-2400, -2080, -330, -306, -60, mz - 230) - xcyl(301, -2500, -2000) - ycyl(70, -400, -250, -2240, 260), S, c); K.bolts([c * frame((x, -330, z), (0, -1, 0)) for x in (-2340, -2140) for z in (-40, 80)], 24, 30, False, name='motor bed')
    body = Compound([revx([(158, -2600), (168, -2600), (168, -2090), (158, -2090)])] + [Rot(10 * i, 0, 0) * box(-2590, -2110, 160, 192, -3, 3) for i in range(36) if i not in (26, 27, 28, 8, 9, 10)] + [box(x - 30, x + 30, s * 90, s * 150, -208, -120) for x in (-2380, -2110) for s in (1, -1)])
    K.add(g + 'motor body', body, 'cast_painted_grey', mo); K.bolts([mo * Pos(x, s * 120, -188) for x in (-2380, -2110) for s in (1, -1)], 16, 44, True, name='turning motor foot'); K.add(g + 'motor stator', revx([(95, -2540), (157.8, -2540), (157.8, -2160), (95, -2160)]), 'steel_black', mo); K.add(g + 'motor rotor', revx([(28.2, -2535), (92, -2535), (92, -2165), (28.2, -2165)]), 'steel_turned', mo); K.add(g + 'motor shaft', xcyl(28, -2690, -1946), 'steel_ground', mo)
    K.add(g + 'motor end shield', revx([(28.3, -2089.8), (190, -2089.8), (190, -2070, 12), (70, -2050, 8), (28.3, -2050)]), 'cast_painted_grey', mo); K.add(g + 'motor brake', revx([(28.3, -2640), (150, -2640, 6), (150, -2600.2), (28.3, -2600.2)]), 'steel_painted_black', mo); K.add(g + 'motor fan cover', revx([(192, -2598), (196, -2598), (196, -2712, 26), (60, -2724), (60, -2720), (190, -2708, 22)]) - [Rot(15 * i, 0, 0) * box(-2740, -2700, 80, 165, -3, 3) for i in range(24)], 'steel_painted_grey', mo); K.add(g + 'motor fan', xcyl(50, -2690, -2652) + [Rot(40 * i, 0, 0) * box(-2690, -2650, 30, 170, -2, 2) for i in range(9)], 'aluminium', mo, fast=True)
    K.add(g + 'hand turning square', box(-2745, -2690, -13, 13, -13, 13), 'steel_bright', mo); K.add('motor lifting eye', eye_bolt(16), 'steel_zinc', mo * Pos(-2360, 0, 190)); K.junction((-2330, TY + my - 190, TZ + mz), (0, -1, 0), 200, 150, 100, name='turning motor', cables=2, length=120); K.plate((-2480, TY + my - 193, TZ + mz), (0, -1, 0), 90, 60, name='turning motor')
    aa = math.degrees(math.atan2(mz, my)); ln = math.hypot(my, mz); fr = c * Rot(aa, 0, 0)                      # local y from the input shaft to the motor shaft
    K.add(g + 'chain wheel, large', drill(teeth(48, 6.2, -1984, -1972, 0, 40.3), ringx(6, 95, -1980), 40, 60), 'steel_turned', c); K.add(g + 'chain wheel, small', teeth(18, 6.2, -1984, -1972, 0, 28.3), 'steel_turned', mo)
    r1, r2 = 152, 60; bt = math.asin((r1 - r2) / ln); up1 = (r1 * math.sin(bt), r1 * math.cos(bt)); up2 = (ln + r2 * math.sin(bt), r2 * math.cos(bt))
    band = lambda q: (yzp([up1 if 0 else (r1 * math.sin(bt) + q * math.sin(bt), (r1 + q) * math.cos(bt)), (ln + (r2 + q) * math.sin(bt), (r2 + q) * math.cos(bt)), (ln + (r2 + q) * math.sin(bt), -(r2 + q) * math.cos(bt)), (r1 * math.sin(bt) + q * math.sin(bt), -(r1 + q) * math.cos(bt))], -1985, -1971) + xcyl(r1 + q, -1985, -1971) + xcyl(r2 + q, -1985, -1971, ln))
    K.add(g + 'chain', band(9) - Pos(0, 0, 0) * (Pos(-1978, 0, 0) * scale(Pos(1978, 0, 0) * band(1), (3, 1, 1))), 'steel_black', fr)
    def shell(q, x0_, x1_): return xcyl(200 - q, x0_, x1_) + xcyl(110 - q, x0_, x1_, ln) + yzp([(0, 200 - q), (ln, 110 - q), (ln, -110 + q), (0, -200 + q)], x0_, x1_)
    K.add(g + 'chain cover', shell(0, -2005, -1940) - shell(3, -2010, -1943) , 'steel_painted_yellow', fr); K.bolts([fr * frame((-1940, y, 0), (1, 0, 0)) for y in (80, ln * .5, ln - 78)], 10, 62, False, name='chain cover', mat='steel_zinc'); K.add('chain cover stay', xcyl(9, -2018, -1943.5), 'steel_zinc', [fr * Pos(0, y, 0) for y in (178, ln * .5)] , fast=True)
    K.add(g + 'lifting eye', eye_bolt(30), 'steel_zinc', c * Pos(-2200, 60, 292)); K.add(g + 'air vent', cyl(9, -10, 30) + cyl(17, 30, 56), 'brass', c * Pos(-2090, 60, 292)); K.add(g + 'oil gauge', hex_nut(36, 14), 'brass', c * frame((-2150, -322, -20), (0, -1, 0)), fast=True); K.add(g + 'oil gauge glass', cyl(18, 4, 9), 'glass', c * frame((-2150, -322, -20), (0, -1, 0)), fast=True); K.add(g + 'drain plug', hex_bolt(27, 40), 'brass', c * frame((-2210, -322, -200), (0, -1, 0)), fast=True)
    # end support
    es = revx([(122, -3222), (196, -3222, 6), (196, -3074, 6), (122, -3074)]) + (box(-3226, -3076, -320, 320, zb, zb + 45) + yzp([(-290, zb + 40), (290, zb + 40), (150, -110), (-150, -110)], -3164, -3136) + [box(-3222, -3080, y - 12, y + 12, zb + 40, -150) for y in (-120, 120)] - xcyl(190, -3300, -3000)); K.add(g + 'end support', es, G, c); K.bolts([c * Pos(x, s * 275, zb + 45) for s in (1, -1) for x in (-3200, -3102)], 30, 80, True, name='end support foot')
    K.add(g + 'end bearing', revx([(92.2, -3190), (121.8, -3190), (121.8, -3090), (92.2, -3090)]), 'steel_turned', c); K.add(g + 'end cover', drill(revx([(0, -3238), (180, -3238, 4), (180, -3222.2), (121, -3222.2), (121, -3218), (0, -3218)]), ringx(8, 160, -3230), 18, 60), G, c); K.bolts([c * p for p in ringx(8, 160, -3238, -1, 9)], 16, 16, False, name='end cover'); K.add('grease nipple', hex_nut(10, 8) + cyl(4, 0, 18), 'brass', c * frame((-3238, 0, 0), (-1, 0, 0)), fast=True)
    # shifting fork in the pinion's groove, its lever, stand and catch
    fk = (revx([(160, -2921), (205, -2921, 3), (205, -2903, 3), (160, -2903)], 180) + box(-2921, -2903, -24, 24, 200, 420) + Pos(0, 0, 330) * ycyl(38, -26, 26, -2912, 0)) - ycyl(16.2, -60, 60, -2912, 330); K.add(g + 'shifting fork', fk, S, c); K.add(g + 'fork shaft', ycyl(16, -150, 150, -2912, 330), 'steel_ground', c)
    K.add(g + 'fork stand', [0][0:0] or (box(-2950, -2874, 120, 144, 270, 372) + box(-2950, -2874, -144, -120, 270, 372) + box(-2950, -2874, -340, -144, 270, 290) + box(-2950, -2874, -340, -316, zb + 20, 290) + box(-2950, -2874, 144, 330, 270, 290) + box(-2950, -2874, 306, 330, zb + 20, 290) + box(-2980, -2844, -355, -260, zb, zb + 20) + box(-2980, -2844, 255, 345, zb, zb + 20) - ycyl(16.3, -400, 400, -2912, 330)), S, c); K.bolts([c * Pos(x, y, zb + 20) for x in (-2966, -2858) for y in (-300, 290)], 16, 55, True, name='fork stand')
    K.add(g + 'engaging lever', bar((-2912, -172, 330), (-2935, -190, 800), 13) + Pos(-2937, -191, 815) * Sphere(25) + ycyl(32, -186, -150, -2912, 330), 'steel_painted_red', c); K.add(g + 'lever catch plate', (box(-2990, -2830, -152, -146, 372, 470) - ycyl(9, -160, -140, -2868, 440)), S, c); K.add(g + 'lever catch pin', ycyl(8.5, -205, -140, -2918, 440) + ycyl(16, -215, -200, -2918, 440), 'steel_zinc', c, fast=True)
    # bracket on the bedplate's end face
    zt = TZ + zb; y0, y1 = -2560., -1925.
    K.add(g + 'bracket top plate', box(-3278, -1930, y0, y1, zt - 35, zt), S)
    for y in (-2490., -1985.): K.add(g + 'bracket side plate', xzp([(-3278, zt - 35), (-1930, zt - 35), (-1930, -1775), (-1975, -1775), (-3278, -1015)], y - 12.5, y + 12.5) - [ycyl(r, y - 50, y + 50, x, z) for r, x, z in ((95, -2250, -1130), (80, -2560, -1040), (60, -2830, -960))], S); K.add('bracket weld', bead([(-3270, y - 16, zt - 38), (-1936, y - 16, zt - 38), (-1936, y - 16, -1765)], 5) , S, [Pos(0, 0, 0)])
    K.add(g + 'bracket back plate', box(-1930, -1900, -2530, -1940, -1790, zt), S); K.add(g + 'bracket cross plate', box(x_ := -2620, x_ + 20, -2477, -1998, -1180, zt - 35.5), S, [Pos(0, 0, 0)]); K.add(g + 'bracket nose plate', box(-3278, -3260, -2477, -1998, -1010, zt - 35.5), S)
    K.bolts([frame((-1930, y, z), (-1, 0, 0)) for y in (-2035, -2120, -2200) for z in (-900, -1150, -1400, -1650)], 36, 30, False, name='turning gear bracket')
def earthing(K):
    x = -3700; r = 430; K.add('earthing slip ring half', revx([(r + .2, x - 30), (r + 12, x - 30, 2), (r + 12, x + 30, 2), (r + .2, x + 30)], 179.8, .1), 'copper', [Pos(0, 0, 0), Rot(180, 0, 0)], **CR); K.add('slip ring screw', cap_bolt(8, 14), 'brass', [frame(rad(a, r + 10, x + b), rad(a, 1, 0)) for a in range(12, 360, 24) for b in (-22, 22)], fast=True, **CR)
    y = 600; K.add('earthing brush stand', cyl(38, -1840, 60, x, y) - cyl(32, -1845, 50, x, y), 'steel_painted_grey'); K.add('earthing stand foot', Pos(x, y, -1860) * plate(260, 260, 20, 12), 'steel_painted_grey'); K.bolts([Pos(x + a, y + b, -1840) for a in (-100, 100) for b in (-100, 100)], 20, 20, False, name='earthing stand')
    K.add('earthing stand arm', box(x - 40, x + 40, r + 20, y + 40, 60, 74), 'steel_painted_grey'); K.add('brush holder bar', box(x - 40, x - 24, r + 40, r + 80, -100, 60.5), 'steel_zinc')
    for z in (-60, 28): K.add('brush holder', box(x - 24.5, x + 24, r + 20, r + 90, z - 14, z + 14) - box(x - 14, x + 14, r + 10, r + 80, z - 8, z + 8), 'brass'); K.add('earthing brush', box(x - 13.5, x + 13.5, r + 12.5, r + 60, z - 7.5, z + 7.5), 'steel_black'); K.add('brush spring', frame((x, r + 60, z), (0, 1, 0)) * spring(5, 1.4, 20, 5), 'steel_bright', fast=True)
    K.add('earthing cable', pipe_solid([(x - 32, r + 60, -98), (x - 32, r + 66, -200), (x + 4, 648, -500), (x - 10, 652, -1500), (x + 160, 760, -1846), (x + 420, 800, -1850)], 16, 90), 'cable')
    K.add('cable band', tube(38, 41, -9, 9) + box(36, 74, -10, 10, -9, 9), 'steel_zinc', [Pos(x, y, z) * Rot(0, 0, 85) for z in (-560, -1050, -1440)], fast=True); K.add('earthing cable shoe', box(-22, 22, -14, 14, 0, 6) + cyl(9, 0, 10), 'copper', Pos(x + 430, 800, -1860))
# ---------------------------------------------------------------- free end
XB = 23590.; XD = 24104.                                          # last bearing; damper from here to 24595 (manual p191, final p007, p010 detail G)
def free_end(K):
    xj = 22750 + X0 + 1; c = 22750 + X1; hb = ringx(12, 650, XF, 1, 15); x = lambda q: XB + q
    s = revx([(25, xj), (RJ - 8, xj), (RJ, xj + 9), (RJ, c - 1), (RJ - 5, c + 1), (RJ - 5, c + 12), (RJ, c + 18), (RJ, x(287), 12), (654, x(287), 3), (654, x(345), 3), (RJ, x(345), 12), (RJ, x(610), 60), (735, x(610), 5), (735, XF, 3), (25, XF)]); K.add('free end shaft with damping flange', drill(s, hb, 95.4, 400), 'steel_turned', None, fine=1., **CR); K.add('free end bore plug', cyl(24.8, 0, 50), 'steel_black', frame((xj + 65, 0, 0), (1, 0, 0)), fast=True, **CR)
    # axial damper, manual p190 and p191: a flange of the shaft between two oil spaces, a cylinder in two halves screwed to the last bearing girder, a throttle valve on top
    a = 'axial damper '; hl = [Pos(0, 0, 0), Rot(180, 0, 0)]; G = 'cast_painted_grey'; gb = [frame(rad(q, 740, x(422)), (1, 0, 0)) for q in (-14, -30, -48, -66, -84, -104, -122, -166)]
    b = revx([(RJ + 1.5, x(203)), (700, x(203)), (700, x(214)), (836, x(218), 5), (836, x(422), 6), (RJ + 1.5, x(422), 3), (RJ + 1.5, x(396)), (529, x(396)), (529, x(378)), (RJ + 1.5, x(378)), (RJ + 1.5, x(356)), (658, x(356)), (658, x(330)), (691, x(330)), (691, x(302)), (658, x(302)), (658, x(276)), (RJ + 1.5, x(276)), (RJ + 1.5, x(254)), (529, x(254)), (529, x(236)), (RJ + 1.5, x(236))], 180)
    b += [box(x(222), x(418), q * 690, q * 868, 0, 62) - xcyl(695, 0, 30000) for q in (1, -1)]; jb = [(x(u), q * 800) for u in (262, 378) for q in (1, -1)]; b = b - [cyl(25, -1, 100, u, y) for u, y in jb]; K.add(a + 'lower part of cylinder', drill(hl[1] * b, gb, 50, 700), G); top = b + box(x(224), x(416), -218, 218, 800, 862) - [cyl(16, 640, 900, x(u), y) for u in (266, 366) for y in (-60, 60)]; K.add(a + 'upper part of cylinder', top, G, hl[0])
    K.bolts(gb, 48, 219, False, name='axial damper to girder'); K.bolts([Pos(u, y, 62) for u, y in jb], 48, 124, True, name='axial damper joint'); K.add('axial damper joint pin', cyl(12, -40, 40), 'steel_bright', [Pos(x(320), q * 830, 0) for q in (1, -1)], fast=True)
    K.add(a + 'large sealing ring', revx([(654.5, x(303)), (690, x(303)), (690, x(329)), (654.5, x(329))], 119.4), 'bronze', [Rot(10 + 120 * i, 0, 0) for i in range(3)]); K.add(a + 'small sealing ring', revx([(495.4, 0), (528, 0), (528, 17), (495.4, 17)], 119.4), 'bronze', [Pos(x(u), 0, 0) * Rot(40 + 120 * i, 0, 0) for u in (236.5, 378.5) for i in range(3)])
    # throttle valve block with its spindle up through the cover's top
    zv, zw = 862, 1168; bl = soft(box(x(232), x(380), -214, 214, zv, zw), 6) - cyl(16, 800, 1010, x(266), 60) - cyl(16, 800, 1010, x(366 - 14), 60) - cyl(16, 800, 1010, x(266), -60) - xcyl(16, x(260), x(330), 60, 1000) - cyl(24, 990, 1200, x(330), 60) - [ycyl(20, -240, -60, x(306), 1040), cyl(20, 1020, 1200, x(306), -120)] - [cyl(13, 800, 1200, x(u), y) for u in (252, 360) for y in (-190, 0, 190)]
    K.add(a + 'throttle valve block', bl, G); K.bolts([Pos(x(u), y, zw) for u in (252, 360) for y in (-190, 0, 190)], 24, zw - zv, False, name='throttle valve'); K.add(a + 'side plug', hex_bolt(36, 40), 'steel_black', frame((x(306), -214, 1040), (0, -1, 0)), fast=True)
    zt = math.sqrt(1922 ** 2 - 60 ** 2); K.add(a + 'throttle spindle', rev([(0, 1004), (6, 1004), (20, 1030), (23.8, 1036), (23.8, 1140), (17, 1144), (17, 1235), (26, 1240), (26, 1300), (15, 1306), (15, 1890), (18, 1896), (18, zt + 62), (12, zt + 66), (12, zt + 96), (0, zt + 96)]), 'steel_ground', Pos(x(330), 60, 0)); K.add(a + 'spindle gland', rev([(17.3, zw), (46, zw), (46, zw + 14), (30, zw + 16), (30, zw + 36), (17.3, zw + 36)]), 'bronze', Pos(x(330), 60, 0)); K.bolts([Pos(x(330), 60, zw + 14) * q for q in ring(4, 38, 45)], 8, 14, False, name='spindle gland')
    p = Pos(x(330), 60, zt - 8); K.add(a + 'locking device base', rev([(18.5, 0), (80, 0), (80, 24), (44, 26), (44, 46), (18.5, 46)]), 'steel_painted_grey', p); K.bolts([p * Pos(0, 0, 24) * q for q in ring(6, 62)], 12, 24, False, name='locking device', mat='steel_zinc'); K.add(a + 'locking plate', plate(120, 64, 8, 10, [(0, 0, 25)]), 'steel_zinc', p * Rot(0, 0, 24) * Pos(0, 0, 72)); K.add(a + 'locking screw', hex_bolt(10, 30), 'steel_zinc', [p * Rot(0, 0, 24) * Pos(q * 38, 0, 80) for q in (1, -1)], fast=True)
    K.plate((x(330) + 130, 60, math.sqrt(1922 ** 2 - 60 ** 2) + 1), (0, 0, 1), 90, 60, name='throttle setting', up=(1, 0, 0))
    # oil in: a header block with two orifices
    K.add(a + 'oil inlet block', box(x(262), x(362), -170, -70, zw + .2, zw + 110) - cyl(14, zw - 5, zw + 60, x(306), -120) - ycyl(20, -180, -110, x(335), zw + 62), G); K.bolts([Pos(x(u), y, zw + 110) for u in (276, 348) for y in (-90,)] , 16, 110, False, name='oil inlet block')
    f = x(335); z = zw + 62
    K.pipe([(f, -170, z), (f, -330, z), (f, -400, z + 120), (f, -300, z + 190), (f, 1300, z + 190), (f, 1380, z), (f, 2300, z), (23968, 2560, z - 90), (23968, 2560, 862)], 48, r=70, name='axial damper oil', ends=(False, True))
    for y0, zz in ((-120, z + 190), (560, z + 190), (1000, z + 190), (1650, z)): K.clamp((f, y0, zz), (0, 1, 0), 48, (-1, 0, 0), f - 23815, name='axial damper oil')
def damper(K):
    """Spring damper: hub flange 120 thick on the shaft's end (p010 detail G), 16 packs of leaf springs between hub star and outer ring; the inside is assumed."""
    x0, x1, x2, x3 = XD, XD + 40, XD + 451, XD + 491; n = 16; d = 'damper '; hb = ringx(12, 650, XF, 1, 15); up = lambda r, a0=11.25: ringx(16, r, x0, 1, a0); out = ringx(32, 1700, x0, 1)
    h = revx([(545, XF, 4), (749, XF, 4), (749, x0, 6), (795, x0, 4), (795, x1 + .6), (900, x1 + .6), (900, x2 - .6), (795, x2 - .6), (795, x3, 4), (749, x3, 6), (749, XF + 120, 30), (545, XF + 120, 4)]) - [Rot(360 / n * i, 0, 0) * box(x1 - 1, x2 + 1, 846, 920, -17, 17) for i in range(n)]; K.add(d + 'hub with spring grooves', drill(h, hb, 95.4, 800), 'steel_turned', None, fine=1., **CR)
    K.add(d + 'hub bolt, 95', big_bolt(95, (-116, 116), 85, 209, 209), 'steel_bright', hb, fast=True, **CR); K.add(d + 'hub nut M85', nut(85, 110, 66, 64), 'steel_bright', [p * Pos(0, 0, 120) * Rot(0, 0, 19 * i) for i, p in enumerate(hb)] + [p * Pos(0, 0, -120) * Rot(180, 0, 11 * i) for i, p in enumerate(hb)], fast=True, **CR)
    sp = pierced(circle(1842, x0), [(0, 0, 1595)] + holes(out + up(1390) + up(1060), 49), x0, x1); K.add(d + 'side plate', sp, 'steel_painted_green', [Pos(0, 0, 0), Pos(x2 - x0, 0, 0)], fine=1., **CR)
    K.add(d + 'outer ring', pierced(circle(1841.4, x1), [(0, 0, 3000)] + holes(out, 49), x1, x2), 'steel_turned', None, fine=1., **CR)
    cut_ = lambda s: yzp([(900, 0), (1600, 0), (1600, s * 61), (1260, s * 61), (1180, s * 86), (900, s * 86)], x1 - 5, x2 + 5)
    seg = (revx([(925, x1 + .3), (1499.6, x1 + .3), (1499.6, x2 - .3), (925, x2 - .3)], 360 / n, 0) - cut_(1) - Rot(360 / n, 0, 0) * cut_(-1)).solids(); seg = max(seg, key=lambda q: q.volume); K.add(d + 'intermediate piece', drill(seg, [frame(rad(11.25, r, x0), (1, 0, 0)) for r in (1060, 1390)], 49, 1200), 'cast_iron', [Rot(360 / n * i, 0, 0) for i in range(n)], **CR)
    for k, r0 in enumerate((856, 970, 1090, 1210)):
        for s in (1, -1): t0 = k * 15 + .3; K.add(d + 'spring leaf', yzp([(r0, s * t0), (1498, s * t0), (1498, s * (t0 + 14.6)), (r0 + 40, s * (t0 + 14.6)), (r0, s * (t0 + 9))], x1 + 1.5, x2 - 1.5), 'steel_bright', [Rot(360 / n * i, 0, 0) for i in range(n)], **CR)
    K.bolts([p * Pos(0, 0, 491) for p in out + up(1390) + up(1060)], 48, 491, True, name='damper side plate', **CR); K.add(d + 'seal ring', revx([(795.2, 0), (797.3, 0), (797.3, 10), (795.2, 10)]), 'rubber', [Pos(x0 + 14, 0, 0), Pos(x2 + 14, 0, 0)], **CR)
    ba, u = balance(); ba += 180; h = weight(1010, 1800, 100, u); at = [(r, q) for q in np.linspace(-h * .55, h * .55, max(2, 2 * round(h / 6))) for r in (1160, 1470, 1590)]
    if u > 20: K.add('balance weight, damper', drills(revx([(1010, x0 - 100, 4), (1800, x0 - 100, 4), (1800, x0 - .3), (1010, x0 - .3)], 2 * h, ba - h), ([frame(rad(ba + q, r, x0), (-1, 0, 0)) for r, q in at], 39, 400), (out, 100, 400), (up(1390), 100, 400), (up(1060), 100, 400)), 'steel_painted_green', None, **CR); K.bolts([frame(rad(ba + q, r, x0 - 100), (-1, 0, 0)) for r, q in at], 36, 100, False, name='damper balance weight', **CR)
    # shaft end plate, drive stub for the encoder, oil feed for the damper through a turning joint
    ep = ringx(12, 510 - 285, XF + 30, 1); K.add('shaft end plate', drill(revx([(26, XF), (240, XF, 3), (240, XF + 30, 5), (70, XF + 34, 8), (62, XF + 60, 3), (26, XF + 60)]), ep, 25, 200), 'steel_turned', None, **CR); K.bolts(ep, 24, 30, False, name='shaft end plate', **CR)
    K.add('encoder drive stub', revx([(8, XF + 2), (25.8, XF + 2), (25.8, XF + 60), (32, XF + 64), (32, 24690), (8, 24690)]), 'steel_ground', None, **CR); oil = ringx(4, 500, XF + 35, 1, 45)
    K.add('damper oil cross pipe', Compound([Rot(a, 0, 0) * (Pos(XF + 95, 0, 0) * cyl(11, 31.5, 700) + frame((XF + 95, 0, 700), (1, 0, 0)) * cyl(11, -11, 28)) for a in (45, 225)][:0]) if 0 else Rot(45, 0, 0) * (cyl(11, 31.5, 757, XF + 95) - cyl(7, 20, 740, XF + 95)), 'steel_zinc', [Pos(0, 0, 0), Rot(180, 0, 0)], fast=True, **CR)
    K.add('damper oil turning joint', revx([(32.4, 24506), (62, 24506, 4), (62, 24586, 4), (32.4, 24586)]) - cyl(12, -100, -20, 24546), 'bronze'); K.add('turning joint retainer', hex_nut(64, 14), 'steel_zinc', [frame((24491, 0, 0), (1, 0, 0)), frame((24587, 0, 0), (1, 0, 0))], fast=True, **CR)
    K.hose([(24546, 0, -61), (24546, 0, -230), (24552, 0, -330), (24596, 0, -405), (24630, 0, -405)], 34, name='damper oil')
def end_cover(K):
    """Drum over the damper, final p007: level joint at the bedplate's top (z 400), upper half on the frame's end wall, lower half on the bedplate's, cross ribs outside, crank angle encoder in the middle."""
    ri, ro, rf, xb = 1912., 1922., 1986., 24630.; c = 'end cover '; g = 'steel_painted_green'; zj = 400.; x0u, x0l = 23815., 23950.; nb = 80
    allb = ringx(nb, 1953, xb + 16, 1, 360 / nb / 2); ok = lambda p: abs(p.position.Z - zj) > 45; bk = [p for p in allb if ok(p)]; fu = [p for p in ringx(60, 1953, x0u + 16, 1, 3) if p.position.Z > zj + 45]; fl = [p for p in ringx(60, 1953, x0l + 16, 1, 3) if p.position.Z < zj - 45]
    yj = lambda r: math.sqrt(r * r - zj * zj)
    jl = [23905 + 88 * i for i in range(1, 8)]
    def half(x0_, fr, sg):
        lap = lambda r, a, b, h: pierced(above(r, a, zj, ri, sg), h, a, b); bb = holes([p for p in bk if (p.position.Z > zj) == (sg > 0)], 22)
        return lap(ro, x0_ + 16, xb - 16, []) + lap(rf, x0_, x0_ + 16, holes(fr, 26)) + lap(rf, xb - 16, xb, bb), bb
    (u, ubk), (l, lbk) = half(x0u, fu, 1), half(x0l, fl, -1)
    for q in (1, -1): u += box(x0u + 16, xb - 16, q * (yj(ri) + 1), q * yj(rf), zj, zj + 18); l += box(x0l + 16, xb - 16, q * (yj(ri) + 1), q * yj(rf), zj - 18, zj)
    ub = [(x, q * (yj(ro) + 34)) for x in jl for q in (1, -1)]; hole = [Pos(x, y, zj) * Cylinder(11, 80) for x, y in ub]; sp = cyl(26, 1800, 2000, XB + 330, 60)
    K.add(c + 'upper drum half', u - hole - sp - ycyl(30, 1300, 1900, XB + 335, 1230), g); K.add(c + 'lower drum half', l - hole, g)
    K.bolts([Pos(x, y, zj + 18) for x, y in ub], 20, 36, True, name='cover level joint', mat='steel_zinc'); K.bolts(fu, 24, 16, False, name='end cover, upper flange', mat='steel_zinc'); K.bolts(fl, 24, 16, False, name='end cover, lower flange', mat='steel_zinc'); K.add('drum pipe seal', ycyl(46, 1468, 1476, XB + 335, 1230) - ycyl(24.5, 1400, 1500, XB + 335, 1230), 'rubber')
    K.add(c + 'upper end plate', pierced(above(rf, xb, zj), ubk, xb, xb + 16), g); K.add(c + 'lower end plate', pierced(above(rf, xb, zj, 0, -1), lbk + [(0, 0, 300), (0, -405, 44), (700, -500, 190)], xb, xb + 16), g); K.bolts(bk, 20, 32, True, name='end cover plate', mat='steel_zinc')
    xr = xb + 16
    def rib_z(y, z0, z1): return xzp([(xr, z0), (xr + 40, z0), (xr + 76, z0 + 45), (xr + 76, z1 - 60), (xr + 30, z1), (xr, z1)] if z1 > z0 else [], y - 6, y + 6)
    for y in (-1300, -780, -260, 260, 780, 1300): h = math.sqrt(1890 ** 2 - y * y); K.add(c + 'upright rib', rib_z(y, zj + 32, h), g); K.add(c + 'upright rib, lower', rib_z(y, -h, zj - 32 if abs(y) != 260 else -260), g)
    for y in (-260, 260): K.add(c + 'upright rib, short', rib_z(y, 250, zj - 32), g)
    for z in (900, 1400, -450, -950, -1450): h = math.sqrt(1885 ** 2 - z * z); e = [-h, -1307, -1293, -787, -773, -267, -253, 253, 267, 773, 787, 1293, 1307, h]; [K.add(c + 'cross rib', box(xr, xr + 56, a, b, z - 5, z + 5), g) for a, b in zip(e[::2], e[1::2]) if b - a > 60 and not (z == -450 and a > 0 and b < 1000)]
    jh = yj(1880); K.add(c + 'joint bar', box(xr, xr + 70, -jh, jh, zj + .1, zj + 18), g, [Pos(0, 0, 0), Pos(0, 0, -18.2)]); K.bolts([Pos(xr + 42, s * (60 + 120 * i), zj + 18) for i in range(15) for s in (1, -1)], 20, 36.2, True, name='cover joint bar', mat='steel_zinc')
    for y in (-900, 900): K.add('end cover lifting lug', yzp([(y - 90, zj + 20), (y + 90, zj + 20), (y + 45, zj + 150, 40), (y - 45, zj + 150, 40)], xr, xr + 25) - xcyl(28, xr - 5, xr + 30, y, zj + 100), g)
    ic = frame((xr, 700, -500), (1, 0, 0), (0, 1, 0)); K.add('inspection cover seal', disc(130, 3, 95), 'rubber', ic); K.add('inspection cover', ic * Pos(0, 0, 3) * disc(130, 10), g); K.bolts([ic * Pos(0, 0, 13) * q for q in ring(10, 113)], 12, 29, False, name='inspection cover', mat='steel_zinc'); K.add('inspection cover handle', bend_bar(70, 40, 6), 'steel_zinc', ic * Pos(0, 0, 13))
    # crank angle encoder: base, gear housing with its two belts, body, cable outlets
    sq = [(y, z) for y in (-175, 0, 175) for z in (-175, 0, 175) if y or z]; K.add('encoder base plate', extrude(Plane(origin=(xr, 0, 0), x_dir=(0, 1, 0), z_dir=(1, 0, 0)) * RectangleRounded(430, 430, 40), 40) - xcyl(33, xb, 24800) - [xcyl(11, xb, 24800, y, z) for y, z in sq], 'aluminium'); K.bolts([frame((xr + 40, y, z), (1, 0, 0)) for y, z in sq], 20, 56, True, name='encoder base', mat='stainless')
    e1 = xr + 40; K.add('encoder belt housing', revx([(33, e1), (205, e1), (205, 24776, 4), (212, 24776), (212, 24790, 4), (33, 24790)]) - revx([(60, e1 + 12), (190, e1 + 12), (190, 24778), (60, 24778)]), 'aluminium')
    K.add('encoder drive end', revx([(0, 24690), (30, 24690), (30, 24850), (0, 24850)]), 'steel_ground', None, **CR)
    K.add('encoder body', revx([(30.5, 24790), (165, 24790, 4), (165, 24944, 10), (85, 24951), (85, 25040, 7), (0, 25047), (0, 24870), (30.5, 24870)]), 'steel_painted_grey'); K.bolts(ringx(8, 188, 24790, 1), 12, 14, False, name='encoder body', mat='stainless')
    for y in (-60, 60):
        zt = math.sqrt(165 ** 2 - y * y); K.add('encoder cable gland', hex_nut(24, 18) + tube(7, 11, 18, 34) + cyl(7, -20, 18), 'brass', frame((24880, y, zt - 2), (0, 0, 1)), fast=True)
        K.add('encoder cable', pipe_solid([(24880, y, zt + 20), (24880, y, zt + 110), (24790, y * .6, zj + 60), (xr + 60, y * .55, 640), (xr + 60, y * .6 + 6, 1000), (xr + 60, y * .55, 1500), (xr + 60, y * .55, 1880), (xr + 40, y * .55, 2010), (xb - 40, y * .55, 1990), (24532, y * .55, 1966)], 12, 60), 'cable')
    for z in (620, 1120, 1680): K.add('encoder cable strap', box(xr - .5, xr + 68, -56, 56, z - 9, z + 9) - box(xr + 6, xr + 62, -50, 50, z - 10, z + 10) - box(xr + 52, xr + 80, -10, 10, z - 10, z + 10) + box(xr, xr + 54, -10, 10, z - 9, z + 9), 'steel_zinc', fast=True)
    K.add('sensor box pad', box(24320, 24560, -110, 110, 1905, 1930) & (xcyl(3000, 24000, 25000) - xcyl(ro - .5, 24000, 25000)), g); K.junction((24440, 0, 1930), (0, 0, 1), 160, 130, 80, name='encoder', up=(-1, 0, 0), cables=2, length=10)
    K.add('damper oil outlet pipe', pipe_solid([(24630, 0, -405), (24860, 0, -405)], 34, wall=4), 'steel_painted_grey'); K.add('damper oil outlet flange', drill(revx([(17, xr), (55, xr), (55, xr + 10), (17, xr + 10)]), ringx(4, 40, xr), 11, 60), 'steel_painted_grey', Pos(0, 0, -405)); K.bolts([Pos(0, 0, -405) * p for p in ringx(4, 40, xr + 10)], 10, 26, False, name='oil outlet flange', mat='steel_zinc'); K.add('damper oil outlet union', hex_nut(34, 40), 'steel_zinc', frame((24850, 0, -405), (1, 0, 0)), fast=True)
def bend_bar(w, h, r): return pipe_solid([(-w, 0, 0), (-w, 0, h), (w, 0, h), (w, 0, 0)], 2 * r, 14)
def build(K):
    t = time.time()
    for f in (throws, journals, coupling, idlers, driving_end, guard, turning_gear, earthing, free_end, damper, end_cover): f(K) if f not in (free_end, damper, end_cover) else moved(K, f, Pos(L.FREE, 0, 0)); print(f.__name__, round(time.time() - t, 1)); t = time.time()
SHOTS = {
 'close': dict(eye=(-6100, -5200, 1500), at=(-2600, -900, -100), fov=36),
 'turning': dict(eye=(-4600, -5000, 900), at=(-2650, -2200, -350), fov=32, ratio=.85),
 'throw': dict(eye=(-1500, -3600, 2300), at=(500, 0, 350), fov=36),
 'cut': dict(eye=(1700, -7600, 1500), at=(1500, 0, 200), fov=36, ratio=.6, cut=(-3000, 5000, -3000, 0, -3000, 3000)),
 'gears': dict(eye=(8400, -5600, 4600), at=(11375, -300, 1500), fov=36, ratio=1.1),
 'gearcut': dict(eye=(7800, -5000, 2600), at=(11375, 0, 1200), fov=34, ratio=1.1, cut=(9000, 14000, -3000, 0, -3000, 5000)),
 'free': dict(eye=(28600, -4600, 1700), at=(24500, 0, 0), fov=36),
 'dampercut': dict(eye=(27600, -4300, 1900), at=(24250, 0, 150), fov=36, cut=(23000, 26000, -3000, 0, 0, 3000)),
 'springs': dict(eye=(28600, -2600, 1500), at=(24400, 0, 0), fov=40, ratio=.9, cut=(24350, 26000, -3000, 3000, -3000, 3000))}
