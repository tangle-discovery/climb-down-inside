#!/usr/bin/env python3
"""One cylinder of a uniflow two-stroke, crank degree by crank degree, matched to its turbochargers. Reads engine.json.

  python3 analysis/cycle.py                        table for 25, 50, 75, 85, 100 % load of the engine in engine.json
  python3 analysis/cycle.py --load 0.6 --trace t.csv
  ENGINE_JSON=/tmp/small.json python3 analysis/cycle.py       your own engine (tools/variant.py writes the file)

  from cycle import load_engine, solve;  r = solve(load_engine(), load=0.75)

What is in it
  Gas        air and stoichiometric products, NASA seven-coefficient polynomials (GRI-Mech 3.0), Noble-Abel covolume.
  Cylinder   two zones while the ports are open (fresh air below, burned gas mixed with some air above), one zone when shut.
             Fresh air displaces first and mixes later: a share mix_fraction of the incoming air mixes at once, and air
             reaches the valve as (fresh volume share)^short_exponent. Gas that blows back into the ports returns first.
  Fuel       injected at the rate the rail pressure and nozzle area give. After an Arrhenius delay it burns at the rate spray
             turbulence mixes it: d(burned)/dt = (injected - burned) sqrt(k) sqrt(air share) / (mix_constant V^(1/3)).
             So load, rail pressure, speed and bore all move the burn. Nothing is prescribed in crank degrees.
  Walls      Hohenberg 1979 film coefficient with his constant, on crown, cover and the liner in view.
             heat.hot_face_ratio raises crown and cover over the liner; 1 is Hohenberg. analysis/cycle_heat_split.py has what the metal says.
  Outside    exhaust receiver at constant pressure; turbine of fixed area; compressor map (turbo.py); cooler; auxiliary blowers.
  Friction   a mean pressure that does not change with load, as MAN B&W's operating manual states.
Integration is fourth-order Runge-Kutta at a fixed crank step. numba makes it about fifty times faster; it runs without."""
import argparse, json, math, os, sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import turbo as tc

ROOT = Path(__file__).resolve().parent.parent
try:
    from numba import njit
    jit = njit(cache=True, fastmath=False)
    FAST = True
except ImportError:
    jit = lambda f: f
    FAST = False
arr = np.array if FAST else list


class BadInput(ValueError):
    pass


# ------------------------------------------------------------------ gas
RU, TREF = 8.314462618, 298.15
NASA = {  # low range a1..a6, high range a1..a6, break at 1000 K (GRI-Mech 3.0 thermo)
    'N2': ((3.298677, .0014082404, -3.963222e-6, 5.641515e-9, -2.444854e-12, -1020.8999), (2.92664, .0014879768, -5.68476e-7, 1.0097038e-10, -6.753351e-15, -922.7977)),
    'O2': ((3.78245636, -.00299673416, 9.84730201e-6, -9.68129509e-9, 3.24372837e-12, -1063.94356), (3.28253784, .00148308754, -7.57966669e-7, 2.09470555e-10, -2.16717794e-14, -1088.45772)),
    'CO2': ((2.35677352, .00898459677, -7.12356269e-6, 2.45919022e-9, -1.43699548e-13, -48371.9697), (3.85746029, .00441437026, -2.21481404e-6, 5.23490188e-10, -4.72084164e-14, -48759.166)),
    'H2O': ((4.19864056, -.0020364341, 6.52040211e-6, -5.48797062e-9, 1.77197817e-12, -30293.7267), (3.03399249, .00217691804, -1.64072518e-7, -9.7041987e-11, 1.68200992e-14, -30004.2971)),
    'Ar': ((2.5, 0, 0, 0, 0, -745.375), (2.5, 0, 0, 0, 0, -745.375))}
MW = {'N2': 28.0134e-3, 'O2': 31.9988e-3, 'CO2': 44.0095e-3, 'H2O': 18.01528e-3, 'Ar': 39.948e-3}
AIR = {'N2': .78084, 'O2': .20946, 'Ar': .00934, 'CO2': .00036}


def mix_poly(moles):
    """cp and h of a mixture per kilogram: twelve numbers, the last of each six fixes h = 0 at 298.15 K."""
    m = sum(n * MW[s] for s, n in moles.items())
    R = RU * sum(moles.values()) / m
    lo = [sum(n * NASA[s][0][i] for s, n in moles.items()) * RU / m for i in range(6)]
    hi = [sum(n * NASA[s][1][i] for s, n in moles.items()) * RU / m for i in range(6)]
    h = lambda c, T: c[5] + T * (c[0] + T * (c[1] / 2 + T * (c[2] / 3 + T * (c[3] / 4 + T * c[4] / 5))))
    h0 = h(lo, TREF)
    lo[5] -= h0
    hi[5] += h(lo, 1000.0) - h(hi, 1000.0)
    return R, lo + hi


@jit
def cph(c, T):
    o = 0 if T < 1000.0 else 6
    cp = c[o] + T * (c[o + 1] + T * (c[o + 2] + T * (c[o + 3] + T * c[o + 4])))
    h = c[o + 5] + T * (c[o] + T * (c[o + 1] / 2 + T * (c[o + 2] / 3 + T * (c[o + 3] / 4 + T * c[o + 4] / 5))))
    return cp, h


@jit
def gas(ca, cp_, x, T):
    a, ha = cph(ca, T)
    b, hb = cph(cp_, T)
    return a + x * (b - a), ha + x * (hb - ha), ha, hb


@jit
def t_of_h(ca, cp_, x, h, T):
    for _ in range(12):
        c, e, _a, _b = gas(ca, cp_, x, T)
        d = (e - h) / c
        T -= d
        if abs(d) < 1e-6: break
    return min(max(T, 150.0), 5000.0)


@jit
def flow(pu, T, R, g, pd):
    """Orifice, kg/s per m2 effective; linear over the last 1 % of pressure ratio so an open port does not chatter."""
    if pu <= pd: return 0.0
    r = pd / pu
    rc = (2 / (g + 1)) ** (g / (g - 1))
    s = 1.0
    if r < rc: r = rc
    if r > .99:
        s = (1 - r) / .01
        r = .99
    return s * pu / math.sqrt(R * T) * math.sqrt(2 * g / (g - 1) * (r ** (2 / g) - r ** ((g + 1) / g)))


# ------------------------------------------------------------------ cylinder
P_ = {n: i for i, n in enumerate(('r', 'L', 'A', 'Vc', 'w', 'bore', 'stroke', 'evo', 'evc', 'w_open', 'w_close', 'lift', 'seat', 'throat', 'cdv', 'hport', 'portk', 'ps', 'Ts', 'pe', 'Te', 'xe', 'mixf', 'shortn', 'soi', 'nozz', 'vin', 'fuel', 'lcv', 'afr', 'cmix', 'diss', 'swirl', 'cm', 'hfac', 'Tw0', 'Tw1', 'Tw2', 'blow', 'Ra', 'Rp', 'cov', 'split', 'inj', 'Acr', 'Aco', 'delay', 'surf'))}
NS = 23
# state: 0 air, 1 products, 2 enthalpy of the mixed zone; 3, 4, 5 the same of the fresh zone; 6 injected; 7 burned; 8 ignition integral;
# 9 turbulent energy; 10 work; 11..13 heat to crown, cover, liner; 14 net air in; 15 gas out; 16 enthalpy out; 17 products out;
# 18, 19, 20 mass, enthalpy, products held in the ports; 21 blown back; 22 leaked past the rings


@jit
def rhs(th, y, k, o, P, ca, cb):
    (r, L, A, Vc, w, bore, stroke, evo, evc, w_open, w_close, lift, seat, throat, cdv, hport, portk, ps, Ts, pe, Te, xe, mixf, shortn, soi, nozz, vin, fuel, lcv, afr, cmix, diss, swirl, cm, hfac, Tw0, Tw1, Tw2, blow, Ra, Rp, cov, split, inj, Acr, Aco, delay, surf) = P
    a = math.radians(th)
    s, c = math.sin(a), math.cos(a)
    q = math.sqrt(L * L - r * r * s * s)
    x = r * (1 - c) + L - q
    V = Vc + A * x
    dV = A * r * s * (1 + r * c / q) * math.radians(w)
    for i in range(NS): k[i] = 0.0
    mM, mU = y[0] + y[1], y[3] + y[4]
    U = split > .5 and mU > 1e-7
    if not U: mU = 0.0
    xM = y[1] / mM
    xU = y[4] / mU if U else 0.0
    TM = t_of_h(ca, cb, xM, y[2] / mM, o[0] if o[0] > 150 else 600.0)
    TU = t_of_h(ca, cb, xU, y[5] / mU, o[1] if o[1] > 150 else 340.0) if U else Ts
    cM, hM, haM, hbM = gas(ca, cb, xM, TM)
    cU, hU, haU, hbU = gas(ca, cb, xU, TU)
    RM, RU_ = Ra + xM * (Rp - Ra), Ra + xU * (Rp - Ra)
    nM, nU = mM * RM * TM, mU * RU_ * TU
    p = (nM + nU) / (V - (mM + mU) * cov)
    VM, VU = nM / p, nU / p
    fv = VU / (VU + VM)
    aM = bM = eM = aU = bU = eU = 0.0
    # ports
    h = x - (stroke - hport)
    fin = 0.0
    if h > 0:
        Ap = portk * h
        if ps > p:
            fin = Ap * flow(ps, Ts, Ra, 1.4, p)
            fp = 0.0
            if y[18] > 1e-9:                                          # what was blown back returns first, its last part within some 3 degrees
                xp, hp = y[20] / y[18], y[19] / y[18]
                fp = fin * y[18] / (y[18] + 3 * fin / w)
                aM += fp * (1 - xp); bM += fp * xp; eM += fp * hp
                k[18] = -fp; k[19] = -fp * hp; k[20] = -fp * xp
            hs = cph(ca, Ts)[1]
            ff = fin - fp
            m = ff * mixf if split > .5 else ff
            aM += m; eM += m * hs; aU += ff - m; eU += (ff - m) * hs
        else:
            fin = -Ap * flow(p, TM, RM, 1.33, ps)
            aM += fin * (1 - xM); bM += fin * xM; eM += fin * hM
            k[18] = -fin; k[19] = -fin * hM; k[20] = -fin * xM; k[21] = -fin
    # exhaust valve: hydraulic rise, dwell, air-spring return; both ramps in the shape measured on an RT-flex (DU2004 fig 6)
    t = th if th > 0 else th + 360
    e1 = evc + 360
    fout = lf = 0.0
    if evo < t < e1:
        lf = lift * min(1 - max(0.0, 1 - (t - evo) / w_open) ** 1.7, min(1.0, (e1 - t) / w_close) ** 1.7)
        Av = cdv * min(math.pi * seat * lf * .85, throat)
        if p > pe:
            fu = fv ** shortn if U else 0.0
            fout = Av * flow(p, fu * TU + (1 - fu) * TM, fu * RU_ + (1 - fu) * RM, 1.34, pe)
            oU = fu * fout; oM = fout - oU
            aM -= oM * (1 - xM); bM -= oM * xM; eM -= oM * hM
            aU -= oU * (1 - xU); bU -= oU * xU; eU -= oU * hU
            k[16] = oM * hM + oU * hU; k[17] = oM * xM + oU * xU
        else:
            fout = -Av * flow(pe, Te, Ra + xe * (Rp - Ra), 1.34, p)
            he = gas(ca, cb, xe, Te)[1]
            aM -= fout * (1 - xe); bM -= fout * xe; eM -= fout * he
            k[16] = fout * he; k[17] = fout * xe
    # fuel
    if nozz > 0 and soi - .5 <= th < 170 and y[6] + inj > 0:
        k[6] = inj
        pb = p / 1e5
        k[8] = pb ** 1.02 * math.exp(-2100 / TM) / 3.45e-3 * min(1.0, max(0.0, 2 * (th - soi - delay * w) + .5))
        ln = V ** (1 / 3)
        sq = math.sqrt(max(0.0, y[9]) / (mM + mU) + swirl * cm * cm)
        k[9] = .5 * k[6] * vin * vin - diss * y[9] * sq / ln
        if y[8] > .5 and y[6] > y[7]:
            b = min(1.0, y[8] - .5) * (y[6] - y[7]) ** surf * fuel ** (1 - surf) * sq / (cmix * ln) * math.sqrt(max(0.0, y[0]) / mM)
            b = min(b, max(0.0, y[0]) / afr * w / 4)                  # the last of the air cannot go faster than in about 4 deg
            k[7] = b
            eM += b * lcv; aM -= afr * b; bM += (1 + afr) * b
    # walls
    T = (nM + nU) / (mM * RM + mU * RU_)
    hw = hfac * 130 * V ** -.06 * (p / 1e5) ** .8 * T ** -.4 * (cm + 1.4) ** .8
    q0, q1, q2 = hw * Acr * (T - Tw0), hw * Aco * (T - Tw1), hw * math.pi * bore * (x + .02 * stroke) * (T - Tw2)
    Q = q0 + q1 + q2
    eM -= Q * (1 - fv); eU -= Q * fv
    if blow > 0 and p > 4e5:
        l = blow * 6.1 * p / math.sqrt(TM) * 1e-5 * A * stroke
        aM -= l * (1 - xM); bM -= l * xM; eM -= l * hM; k[22] = l
    dVe = dV - cov * (aM + bM + aU + bU)
    top = (Ra * aM + Rp * bM) * TM + RM / cM * (eM - haM * aM - hbM * bM) - p * dVe
    if U: top += (Ra * aU + Rp * bU) * TU + RU_ / cU * (eU - haU * aU - hbU * bU)
    elif split > .5: top += Ra * aU * Ts
    dp = top / (VM * (1 - RM / cM) + (VU * (1 - RU_ / cU) if U else 0.0))
    k[0] = aM; k[1] = bM; k[2] = eM + VM * dp
    if split > .5: k[3] = aU; k[4] = bU; k[5] = eU + VU * dp
    k[10] = p * dV; k[11] = q0; k[12] = q1; k[13] = q2; k[14] = fin; k[15] = fout
    o[0] = TM; o[1] = TU; o[2] = p; o[3] = V; o[4] = T; o[5] = fin; o[6] = fout; o[7] = lf; o[8] = k[6]; o[9] = k[7]; o[10] = q0; o[11] = fv; o[12] = q1; o[13] = q2; o[14] = max(h, 0.0)


@jit
def merge(y, o, P, ca, cb, V):
    """Valve shut: stir the two zones into one at constant volume and energy."""
    Ra, Rp, cov = P[39], P[40], P[41]
    m1, m2 = y[0] + y[1], y[3] + y[4]
    x1 = y[1] / m1
    x2 = y[4] / m2 if m2 > 1e-7 else 0.0
    E = y[2] - m1 * (Ra + x1 * (Rp - Ra)) * o[0] + y[5] - m2 * (Ra + x2 * (Rp - Ra)) * o[1]
    a, b = y[0] + y[3], y[1] + y[4]
    m = a + b
    x = b / m
    R = Ra + x * (Rp - Ra)
    T = (m1 * o[0] + m2 * o[1]) / m
    for _ in range(12):
        c, h, _a, _b = gas(ca, cb, x, T)
        T -= (m * (h - R * T) - E) / (m * (c - R))
    y[0] = a; y[1] = b; y[2] = m * gas(ca, cb, x, T)[1]; y[3] = y[4] = y[5] = 0.0
    o[0] = T
    return m, x, T, m * R * T / (V - m * cov)


@jit
def revolve(y, P, ca, cb, n, tr, info, k1, k2, k3, k4, z, o, o2):
    """One revolution from -180 deg; fills tr (n + 1 rows) when it has rows. Returns 0, or the angle where the gas ran away."""
    w, evc, hport, stroke = P[4], P[8], P[15], P[6]
    d = 360.0 / n
    dt = d / w
    P[42] = 1.0
    keep = len(tr) > 1
    for i in range(6): info[i] = 0.0
    soi, soe = P[24], P[24] + P[27] / max(P[25], 1e-9) * w
    for i in range(n + 1):
        th = -180 + i * d
        P[43] = P[25] * max(0.0, min(th + d, soe) - max(th, soi)) / d       # mean injection rate over the step, so its ends may fall between steps
        if P[42] > .5 and evc <= th < 90:
            rhs(th, y, k1, o, P, ca, cb)
            info[2], info[3], info[4], info[5] = merge(y, o, P, ca, cb, o[3])
            P[42] = 0.0
        rhs(th, y, k1, o, P, ca, cb)
        if P[42] < .5 and th > 90 and o[14] > 0: P[42] = 1.0; rhs(th, y, k1, o, P, ca, cb)
        if o[2] > info[0]: info[0] = o[2]; info[1] = th
        if keep:
            for j in range(14): tr[i][j] = o[j]
            tr[i][14] = y[0] + y[1] + y[3] + y[4]; tr[i][15] = (y[0] + y[3]) / tr[i][14]; tr[i][16] = y[7]; tr[i][17] = th; tr[i][18] = y[0] + y[1]; tr[i][19] = y[21]
        if i == n: break
        if not (y[0] + y[1] > 0 and abs(y[2]) < 1e10): return th if th != 0 else 1e-9
        for j in range(NS): z[j] = y[j] + .5 * dt * k1[j]
        for j in range(15): o2[j] = o[j]
        rhs(th + d / 2, z, k2, o2, P, ca, cb)
        for j in range(NS): z[j] = y[j] + .5 * dt * k2[j]
        rhs(th + d / 2, z, k3, o2, P, ca, cb)
        for j in range(NS): z[j] = y[j] + dt * k3[j]
        rhs(th + d, z, k4, o2, P, ca, cb)
        for j in range(NS): y[j] += dt / 6 * (k1[j] + 2 * k2[j] + 2 * k3[j] + k4[j])
        if y[7] > y[6]: y[7] = y[6]
        for j in (0, 1, 3, 4, 18, 19, 20):
            if y[j] < 0: y[j] = 0.0
    return 0.0


# ------------------------------------------------------------------ engine
DEFAULTS = {  # used only when engine.json is silent; solve() lists every one it used
    'gas_exchange.compression_ratio': 18.862, 'gas_exchange.port_width_share': .62, 'gas_exchange.port_cd': .70, 'gas_exchange.valve_cd': .70,
    'gas_exchange.valve_open': 121.5, 'gas_exchange.valve_close': [[.25, .5, .75, 1.0], [-117, -94, -88, -84]], 'gas_exchange.valve_open_time': .042, 'gas_exchange.valve_close_time': .071, 'gas_exchange.valve_drive': 'hydraulic',
    'gas_exchange.mix_fraction': .20, 'gas_exchange.short_exponent': 3.0,
    'combustion.injection_start': .163, 'combustion.timing_offset': [[.25, .5, .7, .85, 1.0, 1.1], [.6, -.8, -2.3, -1.0, 0, .6]], 'combustion.rail_pressure': [[.25, .7, .85, 1.0], [600, 600, 799, 815]],
    'combustion.injection_duration': 18.5, 'combustion.injectors': 3, 'combustion.mix_constant': 1.45, 'combustion.spray_delay': .0049, 'combustion.cloud_exponent': .5, 'combustion.dissipation': .35, 'combustion.swirl_energy': .02,
    'fuel.carbon': .863, 'fuel.hydrogen': .123, 'fuel.density': 868.6,
    'heat.film_factor': .59, 'heat.hot_face_ratio': 1.0, 'heat.crown_temperature': 658.0, 'heat.cover_temperature': 600.0, 'heat.liner_temperature': 480.0,
    'turbo.efficiency_full': .68, 'turbo.compressor_factor': .956, 'turbo.speed_factor': 1.039, 'turbo.size': 1.0, 'turbo.bearing_loss': .02, 'turbo.lambda_full': 2.173,
    'turbo.cooler_effectiveness': .97, 'turbo.cooler_loss': 1570.0, 'turbo.filter_loss': 670.0, 'turbo.back_pressure': 2390.0, 'turbo.blower_head': 4500.0, 'turbo.blower_on': .34, 'turbo.blower_off': .46,
    'friction.fmep': 1.0,
    'governor.torque_limit': [[.725, .936], [.682, 1.0]], 'governor.scavenge_limit': [[0, 2.9], [.58, 1.085]],  # share of the fuel of full load, over share of rated speed and over scavenge pressure
    'governor.air_band': [[.5, .75, .85, 1.0], [1.04, .98, 1.01, .92], [1.06, 1.01, 1.03, .96], [1.22, 1.1, 1.06, 1.03]], 'governor.fuel_band': [1.05, 1.0, .99]}  # scavenge pressure by load, and fuel asked for, measured over computed: worst, middle, best


def load_engine(path=None):
    return json.loads(Path(path or os.environ.get('ENGINE_JSON') or ROOT / 'engine.json').read_text())


def get(e, path, default=None):
    o = e
    for k in path.split('.'):
        if not isinstance(o, dict) or k not in o: return default
        o = o[k]
    return o['v'] if isinstance(o, dict) and 'v' in o else o


def with_values(e, **kv):
    """A copy of the engine with some numbers replaced: with_values(e, **{'combustion.mix_constant': 0.8})."""
    e = json.loads(json.dumps(e))
    for k, v in kv.items():
        o, *rest = e, *k.split('.')
        for q in rest[:-1]: o = o.setdefault(q, {})
        o[rest[-1]] = {'v': v}
    return e


def table(t, x):
    return float(np.interp(x, t[0], t[1])) if isinstance(t, (list, tuple)) else float(t)


def number(v, name, lo, hi, unit):
    if not isinstance(v, (int, float)) or v != v: raise BadInput(f'{name} must be a number, got {v!r}.')
    if not lo <= v <= hi: raise BadInput(f'{name} is {v} {unit}; it has to lie between {lo} and {hi} {unit}.')
    return float(v)


class Design:
    def __init__(s, e):
        def req(k, lo, hi, u):
            v = get(e, k)
            if v is None: raise BadInput(f'engine.json has no {k}.')
            return number(v, k, lo, hi, u)
        s.assumed = []
        s.bore, s.stroke, s.rod = req('geometry.bore', .05, 1.5, 'm'), req('geometry.stroke', .05, 5, 'm'), req('geometry.rod_length', .05, 8, 'm')
        s.ncyl = int(req('geometry.cylinders', 1, 20, 'cylinders'))
        s.P0, s.n0 = req('rating.power_per_cylinder', 1, 1e4, 'kW') * 1e3, req('rating.speed', 20, 3000, 'rpm')
        s.pmax0, s.lcv = req('rating.pmax_full', 40, 300, 'bar'), req('rating.fuel_lcv', 15, 60, 'MJ/kg') * 1e6
        if s.rod < .55 * s.stroke: raise BadInput(f'Connecting rod {s.rod} m is too short for a {s.stroke} m stroke: the crank cannot turn.')
        s.v = {}
        for k, d in DEFAULTS.items():
            v = get(e, k)
            if v is None: v = d; s.assumed.append(k)
            s.v[k.split('.')[1]] = v
        s.A = math.pi / 4 * s.bore ** 2; s.Vd = s.A * s.stroke; s.Vc = s.Vd / (s.v['compression_ratio'] - 1)
        ph = get(e, 'liner.port_height')
        s.hport = (ph - (get(e, 'liner.port_drop') or 0) if ph else 57.6 * s.stroke) / 1000      # what the piston uncovers: the lower edge stands below the crown at bottom centre; mm in engine.json
        s.disc = (get(e, 'valve.disc_diameter') or 536 * s.bore) / 1000
        s.seat, s.lift = .934 * s.disc, get(e, 'gas_exchange.valve_lift') or .123 * s.bore
        s.throat = math.pi / 4 * ((.875 * s.disc) ** 2 - (.214 * s.disc) ** 2)                   # valve seat bore less the spindle, FD11 PDF 15
        s.ntc = int(get(e, 'turbo.count') or max(1, round(s.ncyl / 3.6)))
        s.At = get(e, 'turbo.turbine_area')
        s.size = s.P0 * s.ncyl / s.ntc / (62920e3 / 3) * s.v['size']                             # against the MET83 on the 11RT-flex96C
        s.bmep0 = s.P0 / (s.Vd * s.n0 / 60)
        if not 2e5 < s.bmep0 < 32e5: raise BadInput(f'Rated mean effective pressure works out at {s.bmep0 / 1e5:.1f} bar; a turbocharged two-stroke lies between 2 and 32. Check power, speed, bore and stroke.')
        C, H = s.v['carbon'] / 12.011e-3, s.v['hydrogen'] / 1.00794e-3
        nair = (C + H / 4) / AIR['O2']
        s.Ra, s.ca = mix_poly(AIR)
        s.Rp, s.cb = mix_poly({'N2': nair * AIR['N2'], 'Ar': nair * AIR['Ar'], 'CO2': C + nair * AIR['CO2'], 'H2O': H / 2})
        s.afr = nair * sum(n * MW[k] for k, n in AIR.items())
        s.ca, s.cb = arr(s.ca), arr(s.cb)
        f0 = s.P0 * .1733 / 3.6e6 / (s.n0 / 60)                                                 # rated fuel per cycle sets the nozzle: same crank degrees on every engine
        rail0 = table(s.v['rail_pressure'], 1.0)
        s.rail0 = rail0
        s.nozzle = f0 / (s.v['injection_duration'] / (6 * s.n0)) / math.sqrt(2 * s.v['density'] * (rail0 - 140) * 1e5)


def solve(e, load=1.0, rpm=None, ambientT=298.15, ambientP=1.0, coolerWaterT=298.15, exhaustValveClose=None, exhaustValveOpen=None, injectionStart=None, injectionOffset=0.0, lcv=None,
          turboEfficiency=1.0, turbosCutOut=0, blowby=0.0, cylindersCut=0, railPressure=None, bypass=0.0, step=.5, blowers=None, blowersBefore=None, trace=True, d=None):
    """The matched steady state. Same inputs and result names as page/src/physics/cycle.js."""
    d = d or Design(e if get(e, 'turbo.turbine_area') else rated(e))
    v = d.v
    number(load, 'load', 0, 1.15, 'of rated power'); number(blowby, 'blowby', 0, .3, 'of the charge'); number(bypass, 'bypass', 0, .5, 'of the exhaust'); number(step, 'step', .05, 1, 'deg')
    rpm = number(rpm if rpm is not None else d.n0 * max(load, .02) ** (1 / 3), 'rpm', .1 * d.n0, 1.15 * d.n0, 'rpm')
    T0, p0, Tw = number(ambientT, 'ambientT', 230, 340, 'K'), number(ambientP, 'ambientP', .6, 1.1, 'bar') * 1e5, number(coolerWaterT, 'coolerWaterT', 270, 350, 'K')
    lcv = number(lcv, 'lcv', 15, 60, 'MJ/kg') * 1e6 if lcv else d.lcv
    if isinstance(cylindersCut, (list, tuple)): cylindersCut = len(set(cylindersCut))
    if not 0 <= turbosCutOut < d.ntc: raise BadInput(f'Cannot cut out {turbosCutOut} turbochargers: the engine has {d.ntc} and needs at least one.')
    if not 0 <= cylindersCut < d.ncyl: raise BadInput(f'Cannot cut {cylindersCut} of {d.ncyl} cylinders: at least one has to fire.')
    evc = exhaustValveClose if exhaustValveClose is not None else table(v['valve_close'], load)
    evo = exhaustValveOpen if exhaustValveOpen is not None else table(v['valve_open'], load)
    number(evc, 'exhaustValveClose', -150, -30, 'deg after top'); number(evo, 'exhaustValveOpen', 60, 150, 'deg after top')
    rail = number(railPressure or table(v['rail_pressure'], load), 'railPressure', 300, 2000, 'bar')
    soi = (injectionStart if injectionStart is not None else v['injection_start'] + table(v['timing_offset'], load)) + injectionOffset
    number(soi, 'injectionStart', -30, 30, 'deg after top')
    f, w, cm = rpm / 60, rpm * 6, 2 * d.stroke * rpm / 60
    firing, ntc = d.ncyl - cylindersCut, d.ntc - turbosCutOut
    target = load * d.P0 * d.ncyl
    vin = math.sqrt(2 * (rail - 140) * 1e5 / v['density'])
    nozz = d.nozzle * v['density'] * vin
    wv = d.n0 * 6 if v['valve_drive'] == 'cam' else w                                              # a cam lifts by crank angle, a rail valve by the clock
    hot = max(load, .05) ** .5
    Tc = 340.0
    Tws = [Tc + (v[k + '_temperature'] - Tc) * hot for k in ('crown', 'cover', 'liner')]
    if rpm < .42 * d.n0: step /= 2                                                                # open ports make the pressure stiff when a degree lasts long
    n = int(round(360 / step))
    m_ref = 7.15 / 3.6e6 * d.P0 * d.ncyl                                                         # rated air flow, kg/s, to scale the small pressure losses
    work = [arr([0.0] * NS) for _ in range(5)] + [arr([0.0] * 15) for _ in range(2)]

    def pvec(ps, Ts, pe, Te, xe, fuel):
        return arr([d.stroke / 2, d.rod, d.A, d.Vc, w, d.bore, d.stroke, evo, evc, v['valve_open_time'] * wv, v['valve_close_time'] * wv, d.lift, d.seat, d.throat, v['valve_cd'], d.hport, math.pi * d.bore * v['port_width_share'] * v['port_cd'],
                    ps, Ts, pe, Te, xe, v['mix_fraction'], v['short_exponent'], soi, nozz if fuel > 0 else 0.0, vin, fuel, lcv, d.afr, v['mix_constant'], v['dissipation'], v['swirl_energy'], cm, v['film_factor'], *Tws, blowby, d.Ra, d.Rp, 8.5e-4, 1.0, 0.0, 1.05 * d.A * v['hot_face_ratio'], 1.25 * d.A * v['hot_face_ratio'], v['spray_delay'], v['cloud_exponent']])

    def start(ps):
        m = ps * (d.Vc + d.Vd) / (287 * 360)
        a, b, u = .08 * m, .05 * m, .87 * m
        y = [0.0] * NS
        y[0], y[1], y[2] = a, b, (a + b) * gas(d.ca, d.cb, b / (a + b), 650.0)[1]
        y[3], y[5] = u, u * cph(d.ca, 335.0)[1]
        return arr(y)

    def turn(y, P, keep=False):
        info = arr([0.0] * 6)
        o = work[5]
        o[0], o[1] = 600.0, 340.0
        for j in range(6, 18): y[j] = 0.0
        y[21] = y[22] = 0.0
        tr = np.zeros((n + 1, 20)) if keep else np.zeros((1, 20))
        bad = revolve(y, P, d.ca, d.cb, n, tr, info, *work[:5], o, work[6])
        if bad: raise BadInput(f'The cycle fell apart at {bad:.0f} degrees: the inputs ask for something this engine cannot do.')
        return info, tr

    ps0 = p0 * (1.02 + 2.9 * load ** 1.55)
    st = dict(ps=ps0, pe=p0 + .82 * (ps0 - p0), fuel=load * d.P0 * d.ncyl / firing * .175 / 3.6e6 / f if load > 0 else 0.0, Ts=Tw + 8, Te=690.0, xe=.3)
    ys = {'fire': start(st['ps']), 'cut': start(st['ps'])}
    on = {'v': bool(next((b for b in (blowers, blowersBefore) if b is not None), load < .45))}       # auxiliary blowers; before: how they stood, for between the pressures that switch them
    R = {}

    def evaluate(x, turns=2):
        ps, pe, fuel = p0 * math.exp(x[0]), p0 * math.exp(x[1]), max(0.0, x[2]) * d.P0 * .175 / 3.6e6 / (d.n0 / 60)
        P = pvec(ps, st['Ts'], pe, st['Te'], st['xe'], fuel)
        for _ in range(turns): info, _t = turn(ys['fire'], P)
        parts = [(ys['fire'], firing)]
        if cylindersCut:
            Pc = pvec(ps, st['Ts'], pe, st['Te'], st['xe'], 0.0)
            for _ in range(turns): turn(ys['cut'], Pc)
            parts.append((ys['cut'], cylindersCut))
        tot = lambda i: f * sum(y[i] * c for y, c in parts)
        air, exh, H, prod = max(1e-6, tot(14)), max(1e-6, tot(15)), tot(16), tot(17)
        xe = min(1.0, max(0.0, prod / exh))
        Te = t_of_h(d.ca, d.cb, xe, H / exh, st['Te'])
        cpe = gas(d.ca, d.cb, xe, Te)[0]
        Re = d.Ra + xe * (d.Rp - d.Ra)
        fm = v['fmep'] * 1e5
        Pb = tot(10) - fm * d.Vd * f * d.ncyl
        rel = (air / m_ref) ** 2
        relc = rel * (d.ntc / ntc) ** 2
        p1 = p0 - v['filter_loss'] * relc
        pout = p0 + v['back_pressure'] * rel
        eat = d.At * ntc / d.ntc
        swallowed = tc.turbine_flow(eat, max(pe, pout * 1.0001), Te, Re, pout) / (1 - bypass)
        drop = cpe * Te * (1 - (pout / max(pe, pout * 1.0001)) ** (Re / cpe))                    # J/kg, isentropic
        blow = tc.blower_head(v['blower_head'], air / m_ref / .35) if on['v'] else 0.0
        p2 = ps + v['cooler_loss'] * relc * 3.9e5 / max(ps, 1.0e5) * st['Ts'] / 320 - blow       # what the compressor has to deliver
        pr = max(p2 / p1, 1.0005)
        c = tc.compressor(air / ntc, T0, p1, pr, d.size, v['compressor_factor'] * turboEfficiency ** .5)
        u_ratio = c['n_corr'] * math.sqrt(T0 / 298.15) / 9818 / math.sqrt(max(drop, 1.0) / 2.05e5)
        et = tc.turbine_eta(v['efficiency_full'] / (.862 * .956 * (1 - v['bearing_loss'])) * turboEfficiency ** .5, u_ratio)
        Pt = exh * (1 - bypass) * drop * et
        Pbear = v['bearing_loss'] * 2.2e4 * m_ref * ntc / d.ntc * 6.8 * (c['n_corr'] / 9818) ** 1.8
        dh = tc.head(pr, T0) / c['eta']
        need = air * dh
        T2 = T0 + dh / tc.CP_AIR
        R.update(info=info, air=air, exh=exh, H=H, xe=xe, Te=Te, fm=fm, Pb=Pb, Pt=Pt, need=need, T2=T2, comp=c, p1=p1, pout=pout, drop=drop, et=et, blow=blow, ps=ps, pe=pe, fuel=fuel, P=P, pr=pr, tot=tot, cpe=cpe, u_ratio=u_ratio, Pbear=Pbear, p2=p2)
        scale = max(target, .05 * d.P0 * d.ncyl)
        idle = max(0.0, 1 - p2 / p1) * 20                                                         # the blowers alone give more than this: the compressor only stands in the way
        return np.array([(Pt - Pbear - need) / (.02 * scale + need) * .4 + idle, (exh - swallowed) / exh, (Pb - target) / scale])

    def relax():
        Tnew = R['T2'] - v['cooler_effectiveness'] * (R['T2'] - Tw) + (R['blow'] * 1.25 / 1.15 / tc.CP_AIR if on['v'] else 0.0)
        ch = abs(Tnew - st['Ts']) + abs(R['Te'] - st['Te']) * .1
        st['Ts'], st['Te'], st['xe'] = Tnew, R['Te'], R['xe']
        return ch

    def match(x):
        """Three unknowns: scavenge pressure, exhaust pressure, fuel. First a few plain corrections (more turbine power than the
        compressor needs raises the scavenge pressure, and so on), then Newton steps with Broyden's update; back to plain ones if they fail."""
        J = xold = rold = None
        plain, best, calm, rlast = 8, 1e9, np.ones(3), np.zeros(3)
        for it in range(90):
            try: r = evaluate(x, 2)
            except BadInput:
                if xold is None: raise
                x, J, plain = .5 * (x + xold), None, 4
                ys['fire'] = start(p0 * math.exp(x[0])); ys['cut'] = start(p0 * math.exp(x[0]))
                continue
            ch = relax(); size = np.abs(r).max()
            if size < 3e-5 and ch < .03: return x, True
            if plain > 0 or size > .3:
                xold = x.copy(); plain -= 1; J = None
                ps, pe = math.exp(x[0]), math.exp(x[1])                                        # exhaust flow falls steeply as its pressure nears the scavenge pressure, hence the small second gain
                calm = np.where(r * rlast < 0, calm * .5, np.minimum(1.0, calm * 1.3)); rlast = r.copy()   # a residual that changes sign was overshot: at low load the two pressures lie close and swing against each other
                x = x + calm * np.clip([.4 * r[0] * min(1.0, 2 * ps - 1.8), r[1] / (1.5 + .5 * pe / max(ps - pe, .02)), -.9 * r[2] * max(load, .05) * d.n0 / rpm * d.ncyl / firing], -.12, .12)
            else:
                if size > 3 * best and J is not None: J, plain = None, 3
                best = min(best, size)
                if J is None or since > 9:
                    J, since = np.empty((3, 3)), 0
                    for j in range(3):
                        q = x.copy(); q[j] += .004 * (1 if j < 2 else max(.2, x[2]))
                        J[:, j] = (evaluate(q, 3) - r) / (q[j] - x[j])
                    evaluate(x, 2)
                else:
                    sx = x - xold; J += np.outer(r - rold - J @ sx, sx) / (sx @ sx); since += 1
                if abs(np.linalg.det(J)) < 1e-9: J, plain = None, 3; continue
                sx = np.linalg.solve(J, -r); sx *= min(1.0, .1 / max(1e-12, np.abs(sx).max()))
                xold, rold, x = x.copy(), r.copy(), x + sx
            x[0] = max(x[0], 1e-3); x[1] = min(max(x[1], 1.2e-3), x[0] + .05); x[2] = min(max(x[2], 0), 2.2)
        return x, False

    x = np.array([math.log(st['ps'] / p0), math.log(st['pe'] / p0), st['fuel'] / (d.P0 * .175 / 3.6e6 / (d.n0 / 60))])
    x, ok = match(x)
    if blowers is None:                                                                              # hysteresis: the higher pressure switches off, the lower one on
        over = R['ps'] - p0
        if on['v'] and over > v['blower_off'] * 1e5:
            on['v'] = False; y0 = x.copy(); x, ok = match(x)
            if R['ps'] - p0 < v['blower_on'] * 1e5: on['v'] = True; x, ok = match(y0)
        elif not on['v'] and over < v['blower_on'] * 1e5: on['v'] = True; x, ok = match(x)
    warnings = [] if ok else ['The match did not settle; read the numbers as approximate.']
    info, tr = turn(ys['fire'], R['P'], True)
    y, tot = ys['fire'], R['tot']
    evaluate(x, 1); info, tr = turn(ys['fire'], R['P'], True)
    res = dict(ok=True, reason='', warnings=warnings, settled=ok, assumed=d.assumed, load=load, rpm=rpm, power=R['Pb'] / 1e3, powerPerCylinder=R['Pb'] / 1e3 / d.ncyl)
    pm = info[0] / 1e5
    i0 = int(round((180 + min(0.0, soi)) / step))
    fuel_s = R['fuel'] * f * firing
    drop_real = R['drop'] * R['et'] * (1 - bypass)
    Tout = t_of_h(d.ca, d.cb, R['xe'], gas(d.ca, d.cb, R['xe'], R['Te'])[1] - drop_real, 550.0)
    hx = gas(d.ca, d.cb, R['xe'], Tout)[1] - gas(d.ca, d.cb, R['xe'], T0)[1]
    kw = 1e-3
    pocket = float(tr[:, 19][-1])
    spo = next((i for i in range(n // 2, n + 1) if tr[i][17] > 90 and tr[i][3] > d.Vc + d.A * (d.stroke - d.hport)), n)
    res.update(imep=y[10] / d.Vd / 1e5, bmep=R['Pb'] / d.ncyl / (d.Vd * f) / 1e5, fmep=R['fm'] / 1e5, pmax=pm, thetaPmax=info[1], pcomp=float(tr[:i0 + 1, 2].max() / 1e5), bsfc=fuel_s * 3.6e9 / R['Pb'] if R['Pb'] > 0 else float('nan'),
               pscav=R['ps'] / 1e5, Tscav=st['Ts'], pexh=R['pe'] / 1e5, TexhBeforeTurbine=R['Te'], TexhAfterTurbine=Tout, TcompressorOut=R['T2'], tcRpm=R['comp']['rpm'] * v['speed_factor'], surgeMargin=R['comp']['surge_margin'], surgeMarginAtPressure=R['comp']['V'] / tc.surge_flow_at(R['pr']) - 1,
               airFlow=R['air'], exhaustFlow=R['exh'], efficiency=R['Pb'] / (fuel_s * lcv) if fuel_s else 0.0, trappedMass=info[2], trappedPurity=1 - info[3], trappedT=info[4], trappedP=info[5] / 1e5,
               lambdaTrapped=info[2] * (1 - info[3]) / max(1e-12, R['fuel'] * d.afr), fuelPerCycle=R['fuel'], injectionStart=soi, injectionDuration=R['fuel'] / nozz * w, rail=rail, evo=evo, evc=evc, blowersOn=on['v'], turboEfficiencyTotal=tc.head(R['pr'], T0) * R['air'] / (R['drop'] * R['exh'] * (1 - bypass)),
               compressorEfficiency=R['comp']['eta'], pressureRatio=R['pr'], blowback=pocket, pAtPortOpening=float(tr[spo][2] - R['ps']) / 1e5, TAtPortOpening=float(tr[spo][4]), turbineArea=d.At, compressionRatio=v['compression_ratio'], delivery=R['air'] / f / d.ncyl / info[2],
               heat=dict(fuel=fuel_s * lcv * kw, brake=R['Pb'] * kw, exhaust=R['exh'] * hx * kw, cooler=R['air'] * tc.CP_AIR * (R['T2'] - st['Ts']) * kw, cover=tot(12) * kw, liner=tot(13) * kw, crown=tot(11) * kw, friction=R['fm'] * d.Vd * f * d.ncyl * kw))
    if trace:
        t = tr
        res.update(theta=t[:, 17].tolist(), p=(t[:, 2] / 1e5).tolist(), V=t[:, 3].tolist(), T=t[:, 4].tolist(), mdotIn=t[:, 5].tolist(), mdotOut=t[:, 6].tolist(), valveLift=t[:, 7].tolist(), injection=t[:, 8].tolist(), burn=(t[:, 9] * lcv / 1e6).tolist(), xb=(t[:, 16] / R['fuel']).tolist() if R['fuel'] else [0.0] * (n + 1),
                   mass=t[:, 14].tolist(), purity=t[:, 15].tolist(), heatFlux=(t[:, 10] / (1.05 * d.A)).tolist(), Tmixed=t[:, 0].tolist(), Tfresh=t[:, 1].tolist())
        if cylindersCut:
            _i, tc_ = turn(ys['cut'], pvec(R['ps'], st['Ts'], R['pe'], st['Te'], st['xe'], 0.0), True)
            res['cut'] = dict(theta=tc_[:, 17].tolist(), p=(tc_[:, 2] / 1e5).tolist(), T=tc_[:, 4].tolist(), V=tc_[:, 3].tolist())
            res['imepCut'] = ys['cut'][10] / d.Vd / 1e5
    if pm > d.pmax0 * 1.05: warnings.append(f'Firing pressure {pm:.0f} bar is above the {d.pmax0:.0f} bar the engine is built for.')
    if res['surgeMargin'] < 0: warnings.append('The compressor is past its surge line.')
    if res['lambdaTrapped'] < 1.6 and load > 0: warnings.append(f"Only {res['lambdaTrapped']:.2f} times the air the fuel needs: black smoke.")
    return res


SURGE_KEEP = .05   # rated() never sizes a turbine so small that the compressor runs nearer its surge line than this


def rated(e):
    """The engine set up for its own rating, as a test bed would: turbine area for lambda_full trapped air, injection start for
    rating.pmax_full at full load. Use it on an engine from tools/variant.py. If timing alone cannot hold the pressure the
    compression ratio comes down. If the compressor would come within 5 % of surge first, the turbine stays larger and the engine gets
    less air than lambda_full. Returns a copy of the engine."""
    d = Design(with_values(e, **{'turbo.turbine_area': 1.0}))
    A, floor, x, cr = .332 / 80080e3 * d.P0 * d.ncyl, 0.0, get(e, 'combustion.injection_start', 0.0), get(e, 'gas_exchange.compression_ratio', 18.4)
    want, slope, last = get(e, 'rating.pmax_full'), 5.0, 0.0
    for _ in range(40):
        out = with_values(e, **{'turbo.turbine_area': A, 'combustion.injection_start': x, 'gas_exchange.compression_ratio': cr})
        r = solve(out, 1.0, trace=False, step=1.0); g, miss = r['lambdaTrapped'] / d.v['lambda_full'], r['pmax'] - want
        near = r['surgeMargin'] < SURGE_KEEP or not r['settled']
        if (abs(g - 1) < 1e-3 or (g < 1 and not near and A < floor * 1.012)) and abs(miss) < .1: return out
        if near: floor = max(floor, A); A *= 1.03
        else: A = max(A * min(1.35, max(.85, g ** 1.05)), floor * 1.01)
        if r['pcomp'] > want / 1.03: cr *= (want / 1.05 / r['pcomp']) ** .75; continue
        if miss * last < 0: slope *= 1.4                                                           # overshot: smaller steps. 5 to 11 bar for a degree; a slope from the last two turns would mix in the change of turbine
        last = miss; x = min(12.0, max(-15.0, x + max(-3, min(3, miss / slope))))
    raise BadInput(f'No turbine and injection timing found that hold {want:g} bar at the rating of this engine.')


def governed(e, load=1.0, **kw):
    """With cylinders or turbochargers cut out: the governor holds the ordered speed and gives the cylinders that still fire more fuel, up
    to its limits: the fuel of full load (OPS11 sheet 0500-1), a torque limit by speed and a limit by scavenge pressure (settings of the
    test engine, FD11 PDF 60 and 61). Past them the engine slows down the propeller curve. The limits turn on an air pressure and a
    fuel that this model misses by several percent, so they are asked three times: with the air and the fuel at the worst, the middle and
    the best of what the tests read against the model (governor.air_band, governor.fuel_band; cycle_validate.py). Returns the middle one
    with lever, the load asked for, atStop, and band, the two ends of load, rpm, power and fuelPerCycle, or None when all three agree."""
    d = Design(e); trace = kw.pop('trace', True); p0 = kw.get('ambientP', 1.0); seen = {}
    whole = {k: v for k, v in kw.items() if k not in ('cylindersCut', 'turbosCutOut')}
    full = solve(e, 1.0, d=d, trace=False, **{k: v for k, v in whole.items() if k != 'rpm'})['fuelPerCycle']
    kw.setdefault('blowersBefore', solve(e, load, d=d, trace=False, **whole)['blowersOn'])           # the engine comes down from the lever, so they start as they were
    rpm = kw.pop('rpm', None)
    def at(l):
        if l not in seen: seen[l] = solve(e, l, d=d, trace=False, rpm=rpm and rpm * (l / load) ** (1 / 3), **kw)
        return seen[l]
    def over(l, k):
        r = at(l)
        if not r['settled']: return .05
        g = max(0.0, r['pscav'] - p0) * table([d.v['air_band'][0], d.v['air_band'][k]], l)
        return math.log(r['fuelPerCycle'] / full / min(min(1.0, table(d.v['torque_limit'], r['rpm'] / d.n0)) / d.v['fuel_band'][k - 1], table(d.v['scavenge_limit'], g)))
    def highest(k, top):
        hi = lo = top; f = over(top, k)
        if f <= 2e-3: return top
        while f > 0:
            if lo == .03: return lo
            hi, lo = lo, max(.03, lo * min(.95, math.exp(-1.7 * f))); f = over(lo, k)
        while hi - lo > 1e-3:                                                                        # halving: where a blower starts the two sides do not meet; then the lower one
            m = (hi + lo) / 2; f = over(m, k)
            if abs(f) < 1e-3: return m
            if f > 0: hi = m
            else: lo = m
        return lo
    mid = highest(2, load); ends = highest(1, mid), highest(3, load)
    band = {k: [at(l)[k] for l in ends] for k in ('load', 'rpm', 'power', 'fuelPerCycle')} if ends[1] - ends[0] > .01 else None
    r = solve(e, mid, d=d, trace=True, rpm=rpm and rpm * (mid / load) ** (1 / 3), **kw) if trace else at(mid)
    return dict(r, lever=load, atStop=mid < load, band=band)


HEADLINES = ('power', 'rpm', 'pmax', 'pcomp', 'pscav', 'pexh', 'Tscav', 'TexhBeforeTurbine', 'TexhAfterTurbine', 'tcRpm', 'bsfc', 'airFlow', 'imep', 'lambdaTrapped')


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('--load', type=float, action='append'); a.add_argument('--trace'); a.add_argument('--json')
    a.add_argument('--step', type=float, default=.5); a.add_argument('--cut', type=int, default=0)
    a = a.parse_args()
    e = load_engine()
    print(f"{e.get('name', '')}   load   " + ' '.join(f'{h[:9]:>9s}' for h in HEADLINES))
    out = []
    try:
        d = Design(e)
        for l in a.load or (.25, .5, .75, .85, 1.0):
            r = solve(e, l, step=a.step, cylindersCut=a.cut, d=d)
            if not r['settled']: sys.exit(f'No balance between engine and turbochargers at load {l:g}: no numbers.')
            out.append(r)
            print(f'{"":{len(e.get("name", ""))}s} {l:6.2f}   ' + ' '.join(f'{r[h]:9.2f}' for h in HEADLINES), '; '.join(r['warnings']))
    except BadInput as x:
        sys.exit(str(x))
    if a.trace:
        r = out[-1]; ks = ['theta', 'p', 'T', 'V', 'burn', 'xb', 'injection', 'valveLift', 'mdotIn', 'mdotOut', 'mass', 'purity', 'heatFlux']
        Path(a.trace).write_text(','.join(ks) + '\n' + '\n'.join(','.join(f'{r[k][i]:.6g}' for k in ks) for i in range(len(r['theta']))) + '\n')
    if a.json: Path(a.json).write_text(json.dumps(out))


if __name__ == '__main__':
    main()
