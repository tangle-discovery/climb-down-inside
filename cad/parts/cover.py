"""Hot end: forged cover, valve seat, cage, Nimonic spindle with vanes, air spring and hydraulic actuator, three injectors, starting valve, studs.
FD11 PDF 15 (exhaust valve assembly, printed sizes), FD11 PDF 6 and 7 (sections), TR2008 p17."""
from cad.lib import *
COMMON = 'v5'
FIX = dict(ride='fixed'); VAL = dict(ride='valve')
O = lambda G: (0, 0, G.z_joint)
OV = lambda G: (0, 0, G.z_valve)
up = lambda G, s: Pos(0, 0, G.z_joint) * s            # parts below are written with z = 0 at the liner joint

def stud_angles(P): a = P('cover.stud_angle'); return [q * 90 + b for q in range(4) for b in (a, 90 - a)]
def seat(P): return P('valve.disc_diameter') / 2, P('valve.disc_bottom'), P('valve.seat_throat') / 2
def inj_place(P, u, a): return Rot(0, 0, a) * Pos(P('cover.injector_tip_radius'), 0, 78*u) * Rot(0, P('cover.injector_tilt'), 0)

@part('cylinder_cover')
def cylinder_cover(P, G, u):
    B, W, R, H = G.B / 2, P('cover.width') / 2, P('cover.radius'), P('cover.height'); rc, zs, rt = seat(P); rg = P('liner.collar_radius') - 34*u
    prof = [(366*u, H), (366*u, 377*u), (327*u, 377*u), (327*u, 230*u), (322*u, 218*u), (278*u, zs + 44*u), (286*u, 178*u, 30*u), (360*u, 138*u, 90*u), (B - 18*u, 92*u, 40*u), (B + 6*u, 40*u, 30*u), (B + 6*u, 4*u), (B + 72*u, 4*u), (B + 75*u, 3.1*u), (B + 103*u, 3.1*u), (B + 106*u, 4*u),
            (rg - 2*u, 4*u, 4*u), (rg - 2*u, 128*u, 6*u), (rg + 72*u, 128*u), (rg + 72*u, 154*u, 14*u), (1000*u, 154*u), (1000*u, H - 70*u), (640*u, H - 70*u, 60*u), (560*u, H - 12*u, 30*u), (440*u, H)]
    s = revp(prof) & xyp([(W * sx, W * sy) for sx, sy in ((1, 1), (-1, 1), (-1, -1), (1, -1))], -5, H + 5) & cyl(R, -5, H + 5)
    t = []
    rs = P('cover.stud_circle_radius'); t += [Rot(0, 0, a) * cyl(P('cover.stud_diameter') / 2 + 6*u, 0, H + 5, rs, 0) for a in stud_angles(P)]
    pocket = revp([(0, -40*u), (12*u, -40*u), (12*u, 22*u), (34*u, 48*u), (34*u, 150*u), (52*u, 172*u), (52*u, 330*u), (64*u, 345*u), (64*u, 900*u), (0, 900*u)])
    t += [inj_place(P, u, a) * pocket for a in P('cover.injector_angles')]
    sv = Rot(0, 0, P('cover.starting_valve_angle')) * Pos(478*u, 0, 0)
    t += [sv * revp([(0, 40*u), (30*u, 40*u), (30*u, 150*u), (58*u, 176*u), (58*u, 330*u), (74*u, 345*u), (74*u, 900*u), (0, 900*u)]), sv * xcyl(62*u, 40*u, 600*u, 0, 352*u)]
    t += [cyl(34*u, H - 220*u, H + 5, sx * P('valve.cage_stud_x'), 0) for sx in (-1, 1)]
    n = int(P('cover.cooling_bores'))
    p, q = (rg + 10*u, 0, 58*u), (322*u, 0, 202*u)
    ang = [360 / n * (k + .5) for k in range(n)]; keep = [a for a in ang if min(abs((a - b + 180) % 360 - 180) for b in (*P('cover.injector_angles'), P('cover.starting_valve_angle'))) > 7.5]
    t += [Rot(0, 0, a) * x for a in keep for x in (rod(p, q, 11*u), cyl(9*u, 196*u, 385*u, 341*u, 0))]
    s = s.cut(*t)
    fin = {'hot': lambda f: at(f)[2] - G.z_joint < 212*u and rad(f) < 60*u and crad(f) == 0 and at(f)[2] - G.z_joint > 20*u or 0 < at(f)[2] - G.z_joint < 215*u and rad(f) < B and crad(f) == 0 and f.area > 2e4*u*u,
           'bore': lambda f: abs(crad(f) - 366*u) < 1 or abs(crad(f) - 327*u) < 1 or abs(crad(f) - 64*u) < .5, 'painted': lambda f: at(f)[2] - G.z_joint > 150*u and (is_plane(f) and rad(f) > 60*u or abs(crad(f) - R) < 1)}
    return Part('cylinder_cover', up(G, s), fin, 'machined', O(G), 'forged steel 13CrMo4-5 class, clad below the nozzles', FIX)

@part('cover_stud')
def cover_stud(P, G, u):
    r, H, zt = P('cover.stud_diameter') / 2, P('cover.height') - 70*u, P('cover.stud_top'); zj = G.z_jacket1 - G.z_joint; rs = P('cover.stud_circle_radius')
    b = revp([(0, zj - 238*u), (r - 12*u, zj - 238*u), (r - 9*u, zj - 230*u), (r - 9*u, zj - 40*u), (r - 14*u, zj + 10*u, 10*u), (r - 14*u, H - 60*u, 10*u), (r, H - 20*u), (r, zt - 8*u), (r - 7*u, zt), (0, zt)])
    nut = roundnut(96*u, H, H + 92*u) - cyl(r, H - 5, H + 200*u)
    nut = nut.cut(*[Rot(0, 0, 60 * k) * xcyl(7*u, 80*u, 120*u, 0, H + 60*u) for k in range(6)])
    return Part('cover_stud', up(G, Compound([Rot(0, 0, a) * Pos(rs, 0, 0) * q for a in stud_angles(P) for q in (b, nut)])), {}, 'machined', O(G), '34CrNiMo6 class elastic stud', FIX)

@part('valve_seat')
def valve_seat(P, G, u):
    rd, zs, rt = seat(P)
    s = revp([(rt, 376*u, 6*u), (rt, zs + 72*u, 10*u), (rt + 3*u, zs + 38*u + (rd - rt - 3*u) * .7 + .1*u), (rd - 2*u, zs + 39.4*u), (rd + 5*u, zs + 41*u, 2*u), (rd + 14*u, zs + 50*u, 4*u), (320*u, 219*u), (325*u, 231*u), (325*u, 376*u)])
    n = int(P('cover.cooling_bores')) // 2
    s = s.cut(*[Rot(0, 0, 360 / n * k) * rod((310*u, 0, 372*u), (rd + 16*u, 0, zs + 70*u), 8*u) for k in range(n)])
    return Part('valve_seat', up(G, s), {'hot': lambda f: rad(f) < 1 and at(f)[2] < G.z_joint + zs + 90*u}, 'machined', O(G), 'heat treated Cr-Mo-V steel, water cooled', FIX)

@part('exhaust_valve')
def exhaust_valve(P, G, u):
    rd, zs, rt = seat(P); rs = P('valve.stem_diameter') / 2; L = P('valve.spindle_length')
    E = [Polyline((0, 0, 0), (rd - 24*u, 0, 0)).edge(), *Polyline((rd - 24*u, 0, 0), (rd - 6*u, 0, 6*u), (rd, 0, 18*u), (rd, 0, 38*u), (rd - 30*u, 0, 59*u), (rd - 44*u, 0, 66*u)).edges(),
         Spline((rd - 44*u, 0, 66*u), (150*u, 0, 118*u), (86*u, 0, 200*u), (rs + 14*u, 0, 300*u), tangents=[(-1, 0, .33), (0, 0, 1)]),
         *Polyline((rs + 14*u, 0, 300*u), (rs + 14*u, 0, 352*u), (rs, 0, 364*u), (rs, 0, L - 130*u), (rs - 7*u, 0, L - 122*u), (rs - 7*u, 0, L - 96*u), (rs, 0, L - 88*u), (rs, 0, L - 10*u), (rs - 8*u, 0, L), (0, 0, L), (0, 0, 0)).edges()]
    s = revolve(make_face(Wire(E)), Axis.Z)
    z0, z1 = 364*u, 513*u
    hub = revp([(rs - 4*u, z0), (rs + 14*u, z0), (rs + 24*u, z0 + 16*u, 8*u), (rs + 24*u, z1 - 16*u, 8*u), (rs + 14*u, z1), (rs - 4*u, z1)])
    van = [Rot(0, 0, 60 * k) * Pos(100*u, 0, (z0 + z1) / 2) * Rot(13, 0, 0) * extrude(Plane.YZ * RectangleRounded(12*u, 138*u, 5*u), amount=40*u, both=True) for k in range(6)]
    s = s.fuse(hub, *van)
    fin = {'hot': lambda f: at(f)[2] - G.z_valve < 366*u, 'chrome': lambda f: abs(crad(f) - rs) < .5}
    return Part('exhaust_valve', Pos(0, 0, G.z_valve) * s, fin, 'machined', OV(G), 'Nimonic 80A, chromium plated stem', VAL)

@part('air_spring_piston')
def air_spring_piston(P, G, u):
    z0 = 1622*u - P('valve.disc_bottom'); rs = P('valve.stem_diameter') / 2
    s = revp([(rs + .2, z0), (118*u, z0, 4*u), (118*u, z0 + 60*u), (108*u, z0 + 60*u), (108*u, z0 + 74*u), (118*u, z0 + 74*u), (118*u, z0 + 232*u, 4*u), (86*u, z0 + 232*u), (86*u, z0 + 110*u, 16*u), (rs + 14*u, z0 + 110*u, 10*u), (rs + 14*u, z0 + 232*u), (rs + .2, z0 + 232*u)])
    pist = revp([(0, P('valve.spindle_length') + .2), (46*u, P('valve.spindle_length') + .2), (62*u, P('valve.spindle_length') + 14*u), (62*u, P('valve.spindle_length') + 150*u, 5*u), (0, P('valve.spindle_length') + 150*u)])
    return Part('air_spring_piston', Pos(0, 0, G.z_valve) * Compound([s, pist]), {'ground': lambda f: crad(f) > 60*u}, 'machined', OV(G), 'steel', VAL)

@part('valve_cage')
def valve_cage(P, G, u):
    H, zt = P('cover.height'), P('cover.height') + P('valve.cage_height'); yo, zo, el = P('valve.outlet_y'), P('valve.outlet_z'), math.radians(P('valve.outlet_angle')); bo, fo = P('valve.outlet_bore') / 2, P('valve.outlet_flange') / 2
    xs = P('valve.cage_stud_x'); d = Vector(0, math.cos(el), math.sin(el)); end = Vector(0, yo, zo); rt = P('valve.seat_throat') / 2
    path = Spline((0, 0, 377*u), (0, 60*u, 760*u), tuple(end), tangents=[(0, 0, 1), tuple(d)])
    path2 = Spline((0, 0, 520*u), (0, 78*u, 800*u), tuple(end), tangents=[(0, .06, 1), tuple(d)])
    core = revp([(0, 377*u), (324*u, 377*u), (324*u, 520*u, 10*u), (364*u, 530*u), (364*u, H + 210*u, 60*u), (330*u, H + 330*u, 120*u), (330*u, zt - 200*u, 90*u), (300*u, zt - 60*u), (300*u, zt), (0, zt)]) & box(-900*u, 900*u, -370*u, 330*u, 0, 3000*u)
    duct = sweep(Plane(path2 @ 0, z_dir=path2 % 0) * Circle(bo + 62*u), path=path2)
    fl = Plane(end, z_dir=d) * (Pos(0, 0, -26*u) * Cylinder(fo, 52*u))
    # shoulders at the top carry the two long elastic studs
    sh = xyp([(-xs - 92*u, -92*u, 80*u), (-240*u, -300*u, 90*u), (240*u, -300*u, 90*u), (xs + 92*u, -92*u, 80*u), (xs + 92*u, 92*u, 80*u), (240*u, 250*u, 60*u), (-240*u, 250*u, 60*u), (-xs - 92*u, 92*u, 80*u)], zt - 190*u, zt - 42*u)
    s = core.fuse(duct, sh, fl)
    gas = sweep(Plane(path @ 0, z_dir=path % 0) * Circle(bo - 2*u), path=path)
    t = [gas, Plane(end, z_dir=d) * (Pos(0, 0, 10*u) * Cylinder(bo, 60*u)), revp([(0, 370*u), (rt, 370*u), (rt, 390*u), (bo - 2*u, 520*u), (0, 520*u)])]
    rs = P('valve.stem_diameter') / 2; t += [cyl(rs + 24*u, 700*u, zt + 5)]
    t += [cyl(64*u, 0, zt + 5, sx * xs, 0) for sx in (-1, 1)]
    t += [Plane(end, z_dir=d) * (Rot(0, 0, 360 / 20 * k) * Pos(fo - 32*u, 0, 0) * Cylinder(10.5*u, 90*u)) for k in range(20)]
    # water space on the fuel side
    t += [(tube(bo + 40*u, 330*u, 470*u, 700*u) & box(-250*u, 250*u, -335*u, -20*u, 400*u, 800*u))]
    s = s.cut(*t)
    guide = tube(rs + .3*u, rs + 23.5*u, zt - 420*u, zt - 2)
    cov = [Pos(x * u, -352*u if False else -364*u, z) * Rot(90, 0, 0) * Cylinder(62*u, 26*u) for x, z in ((0, 700*u),)]
    fin = {'gas': lambda f: f.geom_type not in (GeomType.PLANE, GeomType.CYLINDER) and False, 'machined': lambda f: is_plane(f) and (abs(at(f)[2] - G.z_joint - zt) < 1 or abs(Vector(*at(f)).sub(Vector(0, yo, zo + G.z_joint)).length) < 12*u) or crad(f) > 0 and abs(crad(f) - 324*u) < 1,
           'guide': lambda f: abs(crad(f) - rs - .3*u) < .1 or abs(crad(f) - rs - 23.5*u) < .1}
    return Part('valve_cage', up(G, Compound([s, guide] + cov)), fin, 'cast', O(G), 'nodular cast iron, spindle guide in cast iron', FIX)

@part('valve_cage_stud')
def valve_cage_stud(P, G, u):
    zt = P('cover.height') + P('valve.cage_height') - 42*u; xs, H = P('valve.cage_stud_x'), P('cover.height')
    b = revp([(0, H - 214*u), (30*u, H - 214*u), (33*u, H - 206*u), (33*u, H + 10*u), (26*u, H + 40*u, 10*u), (26*u, zt - 60*u, 10*u), (33*u, zt - 30*u), (33*u, zt + 200*u), (28*u, zt + 206*u), (0, zt + 206*u)])
    sl = tube(34*u, 60*u, zt, zt + 60*u); n = roundnut(62*u, zt + 60*u, zt + 124*u) - cyl(33*u, zt, zt + 300*u)
    return Part('valve_cage_stud', up(G, Compound([Pos(s * xs, 0, 0) * q for s in (-1, 1) for q in (b, sl, n)])), {}, 'machined', O(G), '34CrNiMo6 class elastic stud', FIX)

@part('valve_actuator')
def valve_actuator(P, G, u):
    z0 = P('cover.height') + P('valve.cage_height'); H = P('valve.actuator_height'); rs = P('valve.stem_diameter') / 2
    low = revp([(rs + 30*u, z0), (268*u, z0, 4*u), (268*u, z0 + 62*u, 14*u), (196*u, z0 + 190*u, 60*u), (186*u, z0 + 300*u, 40*u), (186*u, z0 + 440*u, 20*u), (206*u, z0 + 462*u), (206*u, z0 + 500*u), (120*u, z0 + 500*u), (120*u, z0 + 74*u), (rs + 30*u, z0 + 74*u)])
    mid = revp([(rs + 6*u, z0 + 500.5*u), (206*u, z0 + 500.5*u), (206*u, z0 + 548*u), (rs + 6*u, z0 + 548*u)])
    top = revp([(63*u, z0 + 548.5*u), (206*u, z0 + 548.5*u), (206*u, z0 + 588*u, 6*u), (150*u, z0 + 620*u, 40*u), (150*u, z0 + H - 14*u), (138*u, z0 + H), (0, z0 + H), (0, z0 + H - 84*u), (63*u, z0 + H - 84*u)])
    zp = 2232*u; port = xyp(rect(-112*u, 112*u, -205*u, 0, 30*u), zp - 112*u, zp + 112*u)
    top = top.fuse(port - cyl(140*u, 0, 3000*u)).cut(ycyl(44*u, -260*u, -20*u, 0, zp))
    knob = revp([(0, z0 + H + .5), (48*u, z0 + H + .5), (57*u, z0 + H + 8*u), (57*u, z0 + H + 80*u), (50*u, z0 + H + 85*u), (0, z0 + H + 85*u)])
    bolts = [Rot(0, 0, 45 * k + 22.5) * (cyl(14*u, z0 + 400*u, z0 + 588*u, 178*u, 0) + hexnut(44*u, z0 + 588*u, z0 + 616*u, 178*u, 0)) for k in range(8)]
    base = [Rot(0, 0, 90 * k + 45) * (hexnut(55*u, z0 + 62*u, z0 + 100*u, 236*u, 0)) for k in range(4)]
    disc = [revp([(rs + 6*u, z0 + 78*u + 13*u * i), (110*u, z0 + 78*u + 13*u * i + (6*u if i % 2 else 0)), (110*u, z0 + 86*u + 13*u * i + (6*u if i % 2 else 0)), (rs + 6*u, z0 + 86*u + 13*u * i)]) for i in range(3)]
    return Part('valve_actuator', up(G, Compound([low, mid, top, knob] + bolts + base + disc)), {'machined': lambda f: is_plane(f) or crad(f) in (0,) and False or crad(f) and crad(f) < 121*u}, 'painted', O(G), 'nodular cast iron air cylinder, steel hydraulic cylinder', FIX)

def _injector(k):
    def f(P, G, u):
        tip = revp([(0, -14*u), (7*u, -10*u), (10*u, 0), (10*u, 26*u), (30*u, 50*u), (32*u, 148*u), (50*u, 174*u), (50*u, 328*u), (61*u, 347*u), (61*u, 560*u, 4*u), (44*u, 575*u), (44*u, 640*u, 4*u), (32*u, 648*u), (32*u, 745*u), (24*u, 752*u), (0, 752*u)])
        a = P('cover.injector_angles')[k]
        t = [Rot(0, 0, 72 * j) * rod((0, 0, 4*u), (22*u, 0, -4*u), 1.1*u) for j in range(5)]
        arm = xzp([(-54*u, 575.5*u, 8*u), (150*u, 575.5*u, 20*u), (150*u, 622*u, 20*u), (-54*u, 622*u, 8*u)], -44*u, 44*u) - cyl(45*u, 560*u, 640*u)
        arm = arm - cyl(15*u, 560*u, 640*u, 112*u, 0); st = cyl(14*u, 470*u, 690*u, 112*u, 0) + hexnut(42*u, 622.5*u, 650*u, 112*u, 0)
        hp = [rod((28*u, s * 26*u, 610*u) if False else (0, s * 30*u, 690*u), (0, s * 92*u, 690*u), 13*u) for s in (-1, 1)]
        s = up(G, inj_place(P, u, a) * Compound([tip.cut(*t).fuse(*hp), arm, st]))
        return Part(f'injector_{k+1}', s, {'hot': lambda f: at(f)[2] < G.z_joint + 150*u}, 'machined', O(G), 'steel body, Stellite atomiser', FIX)
    return f
for _k in range(3): part(f'injector_{_k+1}')(_injector(_k))

@part('starting_valve')
def starting_valve(P, G, u):
    s = Rot(0, 0, P('cover.starting_valve_angle')) * Pos(478*u, 0, 0) * Compound([
        revp([(0, 88*u), (26*u, 88*u), (28*u, 150*u), (56*u, 178*u), (56*u, 326*u), (72*u, 347*u), (72*u, 640*u), (96*u, 640*u), (96*u, 700*u, 6*u), (78*u, 712*u), (78*u, 800*u, 8*u), (40*u, 812*u), (40*u, 838*u), (0, 838*u)])
        .cut(*[Rot(0, 0, 60 * j) * xcyl(20*u, 40*u, 90*u, 0, 352*u) for j in range(6)])] + [Rot(0, 0, 90 * j + 45) * hexnut(36*u, 700*u, 726*u, 86*u, 0) for j in range(4)])
    return Part('starting_valve', up(G, s), {}, 'machined', O(G), 'steel', FIX)
