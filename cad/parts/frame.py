"""Bedplate, main bearings, tie rods and the double-walled A columns, with what a person meets inside: guides, rungs, doors with dogs, oil levers and pipes.
FD11 PDF 6, 7, 8 (bedplate), p9 (main bearing), p16 and p38 (doors), OPS11 p167, p193. Written about the bearing centre (x = 0) or the bay centre."""
from cad.lib import *
COMMON = 'v17'
FIX = dict(ride='fixed')
NB = lambda G: len(G.bearings()); NC = lambda G: G.n
def rung(P, u, x, y, z, s, w=None):
    """Bent bar rung standing 70 mm off a plate at x, on side s of it."""
    w = (w or P('column.rung_width')) / 2; r = 12*u; d = 72*u
    return Pos(x, y, z) * pipe([(-s * 2, -w, 26*u), (s * d * .8, -w, 0), (s * d, -w + 18*u, 0), (s * d, w - 18*u, 0), (s * d * .8, w, 0), (-s * 2, w, 26*u)], r)

@part('bedplate_girder', 'engine', NB)
def bedplate_girder(P, G, u):
    zb, zf = G.z_bed, G.z_foot; r = P('bearing.saddle_bore') / 2; hy, ys, yo = P('bedplate.girder_half'), P('bedplate.side_y') + G.dR, P('bedplate_width') / 2 + G.dR; w = P('bearing.cover_length') / 2; tp = P('bedplate.plate'); yt = P('tie_rod.y')
    s = yzp([(-hy, zf, 20*u), (-hy, zb, 6*u), (-r, zb, 4*u), (-r, 0), (r, 0), (r, zb, 4*u), (hy, zb, 6*u), (hy, zf, 20*u)], -w, w) - xcyl(r, -w - 5, w + 5)
    t = []
    for sx in (-1, 1):
        a, b = (sx * w, sx * (w - 128*u)); x0, x1 = min(a, b) - (5 if sx < 0 else 0), max(a, b) + (5 if sx > 0 else 0)
        rim = xcyl(676*u, x0 - 1, x1 + 1)
        for sy in (-1, 1):
            out = yzp([(sy * 70*u, zf + 130*u, 60*u), (sy * 740*u, zf + 130*u, 60*u), (sy * 740*u, -120*u, 60*u), (sy * 560*u, -420*u, 200*u), (sy * 70*u, -720*u, 40*u)], x0, x1)
            t.append(out - rim)
            t.append(yzp([(sy * 780*u, -200*u, 50*u), (sy * 780*u, zb - 95*u, 50*u), (sy * 690*u, zb - 95*u, 50*u), (sy * 690*u, -40*u, 60*u)], x0 if sx < 0 else x0 + 40*u, x1 - 40*u if sx < 0 else x1) - rim)
    s = s.cut(*t, *[cyl(P('tie_rod.bore') / 2, zf - 5, zb + 5, 0, sy * yt) for sy in (-1, 1)], *[cyl(36*u, 90*u, zb + 5, sx * P('bearing.stud_x'), sy * P('bearing.stud_y')) for sx in (-1, 1) for sy in (-1, 1)], cyl(38*u, zf - 5, -r + 5, 0, 0))
    wing = []
    for sy in (-1, 1):
        for sx in (-1, 1):
            x = sx * 130*u; pl = box(x - tp/2, x + tp/2, sy * (hy - 4), sy * (yo - 14*u), zf + 20*u, zb - 20*u)
            wing.append(pl.cut(box(x - tp, x + tp, sy * (ys + 60*u), sy * (yo - 60*u), zf + 90*u, zf + 440*u)))
        wing += [box(-w, w, sy * (hy - 6), sy * yo, zb - 53*u, zb - .2), box(-w, w, sy * (hy - 6), sy * yo, zf, zf + 42*u), box(-110*u, 110*u, sy * (ys - 20*u), sy * (ys + 20*u), zf + 42*u, zb - 53*u)]
    s = s.fuse(*wing)
    weld = [yzp([(sy * (hy + 1), zf + 60*u), (sy * (hy + 14*u), zf + 60*u), (sy * (hy + 1), zf + 60*u + 1)], -1, 1) for sy in ()]
    beads = [rod((sx * (130*u + tp/2 * sb), sy * (hy + 2), zf + 45*u), (sx * (130*u + tp/2 * sb), sy * (hy + 2), zb - 56*u), 9*u) for sx in (-1, 1) for sb in (-1, 1) for sy in (-1, 1)]
    pr = P('column.rung_pitch'); zs = [146*u - pr * i * 1.05 for i in range(5) if 146*u - pr * i * 1.05 > zf + 150*u]
    rg = [rung(P, u, sx * (130*u + tp/2), sy * 1543*u, z, sx) for sx in (-1, 1) for sy in (-1, 1) for z in zs]
    fin = {'saddle': cyl_r(r), 'machined': lambda f: is_plane(f) and (abs(at(f)[2] - zb) < .5 or abs(at(f)[2] - zf) < .5), 'plate': lambda f: abs(at(f)[1]) > hy - 1 and rad(f) > 0 and not crad(f), 'rung': lambda f: crad(f) and abs(crad(f) - 12*u) < .5, 'weld': lambda f: crad(f) and abs(crad(f) - 9*u) < .3}
    return Part('bedplate_girder', Compound([s] + beads + rg), fin, 'cast', material='cast steel bearing girder GS-20Mn5 class, welded plate wings S275', extras=FIX, group='engine')

@part('bedplate_side', 'engine', NC)
def bedplate_side(P, G, u):
    hb = G.p / 2 - P('bearing.cover_length') / 2; zb, zf, ys, yo = G.z_bed, G.z_foot, P('bedplate.side_y') + G.dR, P('bedplate_width') / 2 + G.dR; yp = P('bedplate.pan_top_half') + G.dR; a, b, h = P('bedplate.foot_top_plate'), P('bedplate.foot_base_plate'), P('bedplate.foot_height'); out = []
    for s in (-1, 1):
        q = [box(-hb, hb, s * (ys - 20*u), s * (ys + 20*u), zf + b - 1, zb - 52*u), box(-hb, hb, s * min(G.R + P('con_rod.big_end_radius') + 30*u, ys - 24*u), s * yo, zb - 53*u, zb), box(-hb, hb, s * yp, s * yo, zf, zf + b),
             box(-hb, hb, s * (ys + 18*u), s * yo, zf + h - a, zf + h), xzp(rect(-hb, hb, zf + b - 1, zf + h - a + 1), s * (yo - 34*u) - 12*u, s * (yo - 34*u) + 12*u)]
        w = q[0].fuse(*q[1:]); d = 36*u; n = 4
        xs = [-hb + 2 * hb * (i + .5) / n for i in range(n)]
        w = w.cut(*[cyl(d, zf - 5, zf + h + 5, x, s * (2150*u + G.dR)) for x in xs], *[xzp([(x - 95*u, zf + b, 0), (x + 95*u, zf + b, 0), (x + 95*u, zf + 300*u, 90*u), (x - 95*u, zf + 300*u, 90*u)], s * (yo - 60*u) if s > 0 else -yo - 20*u, yo + 20*u if s > 0 else -(yo - 60*u)) for x in xs])
        out.append(w)
        out += [cyl(33*u, zf - 60*u, zf + h + 95*u, x, s * (2150*u + G.dR)) for x in xs[::2]] + [hexnut(100*u, zf + h, zf + h + 56*u, x, s * (2150*u + G.dR)) for x in xs[::2]]
        out.append(rod((-hb, s * (ys - 20*u), zb - 56*u), (hb, s * (ys - 20*u), zb - 56*u), 8*u)); out.append(rod((-hb, s * (ys - 20*u), zf + b), (hb, s * (ys - 20*u), zf + b), 9*u))
    return Part('bedplate_side', Compound(out), {'machined': lambda f: is_plane(f) and (abs(at(f)[2] - zb) < .5 or abs(at(f)[2] - zf) < .5), 'weld': lambda f: crad(f) and (abs(crad(f) - 8*u) < .3 or abs(crad(f) - 9*u) < .3), 'painted': lambda f: abs(at(f)[1]) > ys + 10*u}, 'plate', material='steel plate S275, welded', extras=FIX, group='engine')

@part('bedplate_pan', 'engine', NC)
def bedplate_pan(P, G, u):
    a, b, zf, zp, t = P('bedplate.pan_top_half') + G.dR, P('bedplate.pan_bottom_half') + G.dR, G.z_foot, G.z_pan, 14*u; h = G.p / 2
    o = [(-a, zf, 0), (-b, zp, 60*u), (b, zp, 60*u), (a, zf, 0)]; i = [(a - t*1.15, zf + 1, 0), (b - t*.6, zp + t, 48*u), (-b + t*.6, zp + t, 48*u), (-a + t*1.15, zf + 1, 0)]
    s = yzp(o, -h, h) - yzp(i, -h - 5, h + 5)
    rib = [yzp([(-b + 30*u, zp + t - 1), (b - 30*u, zp + t - 1), (b - 30*u, zp + t + 90*u), (-b + 30*u, zp + t + 90*u)], x - 7*u, x + 7*u).cut(*[xcyl(26*u, x - 20*u, x + 20*u, y * u, zp + t + 30*u) for y in (-700, -350, 0, 350, 700)]) for x in (-h * .5, h * .5)]
    grate = [box(-300*u, 300*u, y * u - 4*u, y * u + 4*u, zp + 110*u, zp + 140*u) for y in range(-560, -160, 40)]
    pipe_ = xcyl(75*u, -h, h, 860*u, zp + 230*u)
    feed = [pipe([(h - 1, 860*u, zp + 230*u), (h - 1, 300*u, zp + 230*u)], 30*u)]
    return Part('bedplate_pan', Compound([s.fuse(*rib)] + grate + [pipe_]), {'pipe': lambda f: crad(f) and abs(crad(f) - 75*u) < 1}, 'plate', material='steel plate S275, oil tight welds', extras=FIX, group='engine')

@part('main_bearing_cap', 'engine', NB)
def main_bearing_cap(P, G, u):
    rj, r, w, zt, zs = P('main_journal_diameter') / 2, P('bearing.saddle_bore') / 2, P('bearing.cover_length') / 2, P('bearing.cover_top'), G.z_bed + P('bearing.cover_seat'); ys = P('bearing.stud_y')
    h = [(0, zt), (126*u, zt, 6*u), (126*u, zt - 22*u, 14*u), (330*u, zt - 62*u, 300*u), (512*u, zs, 6*u), (ys + 74*u, zs, 8*u), (ys + 74*u, zs - 158*u, 8*u), (522*u, zs - 170*u, 60*u), (500*u, G.z_bed + 60*u, 110*u), (r - .3*u, G.z_bed - 12*u, 20*u), (r - .3*u, 1.0*u)]
    pts = h[1:] + [(-p[0], *p[1:]) for p in reversed(h[1:])]
    s = yzp(pts, -w, w)
    t = [Pos(0, 0, P('bearing.clearance_main_max')) * xcyl(rj, -w - 5, w + 5)] + [cyl(38*u, zs - 170*u, zs + 5, sx * P('bearing.stud_x'), sy * ys) for sx in (-1, 1) for sy in (-1, 1)]
    k = [(-430*u, 690*u, 90*u), (-300*u, 800*u, 200*u), (0, 846*u, 700*u), (300*u, 800*u, 200*u), (430*u, 690*u, 90*u), (330*u, 520*u, 70*u), (0, 600*u, 500*u), (-330*u, 520*u, 70*u)]
    t += [yzp(k, a, b) for a, b in ((-w - 5, -w + 158*u), (w - 158*u, w + 5))] + [cyl(11*u, zt - 70*u, zt + 5, x * u, 0) for x in (-80, 0, 80)]
    return Part('main_bearing_cap', s.cut(*t), {'white_metal': cyl_r(rj)}, 'cast', material='cast steel GS-20Mn5 class, white metal lined', extras=FIX, group='engine')

@part('main_bearing_shell', 'engine', NB)
def main_bearing_shell(P, G, u):
    rj, r, w = P('main_journal_diameter') / 2 + .01, P('bearing.saddle_bore') / 2 - .01, P('main_bearing_shell_width') / 2
    b = box(-w - 5, w + 5, -r - 5, r + 5, -r - 5, 0); back = (xcyl(r, -w, w) - xcyl(rj + 3*u, -w - 5, w + 5)) & b; lin = (xcyl(rj + 3*u, -w, w) - xcyl(rj, -w - 5, w + 5)) & b
    g = [Rot(a, 0, 0) * box(-60*u, 60*u, -14*u, 14*u, -rj - 6*u, -rj + 20*u) for a in (-86, 86)]
    return Part('main_bearing_shell', Compound([back.cut(*g), lin.cut(*g)]), {'white_metal': cyl_r(rj)}, 'machined', material='steel back, white metal', extras=FIX, group='engine')

@part('main_bearing_stud', 'engine', NB)
def main_bearing_stud(P, G, u):
    zs = G.z_bed + P('bearing.cover_seat')
    b = revp([(0, 99*u), (24*u, 99*u), (32*u, 118*u), (32*u, 225*u), (21*u, 300*u, 20*u), (21*u, zs - 90*u, 20*u), *threaded(32*u, zs - 40*u, zs + 126*u, 6*u), (26*u, zs + 132*u), (0, zs + 132*u)]); n = jacknut(64*u, 32*u, zs, zs + 62*u)
    return Part('main_bearing_stud', Compound([Pos(sx * P('bearing.stud_x'), sy * P('bearing.stud_y'), 0) * q for sx in (-1, 1) for sy in (-1, 1) for q in (b, n)]), {}, 'machined', material='34CrNiMo6 class elastic stud', extras=FIX, group='engine')

def tie_ends(P, G): return G.z_foot - 40 * P.kbs - P('tie_rod.nut_height') - 40 * P.kbs, G.z_jacket1 + P('tie_rod.top_above_jacket')
@part('tie_rod', 'engine', NB)
def tie_rod(P, G, u):
    d, th, y, hn = P('tie_rod.diameter') / 2, P('tie_rod.thread_diameter') / 2, P('tie_rod.y'), P('tie_rod.nut_height'); z0, z1 = tie_ends(P, G); zn0, zn1 = G.z_foot - 40*u, G.z_jacket1 + 50*u
    b = revp([(0, z0), (th - 12*u, z0), (th, z0 + 14*u), (th, zn0 + 60*u), (d - 2*u, zn0 + 66*u), (d - 2*u, zn1 - 66*u), (th, zn1 - 60*u), (th, z1 - 14*u), (th - 12*u, z1), (0, z1)])
    n1 = roundnut(125*u, zn1, zn1 + hn) - cyl(th + .2, zn1 - 5, zn1 + 900*u); n1 = n1.cut(*[Rot(0, 0, 60 * k) * xcyl(10*u, 100*u, 140*u, 0, zn1 + 95*u) for k in range(6)])
    n0 = roundnut(125*u, zn0 - hn, zn0) - cyl(th + .2, zn0 - 900*u, zn0 + 5)
    f1, f0 = tube(P('tie_rod.bore') / 2, 185*u, G.z_jacket1, zn1), tube(P('tie_rod.bore') / 2, 185*u, zn0, G.z_foot)
    bush = tube(d + 2*u, P('tie_rod.bore') / 2 - 1*u, G.z_col - 120*u, G.z_col + 120*u)
    return Part('tie_rod', Compound([Pos(0, s * y, 0) * q for s in (-1, 1) for q in (b, n1, n0, f1, f0, bush)]), {'thread': lambda f: abs(crad(f) - th) < .1, 'shank': lambda f: abs(crad(f) - d + 2*u) < .1}, 'machined', material='42CrMo4 class, rolled M140x6 threads', extras=FIX, group='engine')

def col(P, G):
    yb, yt = (P('column.base_half_width') + G.dR), P('column.top_half_width'); zb, zt = G.z_bed, G.z_col; y = lambda z: yb + (yt - yb) * (z - zb) / (zt - zb)
    return yb, yt, zb, zt, y, P('crosshead.guide_half_width') + P('crosshead.guide_clearance') / 2 * 0, P('column.guide_plate_thickness')

def web_sweep(P, G, xb):
    """Radius the crank web sweeps at a station xb from the bearing centre (the web's outer face is bevelled)."""
    u = G.u; x0 = P('crank.pin_length') / 2; x1 = x0 + P('crank.web_thickness'); zr = min(P('crank.relief_bottom'), G.R - P('crankpin_diameter') / 2 * .2); x = G.p / 2 - xb
    zt = G.R + P('crank.web_top_above_pin') - 30*u; z = zt if x <= x0 + 62*u else zr + (x1 - x) / (x1 - x0 - 62*u) * (zt - zr)
    w0, w1 = P('crank.web_width') / 2, P('crank.web_width_at_pin') / 2 + 6*u; w = w1 + (w0 - w1) * min(max((G.R - 20*u - z) / (G.R - 210*u), 0), 1)
    return math.hypot(z, w)
def guide_low(P, G):
    """Lower end of the guides: where FD11 draws it, or higher if the web would touch."""
    r, yg = web_sweep(P, G, P('column.guide_plate_x')), P('crosshead.guide_half_width'); return max(P('column.guide_bottom_z'), math.sqrt(max(r * r - yg * yg, 0)) + 45*G.u)

@part('column_frame', 'engine', NB)
def column_frame(P, G, u):
    yb, yt, zb, zt, y, yg, tg = col(P, G); xw, tw = P('column.wall_x'), P('column.wall_thickness'); gx = P('column.guide_plate_x'); zg = guide_low(P, G); yc = max(math.sqrt(max(web_sweep(P, G, xb_) ** 2 - z_ * z_, 0)) for xb_, z_ in ((P('column.wall_x') + 90*u, G.z_bed), (P('column.wall_x') + 13*u, G.z_bed))) + 30*u
    yi = yg + tg; ct = P('column.centre_wall') / 2; zl = zb + 420*u; yl = 905*u
    legs, rg, bead = [], [], []; reach = web_sweep(P, G, xw + 95*u) + 25*u; free = lambda y_, z_: math.hypot(y_, z_) > reach          # no rung where a long crank sweeps
    for s in (-1, 1):
        for sx in (-1, 1):
            x = sx * (xw - tw / 2); a = [(s * yl, zb), (s * (yb - 21.5*u), zb), (s * (yt - 21.5*u), zt), (s * (yi - 6*u), zt), (s * (yi - 6*u), zg + 60*u, 200*u), (s * yl, zg - 260*u if zg - 260*u > zb + 100*u else zb + 100*u, 200*u)]
            w = yzp(a, x - tw / 2, x + tw / 2)
            w = w.cut(xcyl(105*u, x - tw, x + tw, s * (yt - 150*u) if False else s * 1010*u, zt - 175*u)); legs.append(w)
        # flange plates: guide, foot, head, outer strap, stiffeners between the walls
        guide = xyp([(-gx, s * yg, 4*u), (gx, s * yg, 4*u), (gx, s * yi, 10*u), (-gx, s * yi, 10*u)], zg, zt)
        legs += [guide, box(-xw, xw, s * (yl - 40*u), s * (yb + 60*u), zb, zb + 46*u), box(-xw - 90*u, xw + 90*u, s * yc, s * (yb + 60*u), zb, zb + 46*u), box(-xw - 60*u, xw + 60*u, s * (yi - 10*u), s * (yt + 0*u), zt - 46*u, zt)]
        for z in np.arange(zg + 330*u, zt - 200*u, 560*u): legs.append(box(-xw + tw - 1, xw - tw + 1, s * (yi - 5*u), s * (y(z) - 26*u), z - 9*u, z + 9*u).cut(cyl(100*u, z - 20*u, z + 20*u, 0, s * P('tie_rod.y')), *[cyl(55*u, z - 20*u, z + 20*u, sx * 95*u, s * (P('tie_rod.y') + 150*u)) for sx in ()]))
        yr = P('tie_rod.y') + P('tie_rod.bore') / 2 + 22*u; legs.append(box(-xw + tw - 1, xw - tw + 1, s * yr, s * (yr + 26*u), zb + 45*u, zb + 330*u))          # cross plate at the foot, outside the tie rod
        # rib behind the guide where it overhangs the wall
        for sx in (-1, 1):
            legs += [xz([(sx * (xw - 2), z), (sx * (gx - 12*u), z), (sx * (gx - 12*u), z + 22*u), (sx * (xw - 2), z + 22*u)], s * (yi - 4*u) if s > 0 else -(yi + 130*u), (yi + 130*u) if s > 0 else -(yi - 4*u)) for z in np.arange(zg + 150*u, zt - 100*u, 560*u)]
            bead.append(rod((sx * xw, s * (yi + 1), zg + 70*u), (sx * xw, s * (yi + 1), zt - 50*u), 10*u)); bead.append(rod((sx * xw, s * yc, zb + 47*u), (sx * xw, s * (yb - 20*u), zb + 47*u), 10*u))
            rp = P('column.rung_pitch')
            for z in np.arange(zt - 466*u, zb + 900*u, -rp):
                if y(z) > 1290*u and free(1085*u - 150*u, z): rg.append(rung(P, u, sx * xw, s * 1085*u, z, sx))
                elif y(z) > 1210*u and free(1060*u - 120*u, z): rg.append(rung(P, u, sx * xw, s * 1060*u, z, sx, 240*u))
            for z in np.arange(zb + 309*u, zb + 1500*u, rp): rg.append(rung(P, u, sx * xw, s * (1540*u + G.dR), z, sx))
    wall = box(-ct, ct, -yg - 5, yg + 5, max(zg + 220*u, zb + 700*u), zt - 1)
    wall = wall.cut(xcyl(330*u, -ct - 5, ct + 5, 0, (max(zg + 220*u, zb + 700*u) + zt) / 2)); 
    s = legs[0].fuse(*legs[1:], wall).cut(*[cyl(P('tie_rod.bore') / 2, zb - 5, zt + 5, 0, sy * P('tie_rod.y')) for sy in (-1, 1)])          # the tie rods pass through head and foot
    fin = {'guide': lambda f: is_plane(f) and abs(abs(at(f)[1]) - yg) < .5 and f.area > 1e5*u*u, 'machined': lambda f: is_plane(f) and (abs(at(f)[2] - zb) < .5 or abs(at(f)[2] - zt) < .5), 'rung': lambda f: crad(f) and abs(crad(f) - 12*u) < .4 or f.geom_type == GeomType.SPHERE, 'weld': lambda f: crad(f) and abs(crad(f) - 10*u) < .3}
    return Part('column_frame', Compound([s] + rg + bead), fin, 'plate', material='steel plate S275 welded, guides S355 machined', extras=FIX, group='engine')

def side_local(P, G, s):
    """Plane on the sloping outer plate: local x along the shaft, local y up the slope, z outward."""
    yb, yt, zb, zt, y, *_ = col(P, G); up_ = Vector(0, s * (yt - yb), zt - zb).normalized(); n = Vector(0, s * (zt - zb), yb - yt).normalized()
    return Plane(origin=(0, s * yb, zb), x_dir=up_.cross(n), z_dir=n), (Vector(0, yt - yb, zt - zb)).length
def door_spec(P, G, u):
    """Fuel side: tall door a person steps through. Exhaust side: round relief door."""
    hb = G.p / 2 - P('column.wall_x'); return min(P('column.door_width') / 2, hb - 70*u), P('column.door_height') / 2, P('column.relief_diameter') / 2

@part('column_door_side', 'engine', NC)
def column_door_side(P, G, u):
    hb = G.p / 2 - P('column.wall_x') + P('column.wall_thickness') / 2; hw, hh, rr = door_spec(P, G, u); t = 20*u; out = []; zd = P('column.door_bottom_above_bed') + hh
    for s in (-1, 1):
        pl, L = side_local(P, G, s)
        w = Pos(0, L / 2, -t / 2) * Box(2 * hb, L, t); flat = pl.location.inverse() * box(-hb - 5, hb + 5, s * 500*u, s * 9000*u, G.z_bed, G.z_col)          # its lower edge is planed level with the bedplate
        if s < 0:
            op = Pos(0, zd, 0) * extrude(RectangleRounded(2 * hw - 90*u, 2 * hh - 90*u, 110*u), amount=300*u, both=True)
            rim = Pos(0, zd, -40*u) * extrude(RectangleRounded(2 * hw - 40*u, 2 * hh - 40*u, 135*u), amount=62*u)
            op2 = Pos(0, 3300*u * (L / (4466*u)), 0) * extrude(RectangleRounded(2 * hw - 200*u, 430*u, 120*u), amount=300*u, both=True)
            rim2 = Pos(0, 3300*u * (L / (4466*u)), -30*u) * extrude(RectangleRounded(2 * hw - 160*u, 470*u, 140*u), amount=46*u)
        else:
            zc = 1080*u; op = Pos(0, zc, 0) * Cylinder(rr - 90*u, 600*u); rim = Pos(0, zc, 1*u) * Cylinder(rr - 50*u, 60*u); op2 = rim2 = None
        b = w.fuse(*[x for x in (rim, rim2) if x is not None]).cut(*[x for x in (op, op2) if x is not None])
        stf = [Pos(x, L * .5, -t - 32*u) * Box(16*u, L - 200*u, 66*u) for x in (-hb + 60*u, hb - 60*u)] + [Pos(0, L - 700*u if s > 0 else L * .56, -t - 32*u) * Box(2 * hb - 140*u, 16*u, 66*u)]
        w = pl * (b.fuse(*stf) & flat)
        if s > 0: (yp, zp), _, _ = lever_points(P, G); w = w.cut(xcyl(76*u, -hb - 5, hb + 5, yp + 40*u, zp - 170*u))          # the stiffeners let the oil main through
        out.append(w)
        top = box(-hb + 76*u, hb - 76*u, s * (P('column.top_half_width') - 160*u), s * P('column.top_half_width'), G.z_col - 46*u, G.z_col); foot = box(-hb + 106*u, hb - 106*u, s * ((P('column.base_half_width') + G.dR) - 90*u), s * ((P('column.base_half_width') + G.dR) + 60*u), G.z_bed, G.z_bed + 46*u)
        out += [top, foot]
    return Part('column_door_side', Compound(out), {'inside': lambda f: False}, 'plate', material='steel plate S275', extras=FIX, group='engine')

@part('column_door', 'engine', NC)
def column_door(P, G, u):
    hw, hh, rr = door_spec(P, G, u); zd = P('column.door_bottom_above_bed') + hh; out = []
    pl, L = side_local(P, G, -1); f = 23*u
    leaf = Pos(0, zd, f) * extrude(RectangleRounded(2 * hw, 2 * hh, 150*u), amount=14*u); lip = Pos(0, zd, f + 13*u) * (extrude(RectangleRounded(2 * hw, 2 * hh, 150*u), amount=22*u) - extrude(RectangleRounded(2 * hw - 44*u, 2 * hh - 44*u, 128*u), amount=30*u))
    ribs = [Pos(0, zd + q * hh, f + 24*u) * Box(2 * hw - 40*u, 14*u, 24*u) for q in (-.45, 0, .45)]
    handle = Pos(hw - 150*u, zd, f + 14*u) * pipe([(0, -90*u, 0), (0, -90*u, 60*u), (0, 90*u, 60*u), (0, 90*u, 0)], 11*u)
    dogs = []
    for x, y_ in [(sx * (hw + 14*u), zd + q * hh) for sx in (-1, 1) for q in (-.72, -.25, .25, .72)] + [(q * hw, zd + sy * (hh + 14*u)) for sy in (-1, 1) for q in (-.45, .45)]:
        a = math.degrees(math.atan2(zd - y_, -x)) if abs(y_ - zd) < hh else (-90 if y_ > zd else 90); a = (180 if x > 0 else 0) if abs(y_ - zd) < hh else a
        dogs += [Pos(x, y_, 0) * Cylinder(15*u, 150*u), Pos(x, y_, f + 44*u) * Rot(0, 0, a) * Pos(20*u, 0, 0) * Box(120*u, 38*u, 18*u), Pos(x, y_, f + 53*u) * hexnut(46*u, 0, 26*u)]
    out += [pl * q for q in (leaf.fuse(lip, *ribs), handle, *dogs)]
    # relief door: domed cover on a sprung spindle, with a flame trap inside
    pr, _ = side_local(P, G, 1); c = Pos(0, 1080*u, 0)
    dome = revp([(0, 74*u), (rr - 190*u, 74*u, 60*u), (rr - 60*u, 40*u, 40*u), (rr, 40*u, 4*u), (rr, 64*u, 8*u), (rr - 60*u, 64*u, 30*u), (rr - 175*u, 100*u, 60*u), (0, 100*u)])
    hub = revp([(0, 100*u), (150*u, 100*u), (150*u, 128*u, 8*u), (60*u, 140*u, 20*u), (60*u, 196*u, 6*u), (0, 196*u)]); trap = revp([(rr - 118*u, -150*u), (rr - 98*u, -150*u), (rr - 98*u, 30*u), (rr - 118*u, 30*u)])
    slots = [Rot(0, 0, 360 / 36 * k) * Pos(rr - 108*u, 0, -60*u) * Box(60*u, 16*u, 130*u) for k in range(36)]
    bol = [Rot(0, 0, 360 / 16 * k) * hexnut(36*u, 64*u, 86*u, rr - 28*u, 0) for k in range(16)]
    out += [pr * c * q for q in (dome.fuse(hub), trap.cut(*slots), *bol)]
    return Part('column_door', Compound(out), {'machined': lambda f: f.area < 9e3*u*u}, 'painted', material='steel plate, relief door in cast steel', extras=FIX, group='engine')

def lever_points(P, G):
    """Pivot on the column, knee, and joint on the crosshead at top centre, (y, z) in engine axes. FD11 PDF 6 for the 960 x 2500 engine;
    heights follow the stroke, and both levers together are 3.4 % longer than the farthest reach, so the knee never straightens."""
    u, k = G.u, G.S / 2500.0; p, e = (1392 * u, G.z_xh - 1155 * k), (669 * u, G.z_xh + 67 * k)
    reach = math.dist(p, (e[0], e[1] - G.S)); r0, r1 = .6417 * reach, .3926 * reach; d = math.dist(p, e)
    a = (r0 * r0 - r1 * r1 + d * d) / (2 * d); h = math.sqrt(max(r0 * r0 - a * a, 0)); ux, uz = (e[0] - p[0]) / d, (e[1] - p[1]) / d
    c = [(p[0] + a * ux - q * h * uz, p[1] + a * uz + q * h * ux) for q in (1, -1)]; return p, max(c), e
def _lever(a, b, r, u, eye):
    p, q = Vector(*a), Vector(*b); L = (q - p).length; pl = Plane(origin=p, z_dir=(1, 0, 0), x_dir=(q - p))
    body = rod(a, b, r); return Compound([body.fuse(*[Pos(*c) * Rot(0, 90, 0) * Cylinder(eye, 78*u) for c in (a, b)]).cut(*[Pos(*c) * Rot(0, 90, 0) * Cylinder(eye * .5, 200*u) for c in (a, b)])] + [Pos(*a) * Rot(0, 90, 0) * Cylinder(eye * .5, 130*u)])

@part('oil_lever_lower')
def oil_lever_lower(P, G, u):
    p, k, _ = lever_points(P, G); a, b = (0, *p), (0, *k)
    return Part('oil_lever_lower', _lever(a, b, 34*u, u, 62*u), {}, 'machined', a, 'steel tube, swinging joint', dict(ride='lever', length_m=round((Vector(*b) - Vector(*a)).length / 1000, 4), pivot='column'))
@part('oil_lever_upper')
def oil_lever_upper(P, G, u):
    _, k, e = lever_points(P, G); a, b = (0, *e), (0, *k)
    return Part('oil_lever_upper', _lever(a, b, 30*u, u, 56*u), {}, 'machined', a, 'steel tube, swinging joint', dict(ride='lever', length_m=round((Vector(*b) - Vector(*a)).length / 1000, 4), pivot='crosshead'))
@part('oil_pipes')
def oil_pipes(P, G, u):
    (y, z), _, _ = lever_points(P, G); hb = G.p / 2 - P('column.wall_x')
    br = box(-90*u, 90*u, y + 20*u, y + 130*u, z - 120*u, z + 90*u) - xcyl(63*u, -45*u, 45*u, y, z) - box(-45*u, 45*u, y - 80*u, y + 90*u, z - 100*u, z + 200*u)
    pl, L = side_local(P, G, 1); br = br & (pl * Pos(0, L / 2, -1520.5*u) * Box(3000*u, 2 * L, 3000*u))          # the bracket is cut to the slope of the side plate
    main = xcyl(60*u, -hb + 5, hb - 5, 1010*u + 330*u if False else y + 40*u, z - 170*u); up_ = pipe([(-150*u, y + 40*u, z - 170*u), (-150*u, y + 30*u, z), (-60*u, y, z)], 28*u)
    spray = pipe([(hb - 140*u, y + 40*u, z - 170*u), (hb - 140*u, 830*u, z - 210*u), (hb - 140*u, 830*u, z - 420*u)], 14*u)
    clip = [xcyl(70*u, x - 12*u, x + 12*u, y + 40*u, z - 170*u) for x in (-hb + 160*u, hb - 160*u)]
    return Part('oil_pipes', Compound([br, main, up_, spray] + [c.cut(main) for c in clip]), {}, 'pipe', (0, 0, 0), 'steel tube', FIX)
