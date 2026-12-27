"""Crosshead and connecting rod. FD11 PDF 13 (connecting rod assembly), OPS11 p192 and p193 (sections of the crosshead).
The rod is a forging turned about its own axis, then cut by milled planes: that is why its flares show those pointed outlines."""
from cad.lib import *
COMMON = 'v11'
XH = lambda G: (0, 0, G.z_xh)
ROD = dict(ride='con_rod'); PIS = dict(ride='piston')
both = lambda s: Compound([s, mirror(s, Plane.YZ)])
at0 = lambda G, s: Pos(0, 0, G.z_xh) * s          # parts below are written about the crosshead pin centre

@part('crosshead_pin')
def crosshead_pin(P, G, u):
    r, a, b, rs = P('crosshead_pin_diameter') / 2, P('crosshead.pin_center_length') / 2, P('crosshead.pin_length') / 2, P('crosshead.journal_small') / 2
    s = revx([(0, -b), (rs - 6*u, -b), (rs, -b + 6*u), (rs, -a, 12*u), (r - 10*u, -a), (r, -a + 10*u, 6*u), (r, a - 10*u, 6*u), (r - 10*u, a), (rs, a, 12*u), (rs, b - 6*u), (rs - 6*u, b), (0, b)])
    h, fx = P('crosshead.foot_height'), P('crosshead.foot_x') / 2; c = P('crosshead.pin_bore') / 2
    t = [xyp(rect(-fx - 6*u, fx + 6*u, -r - 5, r + 5, 14*u), h, r + 20*u)]                                   # seat for the piston rod
    t += [xcyl(c, -b - 5, b + 5)]                                                                             # drain
    t += [cyl(P('piston.oil_pipe') / 2 + 8*u, 0, h + 5)]                                                     # hot oil comes down the pipe into the drain
    t += [cyl(P('crosshead.foot_stud_thread') / 2, h - 195*u, h + 5, x * 207*u, y * 193*u) for x in (-1, 1) for y in (-1, 1)]
    t += [cyl(20*u, -150*u, h + 5, 30*u, y * 115*u) for y in (-1, 1)] + [ycyl(20*u, y * 100*u, y * (r + 5), 30*u, -130*u) for y in (-1, 1)]
    t += [xcyl(12*u, x * (b - 45*u), x * (b + 5), 222*u * math.cos(q), 222*u * math.sin(q)) for x in (-1, 1) for q in np.radians(range(0, 360, 60))]
    s = s.cut(*t)
    return Part('crosshead_pin', at0(G, s), {'journal': lambda f: abs(crad(f) - r) < .5 or abs(crad(f) - rs) < .5}, 'machined', XH(G), 'forged steel, journals ground and polished', PIS)

def middle_seat(u): return 544*u, 580*u          # where a guide shoe sits on its middle part: end face across the shaft, side face along it. OPS11 PDF 194 scaled by the 712 to the guide plate, +/-10
SHOE_BOLT_Z, KEY_Z = (-490, -143, 143, 490), 569          # four bolts to a shoe, and the blocks that carry it up and down

@part('crosshead_middle')
def crosshead_middle(P, G, u):
    """Item 11 of OPS11 PDF 194: turns on the small end of the pin and carries the two shoes. Alone it is 195 deep, so it goes on when the pin is pushed over to the other side."""
    rs, a, yg = P('crosshead.journal_small') / 2, P('crosshead.pin_center_length') / 2 + 3*u, P('crosshead.guide_half_width'); ys, xs = middle_seat(u); xo, xi, xl = 635*u, 543*u, 523*u
    hub = revx([(rs + 1, a), (425*u, a), (425*u, xo - 12*u, 12*u), (400*u, xo, 6*u), (rs + 1, xo)]) - Pos(435*u, 0, 0) * Rot(0, 90, 0) * Torus(449*u, 100*u)
    web = yzp([(-500*u, -550*u, 20*u), (-500*u, 550*u, 20*u), (-300*u, 345*u, 100*u), (300*u, 345*u, 100*u), (500*u, 550*u, 20*u), (500*u, -550*u, 20*u), (300*u, -345*u, 130*u), (-300*u, -345*u, 130*u)], xi, xo)
    t = [xcyl(rs + 1, 0, xo + 50*u), xcyl(297*u, xo - 26*u, xo + 5), rbox(xo - 26*u, xo + 60*u, -115*u, 115*u, -389*u, -200*u, 12*u, lambda e: e.geom_type == GeomType.LINE and abs(e.tangent_at(0).X) > .9)]
    col_, lug = [], []
    for s in (-1, 1):
        col_.append(xyp([(xi, s * 400*u), (xi, s * 452*u, 70*u), (xl, s * 520*u, 30*u), (xl, s * 637*u, 5*u), (xs - 28*u, s * 637*u), (xs, s * 609*u), (xs, s * ys, 5*u), (650*u, s * ys, 3*u), (650*u, s * 470*u, 8*u), (xo, s * 455*u, 6*u), (xo, s * 400*u)], -550*u, 550*u))
        lug.append(xyp([(xl, s * (ys + 8*u)), (xl, s * 637*u, 5*u), (xs - 28*u, s * 637*u), (xs, s * 609*u), (xs, s * (ys + 8*u))], -611*u, 611*u))
        t += [xcyl(19.5*u, xl - 5, xs + 5, s * 598*u, z * u) for z in SHOE_BOLT_Z]
        t += [rod((xo - 20*u, s * (rs - 5), 0), (610*u, s * (ys + 5), 0), 7*u)]                          # oil from the pin to the shoes
    b = web.fuse(hub, *col_, *lug).cut(*t)
    return Part('crosshead_middle', at0(G, both(b)), {'bore': cyl_r(rs + 1), 'machined': lambda f: is_plane(f) and (abs(abs(at(f)[1]) - ys) < .5 or abs(abs(at(f)[0]) - xs) < .5 or abs(abs(at(f)[0]) - xo) < .5 or abs(abs(at(f)[0]) - xo + 26*u) < .5) or abs(crad(f) - 297*u) < .5}, 'cast', XH(G), 'cast steel, bore lined', PIS)

@part('guide_shoe')
def guide_shoe(P, G, u):
    """Item 2: slides on the column. Its foot stands on the end face of the middle part, two blocks hold it up and down, four bolts M36 clamp it. Item 4, the guide rail, is bolted to the shoes of the fuel side and keeps the crosshead in line along the shaft."""
    y1, H, x0, x1 = P('crosshead.guide_half_width') - P('crosshead.guide_clearance') / 2, P('crosshead.shoe_height') / 2, P('crosshead.shoe_x_in'), P('crosshead.shoe_x_out'); ys, xs = middle_seat(u)
    wm = 8*u; yf = y1 - wm; xb = 650*u; out = []; edge = G.p / 2 - P('column.guide_plate_x'); xr = x0 - 22*u
    for s in (-1, 1):
        q = lambda y: s * y
        body = xyp([(x0, q(yf), 0), (x0, q(655*u), 6*u), (xs, q(640*u), 22*u), (xs, q(ys), 3*u), (xb, q(ys), 3*u), (xb, q(640*u), 22*u), (x1, q(650*u), 6*u), (x1, q(yf), 0)], -H, H)
        boss = [Pos(0, q(598*u), z * u) * Rot(0, 90, 0) * revp([(0, xb - 20*u), (44*u, xb - 20*u), (38*u, 713*u, 4*u), (0, 713*u)]) for z in SHOE_BOLT_Z]
        gus = [xyp([(xb - 10*u, q(600*u)), (712*u, q(600*u), 4*u), (712*u, q(654*u)), (xb - 10*u, q(654*u))], z * u - 38*u, z * u + 38*u) for z in SHOE_BOLT_Z]
        body = body.fuse(*boss, *gus).cut(*[ycyl(24*u, q(ys - 5), q(ys + 3*u), 610*u, 0)])
        w = xyp([(x0 + 4*u, q(yf)), (x1 - 4*u, q(yf)), (x1 - 4*u, q(y1), 1.5*u), (x0 + 4*u, q(y1), 1.5*u)], -H + 4*u, H - 4*u)
        lead = [yzp([(q(y1 + 1), z * (H - 27*u)), (q(y1 - 3*u), z * (H + 5)), (q(y1 + 1), z * (H + 5))], x0 - 5, x1 + 5) for z in (-1, 1)]                                         # lead-in at both ends
        slot = [Pos((x0 + x1) / 2, q(y1), z * u) * Rot(90, 0, 0) * extrude(SlotOverall(214*u, 21*u), amount=5*u, both=True) for z in (-194, 194)]                                      # two oil slots across, as OPS11 PDF 193 draws them
        hole = [ycyl(9*u, q(yf - 60*u), q(y1 + 5), (x0 + x1) / 2, z * u) for z in (-194, 194)]
        out += [body.cut(*hole), w.cut(*lead, *slot, *hole)]
        out += [xcyl(18*u, 523*u, 700*u, q(598*u), z * u).fuse(Pos(0, q(598*u), z * u) * Rot(0, 90, 0) * hexnut(55*u, 500*u, 523*u)) for z in SHOE_BOLT_Z]
        for z in (-1, 1):                                                                                                                                                            # block under and over the end of the middle part
            k = rbox(592*u, 630*u, *sorted((q(ys), q(ys - 38*u))), *sorted((z * 550.3*u, z * 588*u)), 2*u); out.append(k.cut(ycyl(12.2*u, q(ys - 60*u), q(ys + 5), 611*u, z * KEY_Z * u)))
            out.append(ycyl(12*u, q(ys - 38*u), q(ys + 1), 611*u, z * KEY_Z * u).fuse(Pos(611*u, q(ys - 38*u), z * KEY_Z * u) * Rot(90 * s, 0, 0) * hexnut(36*u, 0, 15*u)))
        if s < 0:                                                                                                                                                                    # the rail reaches over the edge of the guide plate, 0.3 clear of it
            r_ = xyp([(xr, -753*u, 3*u), (edge - .3*u, -753*u, 3*u), (edge - .3*u, -(yf + wm + 3*u), 2*u), (x0, -(yf + wm + 3*u)), (x0, -656*u, 2*u), (xr, -656*u, 3*u)], -H + 27*u, H - 27*u); zs = [k * 154.5 * u for k in (-3.5, -2.5, -1.5, -.5, .5, 1.5, 2.5, 3.5)]
            out.append(r_); out += [Pos(0, -682*u, z) * Rot(0, 90, 0) * hexnut(24*u, xr - 9*u, xr) for z in zs]
    zc = G.z_xh; bolt = lambda f: abs(crad(f) - 18*u) < .05 or abs(at(f)[0]) < 523.2*u and abs(abs(at(f)[1]) - 598*u) < 33*u or abs(at(f)[0]) < xr - .5*u or abs(abs(at(f)[1]) - ys + 46*u) < 9*u
    fin = {'bolt': bolt, 'rail': lambda f: at(f)[1] < 0 and (abs(at(f)[0]) < x0 - .01 and at(f)[1] < -650*u or at(f)[1] < -y1 - 1), 'groove': lambda f: abs(at(f)[1]) > yf - 1 and abs(abs(at(f)[2] - zc) - 194*u) < 14*u and f.area < 2e4*u*u,
           'white_metal': lambda f: abs(at(f)[1]) > yf + .5 and abs(at(f)[2] - zc) < H - 3*u and (is_plane(f) and abs(at(f)[1]) > y1 - 5*u), 'machined': lambda f: is_plane(f) and (abs(abs(at(f)[1]) - ys) < 1 or abs(abs(at(f)[0]) - xs) < .5)}
    return Part('guide_shoe', at0(G, both(Compound(out))), fin, 'cast', XH(G), 'cast steel, white metal running faces', PIS)

@part('crosshead_retainer')
def crosshead_retainer(P, G, u):
    """Item 3: keeps the middle part on the pin when the crosshead is lifted out. The tongue at its lower edge stands in a slot of the middle part and lets it turn a little, no more (OPS11 PDF 193)."""
    b = P('crosshead.pin_length') / 2; t = 25*u
    s = xcyl(294*u, b, b + t).fuse(rbox(b, b + t, -95*u, 95*u, -385*u, -150*u, 10*u, lambda e: abs(e.tangent_at(0).X) > .9)) - xcyl(P('crosshead.pin_bore') / 2, b - 5, b + 40*u)
    bolts = [Pos(0, 222*u * math.cos(q), 222*u * math.sin(q)) * Rot(0, 90, 0) * hexnut(36*u, b + t, b + t + 15*u) for q in np.radians(range(0, 360, 60))]
    return Part('crosshead_retainer', at0(G, both(Compound([s] + bolts))), {'bolt': lambda f: abs(at(f)[0]) > b + t + .5}, 'machined', XH(G), 'S355 plate', PIS)

@part('piston_rod_stud')
def piston_rod_stud(P, G, u):
    h, ft = P('crosshead.foot_height'), P('crosshead.foot_thickness')
    a = P('crosshead.foot_stud_thread') / 2
    b = revp([(0, h - 195*u), (a - 2*u, h - 195*u), (a, h - 190*u), (a, h - 70*u), (a - 6*u, h - 50*u), (a - 6*u, h + ft - 40*u), *threaded(a, h + ft - 15*u, h + ft + 118*u, 5*u), (a - 4*u, h + ft + 124*u), (0, h + ft + 124*u)])
    n = jacknut(50*u, a, h + ft, h + ft + 56*u)
    return Part('piston_rod_stud', at0(G, Compound([Pos(x * 207*u, y * 193*u, 0) * q for x in (-1, 1) for y in (-1, 1) for q in (b, n)])), {}, 'machined', XH(G), '34CrNiMo6 class elastic stud', PIS)

def _rod(P, u):
    L = P('rod_length'); rp, cp, t = P('crosshead_pin_diameter') / 2, P('crankpin_diameter') / 2, P('crosshead.shell_thickness')
    return dict(L=L, rp=rp, cp=cp, t=t, x=P('con_rod.small_end_thickness') / 2, y=P('con_rod.small_end_width') / 2, X=P('con_rod.big_end_thickness') / 2, Y=P('con_rod.big_end_width') / 2,
                pal=-L + P('con_rod.big_end_height'), R=P('con_rod.shank_diameter') / 2)

@part('con_rod')
def con_rod(P, G, u):
    q = _rod(P, u); L, R = q['L'], q['R']; pal = q['pal']
    # small end: a block, its turned underside, then the shank
    top = revp([(0, 0), (800*u, 0), (800*u, -470*u), (650*u, -470*u, 60*u), (R, -640*u, 330*u), (R, -950*u), (0, -950*u)]) & xyp(rect(-q['x'], q['x'], -q['y'], q['y'], 14*u), -950*u, 0)
    bot = revp([(0, pal + 900*u), (R, pal + 900*u), (R, pal + 640*u, 900*u), (360*u, pal + 40*u, 120*u), (900*u, pal, 1), (900*u, -L), (0, -L)]) & xyp(rect(-q['X'], q['X'], -q['Y'], q['Y'], 14*u), -L, pal + 900*u)
    s = top.fuse(cyl(R, pal + 899*u, -949*u), bot)
    ys, yb = 519*u, P('con_rod.big_stud_y')
    t = [xcyl(q['rp'] + q['t'], -q['x'] - 5, q['x'] + 5), xcyl(q['cp'] + q['t'], -q['X'] - 5, q['X'] + 5, 0, -L), cyl(21*u, -L, 0)]
    t += [cyl(P('con_rod.small_stud_thread') / 2, -448*u, 5, x * 218*u, y * ys) for x in (-1, 1) for y in (-1, 1)]
    t += [cyl(62*u, -L - 5, pal + 20*u, 0, y * yb) for y in (-1, 1)] + [cyl(96*u, pal, pal + 260*u, 0, y * yb) for y in (-1, 1)]          # flat seats for the nuts, with room for the jack
    t += [ycyl(30*u, -q['y'] - 5, -480*u, 0, -130*u), ycyl(22*u, -q['y'] - 5, -480*u, 88*u, -130*u)]            # connections for crosshead oil and piston cooling oil
    c = 11*u; e = pal + 12*u        # edges of the palm broken
    t += [yz([(sy * (q['Y'] + 5), e - c - 5), (sy * (q['Y'] + 5), e + 40*u), (sy * (q['Y'] - c - 40*u), e + 40*u)], -q['X'] - 5, q['X'] + 5) for sy in (-1, 1)]
    s = s.cut(*t)
    fin = {'bearing': lambda f: abs(crad(f) - q['rp'] - q['t']) < .5 or abs(crad(f) - q['cp'] - q['t']) < .5, 'turned': lambda f: abs(crad(f) - R) < .5}
    return Part('con_rod', at0(G, s), fin, 'machined', XH(G), 'forged steel, 42CrMo4 class', ROD)

@part('crosshead_cover')
def crosshead_cover(P, G, u):
    q = _rod(P, u); R, gap = P('con_rod.small_end_radius'), P('con_rod.small_end_fork_gap') / 2; zn = 217*u
    s = (revx([(0, -q['x']), (R, -q['x'], 16*u), (R, q['x'], 16*u), (0, q['x'])]) & box(-q['x'], q['x'], -q['y'], q['y'], 0, R + 5)).fuse(rbox(-q['x'], q['x'], -q['y'], q['y'], 0, zn, 12*u, lambda e: e.center().Z > 1))
    t = [Pos(0, 0, P('crosshead.clearance_vertical')) * xcyl(q['rp'], -q['x'] - 5, q['x'] + 5), box(-gap, gap, -q['y'] - 5, q['y'] + 5, zn, R + 10), box(-gap, gap, -430*u, 430*u, -5, zn + 5)]
    t += [cyl(47*u, -5, zn + 5, x * 218*u, y * 519*u) for x in (-1, 1) for y in (-1, 1)] + [cyl(88*u, zn, R + 10, x * 218*u, y * 519*u) for x in (-1, 1) for y in (-1, 1)]
    t += [xzp([(x * gap, R + 5), (x * (gap + 22*u), R + 5), (x * gap, R - 170*u)], -q['y'], q['y']) for x in (-1, 1)]
    t += [cyl(10*u, R - 60*u, R + 5, x * 364*u, 0) for x in (-1, 1)]
    return Part('crosshead_cover', at0(G, s.cut(*t)), {'white_metal': lambda f: abs(crad(f) - q['rp']) < .2}, 'machined', XH(G), 'forged steel, white metal lined', ROD)

@part('crankpin_cover')
def crankpin_cover(P, G, u):
    q = _rod(P, u); R = P('con_rod.big_end_radius'); Ro = q['Y']; L = q['L']
    s = revx([(0, -q['X']), (Ro, -q['X'], 14*u), (Ro, q['X'], 14*u), (0, q['X'])]) & xzp([(-q['X'], 5), (-q['X'], -R, 14*u), (q['X'], -R, 14*u), (q['X'], 5)], -Ro - 5, Ro + 5) & box(-q['X'], q['X'], -Ro - 5, Ro + 5, -R, 0)
    t = [Pos(0, 0, -P('con_rod.clearance_vertical')) * xcyl(q['cp'], -q['X'] - 5, q['X'] + 5)] + [cyl(P('con_rod.big_stud_thread') / 2, -272*u, 5, 0, y * P('con_rod.big_stud_y')) for y in (-1, 1)]
    t += [xcyl(14*u, x * (q['X'] - 50*u), x * (q['X'] + 5), y * 470*u, -400*u) for x in (-1, 1) for y in (-1, 1)]
    return Part('crankpin_cover', at0(G, Pos(0, 0, -L) * s.cut(*t)), {'white_metal': cyl_r(q['cp'], .2)}, 'machined', XH(G), 'forged steel, white metal lined', ROD)

@part('con_rod_stud')
def con_rod_stud(P, G, u):
    q = _rod(P, u); pal, L = q['pal'], q['L']; zn = 217*u
    A, a = P('con_rod.big_stud_thread') / 2, P('con_rod.small_stud_thread') / 2
    big = revp([(0, -L - 272*u), (A - 9*u, -L - 272*u), (A, -L - 255*u), (A, -L - 85*u), (A - 12*u, -L - 50*u, 20*u), (A - 12*u, pal - 180*u, 20*u), *threaded(A, pal - 30*u, pal + 205*u, 6*u), (47*u, pal + 214*u), (0, pal + 214*u)])
    bn = jacknut(86*u, A, pal, pal + 88*u)
    sm = revp([(0, -448*u), (a - 8*u, -448*u), (a, -430*u), (a, -315*u), (a - 9*u, -290*u, 14*u), (a - 9*u, 110*u, 14*u), *threaded(a, 165*u, 375*u, 6*u), (34*u, 383*u), (0, 383*u)])
    sn = jacknut(79*u, a, zn, zn + 68*u)
    a = [Pos(0, y * P('con_rod.big_stud_y'), 0) * p for y in (-1, 1) for p in (big, bn)] + [Pos(x * 218*u, y * 519*u, 0) * p for x in (-1, 1) for y in (-1, 1) for p in (sm, sn)]
    return Part('con_rod_stud', at0(G, Compound(a)), {}, 'machined', XH(G), '34CrNiMo6 class elastic stud', ROD)

def _shell(r, t, wm, x, z, up):
    zz = (z, z + r + t + 5) if up else (z - r - t - 5, z)
    back = xcyl(r + t, -x, x, 0, z) - xcyl(r + wm, -x - 5, x + 5, 0, z); lin = xcyl(r + wm, -x, x, 0, z) - xcyl(r, -x - 5, x + 5, 0, z)
    b = box(-x - 5, x + 5, -r - t - 5, r + t + 5, *zz); return (back & b), (lin & b)

@part('crosshead_shell')
def crosshead_shell(P, G, u):
    q = _rod(P, u); r = q['rp'] + .01
    b, l = _shell(r, q['t'] - .01, 2*u, q['x'] - 3*u, 0, False)
    g = [box(-q['x'] + 40*u, q['x'] - 40*u, -14*u, 14*u, -r - 1.4*u, -r + 5)] + [Rot(a, 0, 0) * box(-q['x'] + 40*u, q['x'] - 40*u, -9*u, 9*u, -r - 1.4*u, -r + 5) for a in (-54, -36, -18, 18, 36, 54)]
    l = l.cut(*g, cyl(21*u, -r - 40*u, 0)); b = b.cut(cyl(21*u, -r - 40*u, 0))
    return Part('crosshead_shell', at0(G, Compound([b, l])), {'white_metal': lambda f: abs(crad(f) - r) < .3, 'groove': lambda f: is_plane(f) and abs(at(f)[0]) < 1 and f.area > 5e3*u*u and abs(at(f)[2] - G.z_xh) > 60*u}, 'machined', XH(G), 'steel back, white metal', ROD)

@part('crankpin_shell')
def crankpin_shell(P, G, u):
    q = _rod(P, u); r = q['cp'] + .01
    b, l = _shell(r, q['t'] - .01, 2.5*u, q['X'] - 2*u, -q['L'], True); h = cyl(21*u, -q['L'], -q['L'] + r + 60*u)
    return Part('crankpin_shell', at0(G, Compound([b.cut(h), l.cut(h)])), {'white_metal': lambda f: abs(crad(f) - r) < .3}, 'machined', XH(G), 'steel back, white metal', ROD)

@part('locking_segment')
def locking_segment(P, G, u):
    q = _rod(P, u); x = q['x']
    s = xcyl(560*u, x, x + 24*u) - xcyl(418*u, x - 5, x + 40*u)
    s = s & yz([(0, 0), (-330*u, -800*u), (330*u, -800*u)], x - 5, x + 40*u)
    b = [xcyl(17*u, x + 24*u, x + 40*u, 512*u * math.sin(a), -512*u * math.cos(a)) for a in np.radians((-14, -5, 5, 14))]
    return Part('locking_segment', at0(G, both(Compound([s] + b))), {}, 'machined', XH(G), 'S355 plate', ROD)
