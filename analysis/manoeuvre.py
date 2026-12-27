#!/usr/bin/env python3
"""Stop, start, brake and reverse: the sum of page/src/physics/manoeuvre.js written a second time, and held against ships and a test bed. Writes analysis/manoeuvre.json.

HALF DONE: the coasting part is the same sum as the JavaScript. The air part here is still the older, simpler one (starting.line_pressure_share, no limit on what the valve lets
through); manoeuvre.js has since got a valve of real size (WIRZ2011). So the two do not yet check each other on starting and braking, and the air here fails the fourth of the eight test bed starts.

  python3 analysis/manoeuvre.py

What differs from the JavaScript, so that agreement means something: fourth-order steps instead of simple ones; the air is a mean torque and a mean appetite per turn,
worked out by hand from pressure times stroke, instead of fourteen cylinders one by one; the propeller's Fourier sums are taken as they are, without a table; the
governor is replaced by its result, the ordered speed as far as the fuel limits allow. Nothing is tuned on the ships or on the air test."""
import json, math, re, subprocess
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
KN, ATM, TAU = .514444, 1.013e5, 2 * math.pi
E = json.loads((ROOT / 'engine.json').read_text()); ROWS = sorted((r for r in json.loads((ROOT / 'page/assets/cycles.json').read_text())['rows'] if not r['cut']), key=lambda r: r['load'])
B470 = np.array([float(x) for x in re.search(r'const B470 = \[(.*?)\]', (ROOT / 'page/src/physics/manoeuvre.js').read_text(), re.S)[1].split(',')]).reshape(21, 4); K = np.arange(21)


def g(path):
    o = E
    for k in path.split('.'): o = o[k]
    return o['v'] if isinstance(o, dict) and 'v' in o else o


def propeller(D, n, Va, rho=1025.):
    u = .7 * math.pi * n * D; b = math.atan2(Va, u); c, s = np.cos(K * b), np.sin(K * b); q = .5 * rho * (Va * Va + u * u) * math.pi / 4 * D * D
    return q * float(B470[:, 0] @ c + B470[:, 1] @ s), q * D * float(B470[:, 2] @ c + B470[:, 3] @ s)


class Ship:
    def __init__(s, power=None, rpm=None, displacement=None, knots=None, inertia=None, cylinders=None, propeller_on=True, bottle=None, pressure=None):
        s.N = cylinders or g('geometry.cylinders'); s.n0 = (rpm or g('rating.speed')) / 60; s.P0 = (power or g('rating.power_per_cylinder') * s.N) * 1e3; s.Q0 = s.P0 / TAU / s.n0
        S, L, s.A = g('geometry.stroke'), g('geometry.rod_length'), math.pi / 4 * g('geometry.bore') ** 2; s.Vd = s.A * S; s.bar = s.Q0 / (g('rating.power_per_cylinder') * 1e3 / (g('rating.speed') / 60) / s.Vd / 1e5)   # torque of one bar, by rated torque, so that another ship's engine is ours resized
        s.J = inertia or s.N * g('shaft.throw_inertia') + sum(g('shaft.' + k) for k in ('line_inertia', 'propeller_inertia_wet', 'flywheel_inertia', 'gear_inertia', 'free_end_inertia', 'damper_inertia'))
        s.fric, s.idle = g('friction.fmep') * s.bar, g('starting.idle_loss') * s.bar; s.M = (displacement or g('ship.displacement')) * 1e3 * (1 + g('ship.added_mass')); s.w, s.t = 1 - g('ship.wake'), 1 - g('ship.thrust_deduction'); s.V0 = (knots or g('ship.speed_at_rating')) * KN
        lo, hi = 2., 20.
        for _ in range(60): s.D = (lo + hi) / 2; lo, hi = (lo, s.D) if propeller(s.D, s.n0, s.w * s.V0)[1] > s.Q0 else (s.D, hi)
        s.k = propeller(s.D, s.n0, s.w * s.V0)[0] * s.t / s.V0 ** 2
        if not propeller_on: s.D = 1e-3
        s.VB, s.p = bottle or g('starting.bottle_volume'), pressure or g('starting.bottle_pressure'); s.full = s.p
        x = lambda a: S / 2 * (1 - math.cos(a)) + L * (1 - math.sqrt(1 - (S / 2 / L * math.sin(a)) ** 2)); a1, a2 = math.radians(g('starting.valve_close')), math.radians(g('gas_exchange.valve_open'))
        s.Vc = s.Vd / (g('gas_exchange.compression_ratio') - 1); s.x1, s.V1, s.V2 = x(a1), s.Vc + s.A * x(a1), s.Vc + s.A * x(a2); s.open = g('starting.valve_close') / 360
        s.Vmean = s.Vc + s.A * float(np.mean([x(a) for a in np.linspace(0, a1, 200)])); s.V3 = s.Vc + s.A * x(math.radians(-np.interp(.25, *g('gas_exchange.valve_close'))))
        f = [r['fuel_per_stroke_g'] for r in ROWS]; full = next(r for r in ROWS if r['load'] == 1)['fuel_per_stroke_g']; s.F, s.I = [0] + [v / full for v in f], [-g('starting.idle_loss')] + [r['imep'] for r in ROWS]
        s.nm3 = 0.; s.firing = False

    def air(s, braking):
        """Mean torque of a turn on starting air, N m, and what it takes from the bottle, m3 of free air a turn."""
        p = g('starting.line_pressure_share') * s.p * 1e5; P = p + ATM; k = 1.35; comp = ATM * (s.V3 / s.Vc) ** k                                                     # comp: what the piston has pressed together by itself at top centre
        spring = ATM * s.V3 / (k - 1) * ((s.V3 / s.Vc) ** (k - 1) - 1) - ATM * (s.V3 - s.Vc)                                                                   # work put into the gas on the way up, over the crankcase
        if not braking:
            work = p * s.A * s.x1 + P * s.V1 / (k - 1) * (1 - (s.V1 / s.V2) ** (k - 1)) - ATM * (s.V2 - s.V1) - spring
            return work * s.N / TAU, s.N * max(0, P * s.V1 - comp * s.Vc) / ATM
        up = ATM * s.V2 / (k - 1) * ((s.V2 / s.V1) ** (k - 1) - 1) - ATM * (s.V2 - s.V1); back = P * s.Vc / (k - 1) * (1 - (s.Vc / s.V3) ** (k - 1)) - ATM * (s.V3 - s.Vc)
        return (p * s.A * s.x1 + up - back) * s.N / TAU, s.N * s.V1 * (P - ATM * (s.V2 / s.V1) ** k) / ATM

    def rates(s, y, engine):
        w, U = y[0], y[1]; T, Q = propeller(s.D, w / TAU, s.w * U); rub = s.fric + (0 if engine else s.idle); load = engine - Q
        a = 0. if abs(w) < 1e-3 and abs(load) <= rub else (load - (math.copysign(rub, w) if abs(w) >= 1e-3 else math.copysign(rub, load))) / s.J
        return np.array([a, (T * s.t - s.k * U * abs(U)) / s.M, abs(U)])

    def step(s, y, h, engine):
        a = s.rates(y, engine); b = s.rates(y + h / 2 * a, engine); c = s.rates(y + h / 2 * b, engine); d = s.rates(y + h * c, engine); z = y + h / 6 * (a + 2 * b + 2 * c + d)
        if y[0] * z[0] < 0 and not engine and abs(propeller(s.D, 0, s.w * z[1])[1]) <= s.fric + s.idle: z[0] = 0.
        return z

    def fuel(s, w, order, scav):
        """Torque that holds the ordered speed, as far as the limits by speed and by scavenge pressure let it; the governor pulls the speed error out in about three seconds."""
        n = abs(w) / TAU; cap = min(1, np.interp(n / s.n0, *g('governor.torque_limit')), np.interp(scav, *g('governor.scavenge_limit'))); most = np.interp(cap, s.F, s.I) * s.bar
        need = s.fric + abs(s.Qnow) + s.J * TAU * (order - n) / 3; T = min(most, max(0, need)); return T, float(np.interp(T / s.bar, s.I, s.F))

    def stop(s, share=1., astern=0., limit=7200., h=.02, brake=None, until_ship=True):
        """From the steady speed at this share of rated power: fuel shut, and, if astern (turns a second) is given, braked, reversed and driven astern. Returns the moments."""
        y = np.array([TAU * s.n0 * share ** (1 / 3), s.V0 * share ** (1 / 3), 0.]); t = 0.; out = dict(speed_kn=y[1] / KN, rpm=y[0] * 60 / TAU); mode = 'coast'; scav = np.interp(share, [r['load'] for r in ROWS], [r['pscav'] - 1 for r in ROWS]); marks = {120: 'after_2_min', 300: 'after_5_min', 900: 'after_15_min', 2700: 'after_45_min'}; since = 0.
        lim = (brake or g('starting.brake_speed')) * s.n0 * TAU; go = g('starting.fuel_on_speed') * s.n0 * TAU; tries = 0; burn = 0.
        while t < limit:
            engine = 0.; s.Qnow = propeller(s.D, y[0] / TAU, s.w * y[1])[1]
            if astern:
                if mode == 'coast' and y[0] <= lim: mode = 'air'; out.setdefault('braked_after_s', t); s.take(s.N * s.open * s.Vmean * g('starting.line_pressure_share') * s.p * 1e5 / ATM)
                if mode == 'air':
                    q, m3 = s.air(y[0] > 0); engine = -q; s.take(m3 * abs(y[0]) / TAU * h)
                    if y[0] <= -go: mode = 'fuel'; since = 0.; tries += 1; out['first_fuel_astern_s'] = out.get('first_fuel_astern_s', t)
                elif mode == 'fuel':
                    since += h; T, burn = s.fuel(y[0], astern, scav); engine = -(min(T, np.interp(g('starting.start_fuel'), s.F, s.I) * s.bar) if since < 8 and since * abs(y[0]) / TAU < 2 and tries == 1 else T); burn = burn if engine == -T else g('starting.start_fuel')
                    if y[0] > -.5 * g('starting.lowest_speed') * s.n0 * TAU: mode = 'air'
                    elif 'full_astern_s' not in out and -y[0] / TAU > .9 * astern: out['full_astern_s'] = t
            scav += (np.interp(burn * abs(y[0]) / TAU / s.n0 if mode == 'fuel' else 0, [0] + [r['load'] for r in ROWS], [0] + [r['pscav'] - 1 for r in ROWS]) - scav) * h / g('starting.turbo_lag')
            z = s.step(y, h, engine); t += h
            if not astern and z[0] == 0 and 'shaft_stands_s' not in out: out['shaft_stands_s'], out['shaft_stands_kn'] = t, z[1] / KN
            for m, k in marks.items():
                if t - h < m <= t: out[k] = dict(rpm=z[0] * 60 / TAU, kn=z[1] / KN)
            if astern and z[1] <= 0: out['ship_stops_s'], out['ship_stops_m'] = t, z[2]; break
            y = z
        out['tries'] = tries; return out

    def take(s, nm3): s.nm3 += nm3; s.p = max(0, s.p - nm3 * ATM / 1e5 / s.VB)

    def start(s, h=.002):
        """From rest on air alone until the fuel comes on; the bottle is not refilled."""
        y = np.array([0., 0., 0.]); s.take(s.N * s.open * s.Vmean * g('starting.line_pressure_share') * s.p * 1e5 / ATM); t = 0.; go = g('starting.fuel_on_speed') * s.n0 * TAU
        while y[0] < go and t < 30: q, m3 = s.air(False); y = s.step(y, h, q); s.take(m3 * y[0] / TAU * h); t += h
        return t if y[0] >= go else None


def round3(o): return {k: round3(v) for k, v in o.items()} if isinstance(o, dict) else [round3(v) for v in o] if isinstance(o, list) else float(f'{o:.4g}') if isinstance(o, float) else o


JS = """import(process.argv[1]).then(m=>{const fs=require('fs'),e=JSON.parse(fs.readFileSync(process.argv[2])),c=JSON.parse(fs.readFileSync(process.argv[3])),x=m.makeManoeuvre(e,c),o={};
x.reset(1);x.order(0);const at={};for(let t=1;t<=2700;t++){const s=x.step(1);if([120,300,900,2700].includes(t))at[t]={rpm:s.rpm,kn:s.ship_kn};if(s.phase==='stand'&&!o.stand)o.stand={s:t,kn:s.ship_kn};}o.coast=at;
x.reset(1);x.order(-1);const a={};let s=x.state,ps='';for(let t=.1;s.ship_kn>0&&t<4000;t+=.1){s=x.step(.1);if(s.phase==='brake'&&!a.braked)a.braked=t;if(s.firing&&!a.fuel)a.fuel=t;if(!a.full&&s.rpm<-.9*Math.abs(s.rpm_ordered))a.full=t;a.t=t;a.m=s.way_m;}o.astern=a;
x.reset(0);x.order(.1);while(!x.state.firing)x.step(.01);o.start={s:x.state.time_s,bar:x.state.air_bar};o.D=x.diameter;console.log(JSON.stringify(o))})"""

if __name__ == '__main__':
    our = Ship(); coast = our.stop(limit=2701); back = Ship().stop(astern=our.n0 * g('starting.astern_load') ** (1 / 3)); st = Ship(); t = st.start(); one = dict(seconds=t, bar=st.full - st.p, free_air_m3=st.nm3)
    js = json.loads(subprocess.run(['node', '-e', JS, str(ROOT / 'page/src/physics/manoeuvre.js'), str(ROOT / 'engine.json'), str(ROOT / 'page/assets/cycles.json')], check=True, capture_output=True, text=True).stdout)
    # the test bed: 11 cylinders, no ship, 12 m3 at 24.5 bar, eight starts ahead and astern without the compressor, 5.0 bar left (FD11 PDF 55)
    bed = Ship(power=62920, cylinders=11, propeller_on=False, inertia=11 * g('shaft.throw_inertia') + sum(g('shaft.' + k) for k in ('flywheel_inertia', 'gear_inertia', 'free_end_inertia', 'damper_inertia')), bottle=12, pressure=24.5); left = []
    for _ in range(8): ok = bed.start(); left.append(round(bed.p, 2) if ok else None)
    # a ship with a stopping test on file: MSC London, 59,780 kW at 84 rpm, 242,332 t at 16 m, 23.4 kn at 80.9 rpm, then 46.8 astern: 5,569 m (FHR2018 tables 1 and 6)
    london = lambda tons: Ship(power=59780, rpm=84, displacement=tons, knots=23.4 * 84 / 80.9, inertia=our.J * (59780 / 84 / (our.P0 / 1e3 / 102)) ** (5 / 3)).stop(share=(80.9 / 84) ** 3, astern=46.8 / 60)
    laden, light = london(242332), london(.6 * 242332)
    out = dict(what='Stopping, coasting and reversing, computed twice and held against what is printed. Nothing here was tuned on these.', propeller_diameter_m=our.D, inertia_kgm2=our.J,
               coast_from_full=coast, astern_from_full=back, start_from_rest=one, javascript=js,
               test_bed_air=dict(printed='FD11 PDF 55: eight starts, 24.5 to 5.0 bar, 12 m3', bar_left_after_each=left, computed_after_eight=left[-1], measured_after_eight=5.0),
               crash_stop=dict(printed='FHR2018 table 6, MSC London: 23.4 kn, 80.9 rpm to 46.8 astern, 5,569 m; whether laden or light is not said', measured_m=5569, laden_m=laden.get('ship_stops_m'), laden_s=laden.get('ship_stops_s'), at_60_percent_of_that_weight_m=light.get('ship_stops_m')))
    (ROOT / 'analysis/manoeuvre.json').write_text(json.dumps(round3(out), indent=1) + '\n'); print(json.dumps(round3(out), indent=1))
