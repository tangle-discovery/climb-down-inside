#!/usr/bin/env python3
"""The liner: how hot its wall is down the stroke, whether acid and water settle on it, and what that wears away. Reads engine.json.

  python3 analysis/liner.py            all steps, writes analysis/liner.json
  python3 analysis/liner.py --wall     wall temperature only, with the measured walls beside it

Wall   heat from the gas (film coefficient and temperature of analysis/cycle.py, only while the crown has uncovered the place), heat of ring
       and skirt friction, the real section with its slanting cooling bores, water, dry gap, jacket bore and scavenge space outside.
       Two ways: a radial network by hand formulas (radial) and a finite volume section (Section) on three meshes. A thin skin swings on top.
Dew    acid and water dew points at the top ring's line and down the stroke, from vapour pressures of the mixture (acid_vapour.json) and three other
       formulas; load at which the wall crosses them, with every doubt drawn at once; acid and water that settle in a turn (settle).
Tuned: one number, the share of the cycle's film factor that works on the liner, on one point: 180 C measured 270 mm below the top ring's line
on the first 11RTA96C at 18.2 bar (refs/notes/measured-96C.md A2, G2). Every other wall temperature on file is a test, and the misses are printed.
They say 0.62 is too low: all six measured depths together want 0.83. Answers are given for both."""
import hashlib, json, math, sys
from pathlib import Path

import numpy as np
from scipy.optimize import brentq
from scipy.sparse import csr_matrix
from scipy.sparse.linalg import splu

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cycle as C

ROOT = Path(__file__).resolve().parent.parent
CP_W, C0 = 4190.0, 273.15
KEEP = ('p', 'T', 'purity', 'xb', 'V', 'Tmixed', 'Tfresh')


# ------------------------------------------------------------------ gas, kept in a file because the cycle is slow without numba
class Gas:
    """Cycles by load and by change. analysis/liner_cycles.json holds what this file asks for; it is dropped when the engine or cycle.py changes."""
    FILE = ROOT / 'analysis/liner_cycles.json'

    def __init__(s, e=None, name='engine', file=None):
        s.e, s.name, s.file = e or C.load_engine(), name, Path(file) if file else s.FILE
        blob = json.dumps({k: {q: v for q, v in s.e.get(k, {}).items() if not q.startswith('price')} for k in ('geometry', 'rating', 'gas_exchange', 'combustion', 'fuel', 'heat', 'turbo', 'friction', 'valve')}, sort_keys=True) + (ROOT / 'analysis/cycle.py').read_text() + (ROOT / 'analysis/turbo.py').read_text()
        s.key = name + ':' + hashlib.sha256(blob.encode()).hexdigest()[:12]
        s.store = json.loads(s.file.read_text()) if s.file.exists() else {}
        s.store = {k: v for k, v in s.store.items() if not k.startswith(name + ':') or k == s.key}
        s.mine, s.new, s.d = s.store.setdefault(s.key, {}), False, None

    def __call__(s, load, **kw):
        k = json.dumps([round(load, 4), kw], sort_keys=True)
        if k not in s.mine:
            if not s.d: s.ready = s.e if C.get(s.e, 'turbo.turbine_area') else C.rated(s.e); s.d = C.Design(s.ready)   # an engine of our own making first gets its turbine and timing
            r = C.solve(s.ready, load, d=s.d, **kw)
            if not r['settled']: raise SystemExit(f'cycle.py finds no balance at {load:.0%} load, {kw}')
            step = max(1, round(1 / (360 / (len(r['theta']) - 1))))
            t = {q: [float(f'{v:.5g}') for v in r[q][::step]] for q in KEEP}
            t.update({q: float(f'{r[q]:.6g}') for q in ('rpm', 'power', 'pmax', 'pcomp', 'pscav', 'Tscav', 'bsfc', 'fuelPerCycle', 'trappedMass', 'delivery', 'evo', 'evc', 'lambdaTrapped')}, heat={q: float(f'{v:.6g}') for q, v in r['heat'].items()})
            s.mine[k] = t; s.new = True
        o = s.mine[k]
        return {q: np.array(v) if isinstance(v, list) else v for q, v in o.items()} | {'theta': np.linspace(-180, 180, len(o['p'])), 'load': load}

    def save(s):
        if s.new:
            o = json.loads(s.file.read_text()) if s.file.exists() else {}; o = {k: v for k, v in o.items() if not k.startswith(s.name + ':')} | {s.key: s.mine}
            s.file.write_text(json.dumps(o, separators=(',', ':')) + '\n'); s.new = False


# ------------------------------------------------------------------ geometry and heat arriving
class Liner:
    """Sizes in metres. Depth z is measured from the joint with the cover, downwards; the top ring turns at z = ring."""

    def __init__(s, e):
        g = lambda k: C.get(e, k)
        mm = lambda k: g(k) / 1000
        s.e, s.bore, s.stroke, s.rod = e, g('geometry.bore'), g('geometry.stroke'), g('geometry.rod_length')
        s.ri, s.collar, s.zc, s.ro, s.rl = s.bore / 2, mm('liner.collar_radius'), mm('liner.collar_depth'), mm('liner.outer_radius'), mm('liner.lower_radius')
        s.length, s.crown, s.ring = s.stroke + mm('liner.tail'), mm('heights.liner_top_above_crown'), mm('liner.top_ring_line')
        s.n, s.db = g('liner.cooling_bores'), mm('liner.cooling_bore_diameter')
        s.b0, s.rb0, s.rb1 = mm('liner.cooling_bore_top'), mm('liner.cooling_bore_top_radius'), mm('liner.cooling_bore_bottom_radius')
        s.zin, s.zw, s.zj = mm('liner.water_inlet'), mm('liner.water_space_bottom'), mm('liner.jacket_seat_top')
        s.per_cyl = g('rating.power_per_cylinder'); s.zport = s.stroke + s.crown - mm('liner.port_height') + mm('liner.port_drop')
        s.k, s.gap = g('liner.conductivity'), mm('support_ring.inner_radius') - s.ro
        s.mu, s.split, s.ring_h, s.ring_pitch = g('friction.ring_coefficient'), g('friction.ring_share_liner'), mm('piston.ring_height'), mm('piston.groove_pitch')
        s.film, s.Vd = g('heat.film_factor'), math.pi / 4 * s.bore ** 2 * s.stroke; s.fmep = g('friction.fmep') * 1e5
        s.T_out, s.rise = g('liner.water_outlet'), g('liner.water_rise')
        s.jacket = g('heat.jacket_share'); s.known, s.done = {}, {}; s.steam = 1.0        # steam: share of our steam that is let into the gas, to try drier gas
        full = g('rating.power_per_cylinder') * 1e3 * g('rating.bsfc_full') * g('rating.fuel_lcv') / 3600
        s.flow = s.jacket * full / (CP_W * s.rise[1][-1])                       # kg/s for each cylinder, from the maker's heat and the test's temperatures

    def x(s, th):
        r, a = s.stroke / 2, np.radians(th); return r * (1 - np.cos(a)) + s.rod - np.sqrt(s.rod ** 2 - (r * np.sin(a)) ** 2)

    def arriving(s, c, z, film=1.0, crevice=0.0):
        """Mean film coefficient h and gas temperature Tg that each depth sees over a turn, and the friction heat, W/m2.
        film multiplies the cycle's own film factor. crevice: share of the open film that works on the wall beside the top land.
        While the ports are open the fresh air stands below and the burned gas above it, as in cycle.py, so the lower wall sees the cold one."""
        th = c['theta'][:-1]; f = c['rpm'] / 60; cm = 2 * s.stroke * f; dz = z[1] - z[0]; V, T, TM, TU = (c[q][:-1] for q in ('V', 'T', 'Tmixed', 'Tfresh'))
        h = film * s.film * 130 * V ** -.06 * c['p'][:-1] ** .8 * T ** -.4 * (cm + 1.4) ** .8
        x = s.x(th) + s.crown
        part = lambda edge: np.clip((edge[None, :] - z[:, None]) / dz + .5, 0, 1)                         # how much of each cell lies above an edge
        see = part(x)
        mu = np.where((TM - TU > 20) & (T < TM) & (np.abs(th) > 80), (TM - T) / np.maximum(TM - TU, 1), 0).clip(0, 1); fresh = mu * TU / T      # share of the volume that is fresh air
        edge = x - fresh * V / (math.pi / 4 * s.bore ** 2); hot = np.minimum(part(edge), see); cold = see - hot
        if crevice: beside = np.clip(part(x + s.ring - s.crown) - see, 0, 1); hot = hot + crevice * beside; see = see + crevice * beside
        hT = h * (hot * np.where(mu > 0, TM, T) + cold * TU)
        # below the piston the bore stands open to the scavenge space, and the piston pumps that air past it: pipe flow at the piston's speed
        under = 1 - part(x + C.get(s.e, 'piston.height') / 1000); ps, Ts = c['pscav'] * 1e5, c['Tscav']; rho, mu_a, ka = ps / (287 * Ts), 1.95e-5, .0275
        v = np.abs(np.gradient(x, 1 / f / len(th))) + .5; hu = .023 * (rho * v * s.bore / mu_a) ** .8 * .71 ** .4 * ka / s.bore
        hh = (see * h + under * hu).mean(1); Tg = (hT + under * hu * Ts).mean(1) / np.maximum(hh, 1e-9)
        # friction: behind each ring stands a share of the cylinder pressure, half of it balanced by the gas on the ring's face, plus 2 bar of tension
        xr = s.x(np.append(th, 180.0)); pm = (c['p'][1:] + c['p'][:-1]) / 2 * 1e5; edges = np.append(z - dz / 2, z[-1] + dz / 2); acc = np.zeros(len(edges))
        lo, hi = np.minimum(xr[1:], xr[:-1]), np.maximum(xr[1:], xr[:-1])
        for i, share in enumerate((1, .35, .15, .08)):
            F = s.mu * (.5 * pm * share + 2e5) * math.pi * s.bore * s.ring_h
            for e_ in np.arange(5) / 4 - .5: acc += (np.clip((edges[:, None] - s.ring - i * s.ring_pitch - e_ * s.ring_h - lo) / np.maximum(hi - lo, 1e-9), 0, 1) * (hi - lo) * F).sum(1) / 5
        qf = np.diff(acc) * f * s.split / (math.pi * s.bore * dz)
        return hh, Tg, qf, h, see, hT

    def water(s, load, outlet=None, flow=1.0):
        """Temperature of the water at the inlet, in the annulus and half way up the bores, and the film coefficients there.
        flow is the share of the full stream that still passes the liner (a bypass lets the rest go round); the mixed outlet is held."""
        out = outlet if outlet else float(np.interp(load, *s.T_out)); rise = float(np.interp(load, [0, .25] + s.rise[0], [2.5, 5.9] + s.rise[1]))   # below half load: straight line of the measured points
        T_in = out - rise
        up = rise / max(flow, .05) * .5                                         # near half of the jacket heat enters in the liner, the rest in cover and valve cage
        Ta, Tb = T_in + .15 * up, T_in + .65 * up
        def film(v, dh, T):
            mu, kw, rho = 2.414e-5 * 10 ** (247.8 / (T - 140)), .67, 972.0      # Vogel's formula for the viscosity of water
            Re, Pr = rho * v * dh / mu, mu * CP_W / kw
            return max(.023 * Re ** .8 * Pr ** .4, 4.36) * kw / dh              # Dittus and Boelter
        m = s.flow * flow
        vb, va = m / (972 * s.n * math.pi / 4 * s.db ** 2), m / (972 * math.pi * ((s.ro + s.gap) ** 2 - s.ro ** 2))
        still = 300.0                                                           # W/m2K, water that only drifts by its own warmth
        return dict(T_in=T_in, annulus=Ta, bores=Tb, h_bore=film(vb, s.db, Tb), h_annulus=math.hypot(film(va, 2 * s.gap, Ta), still), h_still=still, v_bore=vb)

    def bore_r(s, z): return s.rb0 + (z - s.b0) * (s.rb1 - s.rb0) / (s.zc - s.b0)


# ------------------------------------------------------------------ first way: a radial network, each depth on its own
def outside(L, w, z, T_scav, band=0.0, tube=0.0, tube_len=0.0):
    """Film coefficient and temperature outside the plain part of the liner. band: extra m2K/W of a belt round the water space."""
    if z < L.zin: h, T = w['h_annulus'], w['annulus']
    elif z < L.zw: h, T = w['h_still'], w['T_in']
    elif z < L.zj: return 13.0, (w['T_in'] + T_scav) / 2                         # dry gap: 9 by radiation between iron walls, 4 by air
    elif z < L.zj + .2: return 150.0, T_scav + 10                               # guided in the jacket bore: thin gap, cast iron behind
    else: return 60.0, T_scav                                                   # scavenge air washes it
    return 1 / (1 / h + band), T


def radial(L, w, z, hh, Tg, qf, T_scav, tube=None, band=0.0):
    out = []
    for i, d in enumerate(z):
        if L.b0 <= d < L.zc:                                                    # row of holes near a flat face, by the method of images
            r = L.bore_r(d); pitch = 2 * math.pi * r / L.n; a = r - L.ri
            hb = 1 / (1 / w['h_bore'] + tube_r(L, d, tube))
            R = (math.log(pitch / (math.pi * L.db / 2) * math.sinh(2 * math.pi * a / pitch)) / (2 * math.pi * L.k) + 1 / (hb * math.pi * L.db)) / L.n * (2 * math.pi * L.ri) ; T = w['bores']
        elif d < L.b0: r = L.rb0; R = (r - L.ri) / L.k + (2 * math.pi * L.ri) / (L.n * w['h_bore'] * math.pi * L.db); T = w['bores']
        else:
            ro = L.ro if d < L.zport + .2 else L.rl; h, T = outside(L, w, d, T_scav, band_r(d, band))
            R = L.ri * math.log(ro / L.ri) / L.k + L.ri / ro / h
        out.append((T / R + hh[i] * Tg[i] + qf[i]) / (1 / R + hh[i]))
    return np.array(out)


def tube_r(L, d, tube):
    """Extra resistance at the bore wall, m2K/W: tube = (wall thickness m, conductivity, share of the bore covered from below)."""
    if not tube: return 0.0
    t, k, share = tube; return t / k if d > L.zc - share * (L.zc - L.b0) else 0.0


def band_r(d, band):
    if not band: return 0.0
    r, a, b = band; return r if a <= d <= b else 0.0


# ------------------------------------------------------------------ second way: finite volumes on the section
class Section:
    """Axisymmetric finite volumes on a rectangular grid; cells outside the iron are left out; the row of bores is a ring of heat sinks with the
    strength of the real holes. Everything is linear, so one factorisation gives the wall's answer to heat at every depth."""

    def __init__(s, L, w, T_scav, dr=.005, dz=.010, tube=None, band=0.0):
        s.L = L; nz = int(round(L.length / dz)); dz = L.length / nz; nr = int(math.ceil((L.collar - L.ri) / dr)); dr = (L.collar - L.ri) / nr
        z = (np.arange(nz) + .5) * dz; r = L.ri + (np.arange(nr) + .5) * dr
        ro = np.where(z < L.zc, L.collar, np.where(z < L.zport + .2, L.ro, L.rl))
        fill = np.clip((ro[:, None] - (r - dr / 2)) / dr, 0, 1); on = fill > .5
        idx = -np.ones(on.shape, int); idx[on] = np.arange(on.sum()); n = on.sum()
        I, J, V, D, rhs = [], [], [], np.zeros(n), np.zeros(n)
        def link(a, b, g): I.extend([a, b]); J.extend([b, a]); V.extend([-g, -g]); np.add.at(D, a, g); np.add.at(D, b, g)
        m = on[:, :-1] & on[:, 1:]; a, b = idx[:, :-1][m], idx[:, 1:][m]; link(a, b, np.broadcast_to(L.k * 2 * math.pi * (r[:-1] + dr / 2) * dz / dr, m.shape)[m])
        port = (z > L.zport) & (z < L.zport + C.get(L.e, 'liner.port_height') / 1000)   # between the ports little more than half the iron is left
        kz = np.where(port, .45, 1.0) * L.k; kz = 2 / (1 / kz[1:] + 1 / kz[:-1])
        m = on[:-1] & on[1:]; a, b = idx[:-1][m], idx[1:][m]; link(a, b, (kz[:, None] * 2 * math.pi * r * dr / dz)[m])
        last = on.sum(1) - 1
        for i in range(nz):                                                    # outside surface
            if z[i] < L.zc: continue
            h, T = outside(L, w, z[i], T_scav, band_r(z[i], band)); R = 1 / (h * 2 * math.pi * ro[i] * dz) + (ro[i] - r[last[i]]) / (L.k * 2 * math.pi * ro[i] * dz)
            c = idx[i, last[i]]; D[c] += 1 / R; rhs[c] += T / R
        zz = np.linspace(L.b0, L.zc, 400, endpoint=False) + (L.zc - L.b0) / 800; dl = (L.zc - L.b0) / 400 * math.hypot(1, (L.rb1 - L.rb0) / (L.zc - L.b0))
        for q in zz:                                                           # bores
            rb = L.bore_r(q); i, j = int(q / dz), min(int((rb - L.ri) / dr), nr - 1); pitch = 2 * math.pi * rb / L.n
            hb = 1 / (1 / w['h_bore'] + tube_r(L, q, tube)); G = L.n * dl / (1 / (hb * math.pi * L.db) + max(0, math.log(pitch / (math.pi * L.db))) / (2 * math.pi * L.k))
            # share it between the two rows of cells it lies between, so that the answer does not jump with the mesh
            u = (rb - r[0]) / dr; j0 = int(np.clip(math.floor(u), 0, nr - 2)); f = float(np.clip(u - j0, 0, 1))
            for jj, ff in ((j0, 1 - f), (j0 + 1, f)):
                if on[i, jj]: D[idx[i, jj]] += G * ff; rhs[idx[i, jj]] += G * ff * w['bores']
        I = np.concatenate([np.atleast_1d(x) for x in I] + [np.arange(n)]); J = np.concatenate([np.atleast_1d(x) for x in J] + [np.arange(n)]); V = np.concatenate([np.atleast_1d(x) for x in V] + [D])
        lu = splu(csr_matrix((V, (I, J)), shape=(n, n)).tocsc())
        s.z, s.r, s.on, s.idx, s.dz, s.area, s.lu, s.rhs, s.w = z, r, on, idx, dz, 2 * math.pi * L.ri * dz, lu, rhs, w
        s.half = (dr / 2) / L.k                                                # from the first cell's centre to the running surface
        s.T0 = lu.solve(rhs)[idx[:, 0]]
        B = np.zeros((n, nz)); B[idx[:, 0], np.arange(nz)] = s.area
        s.G = lu.solve(B)[idx[:, 0]] + np.eye(nz) * s.half                     # K per W/m2: wall at i for heat at j

    def wall(s, hh, Tg, qf):
        """Running surface temperature for film hh, gas Tg and friction qf at the depths s.z."""
        n = len(s.z); A = np.eye(n) + s.G * hh[None, :]
        Tw = np.linalg.solve(A, s.T0 + s.G @ (hh * Tg + qf)); return Tw, hh * (Tg - Tw) + qf

    def field(s, q):
        b = s.rhs.copy(); b[s.idx[:, 0]] += s.area * q; t = s.lu.solve(b); out = np.full(s.on.shape, np.nan); out[s.on] = t; return out


def skin(L, h, hT, see, Tw, rpm, rho_c=7200 * 500.0):
    """How far the outermost skin swings about the mean, K: half infinite iron under a periodic heat flux, harmonic by harmonic."""
    q = hT - see * h[None, :] * Tw[:, None]; n = q.shape[1]; Q = np.fft.rfft(q, axis=1); w = 2 * math.pi * rpm / 60 * np.arange(Q.shape[1])
    Z = np.zeros(Q.shape[1], complex); Z[1:] = 1 / np.sqrt(1j * w[1:] * L.k * rho_c); return np.fft.irfft(Q * Z, n, axis=1)


def wall(L, c, film=1.0, sec=None, mesh=(.010, .020), tube=None, band=0.0, outlet=None, flow=1.0, crevice=0.0, water=None):
    w = water or L.water(c['load'], outlet, flow); s = sec; key = (tuple(w.values()), c['Tscav'], mesh, tube, band)
    if s is None: s = L.known.get(key) or L.known.setdefault(key, Section(L, w, c['Tscav'], *mesh, tube=tube, band=band))      # the iron does not change with the gas: one factorisation for each coolant
    mark = None if sec is not None else (key, film, crevice) + tuple(float(c[k]) for k in ('load', 'rpm', 'power', 'pmax', 'pcomp', 'bsfc', 'evo', 'evc', 'trappedMass')) + (float(c['T'].sum()),)
    if mark in L.done: return dict(L.done[mark])                                 # the steam does not change the wall, so the drier gas asks for the same walls again
    hh, Tg, qf, h, see, hT = L.arriving(c, s.z, film, crevice); Tw, q = s.wall(hh, Tg, qf)
    o = dict(z=s.z, Tw=Tw, q=q, qf=qf, hh=hh, Tg=Tg, h=h, see=see, hT=hT, water=w, sec=s, ring=float(np.interp(L.ring, s.z, Tw)), gas_heat=float((hh * (Tg - Tw)).sum() * s.area), friction_heat=float(qf.sum() * s.area))
    if mark: L.done[mark] = o
    return dict(o)


def at(a, d): return float(np.interp(d, a['z'], a['Tw'])) - C0


# ------------------------------------------------------------------ step 1: the wall, tuned on one point, judged on the rest
RTA96C = [(-.160, 275), (-.049, 234), (0, 245), (.065, 225), (.171, 186), (.270, 180)]                       # DU1997 p902 fig 6, metres from the top ring's line, C; that liner had insulating tubes
RTA84T_EARLY = [(.6, 207), (3.0, 199), (6.5, 188), (10.9, 180), (17.2, 167), (24.2, 151), (31.1, 136), (43.7, 123), (56.2, 109), (68.7, 98), (86.2, 108), (98.2, 101)]   # LALIC2012 fig 2, % of stroke; a sister with bare bores, load not stated
R3 = dict(load=4940 / 5720, rpm=90.0)                                                                        # the point those walls were measured at: 54,340 kW from eleven cylinders at 90 rpm
FINE, WORK = (.005, .010), (.010, .020)


def tune(L, c, mesh=WORK, target=180.0):
    """The film share on the liner that gives the one measured point."""
    c = dict(c, load=1.0); s = Section(L, L.water(1.0), c['Tscav'], *mesh)
    return brentq(lambda f: at(wall(L, c, f, sec=s), L.ring + .270) - target, .02, 2.0, xtol=1e-3)


def step_wall(G, L):
    c = dict(G(R3['load'], rpm=R3['rpm']), load=1.0); mu = L.mu; band = {}
    for m, name in ((.02, 'high'), (.10, 'low'), (mu, 'mid')): L.mu = m; band[name] = (m, tune(L, c))
    film = band['mid'][1]; a = wall(L, c, film); tubes = wall(L, c, film, tube=(.0015, .25, .6)); full = {}
    for load in (1.0, .85, .7, .5, .25, .1):
        cl = G(load); b = wall(L, cl, film); r = [wall(L, cl, film, mesh=(.020, .040))['ring'] - C0, b['ring'] - C0, wall(L, cl, film, mesh=FINE)['ring'] - C0] if load in (1.0, .25) else [b['ring'] - C0]
        one = radial(L, b['water'], b['z'], b['hh'], b['Tg'], b['qf'], cl['Tscav']); j = int(np.argmin(abs(b['z'] - L.ring)))
        sw = skin(L, b['h'], b['hT'], b['see'], b['Tw'], cl['rpm'])[j]
        lohi = []
        for k in ('low', 'high'): L.mu, f = band[k]; lohi.append(wall(L, cl, f, sec=b['sec'])['ring'] - C0)
        L.mu = mu; lohi += [wall(L, cl, x, sec=b['sec'])['ring'] - C0 for x in (.46, 1.05)]
        full[load] = dict(ring=b['ring'] - C0, meshes=r, radial=float(np.interp(L.ring, b['z'], one)) - C0, tuned_band=lohi[:2], outer_band=lohi[2:], swing=[float(sw.min()), float(sw.max())],
                          down=[at(b, L.ring + s * L.stroke) for s in (0, .05, .1, .2, .3, .4, .5, .6, .7, .8, .9)], down_radial=[float(np.interp(L.ring + s * L.stroke, b['z'], one)) - C0 for s in (0, .05, .1, .2, .3, .4, .5, .6, .7, .8, .9)],
                          gas_kW=b['gas_heat'] / 1e3, friction_kW=b['friction_heat'] / 1e3, cover_kW=cl['heat']['cover'] / C.get(L.e, 'geometry.cylinders'), flux_ring=float(np.interp(L.ring, b['z'], b['q'])) / 1e3)
    by = lambda load, flow, out=None: wall(L, G(load), film, flow=flow, outlet=out)['ring'] - wall(L, G(load), film)['ring']
    out = dict(film_share=film, film_band=[band['low'][1], band['high'][1]], ring=full,
               judged=dict(rta96c=[dict(mm=int(d * 1000), measured=m, bare=at(a, L.ring + d), with_tubes_guess=at(tubes, L.ring + d)) for d, m in RTA96C],
                           rta84t_early=[dict(percent=p, measured=m, model=at(a, L.ring + p / 100 * L.stroke)) for p, m in RTA84T_EARLY],
                           half_load_drop=dict(model=full[1.0]['ring'] - full[.5]['ring'], patent=62, note='EP0509956 usual cooling, our scale'),
                           bypass={'85 % round the liner': by(.25, .15), '75 %': by(.25, .25), '85 % and outlet 90 C': by(.25, .15, 363.15)}, bypass_published={'85 %': 15, '75 %': 12, '85 % and outlet 90 C': '16 to 20'}),
               water_kg_s=L.flow)
    # who heats the jacket water? cover and liner gas heat, friction, and the valve cage washed by the exhaust (55 to 82 kW from the crank-resolved outflow of cycle.py, no seat or spindle guide)
    f, m = full[1.0], G(1.0)['heat']['fuel'] / C.get(L.e, 'geometry.cylinders'); cage = (55 + 82) / 2
    out['jacket_heat'] = dict(maker_kW=L.jacket * m, cover=f['cover_kW'], liner=f['gas_kW'], friction=f['friction_kW'], valve_cage=cage, sum=f['cover_kW'] + f['gas_kW'] + f['friction_kW'] + cage)
    return out


def show_wall(o):
    print(f"film share on the liner {o['film_share']:.2f} (friction coefficient 0.10 to 0.02: {o['film_band'][0]:.2f} to {o['film_band'][1]:.2f}), tuned on one point")
    print('load  ring line C  meshes 20/10/5 mm   radial network  tuned band   outer band   swing K')
    for l, f in o['ring'].items(): print(f"{l:4.2f}  {f['ring']:8.0f}    {str([round(x, 1) for x in f['meshes']]):22s}{f['radial']:10.0f}      {f['tuned_band'][0]:.0f} to {f['tuned_band'][1]:.0f}   {f['outer_band'][0]:.0f} to {f['outer_band'][1]:.0f}   {f['swing'][0]:.0f} to +{f['swing'][1]:.0f}   down the stroke {[round(x) for x in f['down']]}")
    print('first RTA96C, mm from the ring line: measured (with its tubes), ours bare, ours with guessed tubes'); print('  ' + '; '.join(f"{r['mm']}: {r['measured']} {r['bare']:.0f} {r['with_tubes_guess']:.0f}" for r in o['judged']['rta96c']))
    print('RTA84T early liner, % of stroke: measured, ours'); print('  ' + '; '.join(f"{r['percent']}: {r['measured']} {r['model']:.0f}" for r in o['judged']['rta84t_early']))
    j = o['judged']; print('full to half load:', round(j['half_load_drop']['model']), 'K, patent about 62; bypass at 25 % load:', {k: round(v, 1) for k, v in j['bypass'].items()}, 'published', j['bypass_published']); print('jacket water, kW a cylinder:', {k: round(v) for k, v in o['jacket_heat'].items()})


# ------------------------------------------------------------------ step 2: dew points, and what settles on the wall
MA, MW_, SULPHUR, KOH = 98.08e-3, 18.015e-3, 32.06e-3, 2 * 56.106 / 98.08                                    # kg/mol; mg KOH that one mg of sulphuric acid uses up
LE_A, LE_W, CP_G = 2.6, .9, 1130.0                                                                           # Lewis numbers of acid (Mueller 2.6, Land 2.3, in CORDTZTHESIS2015 p. 58) and of steam; J/kgK


def psat(T):
    """Steam over water, bar: Wagner and Pruss."""
    T = np.asarray(T, float); v = np.maximum(1 - T / 647.096, 1e-6)
    return 220.64 * np.exp(647.096 / T * (-7.85951783 * v + 1.84408259 * v ** 1.5 - 11.7866497 * v ** 3 + 22.6807411 * v ** 3.5 - 15.9618719 * v ** 4 + 1.80122502 * v ** 7.5))


class Vapour:
    """Water and acid over their mixture, from the fitted handbook tables (acid_vapour.json): at a wall temperature and steam pressure, how strong the
    liquid is and how much acid vapour stands over it."""

    def __init__(s):
        d = json.loads((ROOT / 'analysis/acid_vapour.json').read_text()); conc = np.array([0.0] + d['percent_acid']); W, A = np.array(d['water']), np.array(d['acid'])
        s.T, s.w = np.arange(288.0, 640.0, 2.0), np.linspace(math.log(1e-3), math.log(45), 90); s.c, s.a = np.zeros((len(s.T), len(s.w))), np.full((len(s.T), len(s.w)), -60.0)
        for i, T in enumerate(s.T):
            b = np.array([1, 1 / T, math.log(T)]); lw = np.r_[math.log(psat(T)), W @ b]; la = np.r_[A[0] @ b - 6, A @ b]
            wet = s.w >= lw[0]; s.c[i] = np.where(wet, 0, np.interp(-s.w, -lw, conc)); s.a[i] = np.where(wet, -60, np.interp(s.c[i], conc, la))

    def _at(s, M, T, pw):
        u = np.clip((np.asarray(T, float) - s.T[0]) / 2, 0, len(s.T) - 1.001); v = np.clip((np.log(np.maximum(pw, 1e-6)) - s.w[0]) / (s.w[1] - s.w[0]), 0, len(s.w) - 1.001); i, j = u.astype(int), v.astype(int); f, g = u - i, v - j
        return (M[i, j] * (1 - f) + M[i + 1, j] * f) * (1 - g) + (M[i, j + 1] * (1 - f) + M[i + 1, j + 1] * f) * g

    def strength(s, T, pw): return s._at(s.c, T, pw)
    def over(s, T, pw): return np.exp(s._at(s.a, T, pw))

    def water_dew(s, pw): return np.interp(np.log(np.maximum(pw, 1e-6)), np.log(psat(s.T)), s.T)

    def acid_dew(s, pw, pa):
        pw, pa = np.atleast_1d(pw), np.atleast_1d(pa); lo = s.water_dew(pw); lo, hi, want = lo.copy(), np.full(len(pw), s.T[-1]), np.log(np.maximum(pa, 1e-30))
        for _ in range(14): m = (lo + hi) / 2; up = s._at(s.a, m, pw) < want; lo, hi = np.where(up, m, lo), np.where(up, hi, m)      # halving, all crank angles at once
        return np.maximum((lo + hi) / 2, s.water_dew(pw))


def verhoff_banchero(pw, pa):
    a, b = np.log(pw * 750.06), np.log(np.maximum(pa, 1e-12) * 750.06); return 1 / (2.276e-3 - 2.943e-5 * a - 8.58e-5 * b + 6.20e-6 * a * b)


def okkes(pw, pa):
    a, b = np.log10(pw / 1.01325), np.log10(np.maximum(pa, 1e-8) / 1.01325); return C0 + 203.25 + 27.6 * a + 10.83 * b + 1.06 * (b + 8) ** 2.19


def shell1981(p): return C0 + np.interp(np.log(p), np.log([1, 10, 20, 100]), [132, 149, 156, 176])          # 3 % sulphur, 2.5 % to SO3, 35 kg air a kg fuel; read by eye


VAP = Vapour()


def humidity(c, how='ordinary', ambient=.0148):
    """kg of water in a kg of scavenge air. ordinary: the shop test's 14.8 g/kg, or saturation if the cooler takes it below. dry: none. carried: saturated and 5 g/kg of
    drops besides (the manual allows 0.16 kg of condensate a kWh in bad weather, some 23 g/kg, OPS11 p. 349; that a fifth passes the separator is assumed)."""
    e = float(psat(c['Tscav'])); full = .622 * e / (c['pscav'] - e)
    return dict(dry=0.0, ordinary=min(ambient, full), saturated=full, carried=full + .005)[how]


def conversion(load, scale=1.0): return scale * float(np.interp(load, [.25, 1.0], [.0365, .0270]))           # share of the sulphur that is SO3 when the valve opens: CORDTZTHESIS2015 table 6.1


def gas_mix(L, c, S, eps, Y, early=False):
    """Mole fractions of steam and SO3 at each crank degree from top centre until the exhaust valve opens. The SO3 forms late (CORDTZ2017 fig 4: half of it by 55 degrees).
    early: every bit of sulphur has its SO3 the moment it burns, as Shell's charts assume."""
    th = c['theta']; k = (th >= 0) & (th <= c['evo']); xp = 1 - c['purity'][k]; t = th[k]; afr = 14.45
    fuel = xp / (1 + afr); n = 1 / .0289 + Y / (1 + Y) / MW_; w = fuel * C.get(L.e, 'fuel.hydrogen') / 2.016e-3 + Y / (1 + Y) / MW_
    res = xp[0] / xp[-1]; g = 1 / (1 + np.exp(-(t - 55) / 9)) - 1 / (1 + math.exp(55 / 9)); g /= g[-1]
    so3 = eps * S / 100 / SULPHUR * (fuel if early else fuel[-1] * (res + (1 - res) * g))
    return k, t, w / n * L.steam, so3 / n


def dew(L, c, S, eps=None, Y=None, early=False, law='tables'):
    """Dew points at the top ring's line: (at the instant the ring has just moved off it, the highest one after that), acid and water, K."""
    k, t, xw, xa = gas_mix(L, c, S, eps or conversion(c['load']), humidity(c) if Y is None else Y, early); p = c['p'][k]; pw, pa = xw * p, xa * p
    if law == 'tables': ta = VAP.acid_dew(pw, pa)
    elif law == 'vb': ta = verhoff_banchero(pw, pa)
    elif law == 'okkes': ta = okkes(pw, pa)
    else: ta = np.maximum(shell1981(p) + VAP.acid_dew(pw, pa) - VAP.acid_dew(pw, pa * 3 / S * .025 / (eps or conversion(c['load']))), VAP.water_dew(pw))
    tw = VAP.water_dew(pw); x = L.x(t); on = x >= L.ring_h; i = int(np.argmax(on))
    return dict(t=t, p=p, pw=pw, pa=pa, acid=ta, water=tw, off=i, acid_off=float(ta[i]), acid_top=float(ta[i:].max()), water_off=float(tw[i]), water_top=float(tw[i:].max()))


def settle(L, c, z, Tw, film, S, eps=None, Y=None, n=1 / 3, swing=None):
    """Acid and water that condense on each depth while the gas can reach it, from the crown's passing until the valve opens; what evaporates again is taken off.
    Heat and mass transfer analogy with the film that heats the wall (Chilton and Colburn, n = 1/3; n = 1 is the turbulent limit), as CORDTZ2017 does it."""
    k, t, xw, xa = gas_mix(L, c, S, eps or conversion(c['load']), humidity(c) if Y is None else Y); f = c['rpm'] / 60; dt = (t[1] - t[0]) / 360 / f; p, T, V = c['p'][k], c['T'][k], c['V'][k]
    h = film * L.film * 130 * V ** -.06 * p ** .8 * T ** -.4 * (2 * L.stroke * f + 1.4) ** .8; ka, kw = h / CP_G * LE_A ** (n - 1), h / CP_G * LE_W ** (n - 1); M = .0288
    dz = z[1] - z[0]; x = L.x(t) + L.crown; ma, mw, top_w = np.zeros(len(z)), np.zeros(len(z)), np.zeros(len(z)); rub = (z >= L.ring - .01) & (z <= L.ring + L.stroke)
    Ts = np.broadcast_to(Tw, (len(t), len(z))) + (swing[:, np.flatnonzero(k) % swing.shape[1]].T if swing is not None else 0); pw, pa = (xw * p)[:, None], (xa * p)[:, None]; ps = psat(Tw)[None] if swing is None else psat(Ts)
    wet = pw > ps; full = np.broadcast_to(pw, Ts.shape); c_ = np.maximum(VAP.strength(Ts, full), 1e-3) / 100; held = (1 - c_) / c_; over = np.where(wet, 0, VAP.over(Ts, full))
    see = np.clip((x[:, None] - z) / dz + .5, 0, 1) * rub; ga = ka[:, None] * (pa - over) / p[:, None] * MA / M * see * dt; gw = kw[:, None] * (pw - ps) / p[:, None] * MW_ / M * see * dt
    for i in range(len(t)):
        ma = np.maximum(ma + ga[i], 0); h_ = ma * held[i]                                                    # in the dry case the acid holds the water that equilibrium asks for
        mw = np.where(wet[i], mw + gw[i], np.where(mw > h_, np.maximum(mw + gw[i], h_), np.where(see[i] > 0, h_, mw))); top_w = np.maximum(top_w, mw)
    a = 2 * math.pi * L.ri * dz * 1e6; up = z <= L.ring + .2 * L.stroke
    return dict(z=z, acid=ma, water=mw, water_peak=top_w, acid_mg=float(ma.sum() * a), water_mg=float(mw.sum() * a), water_peak_mg=float(top_w.sum() * a), acid_up=float(ma[up].sum() * a), water_up=float(top_w[up].sum() * a), rpm=c['rpm'])


def scaled(e, bore, stroke, power, rpm, pmax, cyl=4, **more):
    """Another engine of the same drawing: sizes across follow the bore, sizes along follow the stroke, then the cycle is set up for its own rating."""
    e = json.loads(json.dumps(e)); b, s = bore / C.get(e, 'geometry.bore'), stroke / C.get(e, 'geometry.stroke')
    for sec in ('liner', 'piston', 'heights', 'support_ring'):
        for k, v in e[sec].items():
            if v['u'] == 'mm' and isinstance(v['v'], (int, float)): v['v'] *= s if k in ('water_inlet', 'water_space_bottom', 'jacket_seat_top', 'tail', 'port_height', 'port_drop') else b
    e['valve']['disc_diameter']['v'] *= b
    if 'valve_lift' in e['gas_exchange']: e['gas_exchange']['valve_lift']['v'] *= b
    kv = {'geometry.bore': bore, 'geometry.stroke': stroke, 'geometry.rod_length': C.get(e, 'geometry.rod_length') * s, 'geometry.cylinders': cyl, 'rating.power_per_cylinder': power, 'rating.speed': rpm, 'rating.pmax_full': pmax, 'turbo.count': 1} | more
    e = C.with_values(e, **kv); e['turbo'].pop('turbine_area', None); return e


LOADS, SULPHURS = (.1, .17, .25, .35, .5, .6, .75, .9, 1.0), (.1, .5, 2.7, 3.5)
FILMS = (.46, .62, .83, 1.05)                                                # share of the cycle's film factor: low end of the friction band, our one point, best fit of all six measured depths, their upper four alone
LOW_HIGH = dict(film=(.46, 1.05), conversion=(.01, .10))                      # SO3 share of the sulphur: engines measured from 1 to 10 % (CIMAC_CC2017, CORDTZTHESIS2015)


def cross(loads, margin):
    """Load above which the wall is dry (margin turns positive), or nan if it never is."""
    m = np.asarray(margin)
    if m[-1] < 0: return math.nan
    k = np.flatnonzero(m < 0)
    if not len(k): return 0.0
    i = k[-1]; return float(loads[i] + (loads[i + 1] - loads[i]) * -m[i] / (m[i + 1] - m[i]))


def dtu_check(steam=1.0):
    """The one published calculation of the same thing: 4T50ME-X, 25 % load, 80 rpm, 0.5 % sulphur, 4 % of it SO3, dry charge air, three walls (CORDTZ2017 fig 7).
    Their depth starts where the rings start to slide ("the liner is only exposed ... once the relative position of the piston top is > 0"), so their walls hang from our ring line. Until 04:30 they hung from the crown
    here, 11 cm too high; what that gave is kept as water_from_crown. Their hot wall: a fortieth of the cold one (their p. 17), the marker cannot be read closer. Their water is what has settled, never taken off again
    between the two dew points (their p. 10), so ours is the most that lay there during the stroke. `own_dew`: their dew curve, read from the figure, through our sum."""
    global gas_mix
    e = scaled(C.load_engine(), .5, 2.2, 1762.5, 123.0, 170.0); G = Gas(e, 't50'); L = Liner(e); L.steam = steam; c = G(.25, rpm=80.0); G.save(); z = np.arange(.005, L.length, .01); out = {}
    kept = gas_mix; k, t, xw, xa = kept(L, c, .5, .04, 0.0); x, p = (L.x(t) - L.ring + L.crown) / L.stroke, c['p'][k]; at_x, dew_x = [-.06, -.05, -.035, 0, .05, .1, .2, .3, .4, .5, .6, .7], [78, 115, 137, 131, 121, 111, 98, 89, 81, 76, 71, 67]
    def water(zero, T): return [settle(L, c, z, np.interp(z - zero, np.array([0, .04, .15, .32, .46, .70, 1.2]) * L.stroke, T) + C0, .62, .5, eps=.04, Y=0.0, n=n) for n in (1 / 3, 1.0)]
    for name, T, a, w in (('hot', [163, 125, 110, 110, 117, 98, 98], (.13, .29), (.9, .9)), ('middle', [150, 113, 110, 105, 110, 94, 94], (.14, .31), (3, 3)), ('cold', [135, 102, 97, 94, 104, 94, 94], (.14, .31), (35, 37))):
        r, old = water(L.ring, T), water(L.crown, T); gas_mix = lambda *_, **__: (k, t, psat(np.interp(x, at_x, dew_x) + C0) / p, xa)
        try: own = water(L.ring, T)
        finally: gas_mix = kept
        out[name] = dict(acid_theirs=a, acid=[q['acid_mg'] for q in r], water_theirs=w, water=[q['water_peak_mg'] for q in r], water_own_dew=[q['water_peak_mg'] for q in own], water_from_crown=[q['water_peak_mg'] for q in old])
    return out | dict(pmax=c['pmax'], dew_at=at_x[3:], dew_theirs=dew_x[3:], dew=[float(np.interp(q, x, VAP.water_dew(xw * p))) - C0 for q in at_x[3:]])


# ------------------------------------------------------------------ what the acid takes from the iron
KOH_MAN, KNEE = 42.0, 7.2                                                     # mg KOH/kWh the oil lost on MAN's 9S90ME-C8.2 at 25 % load and 2.7 % S, and how steeply its iron rose once feed fell short: 510, 130, 55 mg/kg above the floor at 42, 51, 57 mg KOH/kWh
BITE = [[0, 20, 50, 68, 85, 100], [.5, 1, 1, .1, 0, 0]]                        # attack on cast iron against acid strength, %. Peak at 20 % (Yahagi 1987) to 50 % (Amblard), none above 85 (LEJRE2019 pp 31-32);
                                                                              # steel tanks hold it from 68 % up (US 5306477): the 0.1 there and the half at the thin end (Shell's rig, 1981: 1.75 mg of 3.0 at its coldest) are assumed
SHIPS = [(129, .43, 1.17), (132, .32, 1.3), (133, .48, .925), (134, .055, 1.65), (137, .295, 1.36), (139, .08, 1.39), (140, .175, 1.225), (141, .07, 1.05), (142, .05, 1.1), (143, .02, 1.1)]   # KAHAKU2007 fig 3.39: wall C, mm in 1,000 h, oil g/PSh


def oil_misses(R): return min(1.0, max(R, .2) ** -KNEE)                        # share of the acid the alkali does not catch; R is alkali over acid


def wear_rate(L, c, a, S, feed, BN, tune, film=.62, shift=0.0, misses=None, how='ordinary', eps=None):
    """Bore wear, mm off the diameter in 1,000 h, at each depth: rubbing in proportion to the ring load, and iron that acid takes where the oil's alkali
    has not caught it. tune: dict(rub, bite, acid): the three tuned numbers."""
    s = settle(L, c, a['z'], a['Tw'] + shift, film, S, Y=humidity(c, how), eps=eps); kwh = c['power'] / C.get(L.e, 'geometry.cylinders') / (c['rpm'] * 60); need = tune['acid'] * s['acid_mg'] * KOH / kwh; R = feed * BN / max(need, 1e-9)
    c_ = 100 * s['acid'] / np.maximum(s['acid'] + s['water_peak'], 1e-12); m = oil_misses(R) if misses is None else misses; h = c['rpm'] * 60 * 1000
    acid = 2e3 * tune['bite'] * tune['acid'] * s['acid'] * m * np.interp(c_, *BITE) * h / 7200; rub = tune['rub'] * a['qf'] / tune['qf']
    i = int(np.argmin(abs(a['z'] - L.ring))); up = slice(i, i + int(.2 * L.stroke / (a['z'][1] - a['z'][0])))
    return dict(z=a['z'], rate=acid + rub, acid=acid, rub=rub, worst=float((acid + rub)[i:].max()), ring=float((acid + rub)[i:i + 3].mean()), R=R, need=need, strength=float(c_[i:i + 3].mean()), mean_up=float((acid + rub)[up].mean()), s=s)


def tune_wear(G, L):
    """Three numbers, three data. acid: MAN's sweep, 42 mg KOH/kWh. rub: 0.03 mm in 1,000 h on the bore of a sound RTA (liner notes, RTA14), at 85 % load.
    bite: the three coldest starved ships of Mitsubishi's ten, 0.41 mm in 1,000 h near 131 C, with our gas at half load standing in for theirs."""
    c = G(.25); w = wall(L, c, .62); t = dict(acid=KOH_MAN / (settle(L, c, w['z'], w['Tw'], .62, 2.7)['acid_mg'] * KOH / (c['power'] / C.get(L.e, 'geometry.cylinders') / (c['rpm'] * 60))), bite=1.0)
    c = G(.85); b = wall(L, c, .62); i = int(np.argmin(abs(b['z'] - L.ring))); t |= dict(rub=.03, qf=float(b['qf'][i:i + 3].mean()))
    c = G(.5); a = wall(L, c, .62); r = wear_rate(L, c, a, 3.0, 1.0, 70, t, shift=131.3 + C0 - a['ring'], misses=1.0); t['bite'] = (.41 - float(r['rub'][:].max())) / float(np.interp(L.ring + .02, r['z'], r['acid'])); return t


def step_dew(G, L):
    rng = np.random.default_rng(6); N = 4000; P = {}; ring, dews, water, profile = {}, {}, {}, {}
    for l in LOADS:
        c = G(l); s = Section(L, L.water(l), c['Tscav'], *WORK); w = [wall(L, c, f, sec=s) for f in FILMS]; ring[l] = [x['ring'] - C0 for x in w]; profile[l] = w
        for S in SULPHURS:
            for eps in (.01, conversion(l), .10):
                for early in (0, 1):
                    for law in ('tables', 'vb', 'okkes'): d = dew(L, c, S, eps, early=early, law=law); dews[l, S, eps if eps in (.01, .10) else 0, early, law] = d['acid_off'] - C0, d['acid_top'] - C0
        water[l] = {how: [x - C0 for x in (lambda d: (d['water_off'], d['water_top']))(dew(L, c, 2.7, Y=humidity(c, how)))] for how in ('dry', 'ordinary', 'saturated', 'carried')}
        water[l]['d81'] = dew(L, c, 2.7, law='81')['acid_top'] - C0
    R = np.array([ring[l] for l in LOADS]); cool = np.array([L.water(l)['bores'] - C0 for l in LOADS])
    # the band: every doubt drawn at once. Film anywhere between its ends; 25 K that the wall misses its measured points by at full load, less with less heat;
    # SO3 share anywhere from 1 % to 10 % with its peak at the thesis's number; three dew point formulas alike; sulphur's SO3 between late and all at once
    f = np.exp(rng.uniform(*np.log(LOW_HIGH['film']), N)); off = rng.normal(0, 25, N); tri = rng.triangular(0, .5, 1, N); lawk = rng.integers(0, 3, N); mix = rng.uniform(0, 1, N); hum = rng.integers(0, 3, N)
    T = np.array([[np.interp(math.log(x), np.log(FILMS), R[i]) for x in f] for i in range(len(LOADS))]); T += off * (T - cool[:, None]) / (T[-1] - cool[-1])
    L.draws = T, hum                                                          # the levers ask the same 4,000 walls again
    out = dict(ring={l: dict(zip(FILMS, ring[l])) for l in LOADS}, loads=LOADS, cross={}, dew={}, water=water)
    for S in SULPHURS:
        for k, name in ((0, 'uncovered'), (1, 'highest')):
            cen = np.array([dews[l, S, 0, 0, 'tables'][k] for l in LOADS]); D = np.empty((len(LOADS), N))
            for i, l in enumerate(LOADS):
                q = np.array([[[dews[l, S, e, y, w][k] for e in (.01, 0, .10)] for w in ('tables', 'vb', 'okkes')] for y in (0, 1)])      # timing, law, conversion
                m = conversion(l); le = np.where(tri < .5, np.log(.01) + tri * 2 * math.log(m / .01), math.log(m) + (tri - .5) * 2 * math.log(.10 / m)); lx = [math.log(.01), math.log(m), math.log(.10)]
                v = np.empty(N)
                for a in range(3):
                    pick = lawk == a; v[pick] = (1 - mix[pick]) * np.interp(le[pick], lx, q[0, a]) + mix[pick] * np.interp(le[pick], lx, q[1, a])
                D[i] = v
            x = np.array([cross(LOADS, T[:, j] - D[:, j]) for j in range(N)]); y = np.where(np.isnan(x), 1.01, x); at_ = lambda F: cross(LOADS, R[:, F] - cen)
            out['cross'][f'{S} {name}'] = dict(one_point=at_(1), six_points=at_(2), band=[float(v) for v in np.percentile(y, (10, 50, 90))], wet_at_full=float(np.isnan(x).mean()),
                                               wet={LOADS[i]: float((T[i] < D[i]).mean()) for i in (0, 2, 4, 6)}, least_margin_quarter=float((D[2] - T[2]).min()), wet_at_quarter=float((T[2] < D[2]).mean()), dew={l: float(v) for l, v in zip(LOADS, cen)},
                                               alone=dict(film=[cross(LOADS, R[:, F] - cen) for F in (0, 3)], conversion=[cross(LOADS, R[:, 2] - np.array([dews[l, S, e, 0, 'tables'][k] for l in LOADS])) for e in (.01, .10)],
                                                          chart=[cross(LOADS, R[:, 2] - np.array([dews[l, S, 0, 0, w][k] for l in LOADS])) for w in ('vb', 'okkes')], timing=cross(LOADS, R[:, 2] - np.array([dews[l, S, 0, 1, 'tables'][k] for l in LOADS]))))
    for k, name in ((0, 'uncovered'), (1, 'highest')):
        cen = {h: np.array([water[l][h][k] for l in LOADS]) for h in ('dry', 'ordinary', 'saturated', 'carried')}; H = np.array([cen['dry'], cen['ordinary'], cen['carried']])
        x = np.array([cross(LOADS, T[:, j] - H[hum[j]]) for j in range(N)]); y = np.where(np.isnan(x), 1.01, x)
        out['cross'][f'water {name}'] = {h: [cross(LOADS, R[:, F] - cen[h]) for F in (1, 2)] for h in cen} | dict(band=[float(v) for v in np.percentile(y, (10, 50, 90))], wet_at_quarter=float((T[2] < H[hum, 2]).mean()))
    # down the stroke: how far the wall lies under each dew point at the worst crank angle after the crown has passed
    out['down'] = {}
    for l in LOADS:
        c = G(l); d = dew(L, c, .5); a = profile[l][2]; xt = L.x(d['t']) + L.crown; row = []
        for s in (0, .1, .2, .3, .4, .5, .6, .7, .8, .9): q = L.ring + s * L.stroke; k = xt >= q; Tz = at(a, q); row.append([s, Tz, float((d['acid'][k] - C0).max() - Tz) if k.any() else None, float((d['water'][k] - C0).max() - Tz) if k.any() else None])
        out['down'][l] = row
    # what settles, with each doubt turned alone and added as squares of logarithms
    out['settle'] = {}
    for l in (.1, .25, .5, .75, 1.0):
        c = G(l); kwh = c['power'] / C.get(L.e, 'geometry.cylinders') / (c['rpm'] * 60)
        for S in SULPHURS:
            go = lambda F=2, eps=None, n=1 / 3, how='ordinary': settle(L, c, profile[l][F]['z'], profile[l][F]['Tw'], FILMS[F], S, eps=eps, n=n, Y=humidity(c, how)); b = go(); q = {}
            for name, runs in dict(film=(go(0), go(3)), conversion=(go(eps=.01), go(eps=.10)), analogy=(go(n=1.0),), air=(go(how='dry'), go(how='carried'))).items(): q[name] = runs
            band = {}
            for key in ('acid_mg', 'acid_up', 'water_peak_mg', 'water_up'):
                lo = hi = 0.0
                for runs in q.values(): v = [math.log(max(r[key], 1e-6) / max(b[key], 1e-6)) for r in runs]; lo += min(0, *v) ** 2; hi += max(0, *v) ** 2
                band[key] = [b[key], b[key] * math.exp(-lo ** .5), b[key] * math.exp(hi ** .5)]
            out['settle'][f'{l} {S}'] = band | dict(koh_per_kWh=b['acid_mg'] * KOH / kwh, one_point={k: go(1)[k] for k in ('acid_up', 'water_up', 'acid_mg', 'water_peak_mg')}, carried=q['air'][1]['water_up'])
    out['dtu'] = dtu_check(); return out


def show_dew(o):
    pc = lambda v: 'never dry' if v != v else f'{v:.0%}'
    print('\nring line wall, C, at film shares', FILMS); print('  ' + '; '.join(f"{l:.0%}: {' '.join(f'{x:.0f}' for x in v.values())}" for l, v in o['ring'].items()))
    print('load above which the ring line is dry of ... : tuned on one point | fitted on six | band 10 to 90 % and middle | chance wet at full, at quarter load')
    for k, v in o['cross'].items():
        if 'water' in k: print(f"  {k}: " + ', '.join(f"{h} {pc(v[h][0])} | {pc(v[h][1])}" for h in ('dry', 'ordinary', 'saturated', 'carried')) + f"  band {[pc(x) for x in v['band']]}  quarter {v['wet_at_quarter']:.0%}")
        else: print(f"  acid {k}: {pc(v['one_point'])} | {pc(v['six_points'])} | {[pc(x) for x in v['band']]} | {v['wet_at_full']:.0%}, {v['wet_at_quarter']:.0%}   alone: film {[pc(x) for x in v['alone']['film']]} SO3 {[pc(x) for x in v['alone']['conversion']]} VB, Okkes {[pc(x) for x in v['alone']['chart']]} early {pc(v['alone']['timing'])}   dew {[round(x) for x in v['dew'].values()]}")
    print('water dew C:', {l: {h: [round(x) for x in v[h]] for h in ('dry', 'ordinary', 'carried')} for l, v in o['water'].items()}); print('1981 chart, 2.7 %:', {l: round(v['d81']) for l, v in o['water'].items()})
    print('K under the acid (0.5 % S) and water line at the worst angle, by depth:'); [print(f"  {l:.0%}: " + ' '.join(f"{r[0]:.0%} {r[2]:+.0f}/{r[3]:+.0f}" for r in v if r[2] is not None)) for l, v in o['down'].items()]
    print('settled a turn, mg: acid all, acid upper fifth, water all, water upper fifth [low, high]; mg KOH/kWh'); f = lambda v: f"{v[0]:.2f} [{v[1]:.2f}, {v[2]:.2f}]"
    for k, v in o['settle'].items(): print(f"  {k}: {f(v['acid_mg'])}  {f(v['acid_up'])}  {f(v['water_peak_mg'])}  {f(v['water_up'])}  carried {v['carried']:.1f}  {v['koh_per_kWh']:.1f}  at 0.62: {v['one_point']['acid_up']:.2f} {v['one_point']['water_up']:.1f}")
    print('DTU:', o['dtu'])


# ------------------------------------------------------------------ step 4: the way out at a quarter load
def cliff(L, c, a, how='ordinary', S=2.7, film=.62, more=1.0):
    """Ring line temperature, C, at which water thins the acid there to 60 %. A few degrees colder it is weak and bites; a few warmer it is strong and iron stands it. more: times the water we count."""
    i = int(np.argmin(abs(a['z'] - L.ring)))
    def strong(T):
        s = settle(L, c, a['z'], a['Tw'] + T + C0 - a['ring'], film, S, Y=humidity(c, how)); A, W, left = (s[k][i:i + 3].sum() for k in ('acid', 'water_peak', 'water'))
        W = W + (more - 1) * max(W - left, 0) if more != 1 else W                                   # only the free water grows; what is left when the valve opens is what the acid holds by itself
        return A / max(A + W, 1e-12) - .60
    lo, hi = 100.0, 175.0
    for _ in range(10): m = (lo + hi) / 2; lo, hi = (lo, m) if strong(m) > 0 else (m, hi)
    return (lo + hi) / 2


def levers(G, L):
    g = lambda k: C.get(L.e, k); S, load = 2.7, .25; c0, t = G(load), tune_wear(G, L); kWh = load * g('rating.power_per_cylinder') * g('geometry.cylinders') * 24; feed, bn = g('oil.feed_service'), g('oil.alkali'); hsfo, vlsfo = g('fuel.price_hsfo'), g('fuel.price_vlsfo')
    oil = [q / 1e3 for q in (1780, 4500)]                                     # dollars a kg, two weak sources far apart: OILPRICE2026, EVISCO
    walls = {f: wall(L, c0, f) for f in (.62, .83)}; edge = {h: cliff(L, c0, walls[.62], h) for h in ('dry', 'ordinary', 'carried')}; T, hum = L.draws; names = np.array(['dry', 'ordinary', 'carried'])[hum]
    base_edge = np.array([edge[n] for n in names]); shut = C.table(g('gas_exchange.valve_close'), load); rows = {}
    def row(name, dT=None, c=c0, S=S, feed=feed, bn=bn, usd=(0.0, 0.0), ours=None, air=None, note=''):
        w = {f: wall(L, c, f) for f in walls} if c is not c0 else walls; own = {f: w[f]['ring'] - walls[f]['ring'] for f in w}; shift = 0.0 if dT is None else dT; d, d0 = dew(L, c, S), dew(L, c0, 2.7); wr = {f: wear_rate(L, c, w[f], S, feed, bn, t, film=f, shift=shift) for f in w}
        move = shift + own[.62]; e_ = np.full(len(hum), edge[air]) if air else base_edge + (float(d['water_top'] - d0['water_top']))
        fuel = (c['bsfc'] - c0['bsfc']) * kWh / 1e6 * hsfo
        rows[name] = dict(wall=move, wall_ours=ours, acid_dew=d['acid_top'] - d0['acid_top'], flooded=float((T[2] + move < e_).mean()), alkali_over_acid=wr[.62]['R'], wear=[wr[.62]['worst'], wr[.83]['worst']], acid_mg=[wr[f]['s']['acid_mg'] for f in w], water_up=[wr[f]['s']['water_up'] for f in w], g_per_kWh=c['bsfc'] - c0['bsfc'], usd_day=[usd[0] + fuel, usd[1] + fuel], note=note)
    ours = lambda **k: [wall(L, c0, f, **k)['ring'] - walls[f]['ring'] for f in walls]
    row('as she is')
    row('bypass: 85 % of the water goes round the liner', 15.0, ours=ours(flow=.15), note='15 C published, MAN2014SE p. 9; price of the pipe and valve not on file')
    row('bypass and outlet at 90 C', 20.0, ours=ours(flow=.15, outlet=363.15), note='20 C published, same page; this engine\'s manual allows 80 C')
    row('outlet alone from 80 to 90 C', 5.0, ours=ours(outlet=363.15), note='5 C is the published step on top of the bypass; ours says more')
    x = ours(tube=(.0015, .25, .6)); row('insulating tubes in the bores', x[0], ours=x, note='our tubes are a guess: 1.5 mm, 0.25 W/mK, over 60 % of the bore; needs every liner out')
    row('one turbocharger of four cut out', c=G(load, turbosCutOut=1), note='about 7 g/kWh was measured on an 8RT-flex96C-B with one of two cut out (JIME4952 fig 11); ours less')
    row('exhaust valve shuts 12 degrees later', c=G(load, exhaustValveClose=shut + 12)); row('injection 2 degrees later', c=G(load, injectionOffset=2.0))
    row('drain the water behind the air cooler', air='ordinary', note='against an engine that carries water over; one that does not gains nothing'); rows['drain the water behind the air cooler']['flooded_before'] = float((T[2] < edge['carried']).mean())
    m = feed * kWh / 1e3; row('half as much oil again', feed=1.5 * feed, usd=(m * .5 * oil[0], m * .5 * oil[1])); row('oil of BN 100 instead of 70', bn=100, usd=(m * .05 * oil[0], m * .2 * oil[1]), note='price step assumed 5 to 20 %, not on file')
    burn = c0['bsfc'] * kWh / 1e6; row('fuel of 0.5 % sulphur', S=.5, usd=(burn * (641.5 - 560), burn * (vlsfo - hsfo)), note='Rotterdam and Singapore price gaps, 23 December 2026')
    # line 5 of the first prediction, and what 15 to 20 C buys
    three = dew(L, c0, 3.5); near = {f: float(three['acid_off'] - walls[f]['ring']) for f in walls}
    worst = {k: [wear_rate(L, c0, walls[f], 3.5, o * feed, bn, t, film=f, shift=d)['worst'] for f in walls] for k, o, d in (('neither', 1, 0), ('bypass', 1, 15), ('oil', 1.5, 0), ('both', 1.5, 15))}      # line 5: 3.5 % sulphur
    return dict(at_35=worst, load=load, sulphur=S, kWh_day=kWh, oil_kg_day=m, fuel_t_day=burn, cliff=edge, cliff_by_load={l: cliff(L, G(l), wall(L, G(l), .62)) for l in (.25, .5, .75)}, rows=rows, tune=t, short_of_35={str(k): v for k, v in near.items()},
                ships=[dict(wall=T_, measured=m_, oil=o, starved=wear_rate(L, G(.5), wall(L, G(.5), .62), 3.0, 1, 70, t, shift=T_ + C0 - wall(L, G(.5), .62)['ring'], misses=1.0)['ring'], alkali_over_acid=wear_rate(L, G(.5), wall(L, G(.5), .62), 3.0, o * 1.36, 70, t, shift=T_ + C0 - wall(L, G(.5), .62)['ring'])['R']) for T_, m_, o in SHIPS + [(153, .04, 1.1)]])


def step_way(G, L):
    """The levers with our gas, and once more with the steam cut to three quarters: on the Danish engine that brings the highest water dew point from our 148 C to their 137."""
    o = levers(G, L); L.steam = .75; d = levers(G, L); L.steam = 1.0
    c = G(.25); o['cliff_more_water'] = cliff(L, c, wall(L, c, .62), more=2.5)                       # the Danish cold wall gathers 2.5 times our water
    o['drier'] = dict(steam=.75, cliff=d['cliff'], cliff_by_load=d['cliff_by_load'], rows={k: dict(flooded=v['flooded'], wear=v['wear'], usd_day=v['usd_day']) for k, v in d['rows'].items()}, dtu=dtu_check(.75))
    # a belt round the water space (2.5 mm of Teflon, our guess) and tubes in the bores, down the stroke
    o['jackets'] = {f'{l} {n}': {f: [at(wall(L, G(l), f, **k), L.ring + s * L.stroke) for s in (0, .1, .2, .3, .4, .5)] + [settle(L, G(l), *(lambda a: (a['z'], a['Tw']))(wall(L, G(l), f, **k)), f, 2.7)['acid_mg']] for f in (.62, .83)}
                    for l in (.25, 1.0) for n, k in (('bare', {}), ('tubes', dict(tube=(.0015, .25, .6))), ('belt', dict(band=(.010, L.zc, L.zw))))}
    return o


def show_way(o):
    print(f"\nthe way out at {o['load']:.0%} load, {o['sulphur']} % sulphur: {o['fuel_t_day']:.0f} t of fuel and {o['oil_kg_day']:.0f} kg of cylinder oil a day; flooding below {o['cliff']} C at the ring line; by load {o['cliff_by_load']}")
    for k, r in o['rows'].items(): print(f"  {k:48s} wall {r['wall']:+5.1f} {'' if r['wall_ours'] is None else '(ours %.0f, %.0f)' % tuple(r['wall_ours']):14s} dew {r['acid_dew']:+4.0f}  flooded {r['flooded']:4.0%}  alkali/acid {r['alkali_over_acid']:4.1f}  wear {r['wear'][0]:.3f} {r['wear'][1]:.3f}  acid {r['acid_mg'][0]:.2f} {r['acid_mg'][1]:.2f} water {r['water_up'][0]:.2f} {r['water_up'][1]:.2f}  {r['g_per_kWh']:+.1f} g/kWh  {r['usd_day'][0]:+.0f} to {r['usd_day'][1]:+.0f} $/day")
    print('  with a quarter of the steam taken out:'); [print(f"    {k:48s} flooded {v['flooded']:4.0%} wear {v['wear'][0]:.3f} {v['wear'][1]:.3f}") for k, v in o['drier']['rows'].items()]; print('    DTU again:', o['drier']['dtu'])
    print('  3.5 % sulphur: wear', {k: [round(x, 3) for x in v] for k, v in o['at_35'].items()}, 'wall short of the acid line by', o['short_of_35'], ' tuned:', o['tune']); print('  ten ships, wall: measured, ours if no alkali arrives, alkali over acid: ' + '; '.join(f"{s['wall']}: {s['measured']} {s['starved']:.2f} {s['alkali_over_acid']:.1f}" for s in o['ships']))


# ------------------------------------------------------------------ step 5: two eras through one model
OLD = dict(bore=.900, stroke=1.800, rpm=114.0, mep=11.6, pmax=90.0, eta=.55, sulphur=3.0, feed=.5, bn=70, outlet=75.0, ring=157.5, ring_load=.92)
# B&W K90GF of 1973: sizes, speed, mep, firing pressure DRAGSTED2013 PDF 39 and 44. Turbocharger 0.55 assumed (Dragsted's fig 79 is a graph without a table).
# Sulphur 2.5 to 4 %, wall at the top ring 140 to 175 C at 92 % load: BAKERCASALE1976 on an RD90, not a K90GF. Oil 0.5 g/kWh for uniflow engines, GOLOTHAN1977. Outlet 75 C: MAN1987SL for the GFCA of 1981.
NEW = dict(bore=.960, stroke=2.500, rpm=102.0, mep=18.55, pmax=145.5, eta=.68, sulphur=2.7, feed=.75, bn=70)
FACTORS = 'abcdef'


def dose(o, load):
    """Oil for each kWh, g. The old lubricator is driven by the engine's turns, so a slow ship oils more for each kWh (HARROLD2014 PDF p. 3; HE2019: 1/n2); the new one feeds by
    load down to 25 % (MAN2011SL p. 3). This engine's own manual calls feeding by mean pressure the standard setting (OPS11 PDF pp. 285, 288): that is the shop test case in `variants`."""
    return NEW['feed'] if o else OLD['feed'] * load ** (-2 / 3)


def era_engine(e, a, b, f):
    """a: timing and valve closing that hold the pressure up at part load. b: the level: mean pressure, firing pressure, turbocharger. f: bore, stroke, speed. True is this engine, False the old one."""
    G_, P_ = (NEW if f else OLD), (NEW if b else OLD); V = math.pi / 4 * G_['bore'] ** 2 * G_['stroke']
    x = scaled(e, G_['bore'], G_['stroke'], P_['mep'] * 1e5 * V * G_['rpm'] / 60 / 1e3, G_['rpm'], P_['pmax'], cyl=6, **{'turbo.efficiency_full': P_['eta']})
    if not a: x = C.with_values(x, **{'gas_exchange.valve_drive': 'cam', 'gas_exchange.valve_close': C.table(C.get(e, 'gas_exchange.valve_close'), 1.0), 'combustion.timing_offset': 0.0})
    return x


def step_eras(G, L, file=None, new_film=.62, dose=dose, brief=False):
    e = G.e; gas, line = {}, {}
    for k in range(8):
        abf = (bool(k & 1), bool(k & 2), bool(k & 4)); x = era_engine(e, *abf); g = Gas(x, 'era%d' % k, file); gas[abf], line[abf] = g, Liner(x)
        for l in (.25, .5, 1.0) + ((.75, .92) if k in (0, 7) else ()): g(l)
        g.save()
    o0, L0 = gas[False, False, False], line[False, False, False]; c = o0(OLD['ring_load']); sec = Section(L0, L0.water(1.0, OLD['outlet'] + C0), c['Tscav'], *WORK)
    film = brentq(lambda f: wall(L0, c, f, sec=sec)['ring'] - C0 - OLD['ring'], .05, 3.0, xtol=1e-3); walls, acid = {}, {}
    for abf, g in gas.items():
        for l in (.25, .5, 1.0):
            for cc in (False, True):
                c = g(l); w = wall(line[abf], c, new_film if cc else film, outlet=None if cc else OLD['outlet'] + C0); walls[abf, cc, l] = w['ring'] - C0; kwh = c['power'] / 6 / (c['rpm'] * 60)
                for d in (False, True): s = settle(line[abf], c, w['z'], w['Tw'], new_film if cc else film, (NEW if d else OLD)['sulphur']); acid[abf, cc, d, l] = s['acid_up'] * KOH / kwh, s['acid_mg'] * KOH / kwh, s['water_up'] / max(s['acid_up'], 1e-9)
    def load_(v, l, j=0): a, b, cc, d, o, f = v; q = NEW if o else OLD; return acid[(a, b, f), cc, d, l][j] / (dose(o, l) * q['bn'])
    def shapley(fun):
        n = len(FACTORS); out = {}
        for i, k in enumerate(FACTORS):
            tot = 0.0
            for m in range(1 << n):
                if m >> i & 1: continue
                r = bin(m).count('1'); v = [bool(m >> j & 1) for j in range(n)]; u = list(v); u[i] = True; tot += math.factorial(r) * math.factorial(n - 1 - r) / math.factorial(n) * (fun(u) - fun(v))
            out[k] = tot
        return out
    both = lambda v, j=0: (load_(v, .25, j) + load_(v, .5, j)) / 2; none, all_ = [False] * 6, [True] * 6
    slow = lambda v: math.log(both(v, 1) / load_(v, 1.0, 1))                                              # the other question: what slowing down from full load does to the whole liner's acid over alkali
    res = dict(film_old=film, old=dict(OLD), new=dict(NEW), acid_over_alkali=dict(old=both(none), new=both(all_)), ratio=both(all_) / both(none), log_share=shapley(lambda v: math.log(both(v))), plain=shapley(both),
               first=dict((k, math.log(both([j == i for j in range(6)]) / both(none))) for i, k in enumerate(FACTORS)), last=dict((k, math.log(both(all_) / both([j != i for j in range(6)]))) for i, k in enumerate(FACTORS)),
               slope=dict(old=math.exp(slow(none)), new=math.exp(slow(all_)), shares=shapley(slow), pct={k: 100 * v / (slow(all_) - slow(none)) for k, v in shapley(slow).items()}, alone={k: math.exp(slow([j == i for j in range(6)])) for i, k in enumerate(FACTORS)}),
               acid_only=shapley(lambda v: math.log(both(v[:4] + [True] + v[5:]))), engines={})
    res['ring'] = {''.join(k for k, q in zip('abf', abf) if q) + ('c' if cc else '') or 'old': [walls[abf, cc, l] for l in (.25, .5, 1.0)] for abf in gas for cc in (False, True)}
    res['log_share_pct'] = {k: 100 * v / math.log(res['ratio']) for k, v in res['log_share'].items()}
    if brief: return res
    for name, abf, cc in (('old', (False,) * 3, False), ('new', (True,) * 3, True)):
        g, Lx = gas[abf], line[abf]; S, q = (NEW if cc else OLD)['sulphur'], NEW if cc else OLD; rows = {}
        for l in (.25, .5, .75, 1.0):
            c = g(l); f = new_film if cc else film; w = wall(Lx, c, f, outlet=None if cc else OLD['outlet'] + C0); d = dew(Lx, c, S); s = settle(Lx, c, w['z'], w['Tw'], f, S); kwh = c['power'] / 6 / (c['rpm'] * 60)
            rows[l] = dict(pmax=c['pmax'], pcomp=c['pcomp'], pscav=c['pscav'], bsfc=c['bsfc'], ring=w['ring'] - C0, dew=d['acid_off'] - C0, water=d['water_off'] - C0, water_top=d['water_top'] - C0, koh=s['acid_mg'] * KOH / kwh, per_hour=s['acid_mg'] * c['rpm'] * 60 / 1e3, over_alkali=s['acid_mg'] * KOH / kwh / (dose(cc, l) * q['bn']), water_up=s['water_up'], acid_up=s['acid_up'])
        res['engines'][name] = rows
    # the second prediction: this engine with fixed timing and a cam (A), and as it is (B)
    x = C.with_values(e, **{'gas_exchange.valve_drive': 'cam', 'gas_exchange.valve_close': C.table(C.get(e, 'gas_exchange.valve_close'), 1.0), 'combustion.timing_offset': 0.0}); A = Gas(x, 'fixed', file); res['held'] = {}
    for name, g in (('A', A), ('B', G)):
        rows = {}
        for l in (.25, .5, .75, 1.0):
            c = g(l); w = wall(L, c, .62); d = dew(L, c, 2.7); s = settle(L, c, w['z'], w['Tw'], .62, 2.7); kwh = c['power'] / C.get(L.e, 'geometry.cylinders') / (c['rpm'] * 60); rows[l] = dict(pmax=c['pmax'], pcomp=c['pcomp'], ring=w['ring'] - C0, dew=d['acid_off'] - C0, margin=w['ring'] - d['acid_off'], koh=s['acid_mg'] * KOH / kwh, per_hour=s['acid_mg'] * c['rpm'] * 60 / 1e3)
        res['held'][name] = rows
    A.save(); return res


def show_eras(o):
    print(f"\ntwo eras: old film {o['film_old']:.2f}; acid over alkali, 25 to 50 % load: old {o['acid_over_alkali']['old']:.4f}, new {o['acid_over_alkali']['new']:.4f}, {o['ratio']:.2f} times")
    for k, n in zip(FACTORS, ('pressure held at part load', 'level: mep, Pmax, turbocharger', 'liner film and jacket water', 'sulphur', 'oil feed and alkali', 'bore, stroke, speed')): print(f"  {k} {n:32s} x{math.exp(o['log_share'][k]):.2f}  {o['log_share_pct'][k]:+.0f} % of the rise   swapped first x{math.exp(o['first'][k]):.2f}, last x{math.exp(o['last'][k]):.2f}")
    q = o['slope']; print(f"  slowing from full load to 25 to 50 % multiplies acid over alkali by {q['old']:.2f} on the old engine, {q['new']:.2f} on the new; shares of the difference: " + ', '.join(f'{k} {v:+.0f} %' for k, v in q['pct'].items()) + '; one new part alone on the old engine: ' + ', '.join(f'{k} {v:.2f}' for k, v in q['alone'].items()))
    for n, rows in o['engines'].items(): [print(f"  {n} {l:.0%}: " + ' '.join(f'{k} {v:.3g}' for k, v in r.items())) for l, r in rows.items()]
    for n, rows in o['held'].items(): [print(f"  {n} {l:.0%}: " + ' '.join(f'{k} {v:.3g}' for k, v in r.items())) for l, r in rows.items()]


def variants(G, L, file=None):
    """The split again with other guesses. feeding: how the oil follows load."""
    keep = OLD['ring']; out = {}
    runs = {'as above': {}, 'new liner at 0.83 of the film': dict(new_film=.83), 'both pumps feed by load': dict(dose=lambda o, l: NEW['feed'] if o else OLD['feed']), 'new pump feeds as on this engine\'s shop test': dict(dose=lambda o, l: NEW['feed'] * l ** -.285 if o else OLD['feed'] * l ** (-2 / 3)),
            'old pump turned down by hand as B&W allowed in 1990': dict(dose=lambda o, l: NEW['feed'] if o else OLD['feed'] * l ** (-1 / 3)),          # SL90261: below some 80 % load the feed for a day may follow turns times mean pressure
            'old wall at 140 C': dict(ring=140.0), 'old wall at 175 C': dict(ring=175.0)}
    for k, v in runs.items():
        OLD['ring'] = v.pop('ring', keep); r = step_eras(G, L, file, brief=True, **v); out[k] = dict(level=r['ratio'], old=r['slope']['old'], new=r['slope']['new'], pct=r['slope']['pct'])
    OLD['ring'] = keep; return out


# ------------------------------------------------------------------ step 6: wear over the hours, and the table the page reads
S_AT, DT_AT = (0, .004, .012, .02, .028, .036, .044, .055, .07, .1, .15, .2, .27, .35, .45, .5, .55, .65, .75, .85, 1.0), (-25, -15, -10, -5, 0, 5, 10, 15, 20, 30, 45)
P_LOADS = (.1, .17, .25, .35, .5, .75, 1.0)


def page_table(G, L, t):
    """What wear.js needs: for seven loads, eleven shifts of the wall and twenty-one depths the acid of 2.7 % sulphur, the free water and the strength without it."""
    out = dict(loads=P_LOADS, depth=S_AT, shift=DT_AT, tune=dict(bite=t['bite'], acid=t['acid'], koh=KOH, knee=KNEE, curve=BITE), wall=[], rub=[], acid=[], water=[], strong=[], total=[], kwh=[], rpm=[], outlet=[]); r3 = lambda v: [float(f'{x:.3g}') for x in v]
    for l in P_LOADS:
        c = G(l); a = wall(L, c, .62); at_ = lambda v: np.interp(L.ring + .01 + np.array(S_AT) * (L.stroke - .02), a['z'], v); w = L.water(l); out['wall'].append(r3(at_(a['Tw'] - C0))); out['rub'].append(r3(at_(t['rub'] * a['qf'] / t['qf']))); out['kwh'].append(c['power'] / C.get(L.e, 'geometry.cylinders') / (c['rpm'] * 60)); out['rpm'].append(c['rpm']); out['outlet'].append(float(np.interp(l, *L.T_out)))
        A, W, Q, M = [], [], [], []
        for d in DT_AT: s = settle(L, c, a['z'], a['Tw'] + d, .62, 2.7); s0 = settle(L, c, a['z'], a['Tw'] + d, .62, 30.0); m = s['acid']; free = s['water_peak']; A.append(r3(at_(m) * 1e6)); W.append(r3(at_(free) * 1e6)); M.append(float(f"{s['acid_mg']:.4g}")); Q.append(r3(at_(s0['acid'] / np.maximum(s0['acid'] + s0['water_peak'], 1e-12))))
        out['acid'].append(A); out['water'].append(W); out['strong'].append(Q); out['total'].append(M)
    return out


def page_check(G, L, t):
    """wear.js against this file at twelve states nobody put in the table."""
    import subprocess
    cases = [dict(load=l, sulphur=S, oilRate=o) for l in (.17, .35, .6, .9) for S, o in ((2.7, .75), (3.5, .75), (1.0, .6))]
    run = "import{wear}from'%s';import fs from'fs';const j=JSON.parse(fs.readFileSync(0));console.log(JSON.stringify(j.cases.map(c=>wear(j.e,{hours:1000,...c}).rate)))" % (ROOT / 'page/src/physics/wear.js').as_uri()
    r = subprocess.run(['node', '--input-type=module', '-e', run], input=json.dumps(dict(e=L.e, cases=cases)), capture_output=True, text=True)
    if r.returncode: raise SystemExit(r.stderr[-800:])
    rows = []
    for c, js in zip(cases, json.loads(r.stdout)): g = G(c['load']); py = wear_rate(L, g, wall(L, g, .62), c['sulphur'], c['oilRate'], C.get(L.e, 'oil.alkali'), t)['worst']; rows.append(c | dict(python=py, page=js))
    return rows


def step_wear(G, L):
    t = tune_wear(G, L); feed, bn = C.get(L.e, 'oil.feed_service'), C.get(L.e, 'oil.alkali'); rate = {}
    for l in P_LOADS:
        c = G(l); w = {f: wall(L, c, f) for f in (.62, .83)}
        for S in SULPHURS:
            for o in (.6, .75, 1.1): r = [wear_rate(L, c, w[f], S, o, bn, t, film=f) for f in w]; rate[f'{l} {S} {o}'] = [x['worst'] for x in r] + [r[0]['R']]
    # checks nobody tuned to
    c, half, full = G(.25), G(.5), G(1.0); a, b, d = wall(L, c, .62), wall(L, half, .62), wall(L, full, .62); r = lambda cy, w, S, shift=0.0, o=feed: wear_rate(L, cy, w, S, o, bn, t, shift=shift)['worst']; w83 = wall(L, c, .83)
    checks = dict(warm_15=[r(c, a, 2.7) / r(c, a, 2.7, 15), wear_rate(L, c, w83, 2.7, feed, bn, t, film=.83)['worst'] / wear_rate(L, c, w83, 2.7, feed, bn, t, film=.83, shift=15)['worst']], warm_published=dict(WG67_2016=100 / 24, GGS2014_20C_of_water=.186 / .074),
                  sulphur_nothing_10=[r(G(.1), wall(L, G(.1), .62), S) for S in (2.7, .01)], high_load=[r(G(.75), wall(L, G(.75), .62), 2.7), r(full, d, 2.7)], high_published='below 0.1 (MAN2014SE p. 7)',
                  rta84t_early=dict(measured_top=.44, ours=r(full, d, 3.0, 207 + C0 - d['ring'])),
                  feed_law=dict(published=math.exp(1.889 * .5), ours=r(half, b, 3.0, 0, .68) / r(half, b, 3.0, 0, 1.36)))
    # does the acid made lower down reach the top? how much settles under each fifth of the stroke, and does any settle at the top at full load
    low = {}
    for l in P_LOADS: q = G(l); s = settle(L, q, wall(L, q, .83)['z'], wall(L, q, .83)['Tw'], .83, 2.7); k = (s['z'] - L.ring) / L.stroke; low[l] = [float(s['acid'][(k >= i / 5 - .01) & (k < i / 5 + .2)].sum() / s['acid'].sum()) for i in range(5)]
    # a new liner's first two days at half load: iron that acid takes from the top 100 mm if no alkali stops it, thousandths of a mm, against jacket outlet and sulphur
    new = {}
    for out in (80, 70, 60):
        for f in (.62, .83):
            w = wall(L, half, f, outlet=out + C0); i = int(np.argmin(abs(w['z'] - L.ring))); n = int(round(.1 / (w['z'][1] - w['z'][0])))
            for S in (.5, 1.0, 2.7): q = wear_rate(L, half, w, S, feed, bn, t, film=f, misses=1.0); new[f'{out} {S} {f}'] = float(q['acid'][i:i + n].mean()) / 2 * .048 * 1e3
    return dict(new_liner=new, tune=t, rate=rate, checks=checks, acid_by_fifth=low, page=page_check(G, L, t))


def show_wear(o):
    print('\nwear at the worst place, mm in 1,000 h: load, sulphur, oil g/kWh: wall at 0.62, at 0.83, alkali over acid'); print('  ' + '\n  '.join(f"{k}: {v[0]:.3f} {v[1]:.3f} {v[2]:.1f}" for k, v in o['rate'].items() if ' 0.1 ' not in k))
    print('  checks:', json.dumps(o['checks'], default=float)); print('  new liner, um in 48 h:', {k: round(v, 2) for k, v in o['new_liner'].items()}); print('  acid by fifths of the stroke, 0.83:', {l: [round(x, 2) for x in v] for l, v in o['acid_by_fifth'].items()}); print('  page against this file:', [(c['load'], c['sulphur'], round(c['python'], 3), round(c['page'], 3)) for c in o['page']])


def headline(O):
    """The numbers edge.md, the page and the checks quote, by plain names. Loads in per cent, temperatures in C."""
    h, d = {}, O['dew']; pc = lambda x: 101.0 if x != x else 100 * x                                          # 101 means over 100: never dry
    for S, k in zip(SULPHURS, ('s01', 's05', 's27', 's35')):
        x = d['cross'][f'{S} uncovered']; h |= {f'cross_{k}': pc(x['six_points']), f'cross_{k}_one_point': pc(x['one_point']), f'cross_{k}_low': pc(x['band'][0]), f'cross_{k}_middle': pc(x['band'][1]), f'cross_{k}_high': pc(x['band'][2]),
                                                 f'dry_draws_quarter_{k}': round(4000 * (1 - x['wet'][.25])), f'wet_half_{k}': pc(x['wet'][.5]), f'dew_quarter_{k}': x['dew'][.25]}
    w = d['cross']['water uncovered']; h |= dict(water_one_point=pc(w['ordinary'][0]), water_six_points=pc(w['ordinary'][1]), water_low=pc(w['band'][0]), water_high=pc(w['band'][2]), carried_one_point=pc(w['carried'][0]), carried_six_points=pc(w['carried'][1]))
    s = d['settle']['0.25 2.7']; h |= dict(wall_quarter_one_point=d['ring'][.25][.62], wall_quarter=d['ring'][.25][.83], wall_full_one_point=d['ring'][1.0][.62], wall_full=d['ring'][1.0][.83], koh_used=s['koh_per_kWh'], koh_man=42.0, koh_miss=42.0 / s['koh_per_kWh'],
                                           acid_quarter=s['acid_mg'][0], acid_quarter_low=s['acid_mg'][1], acid_quarter_high=s['acid_mg'][2], water_over_acid=s['water_up'][0] / s['acid_up'][0], water_over_acid_one_point=s['one_point']['water_up'] / s['one_point']['acid_up'])
    w, v = O['way'], O['wear']; r = w['rows']; g = lambda k: next(x for n, x in r.items() if n.startswith(k)); b, by = g('as she is'), g('bypass: 85')
    h |= dict(cliff_quarter=w['cliff']['ordinary'], cliff_half=w['cliff_by_load'][.5], flooded=100 * b['flooded'], flooded_bypass=100 * by['flooded'], flooded_hot=100 * g('bypass and')['flooded'], flooded_tubes=100 * g('insulating')['flooded'], wear_quarter=b['wear'][0], wear_quarter_warm_wall=b['wear'][1], wear_bypass=by['wear'][0], wear_bypass_warm_wall=by['wear'][1],
              warm_low=v['checks']['warm_15'][1], warm_high=v['checks']['warm_15'][0], oil_low=g('half as much')['usd_day'][0], oil_high=g('half as much')['usd_day'][1], oil_base=w['oil_kg_day'], fuel_t=w['fuel_t_day'], low_sulphur_low=g('fuel of')['usd_day'][0], low_sulphur_high=g('fuel of')['usd_day'][1],
              cut_g=g('one turbo')['g_per_kWh'], cut_usd=-g('one turbo')['usd_day'][0], cut_dew=g('one turbo')['acid_dew'], cut_wall=g('one turbo')['wall'], later_g=g('injection')['g_per_kWh'], later_usd=g('injection')['usd_day'][0], short_35=w['short_of_35']['0.83'], short_35_one_point=w['short_of_35']['0.62'])
    y = w['drier']; dr = lambda k: next(x for n, x in y['rows'].items() if n.startswith(k)); u, z = dr('as she is'), dr('bypass: 85'); q0, q1 = d['dtu'], y['dtu']
    h |= dict(cliff_more_water=w['cliff_more_water'], drier_cliff=y['cliff']['ordinary'], drier_flooded=100 * u['flooded'], drier_flooded_bypass=100 * z['flooded'], drier_wear=u['wear'][0], drier_wear_warm_wall=u['wear'][1], drier_bypass=z['wear'][0], drier_bypass_warm_wall=z['wear'][1], drier_cliff_half=y['cliff_by_load'][.5], drier_cut=dr('one turbo')['wear'][1], drier_oil=dr('half as')['wear'][1])
    h |= {f'dtu_{a}_{n}': q0[n][a][0] for a in ('acid', 'water') for n in ('hot', 'middle', 'cold')} | {f'dtu_acid_high_{n}': q0[n]['acid'][1] for n in ('hot', 'middle', 'cold')} | {f'dtu_water_{s}_{n}': q0[n][f'water_{s}'][0] for s in ('own_dew', 'from_crown') for n in ('hot', 'middle', 'cold')} | dict(dtu_dew_top=q0['dew'][0], dtu_dew_top_theirs=q0['dew_theirs'][0], dtu_dew_top_drier=q1['dew'][0])
    h |= {f'hard_{k}': v[0] for k, v in w['at_35'].items()} | {f'hard_{k}_warm_wall': v[1] for k, v in w['at_35'].items()}
    if 'eras' in O:
        e = O['eras']; q = e['slope']; h |= dict(slow_old=q['old'], slow_new=q['new'], level_ratio=e['ratio']) | {f'flip_{k}': x for k, x in q['pct'].items()} | {f'level_{k}': math.exp(x) for k, x in e['log_share'].items()} | {f'{k}_tested': e['variants']["new pump feeds as on this engine's shop test"]['pct'][k[-1]] for k in ('flip_a', 'flip_b', 'flip_c', 'flip_d', 'flip_e', 'flip_f')} | dict(slow_new_tested=e['variants']["new pump feeds as on this engine's shop test"]['new'], slow_old_turned_down=e['variants']['old pump turned down by hand as B&W allowed in 1990']['old'], slow_old_by_load=e['variants']['both pumps feed by load']['old']) | {f'margin_{n}_{k}': e['held'][n][l]['margin'] for n in 'AB' for k, l in (('25', '0.25'), ('50', '0.5'), ('75', '0.75'))}
    return h


if __name__ == '__main__':
    from common import write
    from datetime import datetime, timezone
    G = Gas(); L = Liner(G.e); only = sys.argv[1:]; now = datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'); O = {'run_at': now}
    clean = lambda v: {str(k): clean(x) for k, x in v.items()} if isinstance(v, dict) else [clean(x) for x in v] if isinstance(v, (list, tuple)) else v.item() if isinstance(v, np.generic) else None if isinstance(v, float) and v != v else v   # nan is no JSON: null means never dry
    if '--page' in only:                                                      # the table wear.js reads; run after the engine or the tuning has changed
        (ROOT / 'page/src/physics/wear_table.js').write_text('// written by analysis/liner.py --page; do not edit\nexport default ' + json.dumps(clean(page_table(G, L, tune_wear(G, L))), separators=(',', ':')) + ';\n'); G.save(); only.remove('--page')
    if '--eras' in only:                                                      # nine engines have to be rated first: a minute with numba, an hour or more without, so its result is kept and not run by the checks
        old = json.loads((ROOT / 'analysis/liner.json').read_text()); f = next((x.split('=')[1] for x in only if x.startswith('--cache=')), None); o = step_eras(G, L, f); o['variants'] = variants(G, L, f); o['run_at'] = now; show_eras(o); print(json.dumps(clean(o['variants']))); G.save(); old['eras'] = clean(o); write('liner.json', old); sys.exit()
    if '--page' in sys.argv and not only: sys.exit()
    for name, step, show in (('wall', step_wall, show_wall), ('dew', step_dew, show_dew), ('way', step_way, show_way), ('wear', step_wear, show_wear)):
        if only and '--' + name not in only: continue
        O[name] = step(G, L); show(O[name]); G.save()
    if not only:
        kept = json.loads((ROOT / 'analysis/liner.json').read_text()) if (ROOT / 'analysis/liner.json').exists() else {}
        O |= {k: kept[k] for k in ('eras', 'book') if k in kept}; O['headline'] = headline(O); write('liner.json', clean(O))
