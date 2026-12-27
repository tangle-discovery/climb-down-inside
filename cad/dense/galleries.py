"""Galleries, stairs, rails, lamps and what people left standing there.
Levels, outlines, depths of the beams, posts between the levels, the end stair and the steps up to the rail unit follow the maker's outline and sections of the 11-cylinder sister (FD11, the finished drawings p005, p006, p007).
Assumed: 8 mm checker plate in loose panels of half a cylinder; plate thicknesses for 5 kN/m2; bolts; the low platform, its legs and its stairs; all small things."""
from cad.dense.kit import *

GRN, YEL, DECK, GRY = 'steel_painted_green', 'steel_painted_yellow', 'checker_plate', 'steel_painted_grey'
T = 8                                                     # floor plate
TOP, MID, MF, LOW, TANK, LID = L.Z['gallery_top'], L.Z['gallery_mid'], L.Z['gallery_mid_fuel'], L.Z['gallery_low'], L.Z['tanktop'], L.ENV['fuel']['rail_box'][5]      # MF: middle level on the fuel side; LID: the rail unit's lid, a walkway
BX, TX, CX = L.BEARING_X, L.TURBO_X, L.CYL_X
SUP = L.PORTS['gallery_mid']['cut_out']                   # (x0, x1, y0, y1): the supply unit and its shelf stand in this opening
XL, XR, XE = -2450, 25050, 25850                          # ends of the platforms; XE: the stair's landing at the free end
Y1, Y2, Yl, Yx = -4350, -5050, -3300, 6182                # outer edges: fuel side of the driving half, of the free half, the low platform, exhaust side
XS = 11555                                                # here the top platform steps out from Y1 to Y2
MO = [(t - 1308.7, t + 1308.7) for t in TX]               # openings for the coolers in the middle level: three of seven panels between two sets
TO = [(t - 1908.5, t + 1908.5) for t in TX]               # openings for the turbochargers in the top level: five of eight
PED = [840, 9240, 13510, 21910]          # the exhaust drum's pedestals pass the top level
RACK = (14350, -3780)                                     # the piston stands in its holding rack on the top platform (maker's p005), its rod hangs down through the floor
HOLES = {TOP: [(*RACK, 660)], MF: [(24650, -1480, 380)], MID: [h for t in TX for h in ((t - 800, 5726, 330), (t + 800, 5980, 330))]}      # (x, y, dia): pipes that pass a level, each with a kerb ring (agreed with pipework)
RECT = {TOP: [(x - 260, x + 260, 2200, 2640) for x in PED] + [(x - 790, x - 630, -2715, -2640) for x in CX]}      # and the cables of the cabinets (wiring)
BLOW = [(2270, 7830), (14940, 20500)]                     # here the auxiliary blowers stand on the receiver: no floor of ours between y 2300 and 2950 (air)
CLIP = {                                                  # corners cut at 45 degrees: (x0, x1, y0, y1 of the cells concerned, nx, ny, c): stays where nx x + ny y <= c
 TOP: [(XL, -1600, Y1, -3500, -1, -1, -XL - Y1 - 750), (11000, 12400, Y2, Y1 + 9, -1, -1, -XS - Y1), (24000, XR, Y2, -4200, 1, -1, XR - Y2 - 800), (24000, XR, 5400, Yx, 1, 1, XR + Yx - 800), (XL, -1600, 5400, Yx, -1, 1, -XL + Yx - 800), (XR, XE, -2300, -1400, 1, -1, XR + 2300), (XR, XE, 1500, 2400, 1, 1, XR + 2400)],
 MF: [(XL, -1600, Y1, -3400, -1, -1, -XL - Y1 - 750), (24000, XR, Y1, -3400, 1, -1, XR - Y1 - 750), (XR, XE, -2300, -1400, 1, -1, XR + 2300)],
 MID: [(24000, XR, 5400, Yx, 1, 1, XR + Yx - 800), (XL, -1600, 5400, Yx, -1, 1, -XL + Yx - 800)]}
RY = L.ENV['fuel']['rail_box'][2]                          # front of the rail unit's box
def at(x, y, z, a=0): return Pos(x, y, z) * Rot(0, 0, a)
def steps(a, b, d=840): n = max(1, round((b - a) / d)); return [a + (b - a) * i / n for i in range(n + 1)]
def lines(cuts, d=840): c = sorted(set(cuts)); return sorted({round(v, 1) for a, b in zip(c, c[1:]) for v in steps(a, b, d)})

# ------------------------------------------------------------------ rolled steel, drawn along +X from 0, top at z = 0
@memo
def channel(l, h=335, w=90, t=12): return lift([(0, 0), (w, 0), (w, -t), (t, -t), (t, -h + t), (w, -h + t), (w, -h), (0, -h)], 0, l)          # web outside at y = 0, flanges toward +y
@memo
def mitred(l, t0, t1, h=335, w=90, t=12):
    """Edge channel with its ends cut to meet the next leg; t0, t1: tangent of half the turn at each end."""
    return channel(l, h, w, t) & Pos(0, 0, -h - 1) * poly([(0, 0), (l, 0), (l - t1 * w, w), (t0 * w, w)], h + 2)
@memo
def ibeam(l, h=150, w=75, tw=6, tf=9): a, b = w / 2, tw / 2; return lift([(-a, 0), (a, 0), (a, -tf), (b, -tf), (b, -h + tf), (a, -h + tf), (a, -h), (-a, -h), (-a, -h + tf), (-b, -h + tf), (-b, -tf), (-a, -tf)], 0, l)
@memo
def angle(l, a=75, t=8): return lift([(0, 0), (a, 0), (a, -t), (t, -t), (t, -a), (0, -a)], 0, l)
@memo
def tubex(l, r, t=3): return Rot(0, 90, 0) * tube(r - t, r, 0, l)
@memo
def tubez(l, r, t=3): return tube(r - t, r, 0, l)
@memo
def cyl_(d, w): return Pos(0, 0, w / 2) * Cylinder(d, w)
@memo
def hexa(d, h, l=0):
    r = across(d) / 2; s = extrude(RegularPolygon(r, 6, major_radius=False), h * .82) + Pos(0, 0, h * .82) * extrude(RegularPolygon(r, 6, major_radius=False), h * .18, taper=30)
    return s + Pos(0, 0, -l / 2 + .5) * Cylinder(d / 2, l + 1) if l else s
def light_bolts(k, at, d, grip, nut=True, per='engine', mat='steel_zinc', name='', move='fixed', under=True):
    """The kit's bolt set with flat chamfers: a third of the triangles, for the thousands of small ones here."""
    n = (name + ' ') if name else ''; w = max(1.5, d * .16); K = k.add; up = [a * Pos(0, 0, w) * Rot(0, 0, 17 * (i % 4)) for i, a in enumerate(at)]
    K(n + f'bolt M{d:g}', hexa(d, d * .65, grip + d * 1.5 if nut else grip + d * 1.2), mat, up, per, move, True); K(n + f'washer {d:g}', cyl_(d, w), mat, at, per, move, True)
    if nut: K(n + f'nut M{d:g}', hexa(d, d * .8), mat, [a * Pos(0, 0, -grip - w) * Rot(180, 0, 13 * (i % 5)) for i, a in enumerate(at)], per, move, True); K(n + f'washer {d:g}', cyl_(d, w), mat, [a * Pos(0, 0, -grip - w) for a in at], per, move, True)
@memo
def ring_eye(d=14): return cyl(d / 2, -30, 6) + cyl(17, 0, 4) + Pos(0, 0, 34) * Rot(90, 0, 0) * (extrude(RegularPolygon(28, 10) - Circle(17), 6, both=True))

# ------------------------------------------------------------------ floor panels
@memo
def panel(w, d, kind='plain', cuts=(), clip=()):
    """Floor plate w x d with its top at z = 0; the raised marks are in the material. slots: air slots. cuts: (x, y, dia) and (x, y, w, d). clip: half planes that cut a corner."""
    s = Rectangle(w, d); r = min(75, w * .2, d * .2)
    if kind != 'flat':
        for sx, sy in ((1, 1), (-1, -1), (1, -1), (-1, 1)): s -= Pos(sx * (w / 2 - r), sy * (d / 2 - r)) * Circle(12)
    if kind == 'slots': s = s - [Pos(gx, (i - 3.5) * 46) * SlotOverall(w * .3, 20) for gx in (-w * .21, w * .21) for i in range(8)]
    for c in cuts: s -= Pos(c[0], c[1]) * (Circle(c[2] / 2) if len(c) == 3 else Rectangle(c[2], c[3]))
    for nx, ny, c in clip: q = math.hypot(nx, ny); s -= Pos(nx * (c / q + 2000) / q, ny * (c / q + 2000) / q) * Rot(0, 0, math.degrees(math.atan2(ny, nx))) * Rectangle(4000, 8000)
    return Pos(0, 0, -T) * extrude(s, T)
@memo
def grate_cut(w, d, cuts=(), t=30):
    """Bar grating w x d with trimmed cut-outs: every bar stops at a band round them."""
    C = [(c[0] - c[-2 if len(c) == 4 else -1] / 2, c[0] + c[-2 if len(c) == 4 else -1] / 2, c[1] - c[-1] / 2, c[1] + c[-1] / 2) for c in cuts]
    def bars(lo, hi, q):          # pieces of lo..hi outside the intervals q
        out = [(lo, hi)]
        for a, b in q: out = [p for u, v in out for p in ((u, min(v, a)), (max(u, b), v)) if p[1] - p[0] > 8]
        return out
    s = [box(-w / 2, w / 2, y - 2.5, y + 2.5, -T, 0) for y in (-d / 2 + 2.5, d / 2 - 2.5) if not any(c[2] < y < c[3] for c in C)]
    def bar_(x, a, b):          # a bearing bar: full depth between the supports, 8 mm where it lies on them
        if abs(x) > w / 2 - 88 or b - a < 220: return box(x - 2, x + 2, a, b, -T, 0)
        p, q = a + 82 if a < -d / 2 + 9 else a, b - 82 if b > d / 2 - 9 else b; pts = [(a, 0), (b, 0), (b, -T), (q, -T), (q - 12, -t), (p + 12, -t), (p, -T), (a, -T)]; return lift([v for i, v in enumerate(pts) if v != pts[i - 1]], x - 2, x + 2)
    for x in np.linspace(-w / 2 + 2.5, w / 2 - 2.5, int(w / 34) + 1): s += [bar_(x, a, b) for a, b in bars(-d / 2 + 4, d / 2 - 4, [(c[2], c[3]) for c in C if c[0] < x < c[1]])]
    for y in np.linspace(-d / 2 + 55, d / 2 - 55, max(2, int(d / 110))): s += [box(a, b, y - 2.5, y + 2.5, -5, -.5) for a, b in bars(-w / 2 + 3, w / 2 - 3, [(c[0], c[1]) for c in C if c[2] < y < c[3]])]
    for a, b, c, e in C:
        a, b, c, e = max(a, -w / 2), min(b, w / 2), max(c, -d / 2), min(e, d / 2)
        s += [box(x - 2.5, x + 2.5, c, e, -t, 0) for x in (a, b) if abs(x) < w / 2 - 3] + [box(a, b, y - 2.5, y + 2.5, -t, 0) for y in (c, e) if abs(y) < d / 2 - 3]
    return Compound(s)
def floor(K, z, xs, ys, skip=(), kind=None, name='floor'):
    """Panels between the lines xs and ys, top at z. skip: rectangles (x0, x1, y0, y1) left open. kind(i, j) -> plain, slots, flat, grate."""
    places, eyes = [], []
    for i, (a, b) in enumerate(zip(xs, xs[1:])):
        for j, (c, d) in enumerate(zip(ys, ys[1:])):
            mx, my = (a + b) / 2, (c + d) / 2; w, h = round(b - a - 5), round(d - c - 5); sg = ((1, 1), (1, -1), (-1, 1), (-1, -1))
            if any(q[0] < mx < q[1] and q[2] < my < q[3] for q in skip): continue
            cw = [q for q in CLIP.get(z, ()) if q[0] - 9 <= mx <= q[1] + 9 and q[2] - 9 <= my <= q[3] + 9]; keep = lambda x, y, e=0: all(q[4] * x + q[5] * y <= q[6] - e for q in cw); In = [(mx + sx * (w / 2 - 28), my + sy * (h / 2 - 28)) for sx, sy in sg]
            if not any(keep(x, y) for x, y in In): continue
            cl = tuple((q[4], q[5], round(q[6] - q[4] * mx - q[5] * my) - 14) for q in cw if any(q[4] * x + q[5] * y > q[6] - 20 for x, y in In)); k = kind(i, j) if kind else 'plain'; k = 'plain' if k == 'slots' and min(w, h) < 500 else k
            cc = tuple((round(u - mx), round(v - my), q) for u, v, q in HOLES.get(z, ()) if abs(u - mx) < w / 2 + q / 2 and abs(v - my) < h / 2 + q / 2) + tuple((round((p + q) / 2 - mx), round((r + t) / 2 - my), q - p, t - r) for p, q, r, t in RECT.get(z, ()) if q > a and p < b and t > c and r < d)
            if k == 'grate' and not cl: K.add(name + ' grating panel', grate_cut(w, h, cc), 'steel_galv', Pos(mx, my, z)); places += [Pos(mx + sx * (w / 2 - 40), my + sy * (h / 2 - 5), z + 1) for sx, sy in sg]; continue
            K.add(name + ' checker plate panel', panel(w, h, 'plain' if k == 'grate' else k, cc, cl), DECK if k != 'flat' else GRN, Pos(mx, my, z)); places += [Pos(x, y, z) for x, y in In if keep(x, y, 60) and all((x - mx - q[0]) ** 2 + (y - my - q[1]) ** 2 > (q[2] / 2 + 14) ** 2 for q in cc)]
            if (i * 7 + j * 3) % 6 == 0 and not cc and not cl and k == 'plain': eyes += [Pos(mx + s * (w / 2 - min(75, w * .2, h * .2)), my + s * (h / 2 - min(75, w * .2, h * .2)), z) * Rot(0, 0, 31 * i) for s in (1, -1)]
    K.add(name + ' countersunk screw', csk(), 'steel_zinc', places, fast=True); eyes and K.add(name + ' panel lifting eye', ring_eye(), 'steel_zinc', eyes, fast=True)
@memo
def csk(): return cyl(5, -30, 0) + cyl(10.5, -5, .5)
def kerbs(K):
    K.add('blower opening kerb', box(-4, 4, 2308, 2940, -T, 60), YEL, [Pos(x, 0, TOP) for q in BLOW for x in q])
    for z, H in HOLES.items():
        for d in {h[2] for h in H}: K.add('pipe opening kerb', tube(d / 2 - 1, d / 2 + 5, -T, 60), YEL, [Pos(x, y, z) for x, y, q in H if q == d])
    K.add('pedestal opening kerb', box(-268, 268, 2640, 2648, -T, 60) + box(-268, -260, 2310, 2640, -T, 60) + box(260, 268, 2310, 2640, -T, 60), YEL, [Pos(x, 0, TOP) for x in PED])

# ------------------------------------------------------------------ steel under the floor
def yz(*p): return Plane.YZ * make_face(Polyline(*[(a, b, 0) for a, b in p], close=True))
def slab(f, t): return extrude(f, t / 2, both=True)
def hole_yz(y, z, w, h=None, r=25): return Plane.YZ * Pos(y, z) * (Circle(w / 2) if h is None else RectangleRounded(w, h, min(r, h * .48, w * .48)))
def girder(K, xs, sy, yin, yout, z, h, name, holes=(), wall=None, b=150, pads=True, stiff=(), clear=True):
    """Welded plate girder across the engine under a floor at z: web with openings and rims, flanges, stiffeners, wall plate with bolts. sy: -1 fuel side, 1 exhaust side. wall(z): the leaning wall it is bolted to, else a wall at yin."""
    if not xs: return
    z1 = z - T; z0 = z1 - h; w = wall or (lambda q: yin); g = 20 if pads else 0; a1, a0 = w(z1) + g, w(z0) + g; A = [Pos(x, 0, 0) for x in xs]
    web = yz((sy * a1, z1 - 12), (sy * yout, z1 - 12), (sy * yout, z0 + 12), (sy * a0, z0 + 12))
    for q in holes: web = web - hole_yz(*q)
    K.add(name + ' web', slab(web, 12), GRN, A); ye = yout - 80 if clear else yout; yb = ye if h < 340 else yout; lo, hi = sorted((sy * a1, sy * ye)); K.add(name + ' top flange', box(-b / 2, b / 2, lo, hi, z1 - 12, z1), GRN, A); lo, hi = sorted((sy * a0, sy * yb)); K.add(name + ' bottom flange', box(-b / 2, b / 2, lo, hi, z0, z0 + 12), GRN, A)
    for q in holes:
        if len(q) > 3 and q[2] > 200: K.add(name + ' opening rim', slab(hole_yz(q[0], q[1], q[2], q[3], 40) - hole_yz(q[0], q[1], q[2] - 14, q[3] - 14, 33), 60), GRN, A)
    if stiff: K.add(name + ' stiffener', box(-b / 2 + 6, -6, -5, 5, z0 + 12, z1 - 12), GRN, [q * Pos(0, sy * y, 0) * Rot(0, 0, r) for q in A for y in stiff for r in (0, 180)])
    if pads:
        p0, p1 = Vector(0, sy * w(z0 - 60), z0 - 60), Vector(0, sy * w(z1), z1); u = (p1 - p0).normalized(); out = Vector(0, sy, 0); out = (out - u * out.dot(u)).normalized(); ln = (p1 - p0).length; F = frame(tuple(p0), tuple(out), (1, 0, 0)); up = 1 if (F * Pos(0, 1, 0)).position.Z > p0.Z else -1
        K.add(name + ' wall plate', box(-130, 130, *sorted((0, up * ln)), 0, 20), GRN, [q * F for q in A]); n = max(3, round(ln / 150)); K.bolts([q * F * Pos(s * 95, up * (45 + (ln - 90) * i / (n - 1)), 20) for q in A for s in (1, -1) for i in range(n)], 30, 20, False, name=name + ' wall')
def beam(K, x, y0, y1, z, h=150, name='platform'): K.add(name + ' cross beam', ibeam(round(y1 - y0, 1), h), GRN, at(x, y0, z - T, 90))
def beamx(K, x0, x1, y, z, h=150, name='platform'): K.add(name + ' beam', ibeam(round(x1 - x0, 1), h), GRN, at(x0, y, z - T))
def stringer(K, x0, x1, y, z, name='platform', h=130):
    """Channel along the shaft between two girders with a bolted cleat at each end; it stops at trimmers beside a pipe opening."""
    for u, v, q in HOLES.get(z, ()):
        if x0 < u < x1 and abs(v - y) < q / 2 + 60:
            r = q / 2 + 45; K.add('pipe opening trimmer', ibeam(q + 240, 100, 55), GRN, [at(u + s * r, v - q / 2 - 120, z - T, 90) for s in (1, -1)]); stringer(K, x0, u - r, y, z, name, h); return stringer(K, u + r, x1, y, z, name, h)
    if x1 - x0 < 240: return
    K.add(name + ' stringer', channel(round(x1 - x0 - 12, 1), h, 55, 7), GRN, at(x0 + 6, y, z - T)); c = [at(x0 + 6, y, z - T - h / 2), at(x1 - 76, y, z - T - h / 2)]
    K.add(name + ' cleat', box(0, 70, -8, 0, -h * .3, h * .3), GRN, c); K.bolts([q * Pos(38, -8, v) * Rot(90, 0, 0) for q in c for v in (h * .15, -h * .15)], 12, 15, True, name=name + ' cleat')
def joist(K, x, y0, y1, z, name='platform'): K.add(name + ' joist', tee(round(y1 - y0 - 8, 1)), GRN, at(x, y0 + 4, z - T, 90))
@memo
def tee(l): return lift([(-30, 0), (30, 0), (30, -7), (4, -7), (4, -60), (-4, -60), (-4, -7), (-30, -7)], 0, l)

# ------------------------------------------------------------------ edges and rails
@memo
def stanchion(h, down): return box(0, 50, -6, 0, -down, h) + box(0, 6, -50, -6, -down, h)      # an angle bolted to the outside of the edge channel, as in p007
def outline(K, pts, z, name, h=335, rail=True, gaps=(), closed=False, joints=1680):
    """Edge channel along pts (x, y) with the platform on the left, bolted end plates at every joint, and the handrail outside it: angle stanchions, two rails, toe board. gaps: numbers of legs without a rail."""
    P = [Vector(*p, 0) for p in pts]; n = len(P); legs = [(P[i], P[(i + 1) % n]) for i in range(n if closed else n - 1)]
    for i, (p, q) in enumerate(legs):
        d = q - p; l = d.length; a = math.degrees(math.atan2(d.Y, d.X)); f = at(p.X, p.Y, z - T, a); m = max(1, round(l / joints)); s = l / m; turn = lambda u, v: max(0, (u.X * v.Y - u.Y * v.X) / (u.length * v.length + u.dot(v))); t0 = turn(legs[i - 1][1] - legs[i - 1][0], d) if closed or i else 0; t1 = turn(d, legs[(i + 1) % n][1] - legs[(i + 1) % n][0]) if closed or i < len(legs) - 1 else 0
        for k in range(m): c0, c1 = (round(t0, 3) if k == 0 else 0), (round(t1, 3) if k == m - 1 else 0); K.add(name + ' edge channel', mitred(round(s - 3, 1), c0, c1, h) if c0 or c1 else channel(round(s - 3, 1), h), GRN, f * Pos(k * s + 1.5, 0, 0))
        J = [f * Pos(k * s, 0, 0) for k in range(1, m)]
        if J: K.add(name + ' edge joint plate', box(1.5, 13.5, 13, 88, -h + 13, -13), GRN, [q_ * Rot(0, 0, 0) for q_ in J] + [q_ * Pos(-15, 0, 0) for q_ in J]); K.bolts([q_ * Pos(13.5, yy, -h * u) * Rot(0, 90, 0) for q_ in J for yy in (38,) for u in (.2, .5, .8)], 20, 27, True, name=name + ' edge joint')
        if not rail or i in gaps: continue
        prev = closed or i > 0; nxt = closed or i < len(legs) - 1; prev = prev and ((i - 1) % n) not in gaps; nxt = nxt and ((i + 1) % n) not in gaps; c = max(1, round((l - 260) / 1450)); S = [130 + (l - 260 - 55) * k / c for k in range(c + 1)] if l > 700 else [l / 2]
        F = f * Pos(0, 0, T); K.add(name + ' stanchion', stanchion(1050, 230), YEL, [F * Pos(u, 0, 0) for u in S]); K.bolts([F * Pos(u + 30, -7, -v) * Rot(90, 0, 0) for u in S for v in (70, 190)], 16, 19, True, name=name + ' stanchion'); e0, e1 = 110 if prev else 60, l - 110 if nxt else l - 60
        for zz, r in ((1030, 19), (540, 14)):
            R = steps(e0, e1, 3000); K.add(name + (' handrail' if r > 15 else ' knee rail'), tubex(round(R[1] - R[0] - 2, 1), r, 3), YEL, [F * Pos(u + 1, r + .5, zz) for u in R[:-1]])
            if len(R) > 2: K.add(name + ' rail sleeve', tubex(110, r + 3.2, 3), YEL, [F * Pos(u - 55, r + .5, zz) for u in R[1:-1]])
            if nxt: d2 = legs[(i + 1) % n]; t = (d2[1] - d2[0]).normalized(); b = q - d.normalized() * 110; nn = Vector(-d.Y, d.X, 0).normalized(); n2 = Vector(-t.Y, t.X, 0); K.add(name + ' rail bend', pipe_solid([tuple(b + nn * (r + .5) + Vector(0, 0, z + zz)), tuple(corner(q, d, t, r + .5) + Vector(0, 0, z + zz)), tuple(q + t * 110 + n2 * (r + .5) + Vector(0, 0, z + zz))], 2 * r, 70), YEL)
        t = steps(e0 - 40, e1 + 40, 2000); K.add(name + ' toe board', box(0, round(t[1] - t[0] - 4, 1), 0, 6, 2, 110), YEL, [F * Pos(u + 2, .5, 0) for u in t[:-1]])
def corner(q, d, t, r):
    """Where the lines r inside two edges meet at corner q."""
    a, b = d.normalized(), t.normalized(); c = a.dot(b); na = Vector(-a.Y, a.X, 0); s = a.X * b.Y - a.Y * b.X; return q + na * r - a * (r * (1 - c) / s if abs(s) > 1e-6 else 0)
def rail(K, p, q, z, name='gallery', bars=2, toe=True, step=1400, h=1050, start=True, end=True):
    """Handrail standing on the floor from p to q (x, y): tube stanchions with foot plates, top rail, knee rails, toe board."""
    (x0, y0), (x1, y1) = p, q; l = math.hypot(x1 - x0, y1 - y0); a = math.degrees(math.atan2(y1 - y0, x1 - x0)); n = max(1, round(l / step)); d = l / n; f = at(x0, y0, z, a); P = [f * Pos(i * d, 0, 0) for i in range(n + 1) if (i or start) and (i < n or end)]
    K.add(name + ' stanchion', tubez(h - 21 - 12, 21), YEL, [g * Pos(0, 0, 12) for g in P]); K.add(name + ' stanchion foot', plate(130, 75, 12, 10), YEL, P); K.bolts([g * Pos(s * 45, 0, 12) for g in P for s in (1, -1)], 12, 12 + T, True, name=name + ' stanchion')
    R = steps(0, l, 3000); K.add(name + ' handrail', tubex(round(R[1] - R[0] + 38 / len(R[1:]), 1), 19), YEL, [f * Pos(u - 19 + i * 38 / len(R[1:]), 0, h - 19) for i, u in enumerate(R[:-1])])
    for b in range(1, bars): K.add(name + ' knee rail', tubex(round(d - 38, 1), 14), YEL, [f * Pos(i * d + 19, 0, h * b / bars + 15) for i in range(n)])
    if toe: K.add(name + ' toe board', box(0, round(d - 3, 1), -27, -21, 4, 104), YEL, [f * Pos(i * d + 1.5, 0, 0) for i in range(n)])
def posts(K, P, z0, z1, name, r=51, t=5):
    """Tube posts at P (x, y) between z0 and z1 with foot and head plates, gussets and four bolts at each end."""
    K.add(name + ' post', tubez(round(z1 - z0 - 28, 1), r, t), GRN, [Pos(x, y, z0 + 14) for x, y in P]); K.add(name + ' post plate', plate(2 * r + 98, 2 * r + 98, 14, 10), GRN, [Pos(x, y, z) for x, y in P for z in (z0, z1 - 14)]); c = r + 24; g = slab(yz((r - 1, 0), (r + 40, 0), (r + 40, 10), (r - 1, 85)), 8)
    K.bolts([Pos(x + u * c, y + v * c, z0 + 14) for x, y in P for u in (1, -1) for v in (1, -1)], 20, 14, False, name=name + ' post foot'); K.bolts([Pos(x + u * c, y + v * c, z1 - 14) * Rot(180, 0, 0) for x, y in P for u in (1, -1) for v in (1, -1)], 20, 26, True, name=name + ' post head')
    K.add(name + ' post gusset', g, GRN, [at(x, y, z0 + 14, q) for x, y in P for q in (0, 90, 180, 270)] + [Pos(x, y, z1 - 14) * Rot(180, 0, q) for x, y in P for q in (0, 90, 180, 270)])

# ------------------------------------------------------------------ stairs
def flight(K, x, y, z0, z1, turn, w=620, run=None, name='stair', rails=(1, -1)):
    """Steep stair from (x, y, z0), climbing along the direction `turn` (degrees about Z) to z1."""
    rise = z1 - z0; run = run or rise / math.tan(math.radians(62)); n = round(rise / 225); f = at(x, y, z0, turn); a = math.atan2(rise, run); sx = 95 / math.sin(a); dep = 215
    e = 32; s = make_face(Polyline((-sx, 0, 0), (sx, 0, 0), (run + e, 0, (run + e - sx) * math.tan(a)), (run + e, 0, rise), (run - sx, 0, rise), close=True)); s = Pos(0, 5, 0) * extrude(s, 10, dir=(0, -1, 0)); K.add(name + ' side plate', s, GRN, [f * Pos(0, k * (w / 2 + 5), 0) for k in (1, -1)]); tr = tread(w, dep)
    G = [f * Pos(k * run / n, 0, k * rise / n) for k in range(1, n)]; K.add(name + ' tread', tr, 'steel_galv', G[1:-1]); K.add(name + ' first and last tread', tr, YEL, [G[0], G[-1]])
    K.bolts([g * Pos(u, k * (w / 2 + 10), -42) * Rot(-90 * k, 0, 0) for g in G for k in (1, -1) for u in (-60, 60)], 12, 16, True, name=name + ' tread')
    K.add(name + ' foot angle', box(-70, 70, -60, 0, 0, 10) + box(-70, 70, -10, 0, 0, 80), GRN, [f * Pos(0, -(w / 2 + 10), 0), f * Pos(0, w / 2 + 10, 0) * Rot(0, 0, 180)]); K.bolts([f * Pos(u, k * (w / 2 + 45), 10) for k in (1, -1) for u in (-45, 45)], 12, 20, True, name=name + ' foot')
    K.add(name + ' head angle', box(run + 22, run + 32, -w / 2, w / 2, rise - T - 100, rise), GRN, f)
    for k in rails:
        yy = k * (w / 2 + 34)
        for h, r in ((900, 17), (470, 12)): K.add(name + (' handrail' if r > 12 else ' knee rail'), pipe_solid([(-150, yy, h - 40), (0, yy, h), (run, yy, rise + h), (run + 170, yy, rise + h + 20)], 2 * r, 120), YEL, f)
        m = max(2, round(rise / 1000)); S = [(i + .5) / m for i in range(m)]; K.add(name + ' rail post', tubez(940, 17), YEL, [f * Pos(run * q, yy, rise * q - 40) for q in S], fast=True); K.add(name + ' rail post plate', box(-45, 45, -8, 8, -55, 35), YEL, [f * Pos(run * q, k * (w / 2 + 18), rise * q - 10) for q in S])
        K.bolts([f * Pos(run * q + v, k * (w / 2 + 26), rise * q - 20) * Rot(-90 * k, 0, 0) for q in S for v in (-32, 32)], 12, 18, True, name=name + ' rail post')
@memo
def tread(w, dep):
    bars = [box(x, x + 5, -w / 2 + 5, w / 2 - 5, -30, 0) for x in np.linspace(-dep / 2 + 42, dep / 2 - 6, 7)]
    return Compound([box(-dep / 2, dep / 2, k * (w / 2) - (5 if k > 0 else 0), k * (w / 2) + (0 if k > 0 else 5), -62, 0) for k in (1, -1)] + bars + [box(-dep / 2, -dep / 2 + 38, -w / 2 + 5, w / 2 - 5, -5, 1.5), box(-dep / 2, -dep / 2 + 5, -w / 2 + 5, w / 2 - 5, -36, -5)])

# ------------------------------------------------------------------ the levels
XF = sorted({XL, -1645, *BX, *CX, 24320, XR})              # floor lines across on the fuel side: every half cylinder
WELL = [(-840, 840), (21910, 23590)]                       # openings for the lower stairs, between two girders
def kind(i, j): return 'slots' if (i * 3 + j * 5) % 11 == 2 else 'plain'
def build(K):
    K.bolts = functools.partial(light_bolts, K)
    fuel_top(K); fuel_middle(K); fuel_low(K); exhaust_middle(K); exhaust_top(K); crossings(K); lid(K); kerbs(K); lamps(K); left_things(K)

def fuel_top(K):
    N = 'top platform'; rows = [Y2 + 8, Y1 + 8, -3600, RY - 40, -2400, -1238]; xs = sorted({*XF, XS + 700}); lub = [(x - 840, x, -2400, -1238) for x in CX]          # under the rail unit pipes and cables come up: every second cell stays open
    floor(K, TOP, [x for x in xs if x <= 11830], rows[1:], skip=lub, name=N, kind=lambda i, j: 'flat' if j > 1 else kind(i, j)); floor(K, TOP, [x for x in XF if x >= 11830], rows[1:], skip=lub, name=N, kind=lambda i, j: 'flat' if j > 1 else kind(i, j)); floor(K, TOP, [XS, XS + 700] + [x for x in XF if x > XS + 1000], rows[:2], name=N, kind=kind)
    hol = [(-2700, 6745, 360, 130), (-2200, 6745, 200)]; drv = [x for x in BX if x < 11600]; fre = [x for x in BX if x > 11600]
    girder(K, drv, -1, 1157, -Y1 - 13, TOP, 480, N + ' girder', hol + [(-3830, 6752, 560, 300, 120)], stiff=(3420, 1500)); girder(K, [11830], -1, 1157, 4470, TOP, 480, N + ' girder', hol + [(-3930, 6752, 760, 300, 120)], stiff=(3420, 1500)); girder(K, fre[1:], -1, 1157, -Y2 - 13, TOP, 480, N + ' girder', hol + [(-4200, 6752, 1240, 300, 130)], stiff=(3420, 1500))
    main = [XL + 95] + BX + [XR - 95]
    for a, b in zip(main, main[1:]):
        for y in rows[1:-1]:
            if y != rows[1] or a > 11800: stringer(K, a, b, y, TOP, N)
        if -900 < a < 23500: K.add(N + ' inner edge angle', angle(round(b - a - 170, 1)), GRN, at(b - 85, -1230, TOP - T, 180))
    for x in XF:
        if x not in BX and XL < x < XR: [joist(K, x, a + 60, b, TOP, N) for a, b in zip(rows, rows[1:]) if a > Y1 or x > XS + 700]
    # sloping braces from the foot of the jacket to the girders (p006)
    br = [x for x in BX if x not in (10920, 11830, 13510, 15190)]; p, q = Vector(0, -1177, 5440), Vector(0, -2560, 6496); u = (q - p).normalized(); v = Vector(0, -u.Z, u.Y); l = (q - p).length; A = [Pos(x, 0, 0) for x in br]          # foot set above the cooling water main
    K.add(N + ' brace', frame(tuple(p + u * 175), tuple(u), (1, 0, 0)) * brace(round(l - 350, 1)), GRN, A); ck = lambda o, s, e: slab(yz(*[tuple(o + u * d + v * w)[1:] for d, w in ((s * 330, 100), (s * 330, -100))] + e), 12)
    K.add(N + ' brace foot plate', box(-120, 120, -1177, -1157, 5270, 5640), GRN, A); K.add(N + ' brace foot cheek', ck(p, 1, [(-1177, 5600), (-1177, 5330)]), GRN, [a * Pos(s * 11.2, 0, 0) for a in A for s in (1, -1)]); K.bolts([Pos(x + s * 90, -1177, z) * Rot(90, 0, 0) for x in br for s in (1, -1) for z in (5305, 5455, 5605)], 30, 20, False, name=N + ' brace foot')
    K.add(N + ' brace head plate', box(-110, 110, -2790, -2330, 6496, 6512), GRN, A); K.add(N + ' brace head cheek', ck(q, -1, [(-2370, 6496), (-2740, 6496)]), GRN, [a * Pos(s * 11.2, 0, 0) for a in A for s in (1, -1)]); K.bolts([Pos(x + s * 58, y, 6496) * Rot(180, 0, 0) for x in br for s in (1, -1) for y in (-2760, -2560, -2360)], 24, 28, True, name=N + ' brace head')
    posts(K, [(x, -4250) for x in (-840, 2520, 5880, 9240, 11830, 13510, 15190, 16870, 20230, 23590)], MF, TOP - T - 480, 'fuel side')
@memo
def brace(l): return extrude(Rectangle(10, 220) + Pos(0, 115) * Rectangle(110, 12) + Pos(0, -115) * Rectangle(110, 12), l)

def fuel_middle(K):
    N = 'middle platform'; rows = [Y1 + 8, -3428, -2498, -1568]; op = [(*SUP[:2], -3428, -1500)] + [(a, b, Y1, -3428) for a, b in WELL]; a, b = SUP[:2]
    floor(K, MF, [x for x in XF if x <= 9240] + [a], rows, skip=op, name=N, kind=kind); floor(K, MF, [x for x in XF if x >= 16870], rows, skip=op, name=N, kind=kind); floor(K, MF, lines([a, 11375, b, 16870]), rows[:2], name=N, kind=kind)
    full = [x for x in BX if x <= 9240 or x >= 16870]; hol = [(-1720, 3600, 90)] + [(y, 3662, 170) for y in (-2150, -2750, -3900)]
    girder(K, full, -1, 0, -Y1 - 13, MF, 340, N + ' girder', hol, L.col_y, stiff=(2450, 3428)); girder(K, [a - 80], -1, 0, -Y1 - 13, MF, 340, N + ' girder', hol, L.col_y, stiff=(2450, 3428)); sx = [10920, 11830, 13510, 15190]; girder(K, sx, -1, 3561, -Y1 - 13, MF, 340, N + ' short girder', [(-3900, 3662, 170)], pads=False)
    K.add('supply opening girder', ibeam(16870 - a - 10, 340, 130, 10, 14), GRN, Pos(a - 0, -3495, MF - T)); main = [XL + 95] + [x for x in BX if x <= 9240] + [a - 80] + [x for x in BX if x >= 16870] + [XR - 95]
    for u, v in zip(main, main[1:]):
        if u == a - 80: continue
        for y in rows[1:-1]: stringer(K, u, v, y, MF, N)
        if -900 < u < 23500: K.add(N + ' inner edge angle', angle(round(v - u - 170, 1)), GRN, at(v - 85, -1560, MF - T, 180))
    for x in XF:
        if x not in BX and XL < x < XR and not a - 100 < x < b + 60: [joist(K, x, p + 60, q, MF, N) for p, q in zip(rows, rows[1:]) if not any(w[0] < x < w[1] and p < -3500 for w in WELL)]
    for x in lines([a, 11375, b])[1:-1]: min(abs(x - q) for q in sx) > 120 and joist(K, x, Y1 + 70, -3565, MF, N)
    K.add('supply opening kerb', box(0, (b - a) / 4 - 3, 0, 8, -20, 100), YEL, [Pos(a + i * (b - a) / 4, -3429.5, MF) for i in range(4)]); K.add('supply opening side kerb', box(0, 1850, 0, 8, -T, 100), YEL, [at(a, -3420, MF, 90), at(b + 70, -3420, MF, 90)])
    for x in (a - 45, b + 115): rail(K, (x, -3380), (x, -1620), MF, 'supply opening', toe=False)
    # the lower stairs: tank top, low platform, this level
    for s, x0, w in ((1, -840, WELL[0]), (-1, 23590, WELL[1])):
        X = lambda d: x0 + s * d; y = -3885; t = 0 if s > 0 else 180; run = (MF - LOW) / math.tan(math.radians(62)); flight(K, X(110 + run), y, LOW, MF, 180 - t, name='lower stair'); flight(K, X(2850 + (LOW - TANK) / math.tan(math.radians(62))), y, TANK, LOW, 180 - t, name='floor stair')
        rail(K, (X(150), -3390), (X(1640), -3390), MF, 'stair well'); rail(K, (X(1725), Y1 + 60), (X(1725), -3390), MF, 'stair well')
        xa, xb = sorted((X(1960), X(2860))); floor(K, LOW, [xa, xb], [-4250, -3775, Yl], name='low landing'); outline(K, ([(xa, Yl), (xa, -4258), (xb, -4258), (xb, Yl)]), LOW, 'low landing', h=140, gaps=(0, 2)); posts(K, [(xa + 90, -4160), (xb - 90, -4160)], TANK, LOW - T - 140, 'low landing', 40, 4)
        rail(K, (X(2820), Yl - 10), (X(2820), -3520), LOW, 'low landing', step=900)

def fuel_low(K):
    N = 'low platform'; X = [x for x in XF if -1650 <= x <= 24320]; floor(K, LOW, X, [Yl + 8, -2428], name=N, kind=kind); x0, x1 = X[0], X[-1]
    pts = [(x0, -2420), (x0, Yl), (1120, Yl), (2020, Yl), (20730, Yl), (21630, Yl), (x1, Yl), (x1, -2420)]; outline(K, pts, LOW, N, h=140, gaps=(2, 4)); K.add(N + ' inner edge channel', channel(round((x1 - x0) / 16 - 3, 1), 140, 60, 8), GRN, [at(x1 - i * (x1 - x0) / 16 - 1.5, -2420, LOW - T, 180) for i in range(16)])
    for x in X[1:-1]: beam(K, x, Yl + 13, -2429, LOW, 100, N)
    K.add(N + ' bracket', slab(yz((-2250, -260), (-2250, 101), (-2900, 101), (-2900, 60)), 12), GRN, [Pos(x, 0, 0) for x in BX]); K.add(N + ' bracket wall plate', box(-90, 90, -2252, -2240, -300, 101), GRN, [Pos(x, 0, 0) for x in BX]); K.bolts([Pos(x + a * 60, -2252, z) * Rot(90, 0, 0) for x in BX for a in (1, -1) for z in (-250, -100, 50)], 20, 12, False, name=N + ' bracket')
    posts(K, [(x, Yl + 90) for x in BX[::2] + [23590]], TANK, LOW - T - 140, N, 40, 4)

def exhaust_middle(K):
    N = 'exhaust middle platform'; o = [(*q, 2100, 5450) for q in MO]; rows = [2158, 3255, 4353, 5450, Yx - 8]; xs = lines([XL, -1645, -840, *[v for q in MO for v in q], 23590, 24320, XR], 872); inn = lambda x: any(a - 40 < x < b + 40 for a, b in MO)
    floor(K, MID, xs, rows, skip=o, name=N, kind=lambda i, j: 'grate' if j < 3 else 'plain'); hol = [(2700, 3950, 360, 110), (4000, 4052, 170), (5000, 4052, 170)]
    full = sorted([x for x in BX if not inn(x) and x not in (840, 21910)] + [MO[0][0] - 80, MO[0][1] + 80, MO[1][0] - 80, MO[1][1] + 80, MO[2][0] - 80, MO[2][1] + 80, MO[3][0] - 80, MO[3][1] + 80]); girder(K, full, 1, 0, Yx - 13, MID, 335, N + ' girder', hol, L.col_y, stiff=(2300, 3500, 5450))
    girder(K, [x for x in BX if inn(x)], 1, 0, 2140, MID, 335, N + ' stub girder', [], L.col_y); girder(K, [x for x in BX if inn(x)], 1, 5452, Yx - 13, MID, 335, N + ' outer girder', [(5810, 4052, 170)], pads=False); main = [XL + 95] + full + [XR - 95]; oi = lambda a, b: any(a <= q[0] and b >= q[1] for q in MO)
    for a, b in zip(main, main[1:]):
        for y in rows[1:-1]: (y > 5400 or not oi(a, b)) and stringer(K, a, b, y, MID, N, 130 if not oi(a, b) else 220)
        if -900 < a < 23500 and not oi(a, b): K.add(N + ' inner edge angle', angle(round(b - a - 170, 1)), GRN, at(a + 85, 2150, MID - T))
    for x in xs[1:-1]:
        if min(abs(x - m) for m in main) > 115: [joist(K, x, a + 60, b, MID, N) for a, b in zip(rows, rows[1:]) if b < Yx - 9 and not any(q[0] < x < q[1] for q in MO) or a > 5400]
    for a, b in MO: w = b - a; K.add('cooler opening kerb', box(0, w, 0, 8, -T, 100), YEL, Pos(a, 5442, MID)); K.add('cooler opening side kerb', box(0, 3300, 0, 8, -T, 100), YEL, [at(a, 2150, MID, 90), at(b + 8, 2150, MID, 90)])
    posts(K, [(x, 5930) for x in full if -900 < x < 23700 and x not in (4200, 11830)], MID, TOP - T - 335, 'exhaust side'); K.full = full

def exhaust_top(K):
    N = 'exhaust top platform'; t = [(*q, 2955, 5450) for q in TO]; rows = [2308, 2955, 4202, 5450, Yx - 8]; xs = lines([XL, -1645, -840, *[v for q in TO for v in q], 23590, 24320, XR], 763); inn = lambda x: any(a - 5 < x < b + 5 for a, b in TO)
    floor(K, TOP, xs, rows[1:], skip=t, name=N, kind=lambda i, j: 'grate' if j < 2 else 'plain'); free = [(XL, BLOW[0][0]), (BLOW[0][1], BLOW[1][0]), (BLOW[1][1], XR)]; [floor(K, TOP, lines([a, b] + [x for x in (-1645, -840, 23590, 24320) if a < x < b], 1000), rows[:2], name=N, kind=lambda i, j: 'grate') for a, b in free]; px = [x for x in K.full if -900 < x < 23700 and x not in (4200, 11830)]
    girder(K, px, 1, 5452, Yx - 13, TOP, 335, N + ' outer girder', [(5700, 6822, 170)], pads=False, stiff=(5930,)); mx = sorted([XL + 95, -840, *[v + s * 45 for a, b in TO for v, s in ((a, -1), (b, 1))], 5268, 11375, 17483, 23590, XR - 95])
    for x in mx: beam(K, x, 2955, 5450, TOP, 150, N); any(a < x < b for a, b in free) and beam(K, x, 2655 if min(abs(x - q) for q in PED) < 320 else 2300, 2955, TOP, 40, N + ' inner')
    for x in xs[1:-1]:
        if min(abs(x - m) for m in px) > 90: beam(K, x, 5452, Yx - 13, TOP, 120, N + ' outer')
        if min(abs(x - m) for m in mx) > 70 and not inn(x): [joist(K, x, a + 60, b, TOP, N) for a, b in zip(rows[1:], rows[2:]) if b < 5500]
    for a, b in zip(mx, mx[1:]):
        oi = inn((a + b) / 2); K.add(N + ' inner channel', channel(round(b - a - 4, 1), 250 if oi else 150, 80, 10), GRN, at(a + 2, 5440, TOP - T))
        for y in (2960, 4202): (y < 3000 or not oi) and stringer(K, a, b, y, TOP, N, 120)
    posts(K, [(x, 3040) for x in mx if -900 < x < 23600], MID, TOP - T - 150, 'top platform inner', 40, 4)
    for a, b, c, d in t:
        [rail(K, (max(a - 45, u + 30), c - 45), (min(b + 45, v - 30), c - 45), TOP, 'turbocharger opening') for u, v in free if u < b and v > a]; rail(K, (b + 45, d + 45), (a - 45, d + 45), TOP, 'turbocharger opening'); [rail(K, (x, c - 45), (x, d + 45), TOP, 'turbocharger opening', start=False, end=False) for x in (a - 45, b + 45)]

def crossings(K):
    """The platforms run round both ends of the engine; edges and rails of the top and middle level; the stair at the free end (p005, p007)."""
    N = 'end crossing'; gr = lambda i, j: 'grate'
    outline(K, [(XL, Y1 + 750), (XL + 750, Y1), (XS, Y1), (XS + 700, Y2), (XR - 800, Y2), (XR, Y2 + 800), (XR, -2300), (XE, -1500), (XE, 1600), (XR, 2400), (XR, Yx - 800), (XR - 800, Yx), (XL + 800, Yx), (XL, Yx - 800)], TOP, 'top platform', closed=True)
    outline(K, [(XL, 1700), (XL, Y1 + 750), (XL + 750, Y1), (XR - 750, Y1), (XR, Y1 + 750), (XR, -2300), (XE, -1500), (XE, -560)], MF, 'middle platform'); outline(K, [(XR, 2150), (XR, Yx - 800), (XR - 800, Yx), (XL + 800, Yx), (XL, Yx - 800), (XL, 2150)], MID, 'exhaust middle platform'); outline(K, [(XR, -340), (XR, 1700)], MF, 'middle platform')
    for z, y0, y1, xs, wx in ((MF, -1568, 1700, [XL, -1645, -1270], -1189), (MF, -1568, 1700, [24015, 24532, XR], 23939), (TOP, -1238, 2308, [XL, -1645, -1270], -1060), (TOP, -1238, 2308, [24015, 24532, XR], 23810)):
        ys = steps(y0, y1, 1130); floor(K, z, xs, ys, name=N, kind=gr); s = 1 if wx < 0 else -1; xi = xs[-1] if s > 0 else xs[0]; lo, hi = xs[0], xs[-1]; f = at(xi, y0, z - T, 90) if s > 0 else at(xi, y1, z - T, -90); K.add(N + ' inner channel', channel(round(y1 - y0, 1), 335), GRN, f)
        for y in ys[1:-1]: beamx(K, lo + 13, hi - 13, y, z, 150, N)
        w0, w1 = sorted((xi, wx)); K.add(N + ' engine pad', box(w0, w1, -110, 110, -300, -30), GRN, [Pos(0, y, z - T) for y in (-1000, -500, 500, 1000)])
    # two steps from 3840 up to the exhaust side at 4230
    for a, b in ((XL + 60, -1330), (24075, XR - 60)):
        K.add('level step', box(a, b, 1702, 2148, MF + 187, MF + 195), DECK); K.add('level step side', box(-5, 5, 1702, 2148, MF - 200, MF + 187), GRN, [Pos(x, 0, 0) for x in (a + 5, b - 5)]); K.add('level step riser', box(a + 10, b - 10, 1702, 1708, MF, MF + 187), YEL); K.add('level step grab rail', pipe_solid([(0, 1670, MF), (0, 1670, MF + 950), (0, 2230, MID + 950), (0, 2230, MID)], 34, 120), YEL, [Pos(x, 0, 0) for x in (a - 20, b + 20)]); K.add(N + ' level channel', channel(round(b - a, 1), 335), GRN, at(a, 2160, MID - T))
    # the stair across the free end and its landings
    floor(K, MF, [XR, XE], [-2300, -1430, -560], name='stair landing'); floor(K, TOP, [XR, XE], [-2300, -1430, -560], name='stair landing'); floor(K, TOP, [XR, XE], [1180, 2400], name='stair landing'); flight(K, 25450, -490, MF, TOP, 90, w=600, run=1600, name='end stair')
    for z in (MF, TOP): beamx(K, XR + 13, XE - 13, -555, z, 150, 'stair landing')
    beamx(K, XR + 13, XE - 13, 1185, TOP, 150, 'stair landing'); rail(K, (XR + 40, -600), (XE - 60, -600), TOP, 'stair well', step=1000); rail(K, (XR - 50, -560), (XR - 50, 1100), TOP, 'stair well')

def lid(K):
    """Steps up to the walkway on the rail unit's lid (its rail is fuel's), and the small platforms at both ends of the row of covers (p005 to p007)."""
    g = (CX[3], CX[10])
    for x in g: flight(K, x, RY - 890, TOP, LID, 90, w=640, run=850, name='lid steps'); K.add('lid steps leg', angle(round((LID - TOP) * .7), 50, 6), GRN, [Pos(x + s * 331, RY - 330, TOP) * Rot(0, -90, 0) for s in (1, -1)])
    for x0, x1, xo in ((-1700, -1070, -1660), (23830, 24460, 24420)):
        E = 'end platform'; ys = [RY + 20, -1580, -340, 860]; floor(K, LID, [x0, x1], ys, name=E)
        K.add(E + ' edge channel', channel(840 - RY, 150, 60, 8), GRN, [at(x0, 860, LID - T, -90), at(x1, RY + 20, LID - T, 90)]); [beamx(K, x0 + 8, x1 - 8, q, LID, 120, E) for q in (RY + 60, -1580, -340, 820)]; posts(K, [(x, q) for x in (x0 + 45, x1 - 45) for q in (RY + 80, -1150, 780)], TOP, LID - T - 150, E, 30, 4)
        rail(K, (xo, RY + 30), (xo, 820), LID, E); rail(K, (xo, 820), (x1 - 50 if x0 < 0 else x0 + 50, 820), LID, E, step=700, start=False)

def lamps(K):
    base = [-420 + 2520 * i for i in range(5)] + [12250 + 2520 * i for i in range(5)]
    for y, z, h, xs in ((-3533, TOP, 130, base + [11375]), (-2470, MF, 130, [x for x in base if not 9500 < x < 17000]), (5478, MID, 130, [-420, 4600, 6100, 10700, 12300, 16800, 18300, 22600])):
        for x in xs: K.lamp((x, y, z - T - h - 26), l=700)

def on_post(x, y, z, turn): return at(x, y, z, turn)          # local +y points away from the post
@memo
def coil(r, wire, turns, seed=1):
    """A coil of cable or hose lying on z = 0: turn upon turn, each of a slightly different size and place."""
    g = np.random.default_rng(seed); o = [(wire * math.cos(math.radians(22.5 + 45 * k)), wire * math.sin(math.radians(22.5 + 45 * k))) for k in range(8)]
    return Compound([Pos(*g.normal(0, wire * .45, 2), wire + (2 * wire - .4) * i) * rev([(R + a, b) for a, b in o]) for i, R in enumerate(r * (1 + g.normal(0, .018, turns)))])
@memo
def words(t, h, d=.8): return extrude(Text(t, h, align=(Align.CENTER, Align.CENTER)), d)
def left_things(K):
    """What people keep and leave on the galleries: extinguishers, notices, numbers, coils, buckets, drums, the racks."""
    P = [(x, -4250, MF, 0) for x in (2520, 9240, 16870)] + [(x, 5930, MID, 180) for x in (-840, 10920, 18550)]; A = [on_post(x, y, z + 520, t) for x, y, z, t in P]
    K.add('fire extinguisher bottle', Pos(0, 146, 0) * rev([(0, 0), (70, 0), (78, 10), (78, 450), (66, 492), (30, 515), (22, 516), (22, 530), (0, 530)]), 'steel_painted_red', A); K.add('fire extinguisher valve', Pos(0, 146, 530) * (cyl(17, 0, 34) + box(-10, 10, -22, 60, 20, 40) + box(-9, 9, -20, 110, 52, 58) + box(-9, 9, -16, -8, 34, 58) + box(-9, 9, 40, 104, 66 - 32, 40)), 'steel_black', A); K.add('fire extinguisher gauge', Pos(24, 146, 546) * Rot(0, 90, 0) * cyl(14, -8, 6), 'brass', A)
    K.add('fire extinguisher hose', pipe_solid([(-14, 146, 552), (-70, 146, 560), (-105, 150, 480), (-92, 152, 180), (-88, 152, 110)], 18, 55), 'rubber', A); K.add('fire extinguisher horn', Pos(-88, 152, 20) * rev([(0, 90), (11, 90), (24, 0), (20, 0), (0, 40)]), 'rubber', A); K.add('fire extinguisher label', Pos(0, 146, 0) * (tube(78, 78.8, 170, 380) & box(-60, 60, 30, 90, 160, 390)), 'plate_white', A)
    K.add('fire extinguisher bracket', box(-32, 32, 59, 67, -20, 470) + box(-32, 32, 59, 215, -20, -4), GRY, A); K.add('fire extinguisher strap', [q for q in [Pos(0, 146, 0) * tube(78.2, 81, 330, 354)]][0], 'steel_zinc', A); K.add('post strap', tube(51.2, 55, 0, 30) + box(-24, 24, 51, 60, 0, 30), 'steel_zinc', [q * Pos(0, 0, z) for q in A for z in (40, 400)])
    # numbers of the cylinders on the outer edge of the top level, and the boards
    np_ = plate(190, 190, 3, 14, [(x, y, 9) for x in (-80, 80) for y in (-80, 80)]); F = [frame((x, (Y1 if x < XS else Y2), 6830), (0, -1, 0), (1, 0, 0)) for x in CX]; K.add('cylinder number board', np_, 'plate_white', F); K.add('cylinder number board screw', cap_bolt(8, 14), 'steel_zinc', [f * Pos(x, y, 3) for f in F for x in (-80, 80) for y in (-80, 80)], fast=True)
    for i, f in enumerate(F): K.add(f'cylinder number {i + 1}', words(str(i + 1), 135), 'steel_painted_black', f * Pos(0, 0, 3))
    def notice(x, y, z, w, h, rows, face=-1, mat='plate_white', ink='steel_painted_black'):
        f = frame((x, y, z), (0, face, 0), (-face, 0, 0)); K.add('notice board', plate(w, h, 3, 10, [(a * (w / 2 - 18), h / 2 - 16, 9) for a in (-1, 1)]), mat, f); K.add('notice board tie', Pos(0, h / 2 - 16 + 17, -24 + 4) * Rot(0, 90, 0) * (tube(24, 26, -3, 3)), 'rubber', [f * Pos(a * (w / 2 - 18), 0, 0) for a in (-1, 1)])
        for k, (t, size, dy) in enumerate(rows): K.add('notice lettering', words(t, size), ink, f * Pos(0, dy, 3))
    r = 1030 - 0; notice(3300, Y1 - 6, TOP + r - 190, 620, 400, [('HOT SURFACES', 62, 90), ('KEEP CLEAR OF PIPES', 40, 0), ('WEAR GLOVES AND EAR PROTECTION', 26, -80)]); notice(12900, Y2 - 6, TOP + r - 250, 1300, 520, [('MAIN ENGINE', 150, 90), ('14 CYLINDERS   FUEL SIDE', 62, -110)]); notice(19300, Y1 - 6, MF + r - 170, 520, 360, [('CRANKCASE DOORS', 44, 80), ('DO NOT OPEN UNTIL', 34, 10), ('THE ENGINE HAS COOLED', 34, -50)]); notice(7000, Yx + 6, MID + r - 170, 520, 360, [('NO SMOKING', 60, 60), ('OIL MIST', 48, -50)], 1, 'steel_painted_yellow')
    # coils of cable on the rails, a hose, buckets, drums, cloths
    c = coil(165, 7.5, 6); C = [(5300, Y1 + 20, TOP, 0), (11000, Y1 + 20, MF, 0), (18900, Y2 + 20, TOP, 0), (15500, Yx - 20, MID, 180)]
    for k, (x, y, z, t) in enumerate(C): f = at(x, y, z + 1049 - 172, t); K.add('spare cable coil', c, 'cable' if k % 2 else 'cable_blue', f * Pos(0, 42, 0) * Rot(90, 9 * k, 40 * k)); K.add('cable coil tie', Rot(0, 0, 0) * Pos(0, 42 - 48, 165) * box(-6, 6, -32, 40, -14, -11) + Pos(0, -6, 165) * box(-6, 6, -36, -33, -14, 30) + Pos(0, -6, 165) * box(-6, 6, -36, 40, 27, 30) + Pos(0, -6, 165) * box(-6, 6, 37, 40, -14, 30), 'rubber', f)
    K.add('water hose coil', coil(270, 14, 5, 3), 'rubber', Pos(20600, -4550, TOP + 1)); K.add('air hose coil', coil(210, 10, 5, 4), 'steel_painted_orange', Pos(5500, 5800, TOP + 1))
    bk = rev([(0, 0), (105, 0), (138, 262), (146, 262), (146, 270), (134, 270), (102, 6), (0, 6)]); hd = pipe_solid([(-141, 0, 250), (-141, 60, 330), (0, 170, 390), (141, 60, 330), (141, 0, 250)], 8, 70)
    for x, y, z, t, m in ((8900, -3990, TOP, 25, 'steel_painted_blue'), (21300, -4100, MF, 70, 'steel_galv'), (17600, 5850, MID, 130, 'steel_painted_blue')): K.add('bucket', bk, m, at(x, y, z, t)); K.add('bucket handle', hd, 'steel_zinc', at(x, y, z, t)); K.add('water in the bucket', cyl(124, 150, 175), 'oil', Pos(x, y, z))
    drum = rev([(0, 0), (288, 0), (292, 6), (286, 14), (286, 285), (294, 296), (294, 306), (286, 317), (286, 560), (294, 571), (294, 581), (286, 592), (286, 868), (292, 876), (292, 884), (284, 884), (280, 868), (0, 868)]); D = [at(23950, -4560, TOP + 60, 40), at(23300, -4640, TOP + 60, 200)]
    K.add('oil drum 200 l', drum, 'steel_painted_red', D); K.add('oil drum plug', cyl(32, 868, 880) + box(-24, 24, -5, 5, 880, 890), 'steel_zinc', [d * Pos(205, 0, 0) for d in D] + [d * Pos(-205, 0, 0) * Rot(0, 0, 50) for d in D[:1]]); K.add('drum pump', cyl(17, 868, 1180) + Pos(0, 0, 1180) * Sphere(46) + Pos(95, 0, 1185) * Rot(0, 90, 0) * Cylinder(14, 150) + bar((150, 0, 1185), (190, 0, 1090), 14), 'steel_painted_blue', D[1] * Pos(-205, 0, 0))
    tr = box(-720, 720, -370, 370, 0, 4) + box(-720, 720, -370, -366, 0, 60) + box(-720, 720, 366, 370, 0, 60) + box(-720, -716, -370, 370, 0, 60) + box(716, 720, -370, 370, 0, 60); K.add('drum drip tray', tr, 'steel_painted_grey', at(23625, -4600, TOP, 0)); K.add('drum drip tray grid', grate_cut(1424, 724), 'steel_galv', Pos(23625, -4600, TOP + 60))
    cl = lambda w, a, b: lift([(-20.5, -a), (-23.5, -a), (-23, 0), (-17, 17), (0, 23.5), (17, 17), (23, 0), (24, -b), (21, -b), (20, 0), (14.5, 14.5), (0, 20), (-14.5, 14.5), (-20, 0)], -w / 2, w / 2)
    K.add('cleaning cloth', cl(260, 230, 150), 'lagging_cloth', [at(8000, Y1 + 19.5, TOP + 1030, 0), at(20900, Y1 + 19.5, MF + 1030, 180)]); K.add('cleaning cloth', cl(190, 120, 260), 'steel_painted_red', at(17000, Y2 + 19.5, TOP + 1030, 0))
    # a small pair of steps to reach over the rail unit, as in P7
    st = [box(-230, 230, y, y + 190, z, z + 5) + box(-230, 230, y, y + 5, z - 30, z) for y, z in ((0, 240), (200, 480))]; leg = [bar((x, y0, 0), (x, y1, z), 14) for x in (-222, 222) for y0, y1, z in ((-60, 5, 478), (395, 385, 478), (-10, 5, 238))]; K.add('step stool', Compound(st + leg + [bar((-222, y, z), (222, y, z), 11) for y, z in ((393, 120), (390, 330))]), GRY, [at(10500, -3420, TOP, 0), at(19900, -3420, TOP, 4)])
    piston_rack(K); cover_rack(K); chains(K); post_lamps(K)
def piston_rack(K):
    """The spare piston in its holding rack: rack top 1220 over the floor, the rod through the floor as in the maker's outline."""
    x, y = RACK; h = 1220; Q = Pos(x, y, TOP); L_ = [(a, b) for a in (-1, 1) for b in (-1, 1)]
    K.add('piston rack leg', angle(h - 32, 90, 9), GRN, [Q * at(a * 510, b * 510, 16, {(-1, -1): 0, (1, -1): 90, (1, 1): 180, (-1, 1): 270}[(a, b)]) * Rot(0, -90, 0) * Rot(90, 0, 0) * Rot(0, 0, 0) for a, b in L_]); K.add('piston rack foot', plate(190, 190, 16, 10), GRN, [Q * Pos(a * 470, b * 470, 0) for a, b in L_]); K.bolts([Q * Pos(a * (470 + u), b * (470 + v), 16) for a, b in L_ for u, v in ((62, -55), (-55, 62))], 20, 24, True, name='piston rack foot')
    top = box(-560, -1.5, -560, 560, h - 16, h + 14) - cyl(196, h - 40, h + 40); K.add('piston rack top plate half', top, GRN, [Q, Q * Rot(0, 0, 180)]); K.add('piston rack rail', channel(1000, 120, 50, 8), GRN, [Q * at(-500, -508, h - 16, 0), Q * at(500, 508, h - 16, 180), Q * at(508, -500, h - 16, 90), Q * at(-508, 500, h - 16, -90)])
    K.add('piston rack middle tie', box(-470, 470, -5, 5, 420, 480), GRN, [Q * Rot(0, 0, r) * Pos(0, -506, 0) for r in (0, 90, 180, 270)]); K.add('piston rack diagonal', bar((-480, -515, 500), (0, -515, h - 80), 14) + bar((480, -515, 500), (0, -515, h - 80), 14), GRN, [Q * Rot(0, 0, r) for r in (0, 180)]); K.bolts([Q * Pos(a * 60, b * 520, h + 14) for a in (-1, 1) for b in (-1, 1)], 20, 30, True, name='piston rack top')
    K.add('support collar half', tube(188, 230, h + 14, h + 470) & box(-300, -1, -300, 300, 0, 3000), 'steel_painted_red', [Q, Q * Rot(0, 0, 180)]); K.add('support collar lug', box(-34, -1, 228, 290, h + 120, h + 360), 'steel_painted_red', [Q * Rot(0, 0, r) for r in (0, 180)] + [Q * Pos(0, 0, 0) * Rot(0, 0, r) * Pos(35, 0, 0) for r in (0, 180)]); K.bolts([Q * Pos(-34, s * 262, h + z) * Rot(0, -90, 0) for s in (1, -1) for z in (170, 310)], 20, 68, True, name='support collar')
    b = h + 470; K.add('spare piston skirt', rev([(190, b), (418, b), (478, b + 10), (478, b + 430), (400, b + 430), (400, b + 60), (190, b + 60)]), 'cast_iron', Q); K.add('spare piston bronze band', tube(478, 480, b + 90, b + 130), 'bronze', [Q, Q * Pos(0, 0, 190)])
    cr = [(0, b + 520), (400, b + 431), (476, b + 431)]
    for k in range(4): z = b + 455 + k * 53.4; cr += [(476, z), (448, z), (448, z + 20.5), (476, z + 20.5)]
    cr += [(476, b + 712), (468, b + 727), (430, b + 720), (300, b + 690), (0, b + 668)]; K.add('spare piston crown', rev(cr), 'steel_turned', Q); K.add('spare piston ring', tube(449, 480, 0, 20) - box(440, 490, -5, 5, -5, 40), 'cast_iron', [Q * Pos(0, 0, b + 455.2 + k * 53.4) * Rot(0, 0, 97 * k) for k in range(4)])
    K.add('spare piston rod', rev([(0, b - 3000), (185, b - 3000), (185, b + 58), (0, b + 58)]), 'steel_ground', Q); K.add('spare piston rod foot', soft(box(-281, 281, -248, 248, b - 3358, b - 3204) + cyl(185, b - 3204, b - 2999), 12, lambda s: s.edges().filter_by(Axis.Z)), 'steel_forged', Q); K.add('rod wrapping', tube(186, 189, b - 2950, b - 480), 'lagging_cloth', Q); K.add('rod wrapping tape', tube(189, 190, 0, 45), 'steel_painted_yellow', [Q * Pos(0, 0, b - 2900 + 560 * k) for k in range(5)])
    K.add('piston lifting eye', eye_bolt(30), 'steel_zinc', [Q * Pos(s * 300, 0, b + 690) for s in (1, -1)], fast=True)
def cover_rack(K):
    """Three trestles for a cylinder cover on the top platform, empty, with their wooden pads."""
    x, y = 22200, -4180; Q = [Pos(x, y, TOP) * Rot(0, 0, 90 + 120 * k) * Pos(430, 0, 0) for k in range(3)]
    K.add('cover rack trestle', slab(yz((-120, 12), (120, 12), (70, 430), (-70, 430)) - hole_yz(0, 190, 90), 14) + box(-60, 60, -70, 70, 430, 444) + box(-60, 60, -5, 5, 12, 430), GRN, Q); K.add('cover rack foot', plate(170, 270, 12, 10), GRN, Q); K.add('cover rack pad', soft(box(-70, 70, -80, 80, 444, 494), 5), 'wood', Q); K.add('cover rack stop', box(62, 74, -50, 50, 380, 560), GRN, Q); K.bolts([q * Pos(a * 62, b * 112, 12) for q in Q for a in (1, -1) for b in (1, -1)], 16, 20, True, name='cover rack foot'); K.add('cover rack tie', bar((430, 0, 150), (430 * math.cos(math.radians(120)), 430 * math.sin(math.radians(120)), 150), 17), GRN, [Pos(x, y, TOP) * Rot(0, 0, 90 + 120 * k) for k in range(3)])
def chains(K):
    """Safety chains with rings at the heads of the stairs."""
    lk = Rot(90, 0, 0) * extrude(SlotOverall(46, 24) - SlotOverall(35, 13), 2.6, both=True); links, rings = [], []
    def one(p, q, z):
        p, q = Vector(*p, z), Vector(*q, z); d = q - p; n = max(3, int(d.length / 34)); u = d.normalized()
        for h in (1000, 540):
            for i in range(n): s = (i + .5) / n; g = p + d * s + Vector(0, 0, h - 110 * 4 * s * (1 - s)); t = d + Vector(0, 0, -440 * (1 - 2 * s)); links.append(frame(tuple(g), tuple(Vector(0, 0, 1) - t * (t.Z / t.dot(t))), tuple(t)) * Rot(90 * (i % 2), 0, 0))
            rings.extend(frame(tuple(g + Vector(0, 0, h)), tuple(u), (0, 0, 1)) for g in (p, q))
    for s, x0 in ((1, -840), (-1, 23590)): one((x0 + s * 60, -4290), (x0 + s * 60, -3480), MF)
    one((25130, 1190), (25770, 1190), TOP); [one((x - 345, RY + 25), (x + 345, RY + 25), LID) for x in (CX[3], CX[10])]
    K.add('chain link', lk, 'steel_galv', links, fast=True); K.add('chain ring', tube(20, 26, -4, 4), 'steel_galv', rings, fast=True)
def post_lamps(K):
    """Tube lamps clamped upright to the posts under the top level, each with its plug and a hanging lead."""
    A = [on_post(x, -4250, MF + 1350, 0) for x in (-840, 5880, 11830, 15190, 20230)] + [on_post(x, 5930, MID + 1250, 180) for x in (4200 - 631, 9676, 15784, 21925)]
    K.add('post lamp housing', soft(box(-42, 42, 66, 104, 0, 1240), 9), 'steel_painted_white', A); K.add('post lamp tube', cyl(13, 30, 1210, 0, 122), 'lamp', A); K.add('post lamp cover', Pos(0, 104, 20) * (extrude(Circle(39) - Circle(36.5), 1200) & box(-50, 50, 0, 60, -5, 1300)), 'glass', A); K.add('post lamp end cap', Pos(0, 104, 0) * (cyl(41, 0, 22) & box(-60, 60, -5, 60, -5, 30)), 'steel_painted_grey', [q * Pos(0, 0, z) for q in A for z in (0, 1218)])
    K.add('post lamp clamp', tube(51.2, 55, 0, 26) + box(-20, 20, 51, 67, 0, 26), 'steel_zinc', [q * Pos(0, 0, z) for q in A for z in (180, 1020)]); K.add('post lamp clamp screw', cap_bolt(8, 20), 'steel_zinc', [q * Pos(0, -55, z + 13) * Rot(90, 0, 0) for q in A for z in (180, 1020)], fast=True); K.add('post lamp gland', cyl(12, 1240, 1262, 0, 85), 'brass', A, fast=True)
    K.add('post lamp lead', pipe_solid([(0, 85, 1255), (0, 85, 1400), (30, 70, 1480), (70, 20, 1330), (62, 0, 1560), (55, 0, 1700)], 11, 60), 'cable', A); K.add('post lamp lead tie', tube(51.2, 53.5, 0, 9) + box(48, 70, -7, 7, 0, 9), 'rubber', [q * Pos(0, 0, 1640) for q in A])

SHOTS = {
 'close': dict(eye=(-300, -3950, 8650), at=(5500, -2900, 7500), fov=48),
 'fuel': dict(eye=(-6500, -15000, 5200), at=(4200, -2500, 4000), fov=34, ratio=.66),
 'stairs': dict(eye=(32500, -9500, 6800), at=(24300, -1500, 4600), fov=40, ratio=1.0),
 'cut': dict(eye=(-1500, -9500, 6800), at=(4600, -2600, 3900), fov=42, ratio=.9, cut=(-4000, 3300, -6000, 7000, -2000, 13000)),
 'exhaust': dict(eye=(27500, 15500, 11500), at=(17500, 4500, 6000), fov=36, ratio=.66)}
