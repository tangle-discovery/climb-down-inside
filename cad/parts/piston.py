"""Piston: bore-cooled forged crown, four rings, short skirt with a bronze band, hollow rod with its oil pipe, spray plate, twelve elastic bolts.
Shapes read off FD11 PDF 12 (piston assembly) and the photographs in TR2008 p16. All in place at top dead centre of cylinder 1."""
from cad.lib import *

XH = lambda G: (0, 0, G.z_xh)

# (rows of cooling bores) radius at the closed end, depth of the closed end below the rim, tilt outward in degrees, diameter, count, open end below the rim
BORES = [(0, 94, 0, 60, 1, 225), (95, 81, 0, 46, 6, 228), (177, 72, 8, 46, 12, 238), (258, 64, 14, 46, 18, 250), (332, 57, 17, 46, 24, 278), (424, 40, 20.5, 54, 24, 392)]


@part('piston_crown')
def piston_crown(P, G, u):
    zc, R = G.z_crown, P('piston.crown_diameter') / 2; z = lambda d: zc - d * u; dish = P('piston.dish_depth')
    h, gd, gp, tl = P('piston.crown_height'), P('piston.groove_depth'), P('piston.groove_pitch'), P('piston.top_land'); GH = [P('piston.groove_height_upper')] * 2 + [P('piston.groove_height_lower')] * 2; gh = GH[0]
    top = [(0, zc - dish), (150*u, zc - dish + 1*u), (305*u, z(41)), (384*u, z(27)), (443*u, z(7)), (R - 8*u, zc)]
    E = [Line((R - 8*u, 0, zc), (P('piston.top_land_diameter') / 2, 0, zc - 8*u)), Spline(*[(a, 0, b) for a, b in top], tangents=[(1, 0, 0), (1, 0, .35)])]
    Rt = P('piston.top_land_diameter') / 2                                   # the top land runs inside the anti-polishing ring
    pts = [(Rt, zc - 8*u), (Rt, zc - tl)]
    for i in range(4):
        a, gh = zc - tl - i * gp, GH[i]
        pts += ([(R, a)] if i else []) + [(R - gd, a), (R - gd, a - gh), (R, a - gh)]
    pts += [(R, zc - h + 22*u), (R - 2*u, zc - h + 20*u), (R - 28*u, zc - h + 20*u), (R - 28*u, zc - h), (326*u, zc - h), (326*u, z(392)), (300*u, z(372)), (268*u, z(372)), (262*u, z(300))]
    dome = [(262*u, z(262)), (180*u, z(236)), (95*u, z(219)), (0, z(212))]
    E += Polyline(*[(a, 0, b) for a, b in pts]).edges()
    E.append(Line((262*u, 0, z(300)), (262*u, 0, z(262))))
    E.append(Spline(*[(a, 0, b) for a, b in dome], tangents=[(-1, 0, .45), (-1, 0, 0)]))
    E.append(Line((0, 0, z(212)), (0, 0, zc - dish)))
    body = revolve(make_face(Wire(E)), Axis.Z)
    tools = []
    for r, d, tilt, dia, n, dn in BORES:
        L = (dn - d + 60) / math.cos(math.radians(tilt)); q = dia / 2
        drill = revp([(0, 0), (q * .55, 0), (q, -q * .8, q * .5), (q, -L), (0, -L)])
        one = Pos(r, 0, 0) * Rot(0, tilt, 0) * drill          # the closed end leans outward
        one = Pos(0, 0, zc - d * u) * sized(one, u)
        tools += [Rot(0, 0, (360 / n) * (k + .5 * (n % 12 == 0))) * one for k in range(n)]
    nb, rb = int(P('piston.bolts')), P('piston.wall_bore_r')
    tools += [Rot(0, 0, 360 / nb * k) * (cyl(24*u, z(h/u) - 5, z(315), rb, 0)) for k in range(nb)]
    lift = [Rot(0, 0, a) * cyl(12*u, z(60), zc + 5, 440*u, 0) for a in (75, 105, 255, 285)]
    c = body.cut(*tools, *lift)
    fin = {'top': lambda f: at(f)[2] > zc - 60*u and rad(f) < 30*u and not is_cyl(f),
           'wall': lambda f: (abs(crad(f) - R) < .5 or abs(crad(f) - P('piston.top_land_diameter') / 2) < .5), 'groove': lambda f: rad(f) < 1 and is_plane(f) and zc - tl - 3.3*gp - gh - 1 < at(f)[2] < zc - tl + 1,
           'cooled': lambda f: at(f)[2] < zc - 60*u and rad(f) < 430*u and not is_cyl(f) or 0 < crad(f) < 32*u}
    return Part('piston_crown', c, fin, 'machined', XH(G), 'forged Cr-Mo steel, chromium in the ring grooves', dict(ride='piston'))

def _ring(i):
    def f(P, G, u):
        zc, B = G.z_crown, G.B / 2; gp, h, w = P('piston.groove_pitch'), P('piston.ring_height'), P('piston.ring_width'); gh = P('piston.groove_height_upper' if i < 2 else 'piston.groove_height_lower')
        a = zc - P('piston.top_land') - i * gp - (gh - h) / 2
        r = revp([(B - w, a - h, .6*u), (B - w, a, .6*u), (B - 2*u, a), (B, a - 5*u, 4*u), (B, a - h + 5*u, 4*u), (B - 2*u, a - h)])
        gap = P('piston.ring_gap_hot'); lap = 45*u; ang = 90 * i
        if i == 0:   # gas tight lap joint: upper half cut one side, lower half the other
            c = [box(B - w - 5, B + 5, -gap/2, lap, a - h/2, a + 1), box(B - w*.45, B + 5, -lap, gap/2, a - h - 1, a - h/2 + .01)]
        else:        # oblique gap
            c = [Pos(B - w/2, 0, a - h/2) * Rot(30, 0, 0) * Box(w + 20, gap, h * 3)]
        r = Rot(0, 0, ang) * r.cut(*c)
        return Part(f'piston_ring_{i+1}', r, {'face': lambda f: is_cyl(f) and abs(crad(f) - B) < .6}, 'machined', XH(G), 'vermicular cast iron, chromium ceramic face', dict(ride='piston'))
    return f
for _i in range(4):
    _f = _ring(_i); part(f'piston_ring_{_i+1}')(_f)
COMMON = 'v6' + str(BORES)

@part('piston_skirt')
def piston_skirt(P, G, u):
    zc, R, Rb = G.z_crown, P('piston.skirt_diameter') / 2 + 1.5*u, P('piston.band_diameter') / 2; z = lambda d: zc - d * u; hb = P('piston.band_height'); zb = z(466)
    h, H = P('piston.crown_height'), P('piston.height')
    s = revp([(326*u, zc - h - 48*u), (326*u, zc - h), (R - 29*u, zc - h), (R - 29*u, zc - h + 18*u), (R - 14*u, zc - h + 18*u), (R - 1.5*u, zc - h + 14*u, 6*u), (R - 1.5*u, zc - h - 2*u),
              (R - 1.5*u, zb), (R - 11*u, zb), (R - 11*u, zb - hb), (R - 1.5*u, zb - hb), (R - 1.5*u, zc - H, 8*u), (R - 44*u, zc - H, 3*u), (R - 44*u, z(530), 20*u), (428*u, z(510), 10*u), (428*u, zc - h - 48*u, 3*u)])
    nb, rb = int(P('piston.bolts')), P('piston.wall_bore_r')
    s = cut(s, [Rot(0, 0, 360/nb*k) * cyl(27.5*u, zc - h - 60*u, zc - h + 5, rb, 0) for k in range(nb)], [Rot(0, 0, 360/nb*(k+.5)) * cyl(11*u, zc - h - 60*u, zc - h + 5, rb, 0) for k in range(nb)])
    band = revp([(R - 11*u + .05, zb - hb + .2), (Rb, zb - hb + .2), (Rb, zb - .2), (R - 11*u + .05, zb - .2)])
    return Part('piston_skirt', Compound([s, band]), {'band': lambda f: zb - hb - .1 < at(f)[2] < zb + .1 and (is_cyl(f) and abs(crad(f) - Rb) < .3), 'wall': cyl_r(R - 1.5*u)}, 'machined', XH(G), 'cast iron, bronze rubbing band', dict(ride='piston'))

@part('spray_plate')
def spray_plate(P, G, u):
    zc = G.z_crown; z = lambda d: zc - d * u; zr = zc - P('piston.crown_height') - 48*u
    pl = revp([(75*u, z(560)), (81*u, z(560)), (128*u, z(478), 12*u), (150*u, z(468)), (250*u, zr + 14*u), (322*u, zr), (322*u, z(394), 3*u), (255*u, z(394), 8*u), (205*u, z(405)), (150*u, z(416), 10*u), (112*u, z(428), 14*u), (96*u, z(480))])
    noz = []
    for r, d, tilt, dia, n, dn in BORES[1:]:
        t = {95: -7, 177: 1, 258: 8, 332: 13, 424: 20.5}[r]; r1 = r - (dn - 5 - d) * math.tan(math.radians(tilt)); top = dn + (18 if r < 400 else -115); r1 = r1 if r < 400 else r - (top - d) * math.tan(math.radians(tilt))
        L = (462 - top) / math.cos(math.radians(t))
        jet = revp([(3, 0), (6, 0), (9, -22), (9, -L), (6, -L), (6, -24), (3, -8)])
        one = Pos(0, 0, z(top)) * sized(Pos(r1, 0, 0) * Rot(0, t, 0) * jet, u)
        noz += [Rot(0, 0, 360 / n * (k + .5 * (n % 12 == 0))) * one for k in range(n)]
    return Part('spray_plate', Compound([pl] + noz), {'nozzle': lambda f: rad(f) > 60*u and f.area < 9e4*u*u and at(f)[2] > z(462)}, 'machined', XH(G), 'steel plate, steel jet nozzles', dict(ride='piston'))

@part('piston_rod')
def piston_rod(P, G, u):
    zc = G.z_crown; z = lambda d: zc - d * u; r, rb = P('piston.rod_diameter') / 2, P('piston.rod_bore') / 2; zf, ft = G.z_foot_rod, P('crosshead.foot_thickness')
    zt = zc - P('piston.crown_height') - 48*u; zl = zc - P('piston.height')
    prof = [(rb, zf), (rb, z(610), 10*u), (165*u, zt - 14*u, 20*u), (165*u, zt), (427*u, zt, 6*u), (427*u, zl, 5*u), (r, zl, 115*u), (r, zf + ft, 40*u), (r + 52*u, zf + ft, 4*u), (r + 52*u, zf)]
    s = revp(prof)
    fx, fy = P('crosshead.foot_x') / 2, P('crosshead.foot_y') / 2; c = 52*u
    foot = xyp([(-fx + c, -fy), (fx - c, -fy), (fx, -fy + c), (fx, fy - c), (fx - c, fy), (-fx + c, fy), (-fx, fy - c), (-fx, -fy + c)], zf, zf + ft) - cyl(rb, zf - 5, zf + ft + 5)
    s = s.fuse(foot)
    nb, rp = int(P('piston.bolts')), P('piston.wall_bore_r')
    t = [Rot(0, 0, 360/nb*k) * cyl(27.5*u, zl - 5, zt + 5, rp, 0) for k in range(nb)]
    t += [cyl(37*u, zf - 5, zf + ft + 5, a * 207*u, b * 193*u) for a in (-1, 1) for b in (-1, 1)]     # studs into the crosshead pin
    t += [Pos(0, b * (rb + 14*u), zf + 45*u) * Cylinder(36*u, 100*u) for b in (-1, 1)]                  # oil inlet slots
    s = s.cut(*t)
    po, ps = P('piston.oil_pipe') / 2, 6*u
    pipe = tube(po - ps, po, zf - 190*u, z(561))
    fin = {'ground': cyl_r(r), 'pipe': lambda f: is_cyl(f) and abs(crad(f) - po) < .3}
    return Part('piston_rod', Compound([s, pipe]), fin, 'machined', XH(G), 'forged steel, induction hardened running surface', dict(ride='piston'))

@part('piston_bolt')
def piston_bolt(P, G, u):
    zc = G.z_crown; z = lambda d: zc - d * u; zl = zc - P('piston.height'); nb, rp = int(P('piston.bolts')), P('piston.wall_bore_r')
    tb = P('piston.bolt_thread') / 2
    b = revp([(0, z(322)), (20*u, z(322)), (tb, z(327)), (tb, z(388)), (15*u, z(410), 12*u), (15*u, zl + 28*u, 12*u), (24*u, zl + 8*u), (24*u, zl - 92*u), (18*u, zl - 98*u), (18*u, zl - 112*u), (0, zl - 112*u)])
    n = revp([(24*u, zl - 39*u), (35*u, zl - 39*u), (38*u, zl - 36*u), (38*u, zl - 3*u), (35*u, zl), (24*u, zl)])
    return Part('piston_bolt', Compound([Rot(0, 0, 360/nb*k) * Pos(rp, 0, 0) * x for k in range(nb) for x in (b, n)]), {}, 'machined', XH(G), '34CrNiMo6 class elastic bolt', dict(ride='piston'))
