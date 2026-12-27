"""Crankshaft (semi-built: throws forged in one with their pin, journals shrunk in), thrust collar, turning wheel, damper, detuner, gear train.
FD11 PDF 6, 7, 10 (crankshaft assembly), p14 (gear train, tooth counts and centres), p63, p64."""
from cad.lib import *
COMMON = 'v6'
CR = dict(ride='crank'); FIX = dict(ride='fixed')

def soften(s, radii, pick=None, quiet=False):
    """Round the edges with the largest radius that closes: a forging has no sharp corner."""
    s = s.solids()[0] if len(s.solids()) == 1 else s
    for r in radii:
        try:
            q = s.fillet(r, [e for e in s.edges() if pick is None or pick(e)])
            if q.is_valid and q.volume > 0: return q
        except Exception: pass
    if quiet: return None
    print('soften: no radius closed'); return s
def web_x(P): return P('crank.pin_length') / 2, P('crank.pin_length') / 2 + P('crank.web_thickness')

@part('crank_throw', 'engine', lambda G: G.n)
def crank_throw(P, G, u):
    R, rp, rj = G.R, P('crankpin_diameter') / 2, P('main_journal_diameter') / 2; x0, x1 = web_x(P); W, wr, wp, tp, zr = P('crank.web_width') / 2, P('crank.web_radius'), P('crank.web_width_at_pin') / 2, P('crank.web_top_above_pin'), P('crank.relief_bottom')
    zt = R + tp; f = P('crank.fillet_radius'); a = math.radians(38)
    prof = [(-W * .988, 190*u, 500*u), (-wp - 6*u, R - 20*u, 200*u), (-wp * .93, R + .42 * tp, 260*u), (-wp * .52, zt, 240*u), (wp * .52, zt, 240*u), (wp * .93, R + .42 * tp, 260*u), (wp + 6*u, R - 20*u, 200*u), (W * .988, 190*u, 500*u), (W, -80*u, 300*u),
            (W * .93, -wr * .42, 300*u), (W * .60, -wr * .84, 300*u), (W * .25, -wr, 400*u), (-W * .25, -wr, 400*u), (-W * .60, -wr * .84, 300*u), (-W * .93, -wr * .42, 300*u), (-W, -80*u, 300*u)]
    zr = min(zr, R - rp * .2); bb = P('crank.belly_bevel')
    # forged cheek: rounded rim, then the side view with its bevels towards the pin and at the belly (weight the shaft does not need), then the edge the top bevel leaves
    side = [(x0, zt + 60*u), (x0 + 62*u, zt + 60*u), (x0 + 62*u, zt - 30*u, 30*u), (x1, zr, 150*u), (x1, -wr * .74, 80*u), (x1 - 104*u, -wr - 20*u), (x0 + bb - 4*u, -wr - 20*u), (x0, -wr * .70, 80*u)]
    blank, bevels = yzp(prof, x0, x1), xzp(side, -W - 60*u, W + 60*u); V0 = (blank & bevels).volume
    for r in (40, 36, 30, 22, 15, 0):                              # at some sizes the modeller rounds the rim but cannot cut the result: take the largest radius that goes through both
        c = blank if not r else soften(blank, [r*u], lambda e: abs(e.bounding_box().size.X) < 1e-6, quiet=True); c = c & bevels if c is not None else None
        if c is not None and len(c.solids()) == 1 and c.is_valid and .9 * V0 < c.volume <= 1.001 * V0: w = c.solids()[0]; break
    else: raise RuntimeError('the modeller cannot cut the web')
    top = max((f for f in w.faces() if is_plane(f) and .02 < abs(f.normal_at().X) < .995 and f.area > 2e4*u*u), key=lambda f: f.center().Z); rim = {hash(e) for e in top.edges() if e.length > 20*u and abs(e.center().Y) > 200*u}
    w = soften(w, [12*u, 6*u], lambda e: hash(e) in rim)
    s = w.fuse(mirror(w, Plane.YZ), xcyl(rp, -x0 - 60*u, x0 + 60*u, 0, R))
    # recessed fillet: it bites into the web under the pin, on the side the bending comes from, so the bearing keeps its full length
    tor = [Pos(sx * (x0 + 14*u), 0, R) * Rot(0, 90, 0) * Torus(rp + f, f) & box(-5e3*u, 5e3*u, -W, W, 0, R - rp * .35) for sx in (-1, 1)]
    s = s.cut(*tor, xcyl(P('crank.pin_bore') / 2, -x1 - 5, x1 + 5, 0, R), *[xcyl(rj, sx * (x0 - 40*u), sx * (x1 + 5)) for sx in (-1, 1)])
    s = s.cut(*[Pos(0, 0, R) * Rot(b, 0, 0) * cyl(16*u, P('crank.pin_bore') / 2 - 5, rp + 5) for b in (-60, 60)])
    fin = {'pin': cyl_r(rp), 'fillet': lambda f_: f_.geom_type == GeomType.TORUS and f_.area > 5e4*u*u, 'relief': lambda f_: abs(crad(f_) - P('crank.pin_bore') / 2) < 1}
    return Part('crank_throw', s, fin, 'machined', material='forged steel S34CrNi class, continuous grain flow', extras=CR, group='engine')

@part('crankshaft_journal', 'engine', lambda G: len(G.bearings()))
def crankshaft_journal(P, G, u):
    rj = P('main_journal_diameter') / 2; x0, x1 = web_x(P); fr = G.p / 2 - x1; e = P('crank.web_thickness')
    s = revx([(0, -fr - e + 1), (rj - 8*u, -fr - e + 1), (rj, -fr - e + 9*u), (rj, -fr - 1), (rj - 5*u, -fr + 1, 2*u), (rj - 5*u, -fr + 12*u, 2*u), (rj, -fr + 18*u), (rj, fr - 18*u), (rj - 5*u, fr - 12*u, 2*u), (rj - 5*u, fr - 1, 2*u), (rj, fr + 1), (rj, fr + e - 9*u), (rj - 8*u, fr + e - 1), (0, fr + e - 1)])
    return Part('crankshaft_journal', s, {'journal': cyl_r(rj)}, 'machined', material='forged steel, shrunk into the webs', extras=CR, group='engine')

def teeth(z, m, w, u):
    r0, ra, rf = z * m / 2, z * m / 2 + m, z * m / 2 - 1.2 * m; pts = []; p = 2 * math.pi / z; al = math.tan(math.radians(20))
    for i in range(z):
        c = i * p
        for r, s in ((rf, -1), (ra, -1), (ra, 1), (rf, 1)):
            half = p / 4 - (r - r0) * al / r0; pts.append((r * math.cos(c + s * half), r * math.sin(c + s * half)))
    f = make_face(Polyline(*[(-w / 2, a, b) for a, b in pts], close=True)); return extrude(f, amount=w, dir=(1, 0, 0))

def gear_pos(P):
    return list(zip(P('layout.gear_teeth'), [y * P.kbs for y in P('layout.gear_y')], [z * P.kbs for z in P('layout.gear_z')]))

def _gear(k):
    def f(P, G, u):
        z, m, W = int(P('layout.gear_teeth')[k]), P('layout.gear_module'), 280*u; r = z * m / 2
        if k == 0:   # rim bolted to the flange pair of the shaft
            rj = P('main_journal_diameter') / 2
            s = teeth(z, m, W, u) - xcyl(960*u, -W, W)
            disc = revx([(560*u, -40*u), (r - 1.2*m - 60*u, -40*u, 40*u), (r - 1.2*m - 60*u, -W/2), (r - 1.2*m - 20*u, -W/2), (r - 1.2*m - 20*u, W/2), (r - 1.2*m - 60*u, W/2), (r - 1.2*m - 60*u, 40*u, 40*u), (560*u, 40*u)])
            rim = teeth(z, m, W, u) - xcyl(r - 1.2*m - 30*u, -W, W); body = rim.fuse(disc)
            fl = revx([(0, -455*u + 80*u), (rj, -375*u), (rj, -260*u, 60*u), (760*u, -260*u, 10*u), (760*u, 180*u, 10*u), (rj, 180*u, 60*u), (rj, 375*u), (0, 375*u)]) - revx([(560*u - .5, -40.5*u), (1100*u, -40.5*u), (1100*u, 40.5*u), (560*u - .5, 40.5*u)])
            b = [xcyl(30*u, -300*u, 230*u, 650*u * math.cos(q), 650*u * math.sin(q)) for q in np.radians(range(0, 360, 15))]
            return Part('gear_drive_1', Compound([body - xcyl(1, -1, 1), fl.cut(*b)] + b), {}, 'machined', material='forged steel rim, hardened teeth', extras=dict(CR), group='engine')
        hub, web = max(150*u, .16 * r), 60*u; ri = r - 1.2*m - 55*u
        s = teeth(z, m, W, u).cut(revx([(hub, -W), (ri, -W), (ri, -web/2, 30*u), (hub, -web/2, 30*u)]), revx([(hub, W), (hub, web/2, 30*u), (ri, web/2, 30*u), (ri, W)]), *[Rot(60 * i, 0, 0) * xcyl(.15 * r, -W, W, 0, (hub + ri) / 2) for i in range(6)])
        sh = xcyl(hub * .72, -300*u, 300*u)
        s = s.fuse(sh)
        return Part(f'gear_drive_{k+1}', s, {}, 'machined', material='forged steel, hardened teeth', extras=dict(ride=f'gear_{k+1}', ratio=(-1) ** k * P('layout.gear_teeth')[0] / z), group='engine')
    return f
for _k in range(4): part(f'gear_drive_{_k+1}', 'engine')(_gear(_k))

@part('thrust_shaft', 'engine')
def thrust_shaft(P, G, u):
    rj, xe = P('main_journal_diameter') / 2, -P('shaft_line.flange_to_cyl1'); x0, x1 = web_x(P); fr = -G.p / 2 - (G.p / 2 - x1)
    a, b, rc = P('crank.collar_x0'), P('crank.collar_x1'), P('crank.collar_radius')
    s = revx([(0, xe), (900*u, xe), (900*u, xe + 90*u, 6*u), (640*u, xe + 100*u, 40*u), (rj, xe + 240*u, 90*u), (rj, a, 60*u), (rc - 10*u, a, 4*u), (rc, a + 10*u), (rc, b - 10*u), (rc - 10*u, b, 4*u), (rj, b, 60*u), (rj, fr - 2), (0, fr - 2)])
    s = s.cut(*[xcyl(30*u, xe - 5, xe + 95*u, 800*u * math.cos(q), 800*u * math.sin(q)) for q in np.radians(range(0, 360, 18))])
    return Part('thrust_shaft', s, {'journal': cyl_r(rj), 'collar': lambda f: is_plane(f) and abs(at(f)[0] - a) < 1 or is_plane(f) and abs(at(f)[0] - b) < 1}, 'machined', material='forged steel, thrust collar in one with the shaft', extras=CR, group='engine')

@part('thrust_bearing', 'engine')
def thrust_bearing(P, G, u):
    a, b, rc, rj = P('crank.collar_x0'), P('crank.collar_x1'), P('crank.collar_radius'), P('main_journal_diameter') / 2; pads = []; t = P('bearing.thrust_clearance') / 2
    for x, s in ((a - t, -1), (b + t, 1)):
        for q in (-90, -50, -10, 190, 230):
            sec = revx([(rj + 60*u, x), (rc - 30*u, x), (rc - 30*u, x + s * 8*u), (rj + 60*u, x + s * 8*u)]); back = revx([(rj + 60*u, x + s * 8*u), (rc - 30*u, x + s * 8*u), (rc - 30*u, x + s * 90*u), (rj + 60*u, x + s * 90*u)])
            w = Rot(q, 0, 0) * yz([(0, 0), (1500*u, -1500*u * math.tan(math.radians(17))), (1500*u, 1500*u * math.tan(math.radians(17)))], min(x, x + s * 95*u) - 5, max(x, x + s * 95*u) + 5)
            pads += [sec & w, back & w]
    cov = (xcyl(rc + 60*u, a - 260*u, b + 180*u) - xcyl(rc + 44*u, a - 244*u, b + 164*u) - xcyl(rj + 30*u, a - 300*u, b + 300*u)) & box(-5e3*u, 5e3*u, -3e3*u, 3e3*u, G.z_bed, 3e3*u)
    return Part('thrust_bearing', Compound(pads + [cov]), {'white_metal': lambda f: is_plane(f) and (abs(at(f)[0] - a + t) < .3 or abs(at(f)[0] - b - t) < .3), 'painted': lambda f: at(f)[2] > G.z_bed}, 'machined', material='steel pads, white metal faced', extras=FIX, group='engine')

@part('flywheel', 'engine')
def flywheel(P, G, u):
    xe, r = -P('shaft_line.flange_to_cyl1'), P('flywheel.radius'); m = 20*u; z = int(round(2 * r / m)) - 2
    s = (Pos(xe - 62*u, 0, 0) * teeth(z, m, 124*u, u)).cut(revx([(905*u, xe - 200*u), (r - 150*u, xe - 200*u), (r - 150*u, xe - 95*u, 20*u), (905*u, xe - 95*u, 20*u)]), xcyl(620*u, xe - 200*u, xe + 5), *[xcyl(150*u, xe - 200*u, xe + 5, 1320*u * math.cos(q), 1320*u * math.sin(q)) for q in np.radians((95, 215, 335))])
    b = [xcyl(28*u, xe - 170*u, xe + 90*u, 800*u * math.cos(q), 800*u * math.sin(q)) for q in np.radians(range(0, 360, 18))]
    return Part('flywheel', Compound([s.cut(*[xcyl(28.2*u, xe - 200*u, xe + 5, 800*u * math.cos(q), 800*u * math.sin(q)) for q in np.radians(range(0, 360, 18))])] + b), {}, 'machined', material='cast steel, cut teeth for the turning gear', extras=CR, group='engine')

@part('axial_detuner', 'engine')
def axial_detuner(P, G, u):
    x = G.x(G.n) + G.p / 2 + 330*u; rj = P('main_journal_diameter') / 2
    cylr = revx([(rj + 1, x), (820*u, x, 10*u), (820*u, x + 190*u, 10*u), (rj + 1, x + 190*u), (rj + 1, x + 150*u), (700*u, x + 150*u), (700*u, x + 40*u), (rj + 1, x + 40*u)])
    b = [xcyl(24*u, x - 30*u, x + 222*u, 770*u * math.cos(q), 770*u * math.sin(q)) for q in np.radians(range(0, 360, 30))]
    return Part('axial_detuner', Compound([cylr.cut(*b)] + b), {}, 'machined', material='nodular cast iron housing', extras=FIX, group='engine')

@part('free_end_shaft', 'engine')
def free_end_shaft(P, G, u):
    xn = G.x(G.n); x0, x1 = web_x(P); rj = P('main_journal_diameter') / 2; a = xn + G.p / 2 + (G.p / 2 - x1) + 2; xd = G.x(G.n) + G.p / 2 + 330*u; e = xn + P('shaft_line.last_cyl_to_damper')
    s = revx([(0, a), (rj, a), (rj, xd + 60*u), (698*u, xd + 60*u), (698*u, xd + 130*u), (rj, xd + 130*u), (rj, e - 130*u, 40*u), (740*u, e - 120*u, 10*u), (740*u, e, 4*u), (0, e)])
    return Part('free_end_shaft', s, {'journal': cyl_r(rj)}, 'machined', material='forged steel', extras=CR, group='engine')

@part('torsional_damper', 'engine')
def torsional_damper(P, G, u):
    e = G.x(G.n) + P('shaft_line.last_cyl_to_damper'); r, w = P('damper.radius'), P('damper.width')
    s = revx([(0, e), (760*u, e), (760*u, e + 60*u, 30*u), (r - 20*u, e + 60*u, 20*u), (r, e + 90*u), (r, e + 60*u + w, 20*u), (560*u, e + 60*u + w, 30*u), (560*u, e + 120*u + w, 20*u), (0, e + 120*u + w)])
    b = [xcyl(38*u, e + 40*u + w, e + 100*u + w, k * u * math.cos(q), k * u * math.sin(q)) for k, n in ((1500, 24),) for q in np.radians(np.arange(0, 360, 360 / n))] + [xcyl(47*u, e - 210*u, e + 60*u, 650*u * math.cos(q), 650*u * math.sin(q)) for q in np.radians(range(0, 360, 30))]
    return Part('torsional_damper', Compound([s] + [x.cut(s) for x in b]), {}, 'painted', material='steel, leaf spring packs in oil', extras=CR, group='engine')
