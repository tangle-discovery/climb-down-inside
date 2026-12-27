#!/usr/bin/env python3
"""Turbocharger, air cooler and auxiliary blowers for the cycle model.

  python3 analysis/turbo.py                 print the compressor map and check it against the shop test's 100 % column

Compressor: the map of a Mitsubishi MET83, the make and frame size fitted to the 11RT-flex96C, read off figure 2 of
Guan 2014 (refs GUAN2014), reduced to four numbers per speed line: volume flow at surge, volume flow at the right-hand end, head
at surge and best efficiency. Between and below the lines the flow grows with speed and the head with speed squared.
Another engine gets the same map scaled: flow by size, speed by 1/sqrt(size), so tip speed and pressure ratio stay.
Turbine: one fixed effective nozzle area, efficiency falling as blade speed over gas speed leaves its best value.
Units inside: Pa, K, kg/s, m3/s, rpm."""
import math

CP_AIR, G = 1006.0, 1.4
K = (G - 1) / G
# One row per printed speed line. rpm is corrected to 298 K. The paper names 5,700 and 6,700; the others come from its figure 7
# and, for lines 3 and 5, from head growing with speed squared, which leaves about 2 % doubt in rpm.
#        rpm   surge   end    pressure ratio at surge   best efficiency
MAP = ((5700, 12.28, 18.95, 1.758, .852), (6700, 15.4, 22.8, 2.097, .857), (7680, 19.9, 28.15, 2.613, .862), (8750, 26.9, 33.9, 3.367, .868),
       (9220, 29.4, 36.3, 3.685, .866), (9750, 33.8, 38.8, 4.117, .861), (10200, 37.5, 40.2, 4.484, .851), (10700, 39.4, 40.8, 4.673, .835))
MAP_ERR = 'flow +/-0.2 m3/s, pressure ratio +/-0.02, speed +/-2 %'
LOW_ETA = ((0, .70), (2500, .76), (3800, .80), (5000, .835), (5700, .852))   # figure 7 and the corrected curves of figure 8


def head(pr, T=298.15):
    """Isentropic enthalpy rise, J/kg."""
    return CP_AIR * T * (pr ** K - 1)


HEAD = [head(r[3]) for r in MAP]


def line(n):
    """Surge flow, end flow, surge head and best efficiency at corrected speed n (rpm of the MET83)."""
    if n <= MAP[0][0]:
        s = n / MAP[0][0]
        e = LOW_ETA[0][1]
        for (a, ea), (b, eb) in zip(LOW_ETA, LOW_ETA[1:]):
            if a <= n <= b: e = ea + (eb - ea) * (n - a) / (b - a)
        return MAP[0][1] * s, MAP[0][2] * s, HEAD[0] * s * s, e
    if n >= MAP[-1][0]:
        s = n / MAP[-1][0]
        return MAP[-1][1] * s, MAP[-1][2] * s, HEAD[-1] * s * s, MAP[-1][4] - .03 * (s - 1) / .1
    i = 0
    while i < len(MAP) - 2 and n > MAP[i + 1][0]: i += 1
    a, b = MAP[i], MAP[i + 1]
    f = (n - a[0]) / (b[0] - a[0])
    # head is interpolated as head over speed squared, so it stays smooth
    psi = HEAD[i] / a[0] ** 2 + f * (HEAD[i + 1] / b[0] ** 2 - HEAD[i] / a[0] ** 2)
    return a[1] + f * (b[1] - a[1]), a[2] + f * (b[2] - a[2]), psi * n * n, a[4] + f * (b[4] - a[4])


def shape(t):
    """Head along a speed line over head at surge; t = 0 at surge, 1 at the right-hand end."""
    if t < 0: return 1.0
    if t > 1: return .805 - .73 * (t - 1)
    return 1 - .11 * t * t - .085 * t ** 6


def eta_shape(t):
    if t < .45: return -.05 * ((.45 - t) / .45) ** 2
    return -.09 * ((t - .45) / .55) ** 3


def compressor(flow, T0, p0, pr, size, eta_factor=1.0):
    """flow kg/s through one compressor -> corrected rpm on the MET83 scale, real rpm, efficiency, surge margin."""
    V = flow * 287.0 * T0 / p0 * math.sqrt(298.15 / T0) / size
    H = head(max(pr, 1.0001))
    lo, hi = 300.0, 12500.0
    for _ in range(50):
        n = .5 * (lo + hi)
        vs, vc, hs, e = line(n)
        if hs * shape((V - vs) / (vc - vs)) < H: lo = n
        else: hi = n
    t = (V - vs) / (vc - vs)
    eta = max(.4, e + eta_shape(min(t, 1.6))) * eta_factor
    return dict(n_corr=n, rpm=n * math.sqrt(T0 / 298.15) / math.sqrt(size), eta=eta, t=t, surge_margin=V / vs - 1, V=V)


def surge_flow_at(pr):
    """Volume flow on the surge line at this pressure ratio, m3/s of a MET83 at 298 K. Makers quote their surge margin from here."""
    H = head(pr); lo, hi = 100.0, 12500.0
    for _ in range(50):
        n = .5 * (lo + hi)
        if line(n)[2] < H: lo = n
        else: hi = n
    return line(n)[0]


def psi(r, g):
    """Orifice flow function: mass flow = area * p_up / sqrt(R T) * psi."""
    rc = (2 / (g + 1)) ** (g / (g - 1))
    r = max(r, rc)
    if r >= 1: return 0.0
    if r > .99:
        z = .99
        return math.sqrt(2 * g / (g - 1) * (z ** (2 / g) - z ** ((g + 1) / g))) * (1 - r) / .01
    return math.sqrt(2 * g / (g - 1) * (r ** (2 / g) - r ** ((g + 1) / g)))


def turbine_flow(area, p1, T1, R, p2):
    return area * p1 / math.sqrt(R * T1) * psi(p2 / p1, 1.34)


def turbine_eta(eta0, u_ratio):
    """u_ratio: blade speed over spouting speed, divided by its value at the match point."""
    return eta0 * max(.3, 1 - (u_ratio - 1) ** 2)


def blower_head(head0, flow_share):
    """Pressure rise of the auxiliary blowers in series after the cooler, Pa; flow_share = air flow over their rated flow."""
    return head0 * max(0.0, 1.15 - .15 * flow_share - .35 * max(0.0, flow_share - 1))


if __name__ == '__main__':
    print('MET83 compressor, corrected to 298 K')
    for n in (2500, 4000, 5700, 6700, 7680, 8750, 9220, 9750, 10200, 10700):
        vs, vc, hs, e = line(n)
        print(f'{n:6d} rpm  {vs:5.1f} to {vc:5.1f} m3/s  pressure ratio {(1 + hs / CP_AIR / 298.15) ** 3.5:.2f} at surge, best efficiency {e:.3f}')
    T1, p1, p2 = 308.65, 1.005e5 - 670, (2.89 + 1.005) * 1e5 + 1569          # sheet 49, 100 %: suction, filter loss, receiver + cooler loss
    pr = p2 / p1; flow = 122.0 / 3
    c = compressor(flow, T1, p1, pr, 1.0)
    dT = 214.3 - 35.5
    print(f'\n11RT-flex96C at 100 %: pressure ratio {pr:.2f}, about {flow:.1f} kg/s each')
    print(f"map gives {c['rpm']:.0f} rpm (measured 10203), efficiency {c['eta']:.3f}; from the measured temperature rise {head(pr, T1) / CP_AIR / dT:.3f}; surge margin {c['surge_margin']:.0%}")
