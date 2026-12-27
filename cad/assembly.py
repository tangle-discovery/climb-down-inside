"""Where every copy of every part stands, with cylinder 1 at top dead centre. The GLB, the STEP assembly, the clearance checks and parts.csv all read this."""
import math
from cad.lib import Pos, Rot, REG, make
from cad.parts import shaft, systems

BEARING = ['bedplate_girder', 'column_frame', 'crankshaft_journal', 'main_bearing_cap', 'main_bearing_shell', 'main_bearing_stud', 'tie_rod']
BAY = ['bedplate_side', 'bedplate_pan', 'column_door_side', 'column_door', 'crank_throw', 'rail_unit']
BLOWER = ['turbocharger', 'air_cooler', 'water_separator', 'aux_blower']


def slider(P, G, th):
    """Crosshead travel below top dead centre (mm) and swing of the rod (degrees) at crank angle th (degrees)."""
    a = math.radians(th); s = G.R * math.sin(a) / G.L
    return G.R * math.cos(a) + G.L * math.sqrt(1 - s * s) - G.R - G.L, -math.degrees(math.asin(s))

def levers(P, G, dz):
    """Turn of the two oil levers when the crosshead has moved by dz: the knee stays on two circles."""
    from cad.parts.frame import lever_points
    p, k, e = lever_points(P, G)
    r0, r1 = math.dist(p, k), math.dist(e, k); e2 = (e[0], e[1] + dz); d = math.dist(p, e2)
    if d >= r0 + r1 or d <= abs(r0 - r1): raise SystemExit(f'The oil levers cannot follow the crosshead: {d:.0f} mm between their ends, {r0 + r1:.0f} mm of lever. Lengthen them in lever_points, cad/parts/frame.py.')
    a = (r0 * r0 - r1 * r1 + d * d) / (2 * d); h = math.sqrt(max(r0 * r0 - a * a, 0)); ux, uy = (e2[0] - p[0]) / d, (e2[1] - p[1]) / d
    c = [(p[0] + a * ux - q * h * uy, p[1] + a * uy + q * h * ux) for q in (1, -1)]; side = (e[0] - p[0]) * (k[1] - p[1]) - (e[1] - p[1]) * (k[0] - p[0]); c = c[0] if side > 0 else c[1]
    ang = lambda o, q: math.degrees(math.atan2(q[1] - o[1], q[0] - o[0]))
    return ang(p, c) - ang(p, k), ang(e2, c) - ang(e, k)

def gear_phase(P):
    """Start angle of each wheel so that a tooth meets a gap at every pitch point."""
    pos = shaft.gear_pos(P); f = [0.0]
    for (za, ya, a), (zb, yb, b) in zip(pos, pos[1:]):
        al = math.atan2(b - a, yb - ya); pa, pb = 2 * math.pi / za, 2 * math.pi / zb; s = ((f[-1] - al) / pa) % 1.0
        f.append((al + math.pi - s * pb + pb / 2) % pb)
    return [math.degrees(v) for v in f]

def motion(ride, P, G, th, origin):
    """Movement of a part from its place at top dead centre to crank angle th."""
    if ride in ('fixed', 'valve'): return Pos(0, 0, 0)
    if ride == 'crank': return Rot(th, 0, 0)
    dz, sw = slider(P, G, th)
    if ride == 'piston': return Pos(0, 0, dz)
    if ride == 'con_rod': return Pos(0, 0, dz + G.z_xh) * Rot(sw, 0, 0) * Pos(0, 0, -G.z_xh)
    raise SystemExit(f'no motion called {ride}')

def places(name, q, P, G):
    """[(parent, location)] of every copy. parent names the group it hangs under."""
    ang = G.crank_angles(); ride = q.extras.get('ride', 'fixed')
    if name in BLOWER: return [(f'blower_{i+1}', Pos(x, 0, 0)) for i, x in enumerate(systems.tc_x(P, G))]
    if name == 'crank_throw': return [('crankshaft', Pos(G.x(c), 0, 0) * Rot(ang[c], 0, 0)) for c in range(1, G.n + 1)]
    if name in BEARING: return [('crankshaft' if name == 'crankshaft_journal' else f'bearing_{i+1}', Pos(x, 0, 0)) for i, x in enumerate(G.bearings())]
    if name in BAY: return [(f'bay_{i+1}', Pos(x, 0, 0)) for i, x in enumerate(G.bays())]
    if name.startswith('gear_drive_'):
        k = int(name[-1]) - 1; xg = (G.x(G.gear_after) + G.x(G.gear_after + 1)) / 2 if G.gear_after else -G.p / 2 - G.gear / 2 if G.gear else -G.p / 2
        _, y, z = shaft.gear_pos(P)[k]; return [('gear_train', Pos(xg, y, z) * Rot(gear_phase(P)[k], 0, 0))]
    if REG[name]['group'] == 'cylinder':
        out = []
        for c in range(1, G.n + 1):
            if ride == 'lever':
                dz, _ = slider(P, G, ang[c]); lo, up = levers(P, G, dz); o = q.origin; low = name.endswith('lower')
                m = Pos(0, 0, 0 if low else dz) * Pos(*o) * Rot(lo if low else up, 0, 0) * Pos(-o[0], -o[1], -o[2])
            else: m = motion(ride, P, G, ang[c], q.origin)
            out.append((f'cylinder_{c}', Pos(G.x(c), 0, 0) * m))
        return out
    return [('engine', Pos(0, 0, 0))]
