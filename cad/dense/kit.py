"""The shared kit. Every group of parts is one file cad/dense/NAME.py with a function build(K) and uses this and cad/dense/layout.py only.
Millimetres. X along the shaft from cylinder 1 (driving end) to cylinder 14 (free end), Y toward the exhaust side, Z up, the shaft's axis at y = z = 0.
K.add(name, solid, material, at=[Pos(...)...], per='engine') puts copies of one closed solid into the engine. A solid is meshed once however often it stands.
per: 'cylinder' (drawn round x = 0 and set at all 14 cylinders), 'bearing' (x = 0, set at all 16 main bearings), 'turbo' (x = 0, at the 4 turbochargers), 'engine' (true x).
move: 'piston', 'crosshead', 'con_rod', 'crank' for what moves with a cylinder's running gear (drawn at top dead centre); default 'fixed'."""
import math, hashlib, functools
import numpy as np
from build123d import *
from cad.dense import layout as L

FAST = ('hex_bolt', 'hex_nut', 'washer', 'stud', 'spring_washer')

# ------------------------------------------------------------------ frames
def frame(p, z, x=None):
    """A place at point p whose Z looks along z."""
    z = Vector(*z).normalized(); x = Vector(*x) if x is not None else (Vector(1, 0, 0) if abs(z.X) < .9 else Vector(0, 1, 0))
    x = (x - z * x.dot(z)).normalized(); return Location(Plane(origin=tuple(p), x_dir=tuple(x), z_dir=tuple(z)))
def ring(n, r, start=0, z=0, axis_turn=True): return [Rot(0, 0, start + 360 * i / n) * Pos(r, 0, z) for i in range(n)]
def row(p, q, n): p, q = np.array(p, float), np.array(q, float); return [Pos(*(p + (q - p) * i / max(n - 1, 1))) for i in range(n)]
def grid(xs, ys, z=0): return [Pos(x, y, z) for x in xs for y in ys]
def across(d): return {6: 10, 8: 13, 10: 16, 12: 18, 16: 24, 20: 30, 24: 36, 30: 46, 36: 55, 42: 65, 48: 75, 56: 85, 64: 95, 72: 105, 80: 115, 90: 130, 100: 145}.get(int(d), d * 1.5)

# ------------------------------------------------------------------ simple closed solids (cached: ask as often as you like)
memo = functools.lru_cache(maxsize=None)
def rev(pts, arc=360):
    """Turned part about Z from (r, z) points."""
    return revolve(make_face(Polyline(*[(max(r, 0), 0, z) for r, z in pts], close=True)), Axis.Z, arc)
def cyl(r, z0, z1, x=0, y=0): return Pos(x, y, (z0 + z1) / 2) * Cylinder(r, abs(z1 - z0))
def tube(r0, r1, z0, z1): return rev([(r0, z0), (r1, z0), (r1, z1), (r0, z1)])
def box(x0, x1, y0, y1, z0, z1): return Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * Box(abs(x1 - x0), abs(y1 - y0), abs(z1 - z0))
def plate(w, h, t, r=0, holes=(), window=None):
    """Plate w x h x t standing on z = 0, corners rounded r, holes [(x, y, d)], window (w, h, r)."""
    s = RectangleRounded(w, h, r) if r else Rectangle(w, h)
    if window: s -= RectangleRounded(*window) if window[2] else Rectangle(*window[:2])
    for x, y, d in holes: s -= Pos(x, y) * Circle(d / 2)
    return extrude(s, t)
def disc(r, t, r0=0, holes=()):
    s = Circle(r) - Circle(r0) if r0 else Circle(r)
    for x, y, d in holes: s -= Pos(x, y) * Circle(d / 2)
    return extrude(s, t)
def poly(pts, t):
    """Extrude a closed (x, y) outline up by t."""
    return extrude(make_face(Polyline(*[(a, b, 0) for a, b in pts], close=True)), t)
def lift(pts, x0, x1):
    """Extrude a closed (y, z) outline along X."""
    return extrude(make_face(Polyline(*[(x0, y, z) for y, z in pts], close=True)), amount=x1 - x0, dir=(1, 0, 0))
def soft(s, r, pick=None):
    """Round the edges; when the modeller cannot, half the radius, then none."""
    for q in (r, r * .5, r * .2):
        try: return fillet(pick(s) if pick else s.edges(), q)
        except Exception: pass
    return s
def bar(p, q, r):
    d = Vector(*q) - Vector(*p); return frame(p, tuple(d)) * Pos(0, 0, d.length / 2) * Cylinder(r, d.length)

@memo
def hex_bolt(d, l, head=None):
    """Head on z = 0 upward, shank down to -l, a chamfer on the head and a visible thread end."""
    h = head or d * .65; af = across(d); hx = extrude(RegularPolygon(af / 2, 6, major_radius=False), h) & rev([(0, 0), (af * .56, 0), (af * .56, h * .72), (af * .47, h), (0, h)])
    return hx + rev([(0, .1), (d / 2, .1), (d / 2, -l + d * .15), (d * .38, -l), (0, -l)])
@memo
def cap_bolt(d, l):
    """Socket head screw: head on z = 0 upward."""
    h = d; return rev([(0, -l), (d * .4, -l), (d / 2, -l + d * .1), (d / 2, 0), (d * .75, 0), (d * .75, h * .92), (d * .69, h), (0, h)]) - Pos(0, 0, h * .55) * extrude(RegularPolygon(d * .42, 6, major_radius=False), h)
@memo
def hex_nut(d, h=None):
    h = h or d * .8; af = across(d); return (extrude(RegularPolygon(af / 2, 6, major_radius=False), h) & rev([(0, 0), (af * .5, 0), (af * .57, h * .16), (af * .57, h * .84), (af * .5, h), (0, h)])) - cyl(d / 2, -1, h + 1)
@memo
def washer(d, t=None): return tube(d * .53, d * 1.0, 0, t or max(1.5, d * .16))
@memo
def stud(d, l):
    """From z = 0 up to l, turned down between the threads, end chamfered."""
    return rev([(0, 0), (d * .42, 0), (d / 2, d * .1), (d / 2, d * 1.6), (d * .45, d * 1.8), (d * .45, l - d * 2.4), (d / 2, l - d * 2.2), (d / 2, l - d * .12), (d * .42, l), (0, l)] if l > d * 5 else [(0, 0), (d * .42, 0), (d / 2, d * .1), (d / 2, l - d * .12), (d * .42, l), (0, l)])
@memo
def ring_nut(d, r, h, holes=6):
    """Round nut turned by a tommy bar: radial holes, a chamfer, bore d."""
    s = rev([(d / 2, 0), (r * .93, 0), (r, r * .07), (r, h - r * .07), (r * .93, h), (d / 2, h)])
    for i in range(holes): s -= Rot(0, 0, 360 * i / holes) * Pos(r, 0, h * .5) * Rot(0, 90, 0) * Cylinder(max(3, r * .1), r * .5)
    return s
@memo
def flange_disc(bore, r, t, n, rb, d, face=0):
    """Flange with bolt holes and a raised face."""
    s = rev([(bore / 2, 0), (r, 0), (r, t * .92), (r * .985, t), (bore / 2, t)])
    return s - [q * Cylinder(d * .55, t * 3) for q in ring(n, rb)]
@memo
def eye_bolt(d): return cyl(d / 2, -d * 1.5, d * .5) + Pos(0, 0, d * .3) * Cylinder(d * .95, d * .4) + Pos(0, 0, d * 2.0) * Rot(90, 0, 0) * Torus(d * 1.35, d * .42)
@memo
def handwheel(r, spokes=5):
    return Compound([Torus(r, r * .085), Cylinder(r * .2, r * .3)] + [Rot(0, 0, 17 + 360 * i / spokes) * Pos(r * .575, 0, 0) * Rot(0, 90, 0) * Cylinder(r * .055, r * .79) for i in range(spokes)])
@memo
def spring(r, wire, l, turns):
    """Coil spring standing on z = 0."""
    h = Helix(pitch=(l - wire) / turns, height=l - wire, radius=r); return Pos(0, 0, wire / 2) * sweep(Plane(origin=h @ 0, z_dir=h % 0) * Circle(wire / 2), h)
def bead(pts, r=6):
    """A weld bead along points: a half round run with the ripples left to the material."""
    s = None
    for a, b in zip(pts, pts[1:]): q = bar(a, b, r); s = q if s is None else s + q
    return s
def bend(pts, radius):
    """Line through pts with its corners rounded; radius shrinks where a leg is short."""
    if len(pts) == 2: return Line(*[Vector(*p) for p in pts])
    v = [Vector(*p) for p in pts]; legs = [(b - a).length for a, b in zip(v, v[1:])]; r = min([radius] + [l * .47 for l in legs])
    out = []; last = v[0]
    for i in range(1, len(v) - 1):
        a, b = (v[i] - v[i - 1]).normalized(), (v[i + 1] - v[i]).normalized(); c = max(-1, min(1, a.dot(b)))
        if c > .9999: continue
        th = math.acos(c); t = r * math.tan(th / 2); lim = min(legs[i - 1], legs[i]) * .49
        if t > lim: t = lim
        rr = t / math.tan(th / 2); p, q = v[i] - a * t, v[i] + b * t; m = v[i] + (b - a).normalized() * (math.hypot(rr, t) - rr)
        if (p - last).length > 1e-3: out.append(Line(last, p))
        out.append(ThreePointArc(p, m, q)); last = q
    if (v[-1] - last).length > 1e-3: out.append(Line(last, v[-1]))
    return Wire(out) if len(out) > 1 else out[0]
def pipe_solid(pts, od, r=None, wall=None):
    """One bent pipe as a solid (wall: hollow, for ends you can look into)."""
    w = bend(pts, r or od * 1.5); d = Vector(*pts[1]) - Vector(*pts[0]); pl = Plane(origin=tuple(pts[0]), z_dir=tuple(d)); s = pl * Circle(od / 2)
    if wall: s -= pl * Circle(od / 2 - wall)
    return sweep(s, w)

# ------------------------------------------------------------------ the kit that builders add with
class Kit:
    def __init__(k, name): k.name = name; k.rows = {}; k.why = {}
    def add(k, name, solid, mat, at=None, per='engine', move='fixed', fast=False, fine=None):
        """name: what a fitter would call it. mat: a word from MATERIALS. fast: a screw that may sit inside its neighbour's solid. fine: chord error in mm."""
        if mat not in MATERIALS: raise SystemExit(f'{k.name}: no material called {mat}. Known: {", ".join(MATERIALS)}')
        at = [at] if isinstance(at, (Location, Plane)) else (at or [Location()]); at = [Location(a) if isinstance(a, Plane) else a for a in at]
        key = (name, id(solid), mat, per, move)
        if key in k.rows: k.rows[key]['at'] += at
        else: k.rows[key] = dict(name=name, solid=solid, mat=mat, at=list(at), per=per, move=move, fast=fast or name.split('/')[0] in FAST, fine=fine)
        return solid
    # --- fasteners
    def bolts(k, at, d, grip, nut=True, per='engine', mat='steel_bright', name='', move='fixed', under=True):
        """Hexagon bolts: each place looks out along its Z, the head stands on it; grip is what it clamps. With nut and two washers when nut is true."""
        n = (name + ' ') if name else ''; w = max(1.5, d * .16); up = [a * Pos(0, 0, w) for a in at]
        k.add(n + f'bolt M{d:g}', hex_bolt(d, grip + (d * 1.35 if nut else d * 1.4)), mat, up, per, move, True); k.add(n + f'washer {d:g}', washer(d), mat, at, per, move, True)
        if nut: k.add(n + f'nut M{d:g}', hex_nut(d), mat, [a * Pos(0, 0, -grip - d * .8 - (w if under else 0)) for a in at], per, move, True); under and k.add(n + f'washer {d:g}', washer(d), mat, [a * Pos(0, 0, -grip - w) for a in at], per, move, True)
    def studs(k, at, d, out, per='engine', mat='steel_bright', name='', move='fixed', double=False):
        """Studs standing out of a face by `out`, with washer and nut at the face."""
        n = (name + ' ') if name else ''; w = max(1.5, d * .16)
        k.add(n + f'stud M{d:g}', stud(d, out + d * 1.3), mat, [a * Pos(0, 0, -d * 1.3) for a in at], per, move, True); k.add(n + f'washer {d:g}', washer(d), mat, at, per, move, True); k.add(n + f'nut M{d:g}', hex_nut(d), mat, [a * Pos(0, 0, w) for a in at], per, move, True)
        if double: k.add(n + f'lock nut M{d:g}', hex_nut(d, d * .5), mat, [a * Pos(0, 0, w + d * .8) for a in at], per, move, True)
    # --- pipes
    def flange(k, p, axis, od, per='engine', mat='steel_painted_grey', n=None, name='', move='fixed', blank=False):
        """A pair of flanges with gasket, bolts, nuts and washers across a joint at p. Sizes follow the pipe roughly as DIN PN16 does."""
        r = od * .5 + max(22, od * .32); d = 12 if od < 60 else 16 if od < 160 else 20 if od < 260 else 24 if od < 450 else 30; n = n or (4 if od < 100 else 8 if od < 220 else 12 if od < 400 else 16 if od < 600 else 20)
        t = max(12, min(32, od * .1)); rb = r - d * 1.15; f = frame(p, axis); q = flange_disc(od * (0 if blank else .985), r, t, n, rb, d); m = (name + ' ') if name else ''
        k.add(m + 'flange', q, mat, [f * Pos(0, 0, 1.5), f * Rot(180, 0, 0) * Pos(0, 0, 1.5)], per, move); k.add(m + 'gasket', tube(od * .5, rb - d * .7, -1.5, 1.5), 'gasket', f, per, move)
        k.bolts([f * a * Pos(0, 0, t + 1.5) for a in ring(n, rb)], d, 2 * t + 3, True, per, 'steel_zinc', name, move)
    def pipe(k, pts, od, mat='steel_painted_grey', r=None, per='engine', name='', ends=(True, True), flanges=(), clamps=(), wall_dir=(0, 0, -1), off=None, move='fixed'):
        """A pipe through pts with bends, a flange pair at each end that asks for one and at every point in `flanges` (a share 0..1 of the way), clamps at the shares in `clamps`.
        wall_dir: where the clamp's bracket finds steel; off: how far that is from the pipe's centre."""
        w = bend(pts, r or od * 1.5); m = (name + ' ') if name else ''; k.add(m + 'pipe', pipe_solid(pts, od, r, max(2.6, od * .055) if od >= 26 else None), mat, None, per, move)
        for e, s in zip(ends, (0, 1)):
            if e: k.flange(w @ s, w % s, od, per, mat, name=name, move=move)
        for s in flanges: k.flange(w @ s, w % s, od, per, mat, name=name, move=move)
        for s in clamps: k.clamp(w @ s, w % s, od, wall_dir, off or od * .5 + 60, per, name, move)
    def clamp(k, p, axis, od, to, off, per='engine', name='', move='fixed', mat='steel_painted_grey'):
        """Two half shells with two bolts, a stem and a foot plate with four bolts on the steel that lies `off` away in direction `to`."""
        z = Vector(*to).normalized() * -1; a = Vector(*axis).normalized(); z = (z - a * z.dot(a)).normalized(); f = frame(p, tuple(z), tuple(a)); m = (name + ' ') if name else ''   # local x along the pipe, z away from the wall
        w = max(20, min(60, od * .45)); t = max(4, od * .06); R = od / 2; ear = R + 26
        up = Rot(0, 90, 0) * (extrude(Circle(R + t) - Circle(R), w / 2, both=True) & Pos(-(R + t), 0, 0) * Box(2 * (R + t) - 3, 4 * R + 4 * t, 2 * w)) + Pos(0, ear - 8, 1.5 + t / 2) * Box(w, 36, t) + Pos(0, -(ear - 8), 1.5 + t / 2) * Box(w, 36, t)
        k.add(m + 'clamp half', up, mat, [f, f * Rot(180, 0, 0)], per, move); d = 8 if od < 60 else 12 if od < 200 else 16
        k.bolts([f * Pos(0, s * ear, 1.5 + t) for s in (1, -1)], d, 2 * t + 3, True, per, 'steel_zinc', name, move)
        if off > R + t + 14: k.add(m + 'clamp stem', Pos(0, 0, -(off - 8 + R + t) / 2) * Box(w * .8, max(10, od * .16), off - 8 - R - t), mat, f, per, move)
        k.add(m + 'clamp foot', Pos(0, 0, -off) * plate(w + 40, od * .5 + 60, 8, 6), mat, f, per, move); k.bolts([f * Pos(sx * (w / 2 + 10), sy * (od * .25 + 20), -off + 8) for sx in (1, -1) for sy in (1, -1)], 8, 10, False, per, 'steel_zinc', name, move)
    def tube_run(k, pts, od, mat='copper', per='engine', name='', clips=0, to=(0, 0, -1), move='fixed', r=None):
        """Small bore tube with a union nut at both ends and saddle clips with a screw on the steel right behind it."""
        w = bend(pts, r or od * 3); m = (name + ' ') if name else ''; k.add(m + 'tube', pipe_solid(pts, od, r or od * 3), mat, None, per, move)
        for s, q in ((0, 1), (1, -1)): k.add(m + 'union nut', hex_nut(od, od * 1.3), 'brass', frame(w @ s, tuple((w % s) * q)), per, move, True)
        for i in range(clips):
            s = (i + .5) / clips; f = frame(w @ s, tuple(Vector(*to) * -1), tuple(w % s)); c = Rot(0, 90, 0) * extrude(Circle(od * .5 + 2) - Circle(od * .5), 9, both=True) + Pos(0, od * .5 + 12, -od * .5 + 1) * Box(18, 22, 2)
            k.add(m + 'saddle clip', c, 'steel_zinc', f, per, move); k.add(m + 'clip screw', cap_bolt(6, 12), 'steel_zinc', f * Pos(0, od * .5 + 14, -od * .5 + 2), per, move, True)
    def hose(k, pts, od, per='engine', name='', move='fixed'):
        """Braided hose with swaged ends and hexagon couplings."""
        w = bend(pts, od * 5); m = (name + ' ') if name else ''; k.add(m + 'braided hose', pipe_solid(pts, od, od * 5), 'braid', None, per, move)
        for s, q in ((0, 1), (1, -1)): f = frame(w @ s, tuple((w % s) * q)); k.add(m + 'hose ferrule', tube(od * .5, od * .62, 0, od * 1.6), 'steel_zinc', f, per, move); k.add(m + 'hose coupling', hex_nut(od, od * .9), 'steel_zinc', f * Pos(0, 0, -od * .9), per, move, True)
    # --- fittings
    def valve(k, p, axis, od, stem=(0, 0, 1), per='engine', body='cast_painted_grey', wheel='cast_painted_red', name='', move='fixed'):
        """Globe valve with its own flanges: body, bonnet, bonnet studs, yoke, spindle, gland, handwheel, wheel nut, position plate."""
        od += .3 if od == 60 else 0; f = frame(p, stem, axis); R = od * .5; m = (name + ' ') if name else ''; L2 = od * 1.15 + 60; t = max(12, od * .1)
        b = Sphere(R * 1.5) + Rot(0, 90, 0) * Cylinder(R * 1.12, L2 * 2 - 2 * t) + Pos(0, 0, R * 1.3) * Cylinder(R * 1.15, R * 1.0) + Pos(0, 0, R * 1.8) * Cylinder(R * 1.6, t); ins = Sphere(R * 1.3) + Rot(0, 90, 0) * Cylinder(R * .94, L2 * 2) + Pos(0, 0, R * 1.5) * Cylinder(R * .95, R * 1.4)
        web = (Cylinder(R * 1.32, R * .2) + box(-R * 1.36, -R * 1.18, -R * .95, R * .95, 0, R * .95) + box(R * 1.18, R * 1.36, -R * .95, R * .95, -R * .95, 0)) & (Sphere(R * 1.4) + Rot(0, 90, 0) * Cylinder(R * 1.0, L2)); b = b - (ins - (web - Cylinder(R * .74, R))); k.add(m + 'valve body', b, body, f, per, move)
        k.add(m + 'valve seat ring', tube(R * .6, R * .74, -R * .1, R * .16), 'bronze', f, per, move); k.add(m + 'valve disc', Pos(0, 0, R * .46) * rev([(0, 0), (R * .56, 0), (R * .7, R * .14), (R * .7, R * .3), (R * .3, R * .36), (R * .3, R * .62), (0, R * .62)]), 'bronze', f, per, move)
        for s in (1, -1): q = tuple(Vector(*axis).normalized() * s); k.flange(Vector(*p) + Vector(*q) * L2, q, od, per, body, name=name, move=move)
        rs = max(5, R * .16); k.add(m + 'valve bonnet', Pos(0, 0, R * 1.8 + t / 2 + 2) * rev([(rs + .4, -R * .1), (R * .93, -R * .1), (R * .93, 0), (R * 1.6, 0), (R * 1.6, t), (R * .8, t), (R * .55, R * .9), (R * .3, R * .9 + 2), (rs * 1.8, R * .9 + 2), (rs * 1.8, R * .5), (rs + .4, R * .5)]), body, f, per, move); k.add(m + 'gland packing', Pos(0, 0, R * 1.8 + t / 2 + 2) * tube(rs + .1, rs * 1.8 - .1, R * .5, R * .86), 'gasket', f, per, move); d = 12 if od < 120 else 16
        n = 6 if od < 120 else 8; k.studs([f * a * Pos(0, 0, R * 1.8 + t * 1.5 + 2) for a in ring(n, R * 1.38, 15)], d, d * 1.6, per, 'steel_zinc', name, move); h = R * 4.4 + 40; k.add(m + 'valve spindle', cyl(max(5, R * .16), R * 1.08, h), 'steel_ground', f, per, move)
        k.add(m + 'valve yoke', box(-R * .5, -R * .34, -R * .14, R * .14, R * 2.4, h - 26) + box(R * .34, R * .5, -R * .14, R * .14, R * 2.4, h - 26) + (cyl(R * .5, h - 40, h - 20) - cyl(max(5, R * .16), h - 50, h)), body, f, per, move)
        k.add(m + 'gland nut', hex_nut(max(12, round(R * .34)), R * .3), 'brass', f * Pos(0, 0, R * 2.72), per, move, True); k.add(m + 'handwheel', handwheel(max(45, R * 1.5)), wheel, f * Pos(0, 0, h - 8), per, move); k.add(m + 'wheel nut', hex_nut(max(8, round(R * .3 / 2) * 2)), 'steel_zinc', f * Pos(0, 0, h - 6 + max(45, R * 1.5) * .15), per, move, True)
    def gauge(k, p, face, d=160, per='engine', name='pressure', pipe_to=None):
        """Dial gauge: case, bezel, white dial, pointer, glass, stem, gauge cock and, if pipe_to is given, its copper pipe."""
        f = frame(p, face); R = d / 2; m = name + ' '; k.add(m + 'gauge case', rev([(0, -42), (R * .9, -42), (R, -34), (R, 0), (R * .93, 0), (R * .93, -8), (0, -8)]), 'steel_painted_black', f, per); k.add(m + 'gauge bezel', tube(R * .9, R * 1.05, 0, 8), 'brass', f, per)
        k.add(m + 'gauge dial', cyl(R * .92, -8, -6), 'dial', f, per); k.add(m + 'gauge pointer', Rot(0, 0, 55) * (box(-2, 2, -R * .2, R * .75, -4, -3)) + cyl(6, -5, -2), 'steel_painted_red', f, per); k.add(m + 'gauge glass', cyl(R * .92, 1, 4), 'glass', f, per)
        k.add(m + 'gauge stem', box(-9, 9, -R - 34, -R * .9, -30, -12), 'brass', f, per); k.add(m + 'gauge cock', box(-13, 13, -R - 74, -R - 34, -34, -8) + Pos(0, -R - 54, -6) * Cylinder(8, 16) + box(-5, 5, -R - 90, -R - 48, 2, 8), 'brass', f, per)
        if pipe_to is not None: a = (f * Pos(0, -R - 74, -21)).position; b = (f * Pos(0, -R - 130, -21)).position; k.tube_run([tuple(a), tuple(b)] + [tuple(q) for q in pipe_to], 10, 'copper', per, name)
    def thermometer(k, p, axis, l=200, per='engine', name=''):
        f = frame(p, axis); m = (name + ' ') if name else ''; k.add(m + 'thermometer pocket', hex_nut(24, 26) + cyl(10, -30, l * .3), 'brass', f, per); k.add(m + 'thermometer case', Pos(0, 0, l * .62) * (Box(26, 20, l * .66) - Pos(0, 9, 0) * Box(12, 14, l * .5)), 'brass', f, per); k.add(m + 'thermometer glass', cyl(3, l * .36, l * .88, 0, 4), 'glass', f, per)
    def plate(k, p, face, w=120, h=70, per='engine', name='data', up=(0, 0, 1), mat='plate_brass', move='fixed'):
        """Data plate on four rivets. face: outward; the plate stands w wide and h high with `up` up."""
        z = Vector(*face).normalized(); y = Vector(*up); f = frame(p, face, tuple(y.cross(z))); k.add(name + ' plate', plate(w, h, 1.5, 4), mat, f, per, move); k.add(name + ' plate rivet', rev([(0, 0), (3.5, 0), (2.5, 2), (0, 2.6)]), 'steel_bright', [f * Pos(a * (w / 2 - 7), b * (h / 2 - 7), 1.5) for a in (1, -1) for b in (1, -1)], per, move, True)
        k.add(name + ' plate lettering', extrude(Rectangle(w * .7, h * .06) + Pos(0, h * .22) * Rectangle(w * .8, h * .12) + Pos(0, -h * .2) * Rectangle(w * .62, h * .06), .6), 'steel_painted_black', f * Pos(0, 0, 1.5), per, move, True)
    def junction(k, p, face, w=220, h=160, t=90, per='engine', name='', up=(0, 0, 1), cables=3, drop=(0, 0, -1), length=160, mat='steel_painted_grey'):
        """Terminal box with lid, four lid screws, glands and the first piece of each cable."""
        z = Vector(*face).normalized(); y = Vector(*up); f = frame(p, face, tuple(y.cross(z))); m = (name + ' ') if name else ''; k.add(m + 'terminal box', soft(box(-w / 2, w / 2, -h / 2, h / 2, 0, t - 8), 8) - box(-w / 2 + 4, w / 2 - 4, -h / 2 + 4, h / 2 - 4, 4, t), mat, f, per); k.add(m + 'terminal rail', box(-w * .4, w * .4, -8, 8, 4, 12), 'steel_zinc', f, per); nb = max(3, int(w * .7 / 14)); k.add(m + 'terminal block', box(-6, 6, -h * .2, h * .2, 12, t * .55), 'plate_white', [f * Pos((i - (nb - 1) / 2) * 14, 0, 0) for i in range(nb)], per); k.add(m + 'terminal box seal', plate(w - 6, h - 6, 3, 6), 'rubber', f * Pos(0, 0, t - 8), per); k.add(m + 'terminal box lid', soft(plate(w + 4, h + 4, 9, 8), 2), mat, f * Pos(0, 0, t - 5), per)
        k.add(m + 'lid screw', cap_bolt(6, 14), 'steel_zinc', [f * Pos(a * (w / 2 - 12), b * (h / 2 - 12), t + 3) for a in (1, -1) for b in (1, -1)], per, 'fixed', True)
        for i in range(cables): x = (i + 1) / (cables + 1) * w - w / 2; g = f * Pos(x, -h / 2, t * .45) * Rot(90, 0, 0); k.add(m + 'cable gland', hex_nut(18, 14) + tube(9, 13, 14, 26), 'brass', g, per, 'fixed', True); k.add(m + 'cable', cyl(8.9, -4, length), 'cable', g, per, 'fixed', True)
    def cable_tray(k, pts, w=200, per='engine', name='', cables=8, up=(0, 0, 1), brackets=0, to=None):
        """Ladder tray along straight legs, its rungs, side rails, the cables lying in it with ties, brackets to the steel."""
        m = (name + ' ') if name else ''
        for a, b in zip(pts, pts[1:]):
            d = Vector(*b) - Vector(*a); l = d.length; f = frame(a, tuple(d), tuple(d.cross(Vector(*up)))) ; n = max(2, int(l / 250))     # local z along, x across, y down
            k.add(m + 'tray side rail', box(-1.5, 1.5, -25, 25, 0, l), 'steel_zinc', [f * Pos(s * w / 2, 0, 0) for s in (1, -1)], per); k.add(m + 'tray rung', box(-w / 2 + 2, w / 2 - 2, 10, 16, -12, 12), 'steel_zinc', [f * Pos(0, 0, (i + .5) * l / n) for i in range(n)], per)
            for i in range(cables): dd = (9, 13, 7, 11, 15)[i % 5]; k.add(m + f'cable {2 * dd:g} mm', cyl(dd, 0, l), 'cable' if i % 4 else 'cable_blue', f * Pos((i + .5) / cables * (w - 24) - w / 2 + 12, 10 - dd, 0), per)
            nt = max(1, int(l / 900)); k.add(m + 'cable tie', box(-w / 2 + 6, w / 2 - 6, -16, -14.5, -4, 4), 'rubber', [f * Pos(0, -5, (i + .5) * l / nt) for i in range(nt)], per, 'fixed', True)
            for i in range(brackets): k.add(m + 'tray bracket', box(-w / 2 - 20, w / 2 + 20, 26, 32, -20, 20) + box(w / 2 + 14, w / 2 + 20, 26, 26 + (to or 120), -20, 20), 'steel_painted_grey', f * Pos(0, 0, (i + .5) * l / brackets), per)
    def rail(k, pts, h=1050, per='engine', name='gallery', step=1400, mat='steel_painted_yellow', toe=True):
        """Handrail along pts (deck level): stanchions with foot plates and bolts, top rail, knee rail, toe board."""
        top = [(x, y, z + h) for x, y, z in pts]; mid = [(x, y, z + h * .52) for x, y, z in pts]; k.add(name + ' handrail', pipe_solid(top, 42, 80), mat, None, per); k.add(name + ' knee rail', pipe_solid(mid, 27, 60), mat, None, per)
        for a, b in zip(pts, pts[1:]):
            a, b = Vector(*a), Vector(*b); n = max(1, round((b - a).length / step)); at = [Pos(*(a + (b - a) * (i / n))) for i in range(n + 1)]; k.add(name + ' stanchion', cyl(17, 10, h - 19), mat, at, per, 'fixed', True); k.add(name + ' stanchion foot', plate(110, 70, 10, 8), mat, at, per); k.bolts([q * Pos(s * 40, 0, 10) for q in at for s in (1, -1)], 12, 10, True, per, 'steel_zinc', name)
            if toe: k.add(name + ' toe board', frame(tuple(a), tuple(b - a), (0, 0, 1)) * box(6, 156, -3, 3, 0, (b - a).length), mat, None, per)
    def grating(k, x0, x1, y0, y1, z, per='engine', name='gallery', pitch=34, t=30, mat='steel_galv'):
        """Panels of real bar grating about 1 m wide: bearing bars, cross rods, a frame and four clips each; top at z."""
        n = max(1, round((x1 - x0) / 1000)); w = (x1 - x0) / n; nb = max(2, int((w - 6) / pitch)); d = y1 - y0; s = grate(round(w - 4), round(d - 4), nb, t); k.add(name + ' grating panel', s, mat, [Pos(x0 + (i + .5) * w, (y0 + y1) / 2, z) for i in range(n)], per)
        k.add(name + ' grating clip', box(-22, 22, -14, 14, 0, 4) + cyl(8, 4, 12), 'steel_zinc', [Pos(x0 + i * w + s1 * 60, y, z) for i in range(n + 1) for s1 in ((1,) if i == 0 else (-1,) if i == n else (1, -1)) for y in (y0 + 40, y1 - 40)], per, 'fixed', True)
    def ladder(k, p, h, out=(0, 1, 0), per='engine', name='ladder', w=400, mat='steel_painted_yellow'):
        """Upright ladder from p up by h, its rungs facing `out`, stand-off brackets with bolts."""
        f = frame(p, (0, 0, 1), tuple(Vector(*out).cross(Vector(0, 0, 1)))); k.add(name + ' stile', box(-5, 5, -30, 30, 0, h), mat, [f * Pos(s * w / 2, 0, 0) for s in (1, -1)], per); n = int(h / 300); k.add(name + ' rung', Rot(0, 90, 0) * Cylinder(11, w), mat, [f * Pos(0, 0, 200 + 300 * i) for i in range(n)], per, 'fixed', True)
        m = max(2, int(h / 1500) + 1); at = [f * Pos(s * (w / 2 + 9), 0, 250 + (h - 500) * i / (m - 1)) for i in range(m) for s in (1, -1)]; k.add(name + ' bracket', box(-4, 4, -150, 30, -30, 30) + box(-34, 34, -158, -150, -30, 30), mat, at, per)
    def lamp(k, p, face=(0, 0, -1), l=700, per='engine', name='gallery'):
        """Bulkhead tube lamp: housing, glowing tube, clear cover, end caps, guard wires, two brackets."""
        f = frame(p, face, (1, 0, 0)); m = name + ' '; k.add(m + 'lamp housing', soft(box(-l / 2, l / 2, -60, 60, 0, 45), 10), 'steel_painted_white', f, per); k.add(m + 'lamp tube', Pos(0, 0, 68) * Rot(0, 90, 0) * Cylinder(13, l - 60), 'lamp', f, per); k.add(m + 'lamp cover', Pos(0, 0, 45) * (extrude(RectangleRounded(l - 16, 104, 20) - RectangleRounded(l - 22, 98, 17), 50) + Pos(0, 0, 50) * extrude(RectangleRounded(l - 16, 104, 20), 3)), 'glass', f, per)
        k.add(m + 'lamp guard', Pos(0, 0, 104) * Box(l - 10, 5, 5) + [Pos(x, 0, 104) * Box(5, 118, 5) + Pos(x, 57, 74) * Box(5, 4, 62) + Pos(x, -57, 74) * Box(5, 4, 62) for x in np.linspace(-l / 2 + 40, l / 2 - 40, max(3, int(l / 140)))], 'steel_zinc', f, per); k.add(m + 'lamp bracket', box(-20, 20, -66, 66, -26, 0), 'steel_painted_grey', [f * Pos(s * l * .32, 0, 0) for s in (1, -1)], per)
@memo
def grate(w, d, nb, t):
    s = extrude(Rectangle(w, d) - Rectangle(w - 10, d - 10), -t) ; xs = np.linspace(-w / 2 + 5, w / 2 - 5, nb + 2)[1:-1]
    return Compound([s] + [box(x - 2, x + 2, -d / 2 + 5, d / 2 - 5, -t, 0) for x in xs] + [box(-w / 2 + 5, w / 2 - 5, y - 2.5, y + 2.5, -5, -.5) for y in np.linspace(-d / 2 + 60, d / 2 - 60, max(2, int(d / 110)))])

# material word -> (family, colour as linear RGB 0..1, roughness, metallic). cad/dense/look.py turns the family into a full Cycles material.
MATERIALS = {
 'cast_painted_green': ('cast_paint', (.16, .27, .22), .42, 0), 'cast_painted_grey': ('cast_paint', (.33, .36, .36), .45, 0), 'cast_painted_red': ('cast_paint', (.45, .03, .02), .4, 0), 'cast_painted_cream': ('cast_paint', (.62, .56, .42), .45, 0),
 'steel_painted_green': ('paint', (.16, .27, .22), .36, 0), 'steel_painted_grey': ('paint', (.33, .36, .36), .38, 0), 'steel_painted_white': ('paint', (.75, .74, .7), .35, 0), 'steel_painted_yellow': ('paint', (.72, .42, .02), .35, 0), 'steel_painted_red': ('paint', (.5, .03, .02), .35, 0), 'steel_painted_black': ('paint', (.02, .02, .022), .35, 0), 'steel_painted_blue': ('paint', (.03, .12, .3), .36, 0), 'steel_painted_cream': ('paint', (.62, .56, .42), .38, 0),
 'cast_iron': ('cast', (.2, .2, .2), .6, 1), 'steel_forged': ('forged', (.2, .19, .185), .5, 1), 'steel_turned': ('turned', (.56, .56, .55), .26, 1), 'steel_ground': ('ground', (.62, .62, .62), .12, 1), 'steel_bright': ('bright', (.52, .52, .51), .28, 1), 'steel_zinc': ('zinc', (.55, .56, .55), .36, 1), 'steel_galv': ('galv', (.45, .47, .48), .45, 1), 'steel_black': ('blackened', (.045, .045, .05), .42, 1), 'steel_hot': ('heat', (.36, .27, .2), .36, 1), 'stainless': ('ground', (.58, .57, .55), .22, 1), 'chrome': ('ground', (.7, .71, .72), .06, 1), 'nimonic': ('turned', (.5, .47, .43), .3, 1), 'steel_plate_raw': ('mill', (.22, .21, .2), .5, 1),
 'bronze': ('turned', (.62, .38, .16), .3, 1), 'brass': ('bright', (.72, .5, .2), .25, 1), 'copper': ('copper', (.75, .33, .2), .28, 1), 'aluminium': ('cast_alu', (.62, .62, .62), .4, 1), 'white_metal': ('ground', (.6, .59, .57), .3, 1),
 'lagging': ('lagging', (.68, .69, .7), .34, 1), 'lagging_cloth': ('cloth', (.7, .68, .62), .9, 0), 'gasket': ('rubber', (.05, .05, .05), .7, 0), 'rubber': ('rubber', (.02, .02, .02), .55, 0), 'braid': ('braid', (.5, .5, .5), .35, 1), 'cable': ('rubber', (.03, .03, .035), .5, 0), 'cable_blue': ('rubber', (.03, .1, .3), .5, 0),
 'glass': ('glass', (.95, .98, .97), .02, 0), 'dial': ('paint', (.85, .84, .8), .5, 0), 'plate_brass': ('bright', (.7, .52, .24), .3, 1), 'plate_white': ('paint', (.8, .8, .78), .4, 0), 'plastic_red': ('paint', (.6, .02, .02), .3, 0), 'lamp': ('lamp', (1, .93, .8), .5, 0), 'oil': ('oil', (.25, .12, .02), .03, 0), 'wood': ('wood', (.35, .2, .09), .5, 0), 'soot': ('soot', (.03, .028, .026), .85, 0), 'crown_fired': ('soot', (.03, .028, .026), .8, 0), 'cast_painted_silver': ('cast_paint', (.56, .61, .64), .38, .2), 'steel_painted_silver': ('paint', (.56, .61, .64), .36, .2), 'checker_plate': ('checker', (.07, .075, .085), .34, 1), 'checker_painted_grey': ('checker', (.30, .33, .32), .48, 0), 'checker_painted_red': ('checker', (.17, .055, .048), .5, 0), 'steel_painted_olive': ('paint', (.127, .13, .055), .5, 0), 'steel_painted_beige': ('paint', (.55, .5, .4), .42, 0), 'steel_painted_navy': ('paint', (.006, .02, .085), .35, 0), 'steel_painted_orange': ('paint', (.62, .1, .02), .38, 0), 'primer_red': ('cast_paint', (.52, .058, .02), .6, 0), 'plastic_black': ('rubber', (.045, .06, .065), .45, 0), 'plastic_yellow': ('paint', (.8, .52, .02), .35, 0),
 'cut_face': ('paint', (.42, .025, .02), .45, 0)}
