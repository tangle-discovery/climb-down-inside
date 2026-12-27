"""Running gear: connecting rod, crosshead, guide shoes, guide rails, knee lever that brings the oil.
Sizes: cad/parts/crosshead.py (checked), the maker's connecting rod sheet (final p013) and the manual's sections (p192 crosshead bearing, p193 and p194 crosshead, p196 and p197 knee lever), read with a ruler where no number is printed.
Assumed: shoe end plates and scrapers, drip lips under the guides, lock plates of the nuts, sections and joints of the knee lever's arms.
Calculated clearance: the bottom end swings out to |y| 1955 at shaft height and 1924 at the bedplate's top flange (z 347 to 400), for local |x| up to 185; the flange's notch at 1945 leaves 21."""
import math
import numpy as np
from cad.dense.kit import *

ZX = L.Z['crosshead_tdc']; XH = Pos(0, 0, ZX)                      # everything on crosshead and rod is drawn about the pin's centre
CY, XHD, ROD = dict(per='cylinder'), dict(per='cylinder', move='crosshead'), dict(per='cylinder', move='con_rod')
FOUR = [Pos(0, 0, 0), Rot(180, 0, 0), Rot(0, 0, 180), Rot(0, 180, 0)]   # one corner drawn at +x +y, set at all four; the piece must be alike up and down
TWO = [Pos(0, 0, 0), Rot(0, 0, 180)]
LEN, RP, RC, T = 2880., 450., 495., 22.                              # rod length, crosshead pin and crankpin radius, shell
SX, SY, BX, BY = 440., 625., 185., 705.                             # half sizes of the small end and the big end
PAL, RS = -LEN + 650, 180.                                          # the palm the big nuts stand on, shank radius
SEAT, SHIM = 380., 10.                                              # rod foot above the pin's centre, shim under it
A, B, RJ = 437., 610., 275.5                                        # pin: half length of the journal, half length over all, radius of its ends
YS, XS, XO, XL = 544., 580., 635., 523.                             # where the shoe sits on the middle part
X0, X1, Y1, H, YF, XB = 481., 747., 711.5, 645., 703.5, 650.        # shoe: edges along the shaft, running face, half height, back of the white metal, web
BOLT_Z = (-490, -143, 143, 490)
TURNED = 664.                                                       # the top end is turned to this radius before its flats are cut (final p013: flat 448 wide)
P, E, R0, R1 = (1400., 2965.), (681., 4199.), 960., 590.            # knee lever in the plane x = 0 (manual p196): joint on the column, joint on the rod at the top, lengths

# ------------------------------------------------------------------ outlines with round corners
def outline(pts, to3):
    n = len(pts); segs = []; V = lambda p: np.array(p[:2], float)
    for i, p in enumerate(pts):
        c, r = V(p), (p[2] if len(p) > 2 else 0)
        if r <= 0: segs.append((c, None, c)); continue
        a, b = V(pts[i - 1]) - c, V(pts[(i + 1) % n]) - c; la, lb = np.linalg.norm(a), np.linalg.norm(b); a, b = a / la, b / lb; g = math.acos(max(-1, min(1, float(a @ b))))
        if g > math.pi - 1e-3: segs.append((c, None, c)); continue
        t = min(r / math.tan(g / 2), .49 * la, .49 * lb); r = t * math.tan(g / 2); m = (a + b) / np.linalg.norm(a + b); o = c + m * (r / math.sin(g / 2)); segs.append((c + a * t, o - m * r, c + b * t))
    e = []
    for i, (s0, mid, s1) in enumerate(segs):
        if mid is not None: e.append(ThreePointArc(to3(*s0), to3(*mid), to3(*s1)))
        nx = segs[(i + 1) % n][0]
        if np.linalg.norm(nx - s1) > 1e-6: e.append(Line(to3(*s1), to3(*nx)))
    return Wire(e)
def revp(pts, arc=360): return revolve(make_face(outline([(max(p[0], 0), *p[1:]) for p in pts], lambda a, b: (a, 0, b))), Axis.Z, arc)
def revx(pts): return revolve(make_face(outline([(max(p[0], 0), *p[1:]) for p in pts], lambda a, b: (b, 0, a))), Axis.X)      # (r, x) about the shaft's direction
def yzp(pts, x0, x1): return extrude(make_face(outline(pts, lambda a, b: (x0, a, b))), amount=x1 - x0, dir=(1, 0, 0))
def xzp(pts, y0, y1): return extrude(make_face(outline(pts, lambda a, b: (a, y0, b))), amount=y1 - y0, dir=(0, 1, 0))
def xyp(pts, z0, z1): return extrude(make_face(outline(pts, lambda a, b: (a, b, z0))), amount=z1 - z0, dir=(0, 0, 1))
def rect(a0, a1, b0, b1, r=0): return [(a0, b0, r), (a1, b0, r), (a1, b1, r), (a0, b1, r)]
def xcyl(r, x0, x1, y=0, z=0): return Pos((x0 + x1) / 2, y, z) * Rot(0, 90, 0) * Cylinder(r, abs(x1 - x0))
def ycyl(r, y0, y1, x=0, z=0): return Pos(x, (y0 + y1) / 2, z) * Rot(90, 0, 0) * Cylinder(r, abs(y1 - y0))
def thread(r, z0, z1, p):
    """Outline up one side of a big thread: 60 degree grooves as rings."""
    d, n = .61 * p, int((z1 - z0) / p); out = [(r, z0)]
    for i in range(n): z = z0 + i * p; out += [(r - d, z + .5 * p), (r, z + p)]
    return out
def plug(d, l):
    """Screwed plug with a hexagon socket, its top at z = 0."""
    return rev([(0, 0), (d * .46, 0), (d / 2, -d * .06), (d / 2, -l + d * .1), (d * .4, -l), (0, -l)]) - Pos(0, 0, -d * .45) * extrude(RegularPolygon(d * .27, 6, major_radius=False), d)
def sunk(d, l):
    """Countersunk screw, its head flush at z = 0."""
    return rev([(0, 0), (d * .95, 0), (d / 2, -d * .5), (d / 2, -l), (0, -l)]) - Pos(0, 0, -d * .32) * extrude(RegularPolygon(d * .3, 6, major_radius=False), d)
OUTX = lambda x, y, z, s=1: Pos(x, y, z) * Rot(0, 90 * s, 0)         # a place whose Z looks along +x or -x
OUTY = lambda x, y, z, s=1: Pos(x, y, z) * Rot(-90 * s, 0, 0)        # a place whose Z looks along +y or -y

# ------------------------------------------------------------------ crosshead
def pin():
    s = revx([(0, -B), (RJ - 6, -B), (RJ, -B + 6), (RJ, -A, 12), (RP - 10, -A), (RP, -A + 10, 6), (RP, A - 10, 6), (RP - 10, A), (RJ, A, 12), (RJ, B - 6), (RJ - 6, B), (0, B)]); h = SEAT - SHIM
    t = [xyp(rect(-287, 287, -RP - 5, RP + 5, 14), h, RP + 20), xcyl(88, -B - 5, B + 5), cyl(89, 0, h + 5)] + [xcyl(110, x * (B - 38), x * (B + 5)) for x in (-1, 1)] + [cyl(26.2, h - 190, h + 5, x * 207, y * 193) for x in (-1, 1) for y in (-1, 1)]
    t += [q for y in (-1, 1) for q in (cyl(20, -48, h + 5, -88, y * 124), bar((-88, y * (RP + 6), -72), (-88, y * 124, -22), 20), Pos(-42, y * 124, h - 24) * extrude(SlotOverall(134, 40), 40))]          # piston oil: in at both sides, up, across under the foot
    t += [xcyl(18.2, x * (B - 50), x * (B + 5), 222 * math.cos(q), 222 * math.sin(q)) for x in (-1, 1) for q in np.radians(range(0, 360, 60))]
    return s.cut(*t, *[cyl(20.2, h - 62, h + 5, x, y) for x, y in DOWEL])
DOWEL = ((194, -61), (-207, 61))
def middle():
    hub = revx([(RJ + 6, A + 3), (425, A + 3), (425, XO - 12, 12), (400, XO, 6), (RJ + 6, XO)]) - Pos(435, 0, 0) * Rot(0, 90, 0) * Torus(449, 100)
    web = yzp([(-500, -550, 20), (-500, 550, 20), (-300, 345, 100), (300, 345, 100), (500, 550, 20), (500, -550, 20), (300, -345, 130), (-300, -345, 130)], 543, XO)
    t = [xcyl(RJ + 6, 0, XO + 50), xcyl(297, XO - 26, XO + 5), xyz_slot()]; c = []
    for s in (-1, 1):
        c += [xyp([(543, s * 400), (543, s * 452, 70), (XL, s * 520, 30), (XL, s * 637, 5), (XS - 28, s * 637), (XS, s * 609), (XS, s * YS, 5), (650, s * YS, 3), (650, s * 470, 8), (XO, s * 455, 6), (XO, s * 400)], -550, 550),
              xyp([(XL, s * (YS + 8)), (XL, s * 637, 5), (XS - 28, s * 637), (XS, s * 609), (XS, s * (YS + 8))], -611, 611)]
        t += [xcyl(19.5, XL - 5, XS + 5, s * 598, z) for z in BOLT_Z] + [bar((XO - 20, s * (RJ - 5), 0), (610, s * (YS + 5), 0), 7)]
    return web.fuse(hub, *c).cut(*t)
def xyz_slot(): return yzp(rect(-115, 115, -389, -200, 12), XO - 26, XO + 60)
def shoe():
    """One corner at +x +y: slab with a foot, bosses and gussets for the four bolts."""
    body = xyp([(X0, YF), (X0, 655, 6), (XS, 640, 22), (XS, YS, 6), (XB, YS, 4), (XB, 640, 22), (X1, 650, 6), (X1, YF)], -H, H)
    boss = [OUTX(0, 598, z) * revp([(0, XB - 20), (44, XB - 20), (38, 713, 4), (0, 713)]) for z in BOLT_Z]; gus = [xyp([(XB - 10, 600), (712, 600, 4), (712, 654), (XB - 10, 654)], z - 38, z + 38) for z in BOLT_Z]
    rib = [xzp([(XB - 5, z - 9), (735, z - 9), (735, z + 9), (XB - 5, z + 9)], 640, 660) for z in (-316, 0, 316)]
    t = [ycyl(24, YS - 5, YS + 3, 610)] + [xcyl(18.2, XS - 5, 695, 598, z) for z in BOLT_Z] + [ycyl(9, YF - 60, YF + 5, 614, z) for z in (-194, 194)] + [xcyl(9, X0 - 5, 614, 680, z) for z in (-194, 194)]
    t += [cyl(5.2, s * H - 30, s * H + 30, x, 679) for s in (-1, 1) for x in (505, 575, 655, 725)] + [ycyl(12.2, YS - 5, YS + 26, 611, s * 569) for s in (-1, 1)]
    return body.fuse(*boss, *gus, *rib).cut(*t)
def shoe_metal():
    w = xyp([(X0 + 4, YF), (X1 - 4, YF), (X1 - 4, Y1, 1.5), (X0 + 4, Y1, 1.5)], -H + 4, H - 4)
    lead = [yzp([(Y1 + 1, z * (H - 27)), (Y1 - 3, z * (H + 5)), (Y1 + 1, z * (H + 5))], X0 - 5, X1 + 5) for z in (-1, 1)]
    return w.cut(*lead, *[Pos(614, Y1, z) * Rot(90, 0, 0) * extrude(SlotOverall(214, 21), amount=5, both=True) for z in (-194, 194)], *[ycyl(9, YF - 5, Y1 + 5, 614, z) for z in (-194, 194)])
def crosshead(K):
    at4 = [XH * q for q in FOUR]; at2 = [XH * q for q in TWO]; fuel = [XH * q for q in (FOUR[1], FOUR[2])]
    K.add('crosshead pin', pin(), 'steel_ground', XH, fine=.35, **XHD)
    K.add('crosshead middle part', middle(), 'cast_painted_grey', at2, fine=.7, **XHD); K.add('middle part bush', xtube(RJ + .4, RJ + 5.3, A + 4, B - 2), 'bronze', at2, **XHD)
    # ---- shoes
    K.add('guide shoe', shoe(), 'cast_painted_grey', at4, fine=1.1, **XHD); K.add('guide shoe white metal', shoe_metal(), 'white_metal', at4, fine=.4, **XHD)
    turn = lambda i: Rot(0, 0, (17 * i * i) % 60)
    K.add('shoe bolt M36', hex_bolt(36, 160, 21), 'steel_bright', [q * OUTX(XL - 4, 598, z, -1) * turn(i + 3 * j) for j, q in enumerate(at4) for i, z in enumerate(BOLT_Z)], fast=True, **XHD)
    tab = (disc(33, 3, 19) + box(-14, 14, 26, 38, 0, 3) + box(-14, 14, 35, 38, 0, 16)) - cyl(19, -1, 5); K.add('shoe bolt lock tab', tab, 'steel_zinc', [q * OUTX(XL - .2, 598, z, -1) for q in at4 for z in BOLT_Z], **XHD)
    key = soft(box(592, 630, YS - 38, YS, 550.3, 588), 2) - ycyl(12.2, YS - 60, YS + 5, 611, 569); K.add('shoe key block', key, 'steel_turned', [q * f for q in at4 for f in (Pos(0, 0, 0), Pos(1222, 0, 0) * Rot(0, 180, 0))], **XHD)
    K.add('key block screw M24', cap_bolt(24, 60), 'steel_black', [q * OUTY(611, YS - 38, s * 569, -1) for q in at4 for s in (1, -1)], fast=True, **XHD)
    ep = xyp([(X0 + 4, 660, 6), (X1 - 4, 660, 6), (X1 - 4, 700), (X0 + 4, 700)], 0, 10).cut(*[Pos(x, 679, 10) * sunk_tool(10) for x in (505, 575, 655, 725)]); ends = [Pos(0, 0, H), Pos(1228, 0, -H) * Rot(0, 180, 0)]
    K.add('shoe end plate', ep, 'steel_turned', [q * e for q in at4 for e in ends], **XHD); K.add('end plate screw M10', sunk(10, 28), 'steel_black', [q * e * Pos(x, 679, 10) for q in at4 for e in ends for x in (505, 575, 655, 725)], fast=True, **XHD)
    K.add('shoe oil scraper', box(X0 + 6, X1 - 6, 700, 711.2, 1, 9), 'bronze', [q * e for q in at4 for e in ends], **XHD); K.add('shoe oil way plug', plug(18, 16), 'steel_black', [q * OUTX(X0, 680, z, -1) for q in at4 for z in (-194, 194)], fast=True, **XHD)
    # ---- keep rail on the fuel side shoes: reaches over the edge of the guide rail
    kr = xyp([(459, 753, 3), (490.7, 753, 3), (490.7, 714.5, 2), (X0, 714.5), (X0, 656, 2), (459, 656, 3)], -H + 27, H - 27); K.add('shoe keep rail', kr, 'steel_turned', fuel_side(at4), **XHD)
    K.add('keep rail bolt M16', hex_bolt(16, 55, 9), 'steel_bright', [q * OUTX(459, 682, (k - 3.5) * 154.5, -1) * turn(k) for q in fuel_side(at4) for k in range(8)], fast=True, **XHD)
    # ---- retainer plates on the pin's ends
    ret = (xcyl(294, B, B + 25) + yzp([(-95, -385, 10), (95, -385, 10), (95, -150), (-95, -150)], B, B + 25)).cut(xcyl(110, B - 5, B + 30), *[xcyl(19, B - 5, B + 30, 222 * math.cos(q), 222 * math.sin(q)) for q in np.radians(range(0, 360, 60))]); K.add('pin retainer plate', ret, 'steel_turned', at2, **XHD)
    hx = [(60 * i, 222 * math.cos(math.radians(60 * i)), 222 * math.sin(math.radians(60 * i))) for i in range(6)]; K.add('retainer bolt M36', hex_bolt(36, 62, 22), 'steel_bright', [q * OUTX(XO + 4, y, z) * turn(int(a / 60) + j) for j, q in enumerate(at2) for a, y, z in hx], fast=True, **XHD)
    lp = (plate(290, 58, 4, 24, [(-111, 0, 38), (111, 0, 38)]) + box(-86, -80, -20, 20, 0, 22) + box(80, 86, -20, 20, 0, 22)); K.add('retainer lock plate', lp, 'steel_zinc', [q * OUTX(XO, 192.3 * math.cos(math.radians(a)), 192.3 * math.sin(math.radians(a))) * Rot(0, 0, rz) for q in at2 for a, rz in ((90, 90), (210, 210), (330, 330))], **XHD)
    # ---- rod foot
    sh = plate(560, 494, SHIM, 40, [(x * 207, y * 193, 58) for x in (-1, 1) for y in (-1, 1)] + [(0, 0, 178), (0, 124, 60), (0, -124, 60)] + [(x, y, 40.6) for x, y in DOWEL]); K.add('rod foot shim', sh, 'steel_ground', XH * Pos(0, 0, SEAT - SHIM), **XHD)
    K.add('rod foot dowel', rev([(0, 0), (18, 0), (20, 3), (20, 117), (18, 120), (0, 120)]), 'steel_ground', [XH * Pos(x, y, SEAT - 60) for x, y in DOWEL], **XHD); at = [XH * Pos(x * 207, y * 193, 0) for x in (-1, 1) for y in (-1, 1)]
    st = revp([(0, 188), (24, 188), (26, 194), (26, 310), (20, 332), (20, 494), (26, 505)] + thread(26, 572, 648, 5) + [(21, 655), (0, 655)]); K.add('rod foot stud M52', st, 'steel_bright', at, fine=.45, **XHD); K.add('rod foot nut M52', ring_nut(52.4, 50, 42), 'steel_black', [q * Pos(0, 0, 534) * Rot(0, 0, 23 * i) for i, q in enumerate(at)], **XHD)
def fuel_side(at4): return [at4[1], at4[2]]
def xtube(r0, r1, x0, x1): return Rot(0, 90, 0) * tube(r0, r1, x0, x1)
def sunk_tool(d): return rev([(0, .5), (d * 1.0, .5), (d * 1.0, 0), (d * .54, -d * .52), (d * .54, -40), (0, -40)])

# ------------------------------------------------------------------ connecting rod
def ring_slot(x, w, r0, r1): return xtube(r0, r1, x - w / 2, x + w / 2)
def con_rod():
    q, pal = LEN, PAL
    # one turned forging from end to end, so the blends into the shank are single smooth faces; then the flats are milled off
    s = revp([(0, 0), (TURNED, 0), (TURNED, -480, 24), (RS, -760, 300), (RS, pal + 640, 900), (360, pal + 40, 120), (900, pal, 1), (900, -q), (0, -q)])
    s = s.cut(box(-1000, 1000, -1000, 1000, -905, 5) - xyp(rect(-SX, SX, -SY, SY, 6), -910, 10), box(-1000, 1000, -1000, 1000, -q - 5, pal + 760) - xyp(rect(-BX, BX, -BY, BY, 14), -q - 10, pal + 770))
    t = [cyl(15.2, -q - 5, -q + 40, s * 117, s * 583) for s in (-1, 1)] + [xcyl(RP + T, -SX - 5, SX + 5), xcyl(RC + T, -BX - 5, BX + 5, 0, -q), cyl(21, -q, 0)] + [cyl(40.2, -448, 5, x * 218, y * 519) for x in (-1, 1) for y in (-1, 1)] + [cyl(62, -q - 5, pal + 20, 0, y * 583) for y in (-1, 1)]
    t += [cyl(96, pal, pal + 260, 0, y * 583) for y in (-1, 1)] + [box(-154, 154, y * 583 - 34, y * 583 + 34, pal, pal + 200) for y in (-1, 1)]          # flat seats for the nuts and their lock plates
    t += [ycyl(26, 480, SY + 5, x, -80) for x in (0, -88)] + [ring_slot(0, 26, 460, RP + T + 16), ring_slot(-88, 26, 460, RP + T + 37)]          # oil in from the lever: to the bearing, and beside it to the piston; ring spaces round the shell
    t += [ycyl(28, y * (SY - 120), y * (SY + 5), 0, -344) for y in (-1, 1)] + [ycyl(30, y * 620, y * (BY + 5), 0, -q + 516) for y in (-1, 1)] + [cyl(18.2, -42, 5, x * 300, y * 511) for x in (-1, 1) for y in (-1, 1)]
    t += [yzp([(sy * (BY + 5), pal - 4), (sy * (BY + 5), pal + 52), (sy * (BY - 51), pal + 52)], -BX - 5, BX + 5) for sy in (-1, 1)] + [q for x in (-1, 1) for y in (-1, 1) for q in (cyl(13, -17, 5, x * 370, y * (RP + T + 6)), cyl(8.2, -52, 5, x * 370, y * (RP + T + 6)))]
    return s.cut(*t)
def top_cover():
    """Two arches on one foot. The foot is cut away on the exhaust side, where the knee lever swings in over the pin."""
    R, g, zn = 615, 288, 217
    s = (revx([(0, -SX), (R, -SX, 16), (R, SX, 16), (0, SX)]) & box(-SX, SX, -SY, SY, 0, R + 5)).fuse(box(-SX, SX, -SY, SY, 0, zn)) & revp([(0, 0), (TURNED, 0), (TURNED, R - 60, 60), (TURNED - 90, R + 5), (0, R + 5)])
    t = [xcyl(RP + 7, -SX - 5, SX + 5), box(-g, g, -SY - 5, SY + 5, zn, R + 10), box(-g, g, -430, 430, -5, zn + 5)] + [cyl(47, -5, zn + 5, x * 218, y * 519) for x in (-1, 1) for y in (-1, 1)] + [cyl(88, zn, R + 10, x * 218, y * 519) for x in (-1, 1) for y in (-1, 1)]
    t += [xzp([(x * g, R + 5), (x * (g + 22), R + 5), (x * g, R - 170)], -SY, SY) for x in (-1, 1)] + [cyl(10, R - 60, R + 5, x * 364, 0) for x in (-1, 1)] + [cyl(18.2, -5, 38, x * 300, y * 511) for x in (-1, 1) for y in (-1, 1)]
    t.append(yzp([(640, -5), (604, -5, 0), (604, 60, 20), (425, zn + 5), (640, zn + 5)], -92, 92))
    return s.cut(*t)
def low_cover():
    R = 675
    s = revx([(0, -BX), (BY, -BX, 14), (BY, BX, 14), (0, BX)]) & xzp([(-BX, 5), (-BX, -R, 14), (BX, -R, 14), (BX, 5)], -BY - 5, BY + 5) & box(-BX, BX, -BY - 5, BY + 5, -R, 0)
    return s.cut(xcyl(RC + 7, -BX - 5, BX + 5), *[cyl(55.2, -272, 5, 0, y * 583) for y in (-1, 1)], *[xcyl(14, x * (BX - 50), x * (BX + 5), y * 470, -400) for x in (-1, 1) for y in (-1, 1)], cyl(15.2, -40, 5, 117, 583), cyl(15.2, -40, 5, -117, -583))
def half(r0, r1, x0, x1, up): return xtube(r0, r1, x0, x1) & box(x0 - 5, x1 + 5, -r1 - 5, r1 + 5, *((0, r1 + 5) if up else (-r1 - 5, 0)))
def rod(K):
    BIG = XH * Pos(0, 0, -LEN)
    K.add('connecting rod', con_rod(), 'stainless', XH, fine=.5, **ROD)
    # ---- top end
    K.add('crosshead bearing cover', top_cover(), 'stainless', XH, fine=.5, **ROD); K.add('cover white metal', half(RP + .7, RP + 7, 289, SX - 1, True), 'white_metal', [XH, XH * Rot(0, 0, 180)], fine=.4, **ROD)
    g = [box(-SX + 40, SX - 40, -14, 14, -RP - 1.6, -RP + 5)] + [Rot(a, 0, 0) * box(-SX + 40, SX - 40, -9, 9, -RP - 1.6, -RP + 5) for a in (-54, -36, -18, 18, 36, 54)]
    K.add('crosshead bearing shell', half(RP + 2, RP + T - .6, -SX + 3, SX - 3, False).cut(cyl(21, -RP - 40, 0)), 'steel_turned', XH, fine=.4, **ROD); K.add('crosshead shell white metal', half(RP + .05, RP + 2, -SX + 3, SX - 3, False).cut(*g, cyl(21, -RP - 40, 0)), 'white_metal', XH, fine=.25, **ROD)
    at = [XH * Pos(x * 218, y * 519, 0) for x in (-1, 1) for y in (-1, 1)]; sm = revp([(0, -446), (32, -446), (40, -430), (40, -315), (31, -290, 14), (31, 150, 14), (40, 166)] + thread(40, 278, 374, 6) + [(34, 382), (0, 382)])
    K.add('top end stud M80', sm, 'steel_bright', at, fine=.6, **ROD); K.add('top end nut M80', ring_nut(80.4, 79, 68), 'steel_black', [q * Pos(0, 0, 217) * Rot(0, 0, 19 * i * i) for i, q in enumerate(at)], fine=.3, **ROD)
    lk = (box(96, 142, -30, 30, 0, 14) - cyl(80, -1, 20, 218)) - cyl(7, -1, 20, 114); K.add('top end nut lock plate', lk, 'steel_turned', [XH * Pos(0, y * 519, 217) * r for y in (-1, 1) for r in TWO], **ROD); K.bolts([XH * Pos(0, y * 519, 231) * r * Pos(114, 0, 0) for y in (-1, 1) for r in TWO], 12, 14, False, 'cylinder', 'steel_bright', 'lock plate', 'con_rod')
    K.add('cover dowel pin', rev([(0, -40), (16, -40), (18, -37), (18, 33), (16, 36), (0, 36)]), 'steel_ground', [XH * Pos(x * 300, y * 511, 0) for x in (-1, 1) for y in (-1, 1)], **ROD); K.add('shell fixing screw M16', cap_bolt(16, 34), 'steel_black', [XH * Pos(x * 370, y * (RP + T + 6), -16.4) for x in (-1, 1) for y in (-1, 1)], fast=True, **ROD)
    seg = (xtube(418, 560, SX, SX + 24) & yzp([(0, 0), (-330, -800), (330, -800)], SX - 5, SX + 40)); K.add('shell locking segment', seg, 'steel_turned', [XH, XH * Rot(0, 0, 180)], **ROD)
    K.add('locking segment bolt M20', hex_bolt(20, 56, 13), 'steel_bright', [XH * r * OUTX(SX + 24, 512 * math.sin(a), -512 * math.cos(a)) * Rot(0, 0, 31 * i) for r in TWO for i, a in enumerate(np.radians((-14, -5, 5, 14)))], fast=True, **ROD)
    K.add('cover lifting hole plug M20', plug(20, 24), 'steel_black', [XH * Pos(x * 364, 0, 614.8) for x in (-1, 1)], fast=True, **ROD); K.add('rod lifting hole plug M56', plug(56, 30), 'steel_black', [XH * OUTY(0, y * (SY - 6), -344, y) for y in (-1, 1)], fast=True, **ROD)
    K.add('stud bore plug M60', plug(60, 36), 'steel_black', [XH * OUTY(0, y * (BY - 5), -LEN + 516, y) for y in (-1, 1)], fast=True, **ROD)
    K.add('stamped letters on the rod', extrude(Text('FUEL SIDE', font_size=26), .5), 'steel_black', XH * Pos(0, -SY, -200) * Rot(90, 0, 0), fast=True, **ROD)          # which way round the rod goes in
    K.add('match mark line', box(-1.2, 1.2, -16, 16, 0, .5), 'steel_black', [XH * OUTY(x, s * SY, 0, s) for s in (-1, 1) for x in (-196, -188, 190)] + [BIG * OUTX(s * BX, y * 640, 0, s) * Rot(0, 0, 90) for s in (-1, 1) for y in (-1, 1)], fast=True, **ROD)
    # ---- bottom end
    K.add('bottom end bearing cover', low_cover(), 'stainless', BIG, fine=.5, **ROD); K.add('bottom end cover white metal', half(RC + .65, RC + 7, -BX + 2, BX - 2, False), 'white_metal', BIG, fine=.4, **ROD)
    K.add('bottom end bearing shell', half(RC + 2.5, RC + T - .6, -BX + 2, BX - 2, True).cut(cyl(21, 0, RC + 60)), 'steel_turned', BIG, fine=.4, **ROD); K.add('bottom end shell white metal', half(RC + .05, RC + 2.5, -BX + 2, BX - 2, True).cut(cyl(21, 0, RC + 60)), 'white_metal', BIG, fine=.3, **ROD)
    bg = revp([(0, -270), (46, -270), (55, -255), (55, -85), (43, -50, 20), (43, 600, 20), (55, 622)] + thread(55, 732, 852, 6) + [(47, 862), (0, 862)]); by = [BIG * Pos(0, y * 583, 0) for y in (-1, 1)]
    K.add('bottom end stud M110', bg, 'steel_bright', by, fine=.7, **ROD); K.add('bottom end nut M110', ring_nut(110.4, 86, 88), 'steel_black', [q * Pos(0, 0, 650) * Rot(0, 0, 27 * i) for i, q in enumerate(by)], fine=.3, **ROD)
    lb = (box(82, 150, -30, 30, 0, 16) - cyl(87, -1, 20)) - cyl(9, -1, 20, 124); K.add('bottom end nut lock plate', lb, 'steel_turned', [q * Pos(0, 0, 650) * Rot(0, 0, a) for q in by for a in (0, 180)], **ROD); K.bolts([q * Pos(0, 0, 666) * Rot(0, 0, a) * Pos(124, 0, 0) for q in by for a in (0, 180)], 16, 16, False, 'cylinder', 'steel_bright', 'lock plate', 'con_rod')
    K.add('bottom cover dowel pin', rev([(0, -38), (13, -38), (15, -35), (15, 35), (13, 38), (0, 38)]), 'steel_ground', [BIG * Pos(s * 117, s * 583, 0) for s in (-1, 1)], **ROD); K.add('bottom cover lifting hole plug M24', plug(28, 24), 'steel_black', [BIG * OUTX(s * (BX - 4), y * 470, -400, s) for s in (-1, 1) for y in (-1, 1)], fast=True, **ROD)

# ------------------------------------------------------------------ guide plates, welded into the column (manual p194): each bay draws its half, from the edge at 491 to the middle of the girder at 840
def guides(K):
    Z0, Z1 = 1320., 4786.; zm = (Z0 + Z1) / 2; at = [Pos(0, 0, zm) * q for q in FOUR]
    g = xyp([(491, 712, 4), (752, 712, 2), (756, 716, 2), (802, 716, 2), (806, 712, 2), (840, 712), (840, 812), (491, 812, 10)], Z0 - zm, Z1 - zm)          # the strip beside the girder's middle is left 4 mm back: the shoes never run there
    K.add('guide plate', g, 'steel_ground', at, fine=1.2, **CY)
    foot = [Pos(0, 0, Z0), Pos(0, 0, Z0) * Rot(0, 0, 180)]; pts = [(717, 0), (717, 4), (798, 4), (809, -7), (809, -20), (805, -20), (805, -8.5), (796.4, 0)]; sc = [(x, 756) for x in (520, 620, 720, 815)]
    for s in (1, -1):
        K.add('guide drip lip', lift([(s * y, z) for y, z in pts], 495, 838), 'steel_painted_cream', [q * Pos(0, 0, -4.1) for q in foot], **CY); K.bolts([q * Pos(x, s * y, -4.1) * Rot(180, 0, 13 * x) for q in foot for x, y in sc], 10, 4, False, 'cylinder', 'steel_zinc', 'drip lip')

# ------------------------------------------------------------------ knee lever: brings the oil from the frame to the crosshead
def knee():
    ey, ez = E; d = math.hypot(ey - P[0], ez - P[1]); a = (R0 ** 2 - R1 ** 2 + d * d) / (2 * d); h = math.sqrt(R0 ** 2 - a * a); u, w = (ey - P[0]) / d, (ez - P[1]) / d; return P[0] + a * u + h * w, P[1] + a * w - h * u          # it buckles upwards
def arm(l, fork):
    """Forged arm with two bores, one for each oil: an eye at z = 0, at z = l an eye or a fork; the joints' axes along X."""
    e = lambda z: xcyl(57, -32, 32, 0, z); s = extrude(SlotOverall(74, 60, rotation=90), l - 40 - (100 if fork else 0)); s = Pos(0, 0, 40) * s if not fork else Pos(0, 0, 40) * s
    s = (s & box(-31, 31, -60, 60, 0, l)) + e(0)
    if fork: s = s + [xcyl(54, a, b, 0, l) + yzp([(-52, l), (52, l), (37, l - 122), (-37, l - 122)], a, b) for a, b in ((33.5, 51), (-51, -33.5))] + xzp([(-51, l - 96), (51, l - 96), (51, l - 118, 10), (30, l - 156), (-30, l - 156), (-51, l - 118, 10)], -36, 36)
    else: s = s + e(l)
    return s.cut(xcyl(33, -60, 60), xcyl(27 if fork else 33, -60, 60, 0, l), *[cyl(11, 26, l - (104 if fork else 26), 0, y) for y in (-17, 17)], *([bar((0, y, l - 108), (y * 2.5, y, l - 40), 6) for y in (-17, 17)] if fork else []))
def lever(K):
    k = knee(); p3, e3, k3 = (0, *P), (0, *E), (0, *k); lo, hi = dict(per='cylinder', move='lever_low'), dict(per='cylinder', move='lever_up'); X = (1, 0, 0); d = lambda a, b: tuple(Vector(*b) - Vector(*a)); fp, fe = frame(p3, d(p3, k3), X), frame(e3, d(e3, k3), X); fk, fk2 = fp * Pos(0, 0, R0), fe * Pos(0, 0, R1)
    K.add('lower knee lever', arm(R0, True), 'steel_forged', fp, fine=.4, **lo); K.add('upper knee lever', arm(R1, False), 'steel_forged', fe, fine=.4, **hi)
    # ---- joints: three seals keep the two oils apart, two bushes between them ride in the eyes
    bush, seal = xtube(27.1, 33, 5, 27), Rot(0, 90, 0) * tube(27.2, 33, -2, 2)
    for f, m in ((fp, lo), (fe, hi), (fk2, hi)): K.add('knee joint bush', bush, 'bronze', [f, f * Rot(0, 0, 180)], **m); K.add('knee joint seal', seal, 'rubber', [f * Pos(x, 0, 0) for x in (-29.5, 0, 29.5)], **m)
    pn = Rot(0, 90, 0) * (rev([(0, -61), (38, -61), (38, -51.2), (26.9, -51.2), (26.9, 51), (0, 51)]).cut(cyl(11, -45, -6), cyl(11, 6, 60), *[Pos(0, 0, z) * Rot(0, 90, a) * Cylinder(6, 60) for z in (-15, 15) for a in (0, 90)])); cap = Rot(0, 90, 0) * rev([(0, 51.2), (38, 51.2), (38, 58), (34, 61), (0, 61)])
    for i, (f, m) in enumerate(((frame(p3, (0, 0, 1), X), CY), (fk, lo), (frame(e3, (0, 0, 1), X), ROD))):
        K.add('knee joint pin', pn, 'steel_ground', f, **m); K.add('knee joint cap', cap, 'steel_turned', f, **m); K.add('joint cap screw M6', cap_bolt(6, 16), 'steel_black', [f * OUTX(s * 61, 32 * math.cos(a), 32 * math.sin(a), s) for s in (1, -1) for a in np.radians(np.array((45, 135, 225, 315)) + 17 * i)], fast=True, **m)
    # ---- connecting piece on the rod's exhaust side: crosshead oil at x = 0, piston oil at x = -88
    ck = [xcyl(54, a, b, 681, 69) + yzp([(630, -70), (684, -70), (735, 60), (735, 69), (627, 69)], a, b) for a, b in ((33.5, 51), (-51, -33.5))]
    cp = xzp(rect(-150, 150, -160, -6, 22), SY + 1.5, SY + 36) + ck[0] + ck[1] + yzp([(650, -150), (672, -150), (700, -40, 20), (684, -6), (650, -6)], -51, 51) + yzp([(650, -120), (680, -112), (684, -60), (650, -44)], -118, -40)
    cp = cp.cut(xcyl(27, -70, 70, 681, 69), ycyl(24, 600, 648, 0, -80), ycyl(24, 600, 648, -88, -80), bar((0, 644, -80), (42, 672, 10), 9), bar((42, 672, 6), (42, 681, 69), 6), bar((-88, 644, -80), (-42, 672, -20), 9), bar((-42, 672, -24), (-42, 681, 69), 6), *[ycyl(9, 600, 700, x, z) for x, z in PIECE], *[ycyl(13.5, SY + 36, 740, x, z) for x, z in PIECE])
    K.add('knee lever connecting piece', cp, 'steel_forged', XH, fine=.4, **ROD); K.add('connecting piece gasket', xzp(rect(-150, 150, -160, -6, 22), SY, SY + 1.5).cut(*[ycyl(24, 600, 648, x, -80) for x in (0, -88)], *[ycyl(9, 600, 700, x, z) for x, z in PIECE]), 'gasket', XH, **ROD)
    K.add('connecting piece screw M16', cap_bolt(16, 80), 'steel_black', [XH * OUTY(x, SY + 36, z) * Rot(0, 0, 17 * i) for i, (x, z) in enumerate(PIECE)], fast=True, **ROD); K.add('connecting piece dowel', cyl(8, -50, 0), 'steel_ground', [XH * OUTY(x, SY + 36.4, -139) for x in (-100, 100)], fast=True, **ROD)
    # ---- support on the inside of the column's wall, square to its slope: crosshead oil enters above, piston oil below
    f = frame(WALL, (0, -NW[0], -NW[1]), X); loc = f.inverse() * Pos(*p3); py, pz = loc.position.Y, loc.position.Z; up, dn = ((f.inverse() * Pos(0, WALL[1], z)).position.Y for z in (3030, 2832)); T0 = 24
    bk = plate(264, 384, T0, 22, [(x, y, 17.5) for x, y in SUPPORT]) + [xcyl(54, a, b, py, pz) + yzp([(py - 78, 6), (py + 62, 6), (py + 54, pz), (py - 54, pz)], a, b) for a, b in ((33.5, 51), (-51, -33.5))] + yzp([(dn - 40, 6), (py - 50, 6), (py - 50, 40, 12), (dn - 20, 40, 12)], -51, 51) + [box(s * 51, s * 74, py - 60 + i * 60, py - 44 + i * 60, 6, 42) for s in (1, -1) for i in (0, 1)]
    bk = bk.cut(xcyl(27, -80, 80, py, pz), cyl(36, -5, 15, 0, up), cyl(24, -5, 22, 0, dn), bar((0, up, 9), (42, py + 10, 14), 8), bar((42, py + 10, 9), (42, py, pz), 6), bar((0, dn, 16), (-42, py - 30, 22), 8), bar((-42, py - 30, 16), (-42, py, pz), 6))
    K.add('knee lever support', bk, 'cast_painted_cream', f * Pos(0, 0, 2), fine=.5, **CY); K.add('support gasket', plate(264, 384, 2, 22, [(0, up, 78), (0, dn, 52)] + [(x, y, 17.5) for x, y in SUPPORT]), 'gasket', f, **CY); K.bolts([f * Pos(x, y, 2 + T0) * Rot(0, 0, 11 * i * i) for i, (x, y) in enumerate(SUPPORT)], 16, 20, False, 'cylinder', 'steel_bright', 'knee lever support')
PIECE = [(-66, -27), (66, -27), (-128, -139), (0, -139), (128, -139)]
NW = (.98164, .19075); WALL = (0, 1492.7, 2931.); SUPPORT = [(x, y) for x in (-108, 108) for y in (-164, -56, 56, 164)]          # inner face of the exhaust side wall at the middle of the support

def build(K):
    crosshead(K); rod(K); guides(K); lever(K)

SHOTS = {
 'person': dict(eye=(-150, -1500, 2250), at=(20, 0, 2900), fov=62, ratio=1.2),
 'bay': dict(eye=(330, 1230, 2300), at=(-60, 0, 3050), fov=70, ratio=1.2),
 'close': dict(eye=(-330, -2300, 3650), at=(0, -200, 3850), fov=48, ratio=.8),
 'lever': dict(eye=(900, 3300, 3700), at=(0, 1000, 3650), fov=32, ratio=1.3),
 'levercut': dict(eye=(1500, 1900, 3900), at=(0, 1000, 3650), fov=36, ratio=1.2, cut=(0, 900, 380, 1600, 2500, 4800)),
 'foot': dict(eye=(-900, -2300, 2300), at=(0, 0, 1350), fov=34, ratio=.9),
 'cut': dict(eye=(-900, -3600, 4900), at=(0, 0, 3950), fov=30, ratio=.8, cut=(-900, 900, -900, 0, 3000, 5000)),
 'rodcut': dict(eye=(-1500, -2600, 4300), at=(0, 0, 2700), fov=26, ratio=.8, cut=(-900, 900, -900, 900, 2700, 5000)),
}
