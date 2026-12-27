"""Cylinder: bore-cooled liner, supporting ring, water guide jacket, anti-polishing ring, oil quills, cast jacket, piston rod gland.
OPS11 p174 to p179 (sections and the maker's part names), FD11 PDF 6, 7, 38, 64."""
from cad.lib import *
from build123d.topology import SkipClean
COMMON = 'v7'
FIX = dict(ride='fixed')
O = lambda G: (0, 0, G.z_joint)
OJ = lambda G: (0, 0, G.z_col)

@part('liner')
def liner(P, G, u):
    B, zj = G.B / 2, G.z_joint; z = lambda d: zj - d * u
    rc, ro, rl, zc = P('liner.collar_radius'), P('liner.outer_radius'), P('liner.lower_radius'), G.z_collar
    ah, at_ = P('liner.apr_height'), P('liner.apr_thickness'); st = P('liner.apr_step')
    p0, p1, zb = G.z_port0, G.z_port1, G.z_liner0
    zw = G.z_jacket1 - 30*u                                  # below here the liner is guided in the jacket bore
    nq = int(P('liner.oil_quills')); zq = zj - P('liner.quill_drop'); gw, gd, gr = P('liner.oil_groove_width'), P('liner.oil_groove_depth'), P('liner.oil_groove_rise')
    bands = [p0 - 40*u, p1 + 40*u, zq - 40*u, zq + gr + 40*u]       # the bore in bands, so that ports and holes do not draw long thin triangles up the whole mirror
    prof = [(B, zb + 14*u)] + [(B, z_) for z_ in bands] + [(B, zj - ah), (B + at_ - st, zj - ah), (B + at_ - st, zj), (B + 72*u, zj), (B + 74*u, zj + 3*u), (B + 104*u, zj + 3*u), (B + 106*u, zj), (rc - 34*u, zj, 6*u), (rc - 34*u, zj - 128*u, 8*u), (rc, zj - 128*u, 6*u),
            (rc, zc, 5*u), (rc - 82*u, zc, 4*u), (ro + 14*u, zc - 14*u, 40*u), (ro, zc - 150*u, 60*u), (ro, z(1010), 10*u), (ro + 9*u, z(1030), 10*u), (ro + 9*u, z(1290), 10*u), (ro - 8*u, z(1330), 10*u), (ro - 8*u, zw, 10*u), (ro - 5*u, zw - 40*u, 10*u),
            (ro - 5*u, p1 + 30*u, 10*u), (ro, p1 + 22*u), (ro, p0 - 30*u, 20*u), (rl, p0 - 150*u, 60*u), (rl, zb + 80*u, 10*u), (rl - 22*u, zb, 6*u), (B + 12*u, zb)]
    s = revp(prof)
    n, h, a = int(P('liner.ports')), P('liner.port_height'), P('liner.port_angle')
    w = 2 * math.pi * B / n * .56
    slot = extrude(Plane.YZ * SlotOverall(h, w, rotation=90), amount=260*u)                 # along +X, tall slot
    one = Pos(0, 0, (p0 + p1) / 2) * Pos(B + 40*u, 0, 0) * Rot(0, 0, a) * Pos(-110*u, 0, 0) * slot
    t = [Rot(0, 0, 360 / n * k) * one for k in range(n)]
    m, d = int(P('liner.cooling_bores')), P('liner.cooling_bore_diameter') / 2
    p, q = (652*u, 0, zc - 8*u), (516*u, 0, z(38))
    e = np.array(q) - np.array(p); e /= np.linalg.norm(e); tip = tuple(np.array(q) + e * 6*u)
    bore = rod(p, tip, d); out = rod((520*u, 0, z(46)), (rc, 0, z(78)), d * .8)
    t += [Rot(0, 0, 360 / m * (k + .5)) * x for k in range(m) for x in (bore, out)]
    t += [Rot(0, 0, 360 / nq * (k + .5)) * x for k in range(nq) for x in (xcyl(6*u, B - 5, B + 40*u, 0, zq), xcyl(18*u, B + 34*u, ro + 60*u, 0, zq))]
    # the zigzag that carries the oil round from quill to quill: slanted slabs, trimmed to the skin of the bore
    da = 180 / nq; run = 2 * B * math.sin(math.radians(da / 2)); sl = math.degrees(math.atan2(gr, run)); skin = tube(B - 20*u, B + gd, zq - 60*u, zq + gr + 60*u)
    for k in range(2 * nq): up_ = 1 if k % 2 else -1; t.append(skin & Rot(0, 0, da * (k + .5)) * Pos(B, 0, zq + gr / 2) * Rot(up_ * sl, 0, 0) * Box(40*u, math.hypot(run, gr) + gw * .8, gw))
    with SkipClean(): s = s.cut(*t)                          # keeps the bands of the bore apart
    fin = {'groove': lambda f: B + .2 < crad(f) < B + gd + .5 or (not is_cyl(f) and B - 1 < rad(f) < B + gd + 1 and zq - 30*u < at(f)[2] < zq + gr + 30*u), 'bore': cyl_r(B), 'port': lambda f: p0 - 1 < at(f)[2] < p1 + 1 and rad(f) > B - 10*u and abs(crad(f) - ro) > 1, 'collar': lambda f: at(f)[2] > zc - 1}
    return Part('liner', s, fin, 'outside', O(G), 'grey cast iron with hard phase, bore plateau honed', FIX)

@part('anti_polishing_ring')
def anti_polishing_ring(P, G, u):
    B, zj, ah = G.B / 2, G.z_joint, P('liner.apr_height'); st, t = P('liner.apr_step'), P('liner.apr_thickness')
    s = revp([(B - st, zj - ah + .5), (B - st, zj - 1), (B - st + t - .2, zj - 1), (B - st + t - .2, zj - ah + .5)])
    s = s.cut(tube(B - st - 5, B - st + 1.2*u, zj - ah + 55*u, zj - 55*u))                 # relief that leaves two scraping edges
    return Part('anti_polishing_ring', s, {'edge': cyl_r(B - st, .3)}, 'hot', O(G), 'heat resisting alloy steel', FIX)

@part('support_ring')
def support_ring(P, G, u):
    ri, ro, zj, zc = P('support_ring.inner_radius'), P('support_ring.outer_radius'), G.z_joint, G.z_collar; z = lambda d: zj - d * u; z0 = G.z_jacket1; ro2 = P('liner.outer_radius')
    s = revp([(ri, z0 + 4*u), (ri, z(1370)), (ro2 + 1, z(1355)), (ro2 + 1, z(1310)), (ri, z(1295)), (ri, zc, 26*u), (ro + 48*u, zc, 6*u), (ro + 48*u, zc - 72*u, 8*u), (ro, zc - 78*u, 10*u), (ro, z0 + 130*u, 8*u), (ro + 58*u, z0 + 116*u, 10*u), (ro + 58*u, z0 + 14*u, 6*u), (ro, z0 + 8*u), (ro, z0)])
    s = s & cyl(ro + 200*u, z0, zc)
    t = [xcyl(58*u, ri - 40*u, ro + 80*u, 0, z(985))]
    t = [Rot(0, 0, 90) * t[0], Rot(0, 0, 90) * xcyl(16*u, ri - 40*u, ro + 80*u, 90*u, z(1330))]
    nq = int(P('liner.oil_quills')); zq = zj - P('liner.quill_drop')
    t += [Rot(0, 0, 360 / nq * (k + .5)) * xcyl(44*u, ro2 - 5, ro + 90*u, 0, zq) for k in range(nq)]
    t += [Rot(0, 0, a) * cyl(17*u, z0 - 5, z0 + 200*u, ro + 34*u, 0) for a in (30, 150, 270)]
    s = s.cut(*t)
    sc = [Rot(0, 0, a) * (cyl(14*u, z0 - 60*u, z0 + 130*u, ro + 34*u, 0) + hexnut(42*u, z0 + 116*u, z0 + 140*u, ro + 34*u, 0)) for a in (30, 150, 270)]
    return Part('support_ring', Compound([s] + sc), {'water': cyl_r(ri), 'seat': lambda f: is_plane(f) and (abs(at(f)[2] - zc) < .5 or abs(at(f)[2] - z0) < .5)}, 'cast', O(G), 'nodular cast iron', FIX)

@part('water_guide')
def water_guide(P, G, u):
    zj = G.z_joint; ro, a, b, rc = P('water_guide.outer_radius'), P('water_guide.above_joint'), P('water_guide.below_joint'), P('liner.collar_radius') - 34*u
    s = revp([(rc + 1, zj - 18*u), (rc + 1, zj + 18*u), (rc + 40*u, zj + 18*u, 8*u), (rc + 40*u, zj + a - 26*u, 8*u), (rc + 2*u, zj + a - 26*u), (rc + 2*u, zj + a), (ro - 60*u, zj + a), (ro - 60*u, zj + a - 40*u, 30*u), (ro, zj + 40*u, 30*u), (ro, zj - b, 10*u), (rc + 34*u + 2*u, zj - b), (rc + 36*u, zj - 60*u), (rc + 40*u, zj - 18*u, 8*u)])
    s = s.cut(*[Rot(0, 0, 22.5 * k + 11.25) * cyl(17*u, zj - b - 5, zj + 30*u, rc + 62*u, 0) for k in range(16)],
              *[Rot(0, 0, q * 90 + a) * cyl(P('cover.stud_diameter') / 2 + 7*u, zj - b - 5, zj + a_ + 5, P('cover.stud_circle_radius'), 0) for q in range(4) for a in (P('cover.stud_angle'), 90 - P('cover.stud_angle')) for a_ in (P('water_guide.above_joint'),)])          # scalloped where the cover studs pass
    return Part('water_guide', s, {}, 'cast', O(G), 'cast iron', FIX)

@part('lube_quill')
def lube_quill(P, G, u):
    n = int(P('liner.oil_quills')); B, zq, ro = G.B / 2, G.z_joint - P('liner.quill_drop'), P('support_ring.outer_radius')
    one = revp([(0, -B - 24*u), (4*u, -B - 24*u), (5*u, -B - 60*u), (16*u, -B - 66*u), (16*u, -ro + 60*u), (40*u, -ro + 58*u), (40*u, -ro - 14*u, 4*u), (24*u, -ro - 14*u), (24*u, -ro - 60*u, 5*u), (10*u, -ro - 66*u), (10*u, -ro - 90*u), (0, -ro - 90*u)])
    one = Rot(0, -90, 0) * mirror(one, Plane.XY); one = Pos(0, 0, zq) * one
    c = one.center(CenterOf.BOUNDING_BOX)
    if c.X < 0: one = Rot(0, 0, 180) * one
    return Part('lube_quill', Compound([Rot(0, 0, 360 / n * (k + .5)) * one for k in range(n)]), {}, 'machined', O(G), 'stainless steel body, steel nozzle', FIX)

@part('cylinder_jacket')
def cylinder_jacket(P, G, u):
    z0, z1, hy, hx = G.z_col, G.z_jacket1, P('jacket.half_width'), G.p / 2 - 1.5*u; z = lambda d: z1 - d * u
    rb, rl = P('liner.outer_radius') + 1.5*u, P('liner.lower_radius'); rg = P('gland.housing_radius') + 1
    s = xyp(rect(-hx, hx, -hy, hy, 18*u), z0, z1)
    wall = 62*u; zg = z0 + P('gland.top') - 158.9*u            # the gland flange sits here
    # scavenge space below the piston: a cone under the liner seat, then a box with round corners
    ztop, zcone, zfl = z(395), min(z(1140), G.z_port0 - 120*u), z0 + 168*u
    cone = revp([(0, ztop), (rb + 36*u, ztop, 14*u), (1000*u, zcone, 90*u), (1300*u, zcone - 200*u), (1300*u, zfl), (0, zfl)])
    cav = cone & xyp(rect(-hx + wall, hx - wall, -960*u, 960*u, 170*u), zfl, ztop + 5)
    t = [cav, cyl(rb, z(400), z1 + 5), revp([(0, z1 + 5), (rb + 40*u, z1 + 5), (rb + 40*u, z1), (rb, z(165)), (0, z(165))])]
    # openings to the receiver on the exhaust side, doors on the fuel side
    zo0, zo1 = zfl + 70*u, zcone - 60*u
    t += [xzp(rect(-560*u, 560*u, zo0, zo1, 130*u), 900*u, hy + 5), xzp(rect(-560*u, -30*u, zo0, zo1, 90*u), -hy - 5, -900*u), xzp(rect(30*u, 560*u, zo0, zo1, 90*u), -hy - 5, -900*u)]
    # cored pockets between the top plate, the tie rod posts and the middle flange
    zp1, zp0, zm = z(180), zcone + 160*u, z(600); yp = 1022*u
    for sy in (-1, 1):
        for pts in ([(sy * (hy + 5), zm + 30*u), (sy * (hy + 5), zp1), (sy * 872*u, zp1, 50*u), (sy * 872*u, zm + 30*u, 50*u)], [(sy * (hy + 5), zp0), (sy * (hy + 5), zm - 30*u), (sy * 885*u, zm - 30*u, 40*u), (sy * yp, zp0, 40*u)]):
            t.append(yzp(pts, -600*u, 600*u))
    # tie rods pass in half bores at the joints between jackets
    rt, yt = P('tie_rod.bore') / 2, P('tie_rod.y')
    t += [cyl(rt, z0 - 5, z1 + 5, sx * G.p / 2, sy * yt) for sx in (-1, 1) for sy in (-1, 1)]
    # diaphragm seat for the gland, leak drain to the fuel side, ribs under the floor
    t += [cyl(rg, z0 - 5, zg + 5), rod((0, -300*u, z0 + 108*u), (0, -hy - 20*u, z0 + 66*u), 34*u)]
    t += [Rot(0, 0, k * 90 + a) * cyl(10*u, zg - 80*u, zg + 5, 371*u, 0) for k in (-1, 1) for a in (-50, 50)]          # tapped M20 for the gland box
    t += [Rot(0, 0, a) * cyl(14.2*u, z1 - 64*u, z1 + 5, P('support_ring.outer_radius') + 34*u, 0) for a in (30, 150, 270)]          # and M28 for the supporting ring
    t += [xyp(rect(-hx + wall, hx - wall, sy * 520*u, sy * 930*u, 60*u) if sy > 0 else rect(-hx + wall, hx - wall, -930*u, -520*u, 60*u), z0 - 5, z0 + 78*u) for sy in (1,)]
    rs, ang = P('cover.stud_circle_radius'), P('cover.stud_angle')
    studs = [q * 90 + a for q in range(4) for a in (ang, 90 - ang)]
    t += [Rot(0, 0, a) * cyl(41*u, z1 - 250*u, z1 + 5, rs, 0) for a in studs]
    t += [cyl(22*u, z0 - 5, z0 + 400*u, x * u, sy * (hy - 48*u)) for x in (-700, -420, -140, 140, 420, 700) for sy in (-1, 1)] if False else []
    boss = [Rot(0, 0, a) * cyl(78*u, z(395), z(170), rs, 0) for a in studs]
    s = s.fuse(revp([(rg - 2, z0), (rg - 2, zg), (rg + 92*u, zg, 10*u), (rg + 92*u, z0)])).cut(*t)
    fin = {'machined': lambda f: is_plane(f) and (abs(at(f)[2] - z0) < .5 or abs(at(f)[2] - z1) < .5 or abs(abs(at(f)[0]) - hx) < .5) or abs(crad(f) - rb) < .5 or abs(crad(f) - rg) < .5,
           'painted': lambda f: abs(abs(at(f)[1]) - hy) < 1 or abs(at(f)[1]) > 865*u and at(f)[2] > zcone,
           'inside': lambda f: at(f)[2] < z(390) and at(f)[2] > zfl - 1}
    return Part('cylinder_jacket', s, fin, 'cast', OJ(G), 'grey cast iron EN-GJL-250', FIX)

@part('gland_box')
def gland_box(P, G, u):
    r = P('piston.rod_diameter') / 2; z0 = G.z_col + P('gland.bottom'); H = P('gland.top') - P('gland.bottom'); z = lambda px: G.z_col + P('gland.top') - (px - 143) * .76 * u     # heights read in pixels off OPS11 p179
    rh, rf, rp, rc = P('gland.housing_radius'), P('gland.flange_radius'), P('gland.pin_radius'), 371*u
    HOLD = [s * 90 + a for s in (-1, 1) for a in (-50, 50)]          # four bolts M20 hold it down, 50 degrees from the joint
    grooves = [(180, 217), (233, 268), (284, 319), (335, 378), (393, 476), (491, 575)]
    pts = [(r + 1.5*u, z(158)), (r + 58*u, z(168), 8*u), (r + 60*u, z(285), 6*u), (rf - 61*u, z(285), 4*u), (rf - 61*u, z(298)), (rf, z(298), 3*u), (rf, z(352)), (rh, z(352)), (rh, z(392), 3*u), (r + 112*u, z(392), 30*u), (r + 68*u, z(420), 12*u), (r + 68*u, z(545), 24*u), (r + 100*u, z(569), 16*u), (rh, z(575), 3*u), (rh, z(632)), (rh - 14*u, z(632)), (rh - 26*u, z(596), 8*u), (r + 66*u, z(588), 14*u), (r + 60*u, z(642)), (r + 1.5*u, z(642)),
           (r + 1.5*u, z(628)), (r + 42*u, z(628)), (r + 42*u, z(592)), (r + 1.5*u, z(592))]
    for a, b in reversed(grooves): pts += [(r + 1.5*u, z(b)), (r + 44*u, z(b)), (r + 44*u, z(a)), (r + 1.5*u, z(a))]
    s = revp(pts)
    s = s.cut(*[Rot(0, 0, 45 * k) * rod(((r + 30*u), 0, z(200)), (r + 90*u, 0, z(214)), 7*u) for k in range(8)], *[Rot(0, 0, a) * cyl(11*u, z(360), z(280), rc, 0) for a in HOLD])
    # two halves meet in the plane across the shaft. Six bolts M20 and two dowels hold them together: one bolt in the flange, two in the neutral space, both sides
    JOINT = [(369*u, z(324)), (279*u, z(398)), (279*u, z(530))]; zd = z(432); lugs = [box(-40*u, 40*u, *sorted((sy * (r + 60*u), sy * 316*u)), z(560), z(385)) for sy in (-1, 1)]
    s = s.fuse(*lugs).cut(*[xcyl(11*u, -90*u, 90*u, sy * y, h) for sy in (-1, 1) for y, h in JOINT], *[xcyl(8*u, -30*u, 30*u, sy * 279*u, zd) for sy in (-1, 1)],
              *[box(-90*u, -40*u, sy * 369*u - 21*u, sy * 369*u + 21*u, z(350), z(285)) for sy in (-1, 1)], *[box(40*u, 90*u, sy * 369*u - 21*u, sy * 369*u + 21*u, z(350), z(285)) for sy in (-1, 1)],
              *[Pos(0, 0, z(298)) * Rot(0, 45, 0) * box(-3*u, 3*u, -rf - 5, rf + 5, -3*u, 3*u)], *[cyl(8*u, z(360), z(280), rc * math.cos(math.radians(a)), rc * math.sin(math.radians(a))) for a in (62.6, 117.4, 242.6, 297.4)])
    halves = [q for sx in (-1, 1) for q in solids(s & box(0, sx * 500*u, -500*u, 500*u, z(660), z(120)))]
    tie = [Pos(0, sy * y, h) * Rot(0, 90, 0) * (cyl(10*u, -56*u, 40*u) + hexnut(30*u, 40*u, 53*u) + hexnut(30*u, -56*u, -40*u)) for sy in (-1, 1) for y, h in JOINT] + [xcyl(8*u, -30*u, 30*u, sy * 279*u, zd) for sy in (-1, 1)]
    nyl = [Rot(0, 0, a) * (xcyl(11*u, rf - 12*u, rp - 8*u, 0, z(323)).fuse(Pos(0, 0, z(323)) * Rot(0, 90, 0) * revp([(0, rp - 8*u), (11*u, rp - 8*u), (6*u, rp), (0, rp)]))) for a in HOLD]
    s = Compound(halves + tie)
    skirt = (tube(r + 62*u, r + 70*u, G.z_col - 90*u, z(640)) & box(-900*u, 0, -900*u, 900*u, G.z_col - 95*u, z(600)))
    rings, spr = [], []
    def ring(a, b, seg, grp):
        w = revp([(r + .3, z(b)), (r + 22*u, z(b)), (r + 22*u, z(a)), (r + .3, z(a))])
        w = w.cut(*[Rot(0, 0, 120 * k + 40 * grp) * box(0, r + 60*u, -1.2*u, 1.2*u, z(b) - 1, z(a) + 1) for k in range(3)])
        rings.append(w); n = 1 if b - a < 24 else 2
        spr.extend(Pos(0, 0, z(a + (b - a) * (j + .5) / n)) * Torus(r + 28*u, 4.4*u) for j in range(n))
    for k, (a, b) in enumerate([(143, 171), (182, 215), (235, 267), (286, 318), (337, 377), (395, 434), (435, 475), (493, 532), (533, 573), (594, 646)]): ring(a, b, 3, k)
    bolts = [Rot(0, 0, a) * (cyl(10*u, z(400), z(298), rc, 0) + hexnut(30*u, z(298), z(281), rc, 0)) for a in HOLD]
    fin = {'bolt': lambda f: any(abs(crad(f) - q) < .05 for q in (10*u,)) or f.area < 2.2e3*u*u and is_plane(f) and rad(f) > r + 60*u, 'bronze': lambda f: (crad(f) > 0 or is_plane(f)) and max(math.hypot(v.X, v.Y) for v in f.vertices()) < r + 24*u, 'spring': lambda f: f.geom_type == GeomType.TORUS and f.area > 2e4*u*u and f.area < 6.5e4*u*u}
    return Part('gland_box', Compound([s, skirt] + rings + spr + bolts + nyl), fin, 'machined', OJ(G), 'cast iron housing in two halves, bronze scraper and sealing segments', FIX)
