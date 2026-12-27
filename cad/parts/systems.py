"""Outside the cylinders: scavenge receiver with coolers and separators under the turbochargers, manifold, rails, supply unit, platforms and ladders.
FD11 PDF 5 (outline), p6 (cross section), p14 and p16 (supply unit), p38. Shapes here are simpler than inside the engine; sizes off the outline are +/-2%."""
from cad.lib import *
COMMON = 'v5'
FIX = dict(ride='fixed')
def nt(P, G): return max(1, math.ceil(G.n * P('turbo.count_per_cylinder') - .05))
def tc_x(P, G):
    a, b = -G.p / 2, G.x(G.n) + G.p / 2; n = nt(P, G); return [a + (b - a) * (i + .5) / n for i in range(n)]
def ends(G): return G.x(1) - G.p / 2, G.x(G.n) + G.p / 2
ENG = dict(group='engine', extras=FIX)
xs_of = lambda P, G: ends(G)
def zman(P, G): return G.z_jacket1 + P('layout.manifold_z_above_jacket')
def ztc(P, G): return G.z_jacket1 + P('layout.turbocharger_z_above_jacket')

@part('scavenge_receiver', 'engine')
def scavenge_receiver(P, G, u):
    a, b = ends(G); yj = P('jacket.half_width'); zc = G.z_jacket1 - 1130*u; r = 1000*u; t = 16*u
    o = [(yj, zc + 860*u), (yj + 60*u, zc + 860*u), (yj + 700*u, zc + 780*u, 500*u), (yj + 1060*u, zc, 900*u), (yj + 700*u, zc - 830*u, 500*u), (yj, zc - 960*u)]
    s = yzp(o, a, b) - yzp([(p[0] + (0 if i in (0, 5) else -t if i > 1 else 0), p[1] + (-t if i < 2 else t if i > 3 else 0) - (1 if i == 0 else 0), *p[2:]) for i, p in enumerate(o)], a + t, b - t)
    man = [xzp(rect(x - 240*u, x + 240*u, zc - 340*u, zc + 340*u, 160*u), yj + 1100*u - 200*u, yj + 1100*u + 200*u) for x in ()]
    rings = [yzp(o, x - 9*u, x + 9*u) - yzp([(p[0] + (.0 if i in (0, 5) else -110*u if i > 1 else 0), p[1] + (-110*u if i < 2 else 110*u if i > 3 else 0), *p[2:]) for i, p in enumerate(o)], x - 20*u, x + 20*u) for x in G.bearings()[1:-1]]
    endh = [Pos(x, yj + 560*u, zc) * Rot(0, 90, 0) * extrude(SlotOverall(620*u, 440*u), amount=30*u, both=True) for x in (a, b)]
    flange = [xzp(rect(G.x(i) - 640*u, G.x(i) + 640*u, zc - 960*u + 30*u, zc + 60*u, 40*u), yj - .5, yj + 34*u) - xzp(rect(G.x(i) - 560*u, G.x(i) + 560*u, zc - 860*u, zc - 30*u, 130*u), yj - 50*u, yj + 90*u) for i in range(1, G.n + 1)]
    return Part('scavenge_receiver', Compound([s] + rings + endh + flange), {}, 'plate', material='steel plate S275, welded', **ENG)

@part('exhaust_manifold', 'engine')
def exhaust_manifold(P, G, u):
    a, b = ends(G); z, y = zman(P, G), P('layout.manifold_y'); r = 1010*u; t = 22*u; e = 330*u; mid = (a + b) / 2
    s = Pos(0, y, z) * (revx([(0, a - 100*u), (r * .55, a - 70*u, 300*u), (r, a + e, 300*u), (r, b - e, 300*u), (r * .55, b + 70*u, 300*u), (0, b + 100*u)]) - revx([(0, a - 100*u + t), (r * .55 - t, a - 70*u + t, 300*u), (r - t, a + e, 300*u), (r - t, b - e, 300*u), (r * .55 - t, b + 70*u - t, 300*u), (0, b + 100*u - t)]))
    bell = [Pos(0, y, z) * revx([(r - 2, mid + d - 26*u), (r + 46*u, mid + d - 26*u, 20*u), (r + 46*u, mid + d + 26*u, 20*u), (r - 2, mid + d + 26*u)]) for d in (-200*u, -100*u, 0, 100*u, 200*u)]
    bands = [Pos(0, y, z) * (xcyl(r + 5*u, x - 18*u, x + 18*u) - xcyl(r + .5, x - 30*u, x + 30*u)) for x in G.bearings()]
    feet = [box(x - 200*u, x + 200*u, y - 260*u, y + 260*u, G.z_jacket1 - 260*u, z - r * .93).cut(box(x - 170*u, x + 170*u, y - 300*u, y + 300*u, G.z_jacket1 - 200*u, z - r - 60*u)) for x in G.bearings()[1:-1:3]]
    return Part('exhaust_manifold', Compound([s] + bell + bands + feet), {}, 'painted', material='steel 16Mo3 class, lagged and sheeted', **ENG)

@part('exhaust_pipe', 'cylinder')
def exhaust_pipe(P, G, u):
    el = math.radians(P('valve.outlet_angle')); y0, z0 = P('valve.outlet_y'), G.z_joint + P('valve.outlet_z'); y1, z1 = P('layout.manifold_y'), zman(P, G); ro = P('valve.outlet_bore') / 2 + 14*u
    n = lambda a, b, L: tuple(x + y * L for x, y in zip(a, b)); d = (0, math.cos(el), math.sin(el)); q0 = n((0, y0, z0), d, 1.5*u); k0 = n(q0, d, 150*u); v = (y1 - k0[1], z1 - k0[2]); e = (0, v[0] / math.hypot(*v), v[1] / math.hypot(*v)); L = math.hypot(*v) - 860*u; q1 = n(k0, e, L)          # square to the flange of the cage first, then straight to the manifold
    s = pipe([q0, k0, q1], ro) - pipe([n(q0, d, -9*u), k0, n(q1, e, 9*u)], ro - 14*u); pl = Plane(origin=k0, z_dir=e); f = [Plane(origin=q0, z_dir=d) * tube(ro + .5, P('valve.outlet_flange') / 2, 0, 40*u)]
    bel = [pl * (revp([(0, L * .38 + i * 46*u), (ro + 34*u, L * .38 + i * 46*u + 8*u, 8*u), (ro + 34*u, L * .38 + i * 46*u + 26*u, 8*u), (0, L * .38 + i * 46*u + 34*u)]) - cyl(ro + .5, -9e3*u, 9e3*u)) for i in range(5)]
    return Part('exhaust_pipe', Compound([s] + f + bel), {'hot': lambda f_: True}, 'hot', (0, 0, G.z_joint), 'heat resisting steel, expansion piece', FIX)

@part('turbocharger', 'engine', lambda G: nt(G.P, G))
def turbocharger(P, G, u):
    """Axial turbine, radial compressor, silencer: outline of the MET83SE II as drawn on FD11 PDF 5, 6 and 165. Shaft along the engine."""
    turb = revx([(0, -900*u), (420*u, -900*u, 60*u), (640*u, -780*u, 120*u), (800*u, -560*u, 200*u), (800*u, -140*u, 200*u), (520*u, 40*u, 120*u), (470*u, 40*u), (470*u, 420*u, 60*u), (640*u, 470*u, 60*u), (640*u, 520*u), (0, 520*u)])
    vol = [Rot(30 * k, 0, 0) * Pos(690*u, 0, 520*u + 0 * k) * Sphere((165 + 9 * k) * u) for k in range(12)]
    volute = Pos(690*u, 0, 0) * Rot(0, 90, 0) * Torus(560*u, 215*u); core = revx([(0, 500*u), (560*u, 500*u), (640*u, 560*u, 60*u), (640*u, 860*u, 80*u), (420*u, 930*u), (0, 930*u)])
    sil = revx([(0, 930*u), (430*u, 930*u), (500*u, 1010*u), (800*u, 1010*u, 30*u), (800*u, 1090*u, 30*u), (560*u, 1090*u), (560*u, 1720*u), (800*u, 1720*u, 30*u), (800*u, 1830*u, 40*u), (0, 1830*u)])
    fins = [xcyl(790*u, x * u, (x + 22) * u) - xcyl(560*u, x * u - 5, (x + 22) * u + 5) for x in range(1140, 1700, 78)]
    a = math.radians(60); inn = Pos(-560*u, 0, 0) * rod((0, -300*u, 300*u), (0, -900*u, 1200*u), 330*u); out = box(-560*u, 80*u, 160*u, 700*u, 100*u, 1040*u); foot = [box(x0 * u, x1 * u, -520*u, 520*u, -(P('layout.turbocharger_z_above_jacket')), -430*u) for x0, x1 in ((-620, -120), (120, 430))]
    leg = [Pos(690*u, 0, 0) * rod((0, 480*u, -300*u), (0, 480*u, -P('layout.turbocharger_z_above_jacket')), 230*u)]
    bolts = [xcyl(20*u, 505*u, 560*u, 600*u * math.cos(q), 600*u * math.sin(q)) for q in np.radians(range(0, 360, 20))]
    s = turb.fuse(core, volute, inn, out, *foot, *leg)
    return Part('turbocharger', Pos(0, P('layout.turbocharger_y'), ztc(P, G)) * Compound([s, sil] + fins + bolts), {'machined': lambda f: f.area < 1.2e4*u*u, 'painted': lambda f: at(f)[0] > 935*u}, 'cast', material='cast iron casings, nickel alloy turbine blades, aluminium compressor wheel', **ENG)

@part('air_cooler', 'engine', lambda G: nt(G.P, G))
def air_cooler(P, G, u):
    z1, z0 = -90*u, -1010*u; y0, y1 = 3300*u, 5200*u; hx = 1180*u
    s = yzp([(y0, z0), (y1, z0), (y1, z1 + 0*u), (y0 + 120*u, z1, 300*u), (y0, z1 - 300*u)], -hx, hx); c = [box(-hx - 210*u, -hx, y0 + 180*u, y1 - 120*u, z0 + 90*u, z1 - 160*u), box(hx, hx + 190*u, y0 + 180*u, y1 - 120*u, z0 + 90*u, z1 - 160*u)]
    fr = [box(x - 14*u, x + 14*u, y1, y1 + 60*u, z0, z1) for x in np.linspace(-hx + 14*u, hx - 14*u, 6)] + [box(-hx, hx, y1, y1 + 60*u, z - 14*u, z + 14*u) for z in (z0 + 14*u, (z0 + z1) / 2, z1 - 14*u)]
    b = [xcyl(17*u, -hx - 236*u, -hx - 205*u, y, z) for y in np.linspace(y0 + 215*u, y1 - 155*u, 9) for z in (z0 + 120*u, z1 - 190*u)]
    n = [Pos(-hx - 210*u - 90*u, y, (z0 + z1) / 2) * Rot(0, 90, 0) * (Cylinder(150*u, 200*u) - Cylinder(125*u, 300*u)) for y in (y0 + 560*u, y1 - 480*u)]
    return Part('air_cooler', Pos(0, 0, G.z_jacket1) * Compound([s] + c + fr + b + n), {'machined': lambda f: f.area < 4e3*u*u}, 'painted', material='steel casing, copper alloy finned tubes', **ENG)

@part('water_separator', 'engine', lambda G: nt(G.P, G))
def water_separator(P, G, u):
    yj = P('jacket.half_width'); y0 = yj + 1010*u; z1, z0 = -1030*u, -2850*u; hx = 1290*u; t = 14*u
    o = [(y0 + 80*u, z1), (5230*u, z1), (5230*u, z1 - 300*u, 200*u), (4700*u, z0, 700*u), (3000*u, z0, 700*u), (y0 - 60*u, z1 - 1000*u, 200*u)]
    s = yzp(o, -hx, hx) - yzp([(o[0][0] + t, z1 + 5), (o[1][0] - t, z1 + 5), (5230*u - t, z1 - 300*u, 190*u), (4700*u - t, z0 + t, 690*u), (3000*u + t, z0 + t, 690*u), (y0 - 60*u + t, z1 - 1000*u, 190*u)], -hx + t, hx - t)
    van = [Pos(-hx + 60*u + i * 98*u, 2900*u, z1 - 760*u) * Rot(0, 0, a) * Box(5*u, 150*u, 900*u) for i in range(26) for a in (32,)]
    mh = [Pos(x * hx, 4000*u, z1 - 760*u) * Rot(0, 90, 0) * extrude(SlotOverall(640*u, 460*u), amount=34*u, both=True) for x in (-1, 1)]
    return Part('water_separator', Pos(0, 0, G.z_jacket1) * Compound([s] + van + mh), {'machined': lambda f: abs(f.area - 135000*u*u) < 2e4*u*u}, 'plate', material='steel plate casing, stainless vanes', **ENG)

@part('aux_blower', 'engine', lambda G: nt(G.P, G))
def aux_blower(P, G, u):
    y, z = 2180*u, 560*u
    s = revx([(0, -240*u), (610*u, -240*u, 60*u), (610*u, 200*u, 60*u), (0, 200*u)]).fuse(box(-240*u, 200*u, -20*u, 610*u, -560*u, 0)); m = revx([(0, 205*u), (300*u, 205*u, 10*u), (300*u, 880*u, 40*u), (120*u, 900*u), (0, 900*u)]); f = [Rot(20 * k, 0, 0) * box(260*u, 840*u, 298*u, 322*u, -5*u, 5*u) for k in range(18)]
    b = [xcyl(12*u, 200*u, 222*u, 560*u * math.cos(q), 560*u * math.sin(q)) for q in np.radians(range(0, 360, 24))]
    return Part('aux_blower', Pos(0, y, G.z_jacket1 + z) * Compound([s, m] + f + b), {'machined': lambda f_: f_.area < 2e3*u*u}, 'painted', material='cast iron casing, electric motor', **ENG)

@part('supply_unit', 'engine')
def supply_unit(P, G, u):
    x0 = (G.x(G.gear_after) + G.x(G.gear_after + 1)) / 2 if G.gear_after else -G.p / 2 - 0; y, z = P('layout.gear_y')[3] * P.kbs, P('layout.gear_z')[3] * P.kbs
    sec = [(y - 640*u, z - 330*u, 60*u), (y - 560*u, z + 380*u, 60*u), (y - 330*u, z + 560*u, 60*u), (y + 330*u, z + 560*u, 60*u), (y + 560*u, z + 380*u, 60*u), (y + 560*u, z - 420*u, 60*u), (y + 330*u, z - 700*u, 60*u), (y - 380*u, z - 700*u, 60*u)]
    h = yzp(sec, x0 + 300*u, x0 + 2055*u); g = yzp([(a + (y - a) * .02, b, *c) for a, b, *c in sec], x0 - 420*u, x0 + 290*u)
    win = [xzp(rect(x0 + (430 + 400 * i) * u, x0 + (700 + 400 * i) * u, z - 160*u, z + 90*u, 50*u), y - 700*u, y - 560*u) for i in range(4)]
    pumps, pipes_ = [], []
    for i in range(4):
        for a in (-25, 25):
            T = Pos(x0 + (520 + 400 * i) * u, y, z) * Rot(a, 0, 0)
            pumps += [T * revp([(0, 520*u), (150*u, 520*u), (150*u, 640*u, 10*u), (118*u, 660*u), (118*u, 1020*u, 10*u), (96*u, 1040*u), (96*u, 1190*u, 14*u), (50*u, 1200*u), (50*u, 1300*u), (0, 1300*u)]), T * box(-140*u, 140*u, -150*u, 150*u, 640*u, 690*u)]
            pipes_.append(Pos(x0 + (520 + 400 * i) * u, y, z) * pipe([(0, -math.sin(math.radians(a)) * 1300*u, math.cos(math.radians(a)) * 1300*u), (0, -math.sin(math.radians(a)) * 1420*u, 1440*u), (0, 0, 1600*u)], 28*u))
    acc = Pos(0, y, z + 1600*u) * revx([(0, x0 + 330*u), (96*u, x0 + 330*u, 10*u), (96*u, x0 + 1920*u, 10*u), (0, x0 + 1920*u)])
    servo = [Pos(x0 - 420*u, y + 400*u * math.cos(q), z + 400*u * math.sin(q)) * revx([(0, 0), (165*u, 0), (165*u, -90*u, 10*u), (120*u, -110*u), (120*u, -430*u, 20*u), (0, -430*u)]) for q in np.radians(range(30, 390, 60))]
    brk = [yz([(y + 560*u, z + 300*u), (-1500*u, z + 300*u), (-1610*u, z - 700*u), (y + 330*u, z - 700*u)], x - 20*u, x + 20*u) for x in (x0 + 320*u, x0 + 1180*u, x0 + 2030*u)]
    bol = [xcyl(17*u, x0 + 2055*u, x0 + 2080*u, a + (y - a) * .06, b + (z - b) * .06) for a, b, *_ in sec]
    return Part('supply_unit', Compound([h.cut(*win), g] + pumps + pipes_ + [acc] + servo + brk + bol), {'machined': lambda f: crad(f) and (abs(crad(f) - 28*u) < 1 or abs(crad(f) - 118*u) < 1 or abs(crad(f) - 96*u) < 1)}, 'painted', material='nodular cast iron housing, hardened steel pump elements', **ENG)

@part('rail_unit', 'engine', lambda G: G.n)
def rail_unit(P, G, u):
    """One cylinder's length of the rail casing: open frame, injection control and valve control blocks."""
    h = G.p / 2 - 6*u; y0, y1, z0, z1 = -2640*u, -1660*u, 60*u, 1240*u; t = 12*u
    cas = [box(-h, h, y0, y1, z0, z0 + 40*u), box(-h, h, y0, y1, z1 - t, z1), box(-h, h, y1 - t, y1, z0 + 380*u, z1), box(-h, -h + 40*u, y0, y1, z0, z1).cut(box(-h - 5, h, y0 + 90*u, y1 - 90*u, z0 + 420*u, z1 - 90*u), box(-h - 5, h, y0 + 90*u, y1 - 90*u, z0 + 90*u, z0 + 330*u))]
    lid = box(-h + 45*u, h - 5*u, y0 - t, y0, z0 + 440*u, z1 - 30*u); han = [pipe([(x, y0 - t, z0 + 700*u), (x, y0 - t - 60*u, z0 + 700*u), (x, y0 - t - 60*u, z0 + 880*u), (x, y0 - t, z0 + 880*u)], 10*u) for x in (-h * .6, h * .6)]
    icu = [box(-330*u, 60*u, -1960*u, -1720*u, z0 + 330*u, z0 + 640*u)] + [rod((x * u, -1840*u, z0 + 640*u), (x * u, -1840*u, z0 + 790*u), 40*u) for x in (-270, -135, 0)]
    vcu = [Pos(330*u, -2350*u, 0) * revp([(0, z0 + 40*u), (150*u, z0 + 40*u), (150*u, z0 + 560*u, 20*u), (118*u, z0 + 590*u), (118*u, z0 + 960*u, 20*u), (90*u, z0 + 980*u), (90*u, z1 + 90*u), (0, z1 + 90*u)])]
    return Part('rail_unit', Pos(0, 0, G.z_jacket1) * Compound(cas + [lid] + han + icu + vcu), {'machined': lambda f: crad(f) > 0}, 'painted', material='steel casing, forged steel control blocks', **ENG)

def _rail(nm, r, y, z, mat, u, G, P):
    a, b = ends(G); mid = a + (b - a) / 2; s = [Pos(0, y, G.z_jacket1 + z) * (revx([(0, q0), (r, q0, 12*u), (r, q1, 12*u), (0, q1)]) - xcyl(r * .55, q0 + 40*u, q1 - 40*u)) for q0, q1 in ((a + 60*u, mid - 90*u), (mid + 90*u, b - 60*u))]
    c = [Pos(0, y, G.z_jacket1 + z) * (xcyl(r * 1.22, x - 40*u, x + 40*u) - xcyl(r + .3, x - 50*u, x + 50*u)) for x in G.bays()]; l = Pos(0, y, G.z_jacket1 + z) * xcyl(r * .5, mid - 91*u, mid + 91*u)
    return Part(nm, Compound(s + c + [l]), {}, 'machined', material=mat, **ENG)
@part('fuel_rail', 'engine')
def fuel_rail(P, G, u): return _rail('fuel_rail', 118*u, -1840*u, 300*u, 'forged steel, 600 to 1000 bar', u, G, P)
@part('servo_rail', 'engine')
def servo_rail(P, G, u): return _rail('servo_rail', 128*u, -2060*u, 640*u, 'forged steel, 100 to 200 bar', u, G, P)

@part('actuator_pipe')
def actuator_pipe(P, G, u):
    zt = G.z_joint + 2232*u; z0 = G.z_jacket1 + 1330*u
    path = Bezier((330*u, -2350*u, z0), (330*u, -2350*u, zt - 200*u), (0, -1700*u, zt), (0, -205*u, zt)); s = sweep(Plane(path @ 0, z_dir=path % 0) * Circle(P('layout.actuator_pipe') / 2), path=path)
    f = [Pos(0, -235*u, zt) * Rot(90, 0, 0) * Cylinder(100*u, 58*u), Pos(330*u, -2350*u, z0 + 30*u) * Cylinder(100*u, 60*u)]
    return Part('actuator_pipe', Compound([s] + f), {}, 'machined', (0, 0, G.z_joint), 'steel, 45 inside, 75 outside', FIX)
@part('injection_pipe')
def injection_pipe(P, G, u):
    z0 = G.z_jacket1 + 850*u; out = []
    for k, a in enumerate(P('cover.injector_angles')):
        T = Rot(0, 0, a) * Pos(P('cover.injector_tip_radius'), 0, 78*u) * Rot(0, P('cover.injector_tilt'), 0) * Pos(0, 0, 752*u); e = Pos(0, 0, G.z_joint) * T; q = e.position; x = (-270 + 135 * k) * u
        if math.sin(math.radians(a)) > .5: path = Spline((x, -1840*u, z0), (x, -1840*u, z0 + 1500*u), (-735*u, -560*u, q.Z + 330*u), (-690*u, q.Y - 230*u, q.Z + 170*u), (-190*u, q.Y - 6*u, q.Z + 34*u), tuple(q), tangents=[(0, 0, 1), (1, 0, -.35)])          # the injector on the exhaust side: round the valve cage and in under its duct
        else: path = Bezier((x, -1840*u, z0), (x, -1840*u, z0 + 1500*u), (q.X * 1.2, q.Y - 500*u, q.Z + 700*u), tuple(q))
        out += [sweep(Plane(path @ 0, z_dir=path % 0) * Circle(P('layout.injection_sheath') / 2), path=path), Pos(x, -1840*u, z0 + 20*u) * Cylinder(38*u, 60*u)]
    return Part('injection_pipe', Compound(out), {}, 'machined', (0, 0, G.z_joint), 'high pressure steel pipe, 9 inside, 20 outside, in a sheath', FIX)

def deck(P, G, u):
    a, b = ends(G); a -= 1500*u; b += 1500*u; yj = P('jacket.half_width'); z1, z2 = G.z_platform; mx = 1690.0
    return [(a, b, -5050*u, -yj - 20*u, z1), (a, b, 3300*u, 6190*u, z1), (a, b, -3700*u, -2950*u, z2), (a, b, 5300*u, 6190*u, z2)]
@part('platform', 'engine')
def platform(P, G, u):
    """Frames in channel, railings to a person's height: those do not scale with the bore."""
    fr = []
    for a, b, y0, y1, z in deck(P, G, u):
        fr += [box(a, b, y, y + 12 * s, z - 180, z) for y, s in ((y0, 1), (y1, -1))] + [box(x - 5, x + 5, y0, y1, z - 120, z - 32) for x in np.linspace(a + 5, b - 5, max(3, int((b - a) / 1700) + 1))]
        yo = y0 + 30 if y0 < 0 else y1 - 30; n = max(2, int((b - a) / 1500) + 1)
        fr += [xcyl(21, a, b, yo, z + 1100), xcyl(14, a, b, yo, z + 550), box(a, b, yo - 4, yo + 4, z, z + 110)] + [cyl(21, z, z + 1100, x, yo) for x in np.linspace(a + 25, b - 25, n)]
    return Part('platform', Compound(fr), {'rail': lambda f: crad(f) > 0}, 'painted', material='steel channel and tube, galvanised grating', **ENG)
@part('grating', 'engine')
def grating(P, G, u):
    pls = [box(a, b, y0 + 12, y1 - 12, z - 32, z - 1) for a, b, y0, y1, z in deck(P, G, u)]
    return Part('grating', Compound(pls), {}, 'grating', material='steel grating 30 x 3 bars, 34 mm pitch', **ENG)
@part('ladder', 'engine')
def ladder(P, G, u):
    a, b = ends(G); z1, z2 = G.z_platform; out = []
    for x, y, z0, zt in ((a - 1100*u, -3400*u, z2, z1), (b + 1100*u, -3400*u, z2, z1), (b + 1100*u, 5700*u, z2, z1)):
        run = (zt - z0) / math.tan(math.radians(62)); n = int((zt - z0) / 230); d = 1 if x < 0 else -1; x0 = x + (-d) * 0
        for s in (-1, 1):
            p = [(x0, z0), (x0 + d * run, zt), (x0 + d * run + 190, zt), (x0 + 190, z0)]; out.append(xz(p, y + s * 330 - 6, y + s * 330 + 6)); out.append(pipe([(x0 + 95, y + s * 330, z0 + 950), (x0 + d * run + 95, y + s * 330, zt + 950)], 17))
        out += [box(x0 + d * run * k / n, x0 + d * run * k / n + 190, y - 324, y + 324, z0 + (zt - z0) * k / n - 4, z0 + (zt - z0) * k / n + 4) for k in range(1, n)]
    return Part('ladder', Compound(out), {}, 'painted', material='steel plate treads', **ENG)
@part('top_bracing', 'engine')
def top_bracing(P, G, u):
    out = []
    for x in G.bearings()[1:-1:3]: out += [rod((x, -P('jacket.half_width'), G.z_jacket1 - 220*u), (x, -5600*u, G.z_jacket1 - 220*u), 60*u), box(x - 160*u, x + 160*u, -P('jacket.half_width') - 40*u, -P('jacket.half_width'), G.z_jacket1 - 380*u, G.z_jacket1 - 60*u)]
    return Part('top_bracing', Compound(out), {}, 'painted', material='steel, friction or hydraulic stay to the hull', **ENG)
