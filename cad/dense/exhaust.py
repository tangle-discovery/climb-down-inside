"""Exhaust receiver: drum of rolled plate in two halves with a bellows in the gear bay, a lagged branch with bellows per cylinder, four outlets to the turbines, lagging, feet, pedestals and small gear.
Published: drum axis y 2400, z 10426, valve flange with 20 holes on 620 (FD11 PDF 6 and 15). Measured on the cross section, FD11 PDF 6, +-10: plate r 1000, lagging r 1070, branches 508 outside that run straight in at 40 degrees and stand 1760 long,
second flange 680 from the valve, outlet duct at 60 degrees tangent to the drum's top, bellows 15 degrees off upright, strainer across the drum in front of the outlet. Lap seams, pie-shaped ends, rivets, waves: LOOK.md.
Assumed: plate 20, wool 60, sheet 1.5 in rings of 840, rivets every 80, bellows of 11, 8 and 8 folds, M20, M30 and M24 flange bolts, strainer bars, four pedestals down to the air receiver."""
import random
from cad.dense.kit import *

YD, ZD, RP, T = 2400, 10426, 1000, 20                    # drum axis, outside of the plate, plate thickness
MID = L.GEAR_X; mir = lambda x: 2 * MID - x              # rings and feet are the same both ways from the gear bay
X0L, XJ = -1190, 10960                                   # lagging of the first half: from the end sheet to the open joint
S1, S2, TS = RP + 66.0, RP + 68.0, 1.5                   # outside of the lower and of the upper sheet rings, sheet thickness

# ------------------------------------------------------------------ places
def P(x, phi, r): a = math.radians(phi); return (x, YD + r * math.cos(a), ZD + r * math.sin(a))
def DL(x, phi=0): return Pos(x, YD, ZD) * Rot(0, 90, 0) * Rot(0, 0, phi + 90)                       # local x outward at angle phi, local z along the drum
def out(x, phi, r): a = math.radians(phi); return frame(P(x, phi, r), (0, math.cos(a), math.sin(a)), (1, 0, 0))
def turned(at, rnd=random.Random(5)): return [a * Rot(0, 0, rnd.choice((0, 9, 17, 26, 34, 48))) for a in at]
def dcyl(r, x0=-3000, x1=3000): return Pos((x0 + x1) / 2, YD, ZD) * Rot(0, 90, 0) * Cylinder(r, x1 - x0)
def shell(r0, r1, x0=-700, x1=700): return Pos(x0, YD, ZD) * Rot(0, 90, 0) * tube(r0, r1, 0, x1 - x0)
def along(p, d): """Where a line comes nearest to the drum's axis: (distance along it, offset; plus = to the left of its way)."""; v = (YD - p[1], ZD - p[2]); return v[0] * d[1] + v[1] * d[2], v[0] * d[2] - v[1] * d[1]
# branch: local z along the flange's axis into the drum, local -y up
P0 = L.PORTS['valve_outlet']['p']; D0 = (0, math.cos(math.radians(40)), math.sin(math.radians(40))); BF = frame(P0, D0, (1, 0, 0)); SB, OB = along(P0, D0); SI = 1762.0          # SB: nearest to the axis, OB: 711 above it, SI: end inside
def on_br(x, o, r): return out(x, 220 - math.degrees(math.asin(max(-1, min(1, o / r)))), r)         # a place on the drum at offset o of the branch's direction
# outlet: bellows 15 degrees off upright toward the turbine's shaft, a mitre, then a duct at 60 degrees that runs out tangent to the drum
NPX, NY, NZ = L.PORTS['turbine_inlet']['p']; A15 = (0, -math.sin(math.radians(15)), math.cos(math.radians(15))); A30 = (0, -.5, math.sqrt(.75)); NF = frame((0, NY, NZ), A15, (1, 0, 0)); SM = 445.0
NM = (0, NY + A15[1] * SM, NZ + A15[2] * SM); DF = frame(NM, A30, (1, 0, 0)); SO, OO = along(NM, A30); OO = -OO if OO < 0 else OO; MIT = frame(NM, tuple(Vector(*A15) + Vector(*A30)), (1, 0, 0)); JR = 420.0
TX = [c + NPX for c in L.TURBO_X]; TB = Pos(NPX, 0, 0)
def on_out(x, o, r): return out(x, -60 + math.degrees(math.asin(max(-1, min(1, o / r)))), r)
PED, BOXES = (840, 9240, mir(9240), mir(840)), (5040, mir(5040)); FEET = sorted(PED + tuple(c + d for c in BOXES for d in (-560, 560))); FIXED = (5600, mir(5600));          # on pedestals, and in pairs on the blowers' two suction boxes (builder `air`)
LUGS = [150, 3510, 6870, 9930]; LUGS = LUGS + [mir(x) for x in LUGS]
SLOT = (475, 645, 103, 130)                              # where the beam of the cooling water header (builder `valves`) stands on the drum: local x, angle
def is_open(x, phi, r, gap=0):
    """True where a branch, an outlet, a foot, a lug or a header beam comes through the lagging."""
    _, y, z = P(x, phi, r); v = Vector(0, y, z)
    for c in L.CYL_X:
        w = v - Vector(*P0); s = w.dot(Vector(*D0)); d = (w - Vector(*D0) * s).length
        if abs(x - c) < 420 + gap and 0 < s < SB and math.hypot(x - c, d) < 330 + gap: return True
        if SLOT[0] - gap < x - c < SLOT[1] + gap and SLOT[2] - gap / 18 < phi % 360 < SLOT[3] + gap / 18: return True
    for c in TX:
        w = v - Vector(*NM); s = w.dot(Vector(*A30)); d = (w - Vector(*A30) * s).length
        if abs(x - c) < 460 + gap and s < SO and math.hypot(x - c, d) < JR + 1 + gap: return True
    for c in FEET:
        if abs(x - c) < 145 + gap and abs(y - YD) < 355 + gap and z < ZD: return True
    return any(abs(x - c) < 25 + gap and abs(y - YD) < 90 + gap and z > ZD for c in LUGS)

# ------------------------------------------------------------------ solids
def folds(ri, ro, n, pitch, t, z0):
    """A real bellows: U folds of sheet t thick, turned about Z. The round of a fold is six short cones outside and three inside."""
    q = pitch / 4; rc, rr = ro - t / 2 - q, ri + t / 2 + q; sides = []
    def arc(r, z, a, d, m): return [(r + a * math.cos(math.radians(w)), z + a * math.sin(math.radians(w))) for w in np.linspace(*d, m + 1)]
    for s in (1, -1):
        a, b = q + s * t / 2, q - s * t / 2; m = 6 if s > 0 else 3; o = arc(rr, z0, b, (180, 90), 2)
        for i in range(n): z = z0 + pitch * i + 2 * q; o += arc(rc, z, a, (-90, 90), m) + arc(rr, z + 2 * q, b, (270, 90) if i < n - 1 else (270, 180), 3 if i < n - 1 else 2)
        sides.append(o)
    return rev(sides[0] + sides[1][::-1])
def skin(point, nu, nv, inward):
    """Thin solid sheet through a net of points; `inward` is a point on the side where the thickness goes."""
    f = Face.make_surface_from_array_of_points([[Vector(*point(i / nu, j / nv)) for j in range(nv + 1)] for i in range(nu + 1)], tol=.05)
    c = Vector(*point(.5, .5)); n = f.normal_at(c); s = Solid.thicken(f, TS if n.dot(Vector(*inward) - c) > 0 else -TS); return s if s.volume > 0 else Solid(s.wrapped.Reversed())
def waves(seed, amp, lu, lv):
    """Hand-worked sheet is never flat: a sum of slow waves that dies out at the riveted edges."""
    r = random.Random(seed); k = [(r.uniform(.5, 1), lu / r.uniform(260, 620), lv / r.uniform(260, 620), r.uniform(0, 6.3), r.uniform(0, 6.3)) for _ in range(5)]
    def edge(u): q = max(0, min(1, min(u, 1 - u) / .14)); return q * q * (3 - 2 * q)
    return lambda u, v: amp * edge(u) * edge(v) * sum(a * math.sin(6.283 * f * u + p) * math.sin(6.283 * g * v + q) for a, f, g, p, q in k) / 2
def strip(R, w=90, b=62):
    """Riveted edge of a sheet with its rolled bead."""
    o = [(R, 0), (R, b - 11), (R + 3.5, b - 7), (R + 5.5, b), (R + 3.5, b + 7), (R, b + 11), (R, w)]; return o + [(r - TS, z) for r, z in reversed(o)]
@memo
def sheet(seed, R, l, arc=120.0):
    """One sheet of a lagging ring: rolled beads along both round edges, waves between, the last 2.3 degrees stepped up over the next sheet."""
    a = math.radians(arc); w = waves(seed, 1.7, R * a, l - 180); m = skin(lambda u, v: ((R + w(u, v)) * math.cos(a * u), (R + w(u, v)) * math.sin(a * u), 90 + (l - 180) * v), int(R * a / 60), max(6, int((l - 180) / 60)), (0, 0, l / 2))
    e = rev(strip(R), arc); q = R + TS + .5; o = [(q, 0), (q, 51), (q + 5.5, 58), (q + 5.5, 66), (q, 73), (q, l - 73), (q + 5.5, l - 66), (q + 5.5, l - 58), (q, l - 51), (q, l)]
    return Compound([m, e, Pos(0, 0, l) * Rot(0, 0, arc) * Rot(180, 0, 0) * e, Rot(0, 0, arc - .4) * rev(o + [(r - TS, z) for r, z in reversed(o)], 2.6)])
def less(s, cut):
    """Take a hole out of every part of a sheet."""
    q = [b for a in s.solids() for b in (a - cut).solids()]; return Compound(q)
@memo
def rivet(): return rev([(0, -1), (5.2, -1), (4.6, 1.6), (0, 2.9)])
@memo
def mat_ring(r0, r1, l, arc=119.7): return rev([(r0, 0), (r1, 0), (r1, l), (r0, l)], arc)
@memo
def bow_handle(w=150, h=55, d=14): return pipe_solid([(-w / 2, 0, 0), (-w / 2, 0, h), (w / 2, 0, h), (w / 2, 0, 0)], d, 24) + Pos(-w / 2, 0, 0) * plate(44, 30, 5, 6) + Pos(w / 2, 0, 0) * plate(44, 30, 5, 6)

# ------------------------------------------------------------------ the drum's steel
def drum(K):
    cutb = BF * cyl(254.3, 700, SB); cutn = DF * cyl(344, 0, SO); rows = ((-1040, 420, 2520, 4200, 5880, 7800, 9240, 11160), (11590, 13820, 15190, 16870, 18550, 20230, 21910, 23790))          # seams keep clear of every hole
    for side in (0, 1):
        ms = rows[side]
        for a, b in zip(ms, ms[1:]):
            s = Pos(a, YD, ZD) * Rot(0, 90, 0) * tube(RP - T, RP, 1, b - a - 1)
            for c in L.CYL_X:
                if a - 250 < c < b + 250: s -= Pos(c, 0, 0) * cutb
            for c in TX:
                if a - 400 < c < b + 400: s -= Pos(c, 0, 0) * cutn
            K.add('receiver strake', s, 'steel_plate_raw', fine=.8); ph = random.Random(a).choice((45, 58, 70)); K.add('strake long seam', bar(P(a + 12, ph, RP + .5), P(b - 12, ph, RP + .5), 5) - dcyl(RP, a, b), 'steel_hot')
        K.add('strake ring seam', rev([(RP - .9, -.9), (RP, -.9), (RP, -10), (RP + 3, -6), (RP + 4, 0), (RP + 3, 6), (RP, 10), (RP, .9), (RP - T, .9), (RP - T, 8), (RP - T - 3, 0), (RP - T, -8), (RP - T, -.9)]), 'steel_hot', [DL(m) for m in ms[1:-1]], fine=.8)
        # end plate with manhole
        xe = -1070 if not side else mir(-1070); E = Pos(xe, YD, ZD) * Rot(0, -90 if not side else 90, 0)          # local z out of the engine
        K.add('receiver end plate', disc(RP, 30, 250), 'steel_plate_raw', E * Pos(0, 0, -30)); K.add('end plate seam', rev([(RP - 1, -4), (RP + 4, 2), (RP - 6, 5), (RP - 12, -1)]), 'steel_hot', E); K.add('end plate rib', box(330, RP - 20, -10, 10, 0, 70) - Pos(RP - 20, 0, 70) * Rot(0, 45, 0) * Box(90, 60, 90), 'steel_plate_raw', [E * Rot(0, 0, 22.5 + 45 * i) for i in range(8)])
        K.add('manhole neck', tube(250, 264, -30, 46), 'steel_plate_raw', E); K.add('manhole flange', flange_disc(528, 330, 24, 16, 298, 20), 'steel_plate_raw', E * Pos(0, 0, 30)); K.add('manhole gasket', tube(262, 284, 54, 57), 'gasket', E)
        K.add('manhole cover', disc(330, 24, 0, [(298 * math.cos(math.radians(22.5 * i)), 298 * math.sin(math.radians(22.5 * i)), 22) for i in range(16)]), 'steel_plate_raw', E * Pos(0, 0, 57)); K.bolts(turned([E * Pos(0, 0, 81) * q for q in ring(16, 298)]), 20, 51, True, mat='steel_black', name='manhole'); K.add('manhole cover handle', bow_handle(140, 34, 12), 'steel_black', [E * Pos(0, s * 120, 81) for s in (1, -1)])
    # bellows between the halves
    J = Pos(MID, YD, ZD) * Rot(0, 90, 0); both = [J, J * Rot(180, 0, 0)]; RB = RP + 46; h = [(RB * math.cos(math.radians(7.5 * i)), RB * math.sin(math.radians(7.5 * i)), 27) for i in range(48)]
    K.add('joint flange', disc(RP + 80, 32, RP + .5, h), 'steel_plate_raw', [q * Pos(0, 0, -242) for q in both]); K.add('joint flange weld', rev([(RP, -242), (RP + 10, -242), (RP, -254)]), 'steel_hot', both); K.add('joint gasket', tube(RP - 8, RP + 30, -210, -207), 'gasket', both)
    K.add('joint bellows flange', disc(RP + 80, 32, RP + 3, h), 'steel_hot', [q * Pos(0, 0, -207) for q in both]); K.add('joint bellows', folds(RP - 2, RP + 62, 8, 37.5, 3, -150) + tube(RP - 2, RP + 1, -207, -150) + tube(RP - 2, RP + 1, 150, 207), 'stainless', J, fine=2)
    K.add('joint flow sleeve', tube(RP - 30, RP - 26, -235, 200) + tube(RP - 27, RP - T, -235, -225), 'steel_hot', J); K.bolts(turned([q * Pos(0, 0, -175) * a for q in both for a in ring(48, RB)]), 24, 67, True, mat='steel_black', name='joint')

# ------------------------------------------------------------------ lagging of the drum
def near(xs, a, b, w=0): return [c for c in xs if a - w < c < b + w]
def rings():
    """(first x, last x, kind, angles where its sheets begin) of every sheet ring; kind 1 lies under kind 2. No seam runs into a hole."""
    o = [(X0L, -400, 2)] + [(c - 440, c + 440, 1) for c in L.CYL_X[:7]] + [(400 + 1680 * i, 1280 + 1680 * i, 2) for i in range(6)] + [(10460, XJ, 2)]; o = sorted(o + [(mir(b), mir(a), k) for a, b, k in o])
    return [(a, b, k, (125, 250, 390) if k == 1 else (90, 240, 300) if near(FEET, a, b) else (40, 160, 280) if b - a != 880 else (45, 165, 285)) for a, b, k in o]
def lagging(K):
    bcut, ncut = BF * cyl(329.5, 700, SB), DF * cyl(JR + 1, 0, SO); lcut = DL(SLOT[0], SLOT[2]) * mat_ring(RP - 20, RP + 90, SLOT[1] - SLOT[0], SLOT[3] - SLOT[2]); fcut = box(-140, 140, YD - 350, YD + 350, 9200, 9700); rv, pins, done = [], [], {}
    spans = {'b': (128, 202), 't': (-50, 31), 'f': (-111, -69), 's': (102.5, 130.5)}          # angles that a branch, an outlet and a foot take out of the lagging
    def hit(ph, arc, k): p, q = spans[k]; d = (p - ph) % 360; return d < arc or d + q - p > 360
    def put(name, solid, ph, arc, mt, x, m, holes, fine):
        """One sheet or mat with the holes it needs; equal ones are cut once."""
        h = [q for q in holes if hit(ph, arc, q[0])]
        if not h: K.add(name, solid, mt, DL(x, ph), fine=fine); return
        key = (id(solid), ph, round(x - m), tuple((q[0], round(q[1] - m)) for q in h))
        if key not in done:
            c = DL(x - m, ph) * solid
            for q in h: c = less(c, Pos(q[1] - m, 0, 0) * q[2])
            done[key] = c
        K.add(name, done[key], mt, Pos(m, 0, 0), fine=fine)
    for n, (a, b, kind, seams) in enumerate(rings()):
        R = S1 if kind == 1 else S2; l = b - a; m = (a + b) / 2; wa, wb = a + 20 if a != X0L and a != mir(XJ) else a + 4, b - 20 if b != mir(X0L) and b != XJ else b - 4
        holes = [('b', c, bcut) for c in near(L.CYL_X, a, b) if kind == 1] + [('t', c, ncut) for c in near(TX, a, b, 440)] + [('f', c, fcut) for c in near(FEET, a, b)] + [('s', c, lcut) for c in L.CYL_X if a < c + 560 < b]
        for i in range(3):
            ph = seams[i]; arc = (seams[(i + 1) % 3] - ph) % 360 or 360; seed = (n * 3 + i * 5) % 4 if not any(hit(ph, arc, q[0]) for q in holes) else n % 2
            put('lagging sheet', sheet(seed, R, l, float(arc)), ph, arc + 2, 'lagging', a, m, holes, .7)
            for j in range(int((l - 30) / 80)): rv.append((a + 25 + 80 * j if j else a + 12, ph + arc + 1.25, R + TS + .5))
        for r0, r1, tw in ((RP + 5, RP + 32, 15), (RP + 33.5, RP + 61, 75)):          # two layers of wool, seams never above each other
            for i in range(3): put('wool mat', mat_ring(r0, r1, wb - wa), tw + 120 * i, 120, 'lagging_cloth', wa, m, holes, 1.2)
        if kind == 2: rv += [(x, 4.286 * i + 1.1, R) for x in ((a + 20, b - 20) if a > X0L and b < mir(X0L) and b != XJ and a != mir(XJ) else (b - 20,) if a in (X0L, mir(XJ)) else (a + 20,)) for i in range(84)]
        pins += [(x, 15 + 30 * i) for x in np.linspace(wa + 110, wb - 110, max(2, round((wb - wa) / 270))) for i in range(12)]
    K.add('lagging rivet', rivet(), 'aluminium', [out(x, p, r) for x, p, r in rv if not is_open(x, p, r, 8)], fast=True); ok = [q for q in pins if not is_open(*q, RP + 60, 40) and not is_open(*q, RP, 30)]
    K.add('lagging pin', extrude(RegularPolygon(2.6, 6), 62), 'steel_zinc', [out(x, p, RP) for x, p in ok], fast=True); K.add('lagging pin washer', plate(44, 44, 1.2), 'steel_zinc', [out(x, p, RP + 61.5) for x, p in ok], fast=True)
def ends(K):
    """Flat ends of pie-shaped sheets round a centre disc, and the plain end rings at the open joint."""
    E = [Pos(X0L, YD, ZD) * Rot(0, -90, 0), Pos(mir(X0L), YD, ZD) * Rot(0, 90, 0) * Rot(0, 0, 11)]; rib = [Rot(0, 0, 22.5 + 45 * i) * box(300, RP, -11, 11, -130, -48) for i in range(8)]
    sec = rev([(340, -118), (RP + 58, -118), (RP + 58, -50), (340, -50)], 89.8); [sec := sec - q for q in rib[:2]]; K.add('end wool inner', sec, 'lagging_cloth', [e * Rot(0, 0, 90 * i) for e in E for i in range(4)], fine=4)
    K.add('end wool outer', rev([(340, -49), (RP + 58, -49), (RP + 58, -2), (340, -2)], 119.8), 'lagging_cloth', [e * Rot(0, 0, 30 + 120 * i) for e in E for i in range(3)], fine=4); K.add('manhole wool plug', cyl(334, -26, -2), 'lagging_cloth', E, fine=4)
    a = math.radians(30)
    def pie(seed):
        w = waves(seed, 2.2, 400, 690); m = skin(lambda u, v: ((318 + (RP - 256) * v) * math.cos(a * u), (318 + (RP - 256) * v) * math.sin(a * u), w(u, v)), 8, 12, (600, 160, -50)); return Compound([m, Rot(0, 0, 30) * box(318, RP + 61, -2, 34, .1, 1.7) + Rot(0, 0, 30) * Pos(690, 24, 1) * Rot(0, 90, 0) * Cylinder(3.5, 700)])
    for s in range(4): K.add('end pie sheet', pie(40 + s), 'lagging', [e * Rot(0, 0, 30 * i + 7) for e in E for i in range(12) if (i * 3) % 4 == s], fine=.5)
    K.add('lagging rivet', rivet(), 'aluminium', [e * Rot(0, 0, 30 * i + 37) * Pos(380 + 82 * j, 10, 1.7) for e in E for i in range(12) for j in range(9)] + [e * Rot(0, 0, 7.5 * i) * Pos(RP + 50, 0, 4) for e in E for i in range(48)] + [e * Rot(0, 0, 7.5 * i + 3) * Pos(S2 + 3.6, 0, -22) * Rot(0, 90, 0) for e in E for i in range(48)], fast=True)
    K.add('end corner ring', rev([(RP + 32, 2.2), (S2 + 2, 2.2), (S2 + 2, -42), (S2 + 3.6, -42), (S2 + 3.6, 2.5), (S2 + 2.2, 4), (RP + 32, 4)]), 'lagging', E, fine=.4)
    K.add('end centre disc', rev([(0, 9), (300, 9), (312, 7.5), (322, 2), (346, 2), (347, -3), (349, -3), (348, 3.6), (322, 3.6), (313, 9.2), (300, 10.6), (0, 10.6)]), 'lagging', E, fine=.4); K.add('centre disc screw', cap_bolt(8, 14), 'steel_bright', [e * q * Pos(334, 0, 3.6) for e in E for q in ring(12, 0, 15)], fast=True)
    K.add('centre disc handle', bow_handle(170, 60, 14), 'steel_bright', [e * Pos(s * 150, 0, 10.6) * Rot(0, 0, 90) for e in E for s in (1, -1)]); K.add('centre disc screw', cap_bolt(6, 12), 'steel_bright', [e * Pos(s * 150 + d, t * 85, 15.6) for e in E for s in (1, -1) for t in (1, -1) for d in (-10, 10)], fast=True)
    M = [Pos(XJ, YD, ZD) * Rot(0, 90, 0), Pos(mir(XJ), YD, ZD) * Rot(0, -90, 0)]; K.add('joint end sheet', rev([(RP + 3, 0), (RP + 63, 0), (RP + 63, 1.5), (RP + 3, 1.5)], 90.5), 'lagging', [m * Rot(0, 0, 90 * i) * Pos(0, 0, .2 * (i % 2)) for m in M for i in range(4)], fine=.4); K.add('joint corner ring', rev([(RP + 36, 2), (S2 + 2, 2), (S2 + 2, -42), (S2 + 3.6, -42), (S2 + 3.6, 3.5), (RP + 36, 3.5)]), 'lagging', M, fine=.4)
    K.add('lagging rivet', rivet(), 'aluminium', [m * Rot(0, 0, 7.5 * i) * Pos(RP + 50, 0, 3.5) for m in M for i in range(48)] + [m * Rot(0, 0, 7.5 * i + 3) * Pos(S2 + 3.6, 0, -22) * Rot(0, 90, 0) for m in M for i in range(48)], fast=True)

# ------------------------------------------------------------------ one branch, fourteen times
LAGB = ((385, 560), (745, None))                         # the two lagged pieces of a branch, from the valve on
def branch(K):
    c = 'cylinder'; h20 = [(310 * math.cos(math.radians(9 + 18 * i)), 310 * math.sin(math.radians(9 + 18 * i)), 23) for i in range(20)]; bolts = [Rot(0, 0, 9 + 18 * i) * Pos(310, 0, 0) for i in range(20)]; at = lambda s: BF * Pos(0, 0, s)
    # expansion piece: loose flange, bellows, pipe, welded flange
    K.add('branch gasket', tube(217, 290, 0, 3), 'gasket', BF, c); K.add('branch bellows loose flange', disc(348, 30, 222, h20), 'steel_hot', at(8), c)
    K.add('branch bellows', folds(250, 298, 11, 24, 2, 84) + rev([(217, 3), (288, 3), (288, 8), (219, 8), (219, 41), (252, 67), (252, 84), (250, 84), (250, 68), (217, 42)]) + tube(250, 252, 348, 362), 'stainless', BF, c, fine=1.2)
    K.add('branch flow sleeve', tube(207, 210, 4, 420) + tube(209, 217, 4, 12), 'steel_hot', BF, c); K.add('expansion piece pipe', rev([(244, 362), (254, 362), (254, 600), (262, 612), (270, 620), (348, 620), (348, 650), (244, 650)]) - [Pos(x, y, 635) * Cylinder(d / 2, 60) for x, y, d in h20], 'steel_hot', BF, c); K.add('branch weld', rev([(254, 354), (257.5, 358), (257.5, 366), (254, 370), (252.1, 362), (252.1, 354)]), 'steel_hot', BF, c)
    # branch pipe: runs through the drum's plate and ends free inside
    K.add('branch gasket', tube(246, 290, 650, 653), 'gasket', BF, c); K.bolts(turned([at(683) * q for q in bolts]), 20, 63, True, c, 'steel_black', 'branch')
    wells = [(at(835) * Pos(-95, 0, 0) * Rot(90, 0, 0), 26), (at(835) * Pos(0, 30, 0) * Rot(0, 90, 0), 22)]          # dial on top, thermocouple at the side
    K.add('branch pipe', BF * (rev([(244, 653), (348, 653), (348, 683), (270, 683), (262, 691), (254, 703), (254, SI), (244, SI)]) - [Pos(x, y, 668) * Cylinder(d / 2, 60) for x, y, d in h20]) - [w * cyl(od * .5, 100, 300) for w, od in wells], 'steel_hot', None, c)
    K.add('branch weld', (shell(RP + .1, RP + 13) & BF * tube(254.2, 268, 900, SB)), 'steel_hot', None, c, fine=.8); K.add('branch weld', (shell(RP - T - 7, RP - T - .1) & BF * tube(254.2, 261, 900, SB - 230)), 'steel_hot', None, c, fine=.8)
    # wool and sheet
    dr = dcyl(RP + 14); holes = [w * (cyl(od + .6, 200, 300) + cyl(12.5, 200, 400)) for w, od in wells]; (a0, a1), (b0, _) = LAGB; K.add('branch wool', tube(255, 325, a0 + 2, a1 - 2), 'lagging_cloth', BF, c, fine=1.5); K.add('branch wool', BF * tube(255, 325, b0 + 2, SB - 3) - dr - holes, 'lagging_cloth', None, c, fine=1.5)
    K.add('branch sheet', tube(327, 328.5, a0, a1), 'lagging', BF, c, fine=.5); K.add('branch sheet', BF * tube(327, 328.5, b0, SB - 3) - dcyl(S1 + .2) - [w * cyl(od * .5 + .4, 200, 400) for w, od in wells], 'lagging', None, c, fine=.5)
    end = rev([(254.2, 0), (330.8, 0), (332, 1.2), (332, 13), (330.5, 13), (330.5, 1.5), (254.2, 1.5)]); K.add('branch end sheet', end, 'lagging', [at(a0 - 1.6), at(a1 + 1.6) * Rot(180, 0, 0), at(b0 - 1.6)], c, fine=.5); K.add('branch end packing', rev([(270, 0), (266, 6), (260, 6), (256, 0), (260, -6), (266, -6)]), 'lagging_cloth', [at(a0 - 9), at(a1 + 9), at(b0 - 9)], c, fine=1.5)
    bead_ = rev([(327.2, -7), (328.8, -7), (332, -4), (333.3, 0), (332, 4), (328.8, 7), (327.2, 7)]); K.add('branch bead', bead_, 'lagging', at(472), c, fine=.5)
    for s in (990, 1290): K.add('branch bead', at(s) * bead_ - dcyl(S1 + 1), 'lagging', None, c, fine=.5)
    for a, l0, l1, n in ((-60, a0 + 12, a1 - 12, 3), (-118, b0 + 14, 1465, 9)): K.add('branch lap', Rot(0, 0, a) * rev([(328.6, l0), (330.1, l0), (330.1, l1), (328.6, l1)], 5), 'lagging', BF, c, fine=.5); K.add('branch rivet', rivet(), 'aluminium', [at(l0 + (l1 - l0) * (k + .5) / n) * Rot(0, 0, a + 2.5) * Pos(330.1, 0, 0) * Rot(0, 90, 0) for k in range(n)], c, fast=True)
    for z, a in ((430, 200), (518, 215), (780, 190), (866, 208)):
        K.add('branch strap', tube(330.2, 331.5, -14, 14), 'steel_bright', at(z), c, fine=.5); g = at(z) * Rot(0, 0, a) * Pos(331.5, 0, 0) * Rot(0, 90, 0)          # z out, y round the branch
        K.add('strap latch base', box(-13, 13, -46, 26, 0, 3) + box(-13, -10, -12, 12, 3, 16) + box(10, 13, -12, 12, 3, 16), 'steel_zinc', g, c); K.add('strap latch pin', Pos(0, 0, 11) * Rot(0, 90, 0) * Cylinder(3, 32), 'steel_bright', g, c, fast=True); K.add('strap latch lever', box(-9, 9, -8, 62, 11, 14) + box(-9, 9, 58, 62, 11, 22), 'steel_zinc', g, c); K.add('strap latch hook', box(-6, 6, -72, 4, 4, 8) + box(-6, 6, -72, -68, 0, 8), 'steel_zinc', g, c)
    K.add('branch rosette', shell(S1 + 1.8, S1 + 3.4) & BF * tube(329, 378, 700, SB - 3), 'steel_hot', None, c, fine=.5); K.add('branch rivet', rivet(), 'aluminium', [on_br(364 * math.cos(q), OB + 364 * math.sin(q), S1 + 3.4) for q in np.radians(np.arange(7, 360, 14)) if OB + 364 * math.sin(q) < S1 - 45], c, fast=True)
    # gas thermometer with a dial, thermocouple with its head
    for g, od in wells:
        K.add('thermometer boss', g * (cyl(od, 230, 292) - cyl(od * .5, 200, 300)) - BF * cyl(254.2, 700, 1000), 'steel_hot', None, c); K.add('thermometer well', cyl(od * .5, 110, 356), 'stainless', g, c); K.add('thermometer nut', hex_nut(od, od * .8), 'steel_bright', g * Pos(0, 0, 292), c, fast=True); K.add('well sheet collar', rev([(od * .5 + .3, 16), (od * .5 + 1.8, 16), (od * .5 + 8, 3), (od * 1.6, -2), (od * 1.6, -4), (od * .5 + .3, 8)]), 'lagging', g * Pos(0, 0, 331), c)
    b = (wells[0][0] * Pos(0, 0, 356)).position; K.gauge((b.X, b.Y + .2496 * 154 - .9684 * 21, b.Z + .9684 * 154 + .2496 * 21), (0, -.9684, .2496), 160, c, 'gas temperature')
    g = wells[1][0]; K.add('thermocouple head', cyl(30, 356.1, 396) + cyl(34, 396, 408) + Pos(0, 0, 374) * Rot(-90, 0, 0) * Pos(0, 0, 32) * Cylinder(11, 24), 'aluminium', g, c); K.add('thermocouple gland', hex_nut(16, 16), 'brass', g * Pos(0, 0, 374) * Rot(-90, 0, 0) * Pos(0, 0, 42), c, fast=True)
    # pad for the beam of the cooling water header, and the frame of its opening
    x0, x1, q0, q1 = SLOT; K.add('header beam pad', DL(x0 + 6, q0 + .4) * mat_ring(RP + .2, RP + 14, x1 - x0 - 12, 20.2), 'steel_plate_raw', None, c, fine=.8); w = x1 - x0; da = q1 - q0
    K.add('header beam opening sheet', DL(x0 + .3, q0 + .02) * (mat_ring(RP + 15, S2 + 7, w - .6, da - .04) - Rot(0, 0, .1) * Pos(0, 0, 1.5) * mat_ring(RP, S2 + 40, w - 3.6, da - .24)), 'lagging', None, c, fine=.5); K.add('header beam opening frame', DL(x0 - 34, q0 - 1.9) * (mat_ring(S2 + 7.2, S2 + 8.8, w + 68, da + 3.8) - Rot(0, 0, 1.94) * Pos(0, 0, 34.4) * mat_ring(RP, S2 + 40, w - .8, da - .08)), 'lagging', None, c, fine=.5)
    K.add('branch rivet', rivet(), 'aluminium', [out(x, q, S2 + 8.8) for x in (x0 - 18, x1 + 18) for q in np.linspace(q0 - .9, q1 + .9, 7)] + [out((x0 + x1) / 2 + d, q, S2 + 8.8) for q in (q0 - .95, q1 + .95) for d in (-40, 40)], c, fast=True)

# ------------------------------------------------------------------ one outlet to a turbine, four times
def outlet(K):
    t = 'turbo'; h = [(412 * math.cos(math.radians(7.5 + 15 * i)), 412 * math.sin(math.radians(7.5 + 15 * i)), 33) for i in range(24)]; at = [Rot(0, 0, 7.5 + 15 * i) * Pos(412, 0, 0) for i in range(24)]
    A = lambda name, s, m, q=None, **k: K.add(name, s, m, [TB * a for a in (q if isinstance(q, list) else [q or Location()])], t, **k); below, above = MIT * Pos(0, 0, -700) * Box(2000, 2000, 1400), MIT * Pos(0, 0, 700) * Box(2000, 2000, 1400)
    def duct(r0, r1, s0): return (NF * tube(r0, r1, s0, SM + 90) - above), (DF * tube(r0, r1, -90, SO - 3) - below)          # the short piece on the flange and the long one, mitred
    A('outlet gasket', tube(346, 380, 0, 3), 'gasket', [NF, NF * Pos(0, 0, 327)]); h2 = [(396 * math.cos(math.radians(5.625 + 11.25 * i)), 396 * math.sin(math.radians(5.625 + 11.25 * i)), 23) for i in range(32)]; A('outlet bellows loose flange', disc(450, 30, 351, h), 'steel_hot', NF * Pos(0, 0, 8)); A('outlet bellows loose flange', disc(424, 30, 351, h2), 'steel_hot', NF * Pos(0, 0, 292))
    lip = lambda z: rev([(346, 3), (380, 3), (380, 8), (350, 8), (348, 14), (348, z), (346, z)]); A('outlet bellows', folds(346, 403, 8, 24, 2, 70) + lip(70) + Pos(0, 0, 330) * Rot(180, 0, 0) * lip(68), 'stainless', NF, fine=1.2)
    a, b = duct(344, 356, 330); A('outlet flange', a + NF * disc(424, 30, 345, h2).moved(Pos(0, 0, 330)), 'steel_plate_raw'); A('outlet duct', b - dcyl(RP + .1), 'steel_plate_raw', fine=1); A('outlet weld', (MIT * box(-380, 380, -390, 390, -5, 5)) & (NF * tube(356.1, 360, 330, 560) + DF * tube(356.1, 360, -90, 90)), 'steel_hot')
    A('outlet weld', shell(RP + .1, RP + 13) & DF * tube(356.2, 370, 0, SO - 3), 'steel_hot', fine=.8); A('outlet flow sleeve', tube(334, 338, 30, 345) + tube(337, 343.8, 335, 345), 'steel_hot', NF)
    K.bolts(turned([TB * NF * q * Pos(0, 0, 38) for q in at]), 30, 74, True, t, 'steel_black', 'outlet'); K.bolts(turned([TB * NF * Rot(0, 0, 5.625 + 11.25 * i) * Pos(396, 0, 360) for i in range(32)]), 20, 68, True, t, 'steel_black', 'outlet')
    # lagging: one short mitred ring, then the long jacket that runs out into the drum's own sheet
    a, b = duct(357, JR - 3, 387); A('outlet wool', a, 'lagging_cloth', fine=1.5); A('outlet wool', b - dcyl(RP + 14), 'lagging_cloth', fine=1.5); a, b = duct(JR - 1.5, JR, 384.5); A('outlet jacket sheet', a, 'lagging', fine=.5); A('outlet jacket sheet', b - dcyl(S1 + .2), 'lagging', fine=.5)
    A('outlet jacket end sheet', rev([(356.3, 0), (JR + 2, 0), (JR + 3.2, 1.2), (JR + 3.2, 14), (JR + 1.7, 14), (JR + 1.7, 1.5), (356.3, 1.5)]), 'lagging', NF * Pos(0, 0, 382.8), fine=.5); rib = rev([(JR - 1, -7), (JR + .3, -7), (JR + 3.5, -4), (JR + 4.8, 0), (JR + 3.5, 4), (JR + .3, 7), (JR - 1, 7)])
    side = lambda q: less(q, dcyl(S1 + 1)); A('outlet jacket bead', side(MIT * rib), 'lagging', fine=.5)
    for s in (330, 640): A('outlet jacket bead', side(DF * Pos(0, 0, s) * rib), 'lagging', fine=.5)
    A('outlet jacket lap', DF * Rot(0, 0, 58) * rev([(JR + .1, 70), (JR + 1.6, 70), (JR + 1.6, 880), (JR + .1, 880)], 4.5), 'lagging', fine=.5); A('outlet rivet', rivet(), 'aluminium', [DF * Rot(0, 0, 60.2) * Pos(JR + 1.6, 0, 100 + 80 * k) * Rot(0, 90, 0) for k in range(10)], fast=True)
    for s in (180, 480, 790):
        A('outlet jacket strap', side(DF * tube(JR + 1.7, JR + 3, s - 14, s + 14)), 'steel_bright', fine=.5); g = DF * Pos(0, 0, s) * Rot(0, 0, 96) * Pos(JR + 3, 0, 0) * Rot(0, 90, 0)
        A('strap latch base', box(-13, 13, -46, 26, 0, 3) + box(-13, -10, -12, 12, 3, 16) + box(10, 13, -12, 12, 3, 16), 'steel_zinc', g); A('strap latch pin', Pos(0, 0, 11) * Rot(0, 90, 0) * Cylinder(3, 32), 'steel_bright', g, fast=True); A('strap latch lever', box(-9, 9, -8, 62, 11, 14) + box(-9, 9, 58, 62, 11, 22), 'steel_zinc', g); A('strap latch hook', box(-6, 6, -72, 4, 4, 8) + box(-6, 6, -72, -68, 0, 8), 'steel_zinc', g)
    A('outlet jacket handle', bow_handle(150, 60, 14), 'steel_bright', [DF * Rot(0, 0, 90) * Pos(JR - .6, 0, s) * Rot(0, 90, 0) for s in (260, 560)]); A('outlet rosette', shell(S2 + 5.6, S2 + 7.2) & DF * tube(JR + 1, JR + 48, 0, SO - 3), 'steel_hot', fine=.5); A('outlet rivet', rivet(), 'aluminium', [on_out(m * math.cos(q), OO + m * math.sin(q), S2 + 7.2) for m in (JR + 30,) for q in np.radians(np.arange(4, 360, 10)) if OO + m * math.sin(q) < S2 - 30], fast=True)
    # strainer across the drum in front of the outlet: four panels of round bars in rails, cheeks to the plate
    ga, gb = np.array([830.0, 455.0]), np.array([448.0, -840.0]); u = (gb - ga) / np.linalg.norm(gb - ga); gm = (ga + gb) / 2; n = np.array([-u[1], u[0]]); n = n if n[0] > 0 else -n; GF = frame((0, YD + gm[0], ZD + gm[1]), (0, float(n[0]), float(n[1])), (1, 0, 0)); H = 650.0          # local z toward the outlet, local y along the panels
    panel = Compound([box(-430, 430, -157, -145, -6, 6), box(-430, 430, 145, 157, -6, 6), box(-430, -418, -145, 145, -6, 6), box(418, 430, -145, 145, -6, 6)] + [Pos(x, 0, 0) * Rot(90, 0, 0) * Cylinder(7, 290) for x in range(-396, 397, 36)]); A('strainer panel', panel, 'steel_hot', [GF * Pos(0, y, 7) for y in (-480, -160, 160, 480)])
    in_ = dcyl(RP - T - .3); cheek = (GF * box(468, 480, -900, 900, 0, 800)) & in_; A('strainer cheek', cheek, 'steel_hot', [Location(), Pos(-948, 0, 0)]); A('strainer rail', box(404, 467.8, -H, H, -9, .8), 'steel_hot', [GF, GF * Rot(0, 0, 180)]); A('strainer end rail', (GF * box(-467.8, 467.8, 650.2, 760, -9, .8)) & in_, 'steel_hot'); A('strainer end rail', (GF * box(-467.8, 467.8, -760, -650.2, -9, .8)) & in_, 'steel_hot')
    K.bolts(turned([TB * GF * Rot(180, 0, 0) * Pos(sx * 424, y, 9) for sx in (1, -1) for y in (-595, -365, -275, -45, 45, 275, 365, 595)]), 12, 22, True, t, 'steel_black', 'strainer')

# ------------------------------------------------------------------ feet and pedestals
def feet(K):
    e = [Pos(x, 0, 0) for x in FEET]; ring_ = dcyl(RP + 12, -140, 140) - dcyl(RP + .3, -200, 200); K.add('saddle pad', ring_ & box(-135, 135, YD - 346, YD + 346, 9380, 9600), 'steel_plate_raw', e, fine=.8); web = lift([(YD - 340, 9090), (YD + 340, 9090), (YD + 340, 9200), (YD + 330, 9640), (YD - 330, 9640), (YD - 340, 9200)], 0, 20) - Pos(0, YD, 9240) * Rot(0, 90, 0) * extrude(SlotOverall(190, 90), 100, both=True)
    K.add('saddle web', web - dcyl(RP + 12.3), 'steel_painted_grey', [q * Pos(s, 0, 0) for q in e for s in (-120, 100)], fine=.8); [K.add('saddle rib', box(-100, 100, YD + y - 9, YD + y + 9, 9090, 9560) - dcyl(RP + 12), 'steel_painted_grey', e) for y in (-240, 0, 240)]; s = [(sx * 165, sy * 135) for sx in (1, -1) for sy in (-2, -1, 1, 2)]
    K.add('foot plate', extrude(Rectangle(440, 700) - [Pos(x, y) * SlotOverall(76, 40) for x, y in s], 30), 'steel_painted_grey', [q * Pos(0, YD, 9060) for q in e]); K.add('foot sliding plate', plate(436, 690, 8, 0, [(x, y, 42) for x, y in s]), 'bronze', [q * Pos(0, YD, 9052) for q in e])
    K.add('foot washer plate', plate(84, 70, 12, 6, [(0, 0, 37)]), 'steel_black', [q * Pos(x, YD + y, 9090) for q in e for x, y in s]); K.bolts(turned([q * Pos(x, YD + y, 9102) for q in e for x, y in s]), 36, 80, True, mat='steel_black', name='foot')
    K.add('foot fillet weld', bead([(-150, -340, 0), (150, -340, 0)], 5) + bead([(-150, 340, 0), (150, 340, 0)], 5), 'steel_painted_grey', [q * Pos(0, YD, 9090) for q in e])
    f0 = box(-139.5, 139.5, YD - 349.5, YD + 349.5, 9330, 9560) - box(-138, 138, YD - 348, YD + 348, 9300, 9700); K.add('foot opening sheet', f0 & (dcyl(S2 + 4, -200, 200) - dcyl(RP + 14, -200, 200)), 'lagging', e, fine=.4); K.add('foot opening frame', (box(-175, 175, YD - 385, YD + 385, 9330, 9560) - box(-139, 139, YD - 349, YD + 349, 9300, 9700)) & (dcyl(S2 + 3.7, -200, 200) - dcyl(S2 + 2.1, -250, 250)), 'lagging', e, fine=.4)
    K.add('lagging rivet', rivet(), 'aluminium', [out(x + a, -90 + math.degrees(math.asin(b / S2)), S2 + 3.7) for x in FEET for a, b in [(s * 158, y) for s in (1, -1) for y in range(-360, 361, 80)] + [(x1, s * 368) for s in (1, -1) for x1 in (-80, 0, 80)]], fast=True)
    e = [Pos(x, 0, 0) for x in PED]
    # pedestal: a welded H between the air receiver's top and the foot
    yb, yt = (1985, 2565), (2075, 2725); K.add('pedestal top plate', plate(440, 720, 30, 0, [(x, y, 39) for x, y in s]), 'steel_painted_green', [Pos(x, YD, 9022) for x in FEET]); fb = [(sx * 165, sy * 270) for sx in (1, -1) for sy in (-1, -.34, .34, 1)]; K.add('pedestal foot plate', plate(440, 630, 30, 0, [(x, y, 33) for x, y in fb]), 'steel_painted_green', [q * Pos(0, 2275, 6950) for q in e])
    for a, b in zip(yb, yt): K.add('pedestal flange', lift([(a - 10, 6980), (a + 10, 6980), (b + 10, 9022), (b - 10, 9022)], -130, 130), 'steel_painted_green', e)
    w = lift([(yb[0] + 10, 6980), (yb[1] - 10, 6980), (yt[1] - 10, 9022), (yt[0] + 10, 9022)], -8, 8); [w := w - Pos(0, 2275 + (z - 6980) * .055, z) * Rot(0, 90, 0) * Cylinder(d, 60) for z, d in ((7330, 150), (7900, 160), (8480, 170))]; K.add('pedestal web', w, 'steel_painted_green', e)
    for z in (7615, 8190, 8760):
        a = yb[0] + 10 + (z - 6980) * (yt[0] - yb[0]) / 2042; b = yb[1] - 10 + (z - 6980) * (yt[1] - yb[1]) / 2042; K.add('pedestal stiffener', box(8, 122, a, b, z - 6, z + 6) - cyl(28, z - 20, z + 20, 8, a) - cyl(28, z - 20, z + 20, 8, b), 'steel_painted_green', [q * m for q in e for m in (Pos(0, 0, 0), Pos(-130, 0, 0))])
    K.bolts(turned([q * Pos(x, 2275 + y, 6980) for q in e for x, y in fb]), 30, 60, False, mat='steel_zinc', name='pedestal')
    for x in (8, -8): K.add('pedestal fillet weld', Compound([bar((x, a, 6984), (x, b, 9018), 6) for a, b in ((yb[0] + 11, yt[0] + 11), (yb[1] - 11, yt[1] - 11))]), 'steel_painted_green', e)
    K.add('pedestal gusset', poly([(0, 0), (75, 0), (75, 12), (12, 170), (0, 170)], 12), 'steel_painted_green', [q * Pos(sx * 8, y, 6980) * Rot(0, 0, 0 if sx > 0 else 180) * Rot(90, 0, 0) * Pos(0, 0, -6) for q in e for sx in (1, -1) for y in (2130, 2420)])
    # on a suction box: sole plate with its bolts, two stools
    bh = [(x, sy * 500) for x in range(-700, 701, 200) for sy in (1, -1)] + [(sx * 760, y) for sx in (1, -1) for y in (-400, -200, 0, 200, 400)]; bb = [Pos(c, 2067, 0) for c in BOXES]; e = [Pos(x, 0, 0) for x in FEET if x not in PED]
    K.add('sole plate', plate(1700, 1150, 30, 0, [(x, y, 32) for x, y in bh]), 'steel_painted_green', [q * Pos(0, 0, 8790) for q in bb]); K.bolts(turned([q * Pos(x, y, 8820) for q in bb for x, y in bh]), 30, 60, True, mat='steel_zinc', name='sole plate')
    K.add('stool web', lift([(2055, 8820), (2480, 8820), (2735, 8998), (2735, 9022), (2055, 9022)], -8, 8) - Pos(0, 2180, 8921) * Rot(0, 90, 0) * cyl(55, -20, 20) - Pos(0, 2390, 8925) * Rot(0, 90, 0) * cyl(50, -20, 20), 'steel_painted_green', [q * Pos(d, 0, 0) for q in e for d in (-110, 0, 110)])
    K.add('stool end plate', box(-150, 150, 2041, 2055, 8820, 9022), 'steel_painted_green', e); K.add('stool end plate', lift([(2480, 8820), (2500, 8820), (2749, 8994), (2749, 9022), (2735, 9022), (2735, 8998)], -150, 150), 'steel_painted_green', e); K.add('stool weld', Compound([bar((d, 2060, 8823), (d, 2475, 8823), 5) for d in (-119, 119)]), 'steel_painted_green', e)
    e = [Pos(x, 0, 0) for x in FEET]
    K.add('earth strap', pipe_solid([(130, YD - 364, 9037), (130, YD - 392, 9037), (130, YD - 392, 9075), (130, YD - 354, 9075)], 9, 14), 'braid', e); K.add('earth strap lug', plate(26, 26, 4, 5), 'copper', [q * frame((130, y, z), (0, -1, 0)) for q in e for y, z in ((YD - 360, 9037), (YD - 350, 9075))])
    # pointer and scale that show how far a sliding foot has moved
    sl = [Pos(x, 0, 0) for x in FEET if x not in FIXED]; K.add('dilatation pointer', box(-3, 3, YD - 372, YD - 350, 9066, 9074) + box(-3, 3, YD - 372, YD - 366, 9020, 9074), 'steel_painted_red', sl); K.add('dilatation scale', box(-60, 60, YD - 364, YD - 360, 9026, 9050) + [box(-50.5 + 10 * i, -49.5 + 10 * i, YD - 364.6, YD - 364, 9030, 9046 if i % 5 else 9049) for i in range(11)], 'plate_brass', sl)

# ------------------------------------------------------------------ small gear on the drum
def gear(K):
    lug = (box(-12, 12, -80, 80, 0, 110) + Pos(0, 0, 110) * Rot(0, 90, 0) * Cylinder(80, 24)) - Pos(0, 0, 118) * Rot(0, 90, 0) * Cylinder(32, 60); K.add('lifting lug', lug, 'steel_plate_raw', [out(x, 90, RP - 3) for x in LUGS])
    K.add('lug collar', plate(110, 240, 2, 14, window=(27, 164, 0)), 'lagging', [out(x, 90, S1 + 2) for x in LUGS]); K.add('lagging rivet', rivet(), 'aluminium', [out(x + a, 90 + b, S1 + 4) for x in LUGS for a in (-44, 44) for b in (-4, 0, 4)], fast=True)
    for x in (-720, 10700, mir(10700), mir(-720)):
        K.add('drain stub', cyl(24, 9319, 9450, x, YD) - cyl(20, 9300, 9540, x, YD), 'steel_hot'); K.valve((x, YD, 9203), (0, 0, -1), 48, (0, -1, 0), 'engine', name='receiver drain'); K.add('drain sheet collar', disc(60, 2, 25), 'lagging', out(x, -90, S2 + .2)); K.add('drain blind plate', disc(40, 10), 'steel_painted_grey', Pos(x, YD, 9063))
    f = 105
    for i, x in enumerate(L.CYL_X):
        g = out(x, 121, S1 + .4); K.add('branch number plate', plate(170, 130, 2, 8), 'dial', g); K.add('branch number', extrude(Text(str(i + 1), font_size=f, font_style=FontStyle.BOLD), 1.6), 'rubber', g * Rot(0, 0, (-2, 1, 3, 0, -1)[i % 5]) * Pos(0, 0, 2)); K.add('lagging rivet', rivet(), 'aluminium', [g * Pos(a * 74, b * 54, 2) for a in (1, -1) for b in (1, -1)], fast=True)

    eye = plate(70, 46, 3, 8) + (Pos(0, 0, 3) * Rot(90, 0, 0) * Torus(17, 4) & box(-30, 30, -10, 10, 0, 40)); at = [out(x, 90 + a, S2 + .5) for x in [840 + 1680 * i for i in range(6)] + [mir(840 + 1680 * i) for i in range(6)] for a in (-24, 26)]
    K.add('sheet lifting eye', eye, 'steel_zinc', at); K.add('lagging rivet', rivet(), 'aluminium', [a * Pos(s * 27, 0, 3) for a in at for s in (1, -1)], fast=True)

def cables(K):
    """Thermocouple of every branch: hose to a conduit box on the drum, conduit along each half to its box on a pedestal, conduit down into the pedestal's foot."""
    PC, RC, OD, XB = 212, S1 + 26, 30, 320; c = 'cylinder'; bx = out(XB, PC, S1 + 2); K.add('conduit box', soft(box(-38, 38, -38, 38, 0, 46), 7), 'aluminium', bx, c); K.add('conduit box lid', plate(74, 74, 5, 7), 'aluminium', bx * Pos(0, 0, 46), c); K.add('conduit box screw', cap_bolt(5, 10), 'steel_zinc', [bx * Pos(a * 30, a * b * 30, 51) for a in (1, -1) for b in (1, -1)], c, fast=True)
    h = BF * Pos(374, 30, 835); p, d, q1, q = [tuple(m.position) for m in (h * Pos(0, 72, 0), h * Pos(0, 170, 0), bx * Pos(0, 170, 34), bx * Pos(0, 68, 24))]; K.hose([p, d, q1, q], 15, c, 'thermocouple')
    nut = hex_nut(30, 18); sad = Compound([box(-12, 12, -40, 40, -24, -15.2)] + [extrude(Circle(18) - Circle(15.1), 11, both=True).moved(Rot(0, 90, 0))])
    for xs, xt, xp in (([x + XB for x in L.CYL_X[:7]], 9240, 9240), ([x + XB for x in L.CYL_X[7:]], 13510, 13510)):
        st = sorted(xs + [xt])
        for a, b in zip(st, st[1:]):
            K.add('thermocouple conduit', bar(P(a + 38, PC, RC + 6), P(b - 38, PC, RC + 6), OD / 2), 'steel_galv'); K.add('conduit nut', nut, 'steel_zinc', [frame(P(x, PC, RC + 6), (s, 0, 0)) for x, s in ((a + 38, 1), (b - 38, -1))], fast=True)
            sp = [a + (b - a) * k for k in ((.33, .67) if b - a > 1000 else (.5,))]; K.add('conduit saddle', sad, 'steel_zinc', [out(x, PC, RC + 6) for x in sp]); K.add('saddle screw', cap_bolt(6, 14), 'steel_zinc', [out(x, PC, RC + 6) * Pos(0, s * 31, -15.2) for x in sp for s in (1, -1)], fast=True)
        T0 = out(xt, PC, S1 + 2); K.add('conduit tee box', soft(box(-38, 38, -38, 38, 0, 50), 7), 'aluminium', T0); K.add('conduit box lid', plate(74, 74, 5, 7), 'aluminium', T0 * Pos(0, 0, 50)); K.add('conduit box screw', cap_bolt(5, 10), 'steel_zinc', [T0 * Pos(a * 30, a * b * 30, 55) for a in (1, -1) for b in (1, -1)], fast=True)
        r = RC + 6; p1 = np.array(P(xt, 224, r)); u = np.array([0, -math.sin(math.radians(224)), math.cos(math.radians(224))]); yv = 1975; kn = p1 + u * (yv - p1[1]) / u[1]; tb = 150 * math.tan(math.acos(-u[2]) / 2); k0, k1 = kn - u * tb, kn - np.array([0, 0, tb]); ce = k1 + np.array([0, -150, 0]); m = (k0 + k1) / 2 - ce; m = ce + m / np.linalg.norm(m) * 150
        w = Wire([ThreePointArc(P(xt, PC + 2.2, r), P(xt, 218, r), tuple(p1)), Line(tuple(p1), tuple(k0)), ThreePointArc(tuple(k0), tuple(m), tuple(k1)), Line(tuple(k1), (xt, yv, 8412))]); K.add('thermocouple conduit', sweep(Plane(origin=w @ 0, z_dir=w % 0) * Circle(OD / 2), w), 'steel_galv')
        K.add('conduit saddle', sad, 'steel_zinc', [frame(P(xt, a, r), (0, math.cos(math.radians(a)), math.sin(math.radians(a))), (0, -math.sin(math.radians(a)), math.cos(math.radians(a)))) for a in (219,)])
        K.junction((xt, 2010, 8300), (0, -1, 0), 300, 220, 90, name='thermocouple', cables=0); K.add('conduit nut', nut, 'steel_zinc', frame((xt, yv, 8408), (0, 0, 1)), fast=True); K.add('box carrier', lift([(2010, 8180), (2016, 8180), (2016, 8420), (2010, 8420)], xt - 160, xt + 160) + box(xt - 90, xt - 70, 2016, 2032, 8180, 8420) + box(xt + 70, xt + 90, 2016, 2032, 8180, 8420), 'steel_painted_grey')
        for dx in (-80, 0, 80): K.add('box conduit', pipe_solid([(xt + dx, yv, 8194), (xt + dx, yv, 7950), (xt + dx, 1948, 7700), (xt + dx, 1948, 6965)], 25, 80), 'steel_galv'); K.add('conduit nut', hex_nut(24, 16), 'steel_zinc', frame((xt + dx, yv, 8190), (0, 0, -1)), fast=True)
        for z, y in ((8060, 1975), (7500, 1948), (7100, 1948)): yf = 1975 + (z - 6980) * 90 / 2042; K.add('conduit rack', box(xt - 115, xt + 115, y + 12.6, y + 18, z - 15, z + 15) + box(xt - 100, xt - 90, y + 18, yf + .5, z - 15, z + 15) + box(xt + 90, xt + 100, y + 18, yf + .5, z - 15, z + 15), 'steel_zinc'); K.add('conduit U clip', Compound([extrude(Circle(14.5) - Circle(12.6), 6, both=True) & box(-20, 20, -20, 12.4, -10, 10)]), 'steel_zinc', [Pos(xt + dx, y, z) for dx in (-80, 0, 80)])

def build(K): drum(K); lagging(K); ends(K); branch(K); outlet(K); feet(K); gear(K); cables(K)

SHOTS = {
 'close': dict(eye=(-1900, -900, 11000), at=(150, 1500, 10150), fov=36),
 'cut': dict(eye=(3600, -900, 11500), at=(0, 1750, 10150), fov=34, cut=(0, 26000, -500, 5000, 6000, 12500)),
 'turbine': dict(eye=(4300, 6400, 9500), at=(2214, 3000, 9800), fov=34),
 'joint': dict(eye=(9000, -1500, 12100), at=(11375, 2300, 10400), fov=34),
 'end': dict(eye=(-5400, -300, 11700), at=(-900, 2350, 10300), fov=32),
 'cutjoint': dict(eye=(9300, -3600, 12300), at=(11200, 2400, 10300), fov=36, cut=(9900, 12900, -500, 2400, 8500, 12500)),
 'cutoutlet': dict(eye=(4300, 4800, 10700), at=(984, 2900, 9900), fov=34, cut=(984, 26000, -500, 6000, 6000, 12500)),
 'cable': dict(eye=(7600, -900, 9900), at=(9400, 1900, 9400), fov=44),
 'foot': dict(eye=(-1300, -600, 8600), at=(840, 2400, 8900), fov=36)}
