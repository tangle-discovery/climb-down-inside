#!/usr/bin/env python3
"""The cycle checked by hand, and against its own crank step. Writes validation/hand_and_step.json.

  python3 analysis/cycle_hand.py

Hand: four numbers at full load from school formulas and the drawings. The only thing taken from the model is what it is matched to (scavenge
and exhaust pressure, scavenge air temperature). Each should land within a few percent, or the model hides a mistake of bookkeeping.
Step: the same load points at 1, 0.5, 0.25 and 0.125 degrees."""
import json, math, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import cycle

e = cycle.load_engine(); g = lambda k: cycle.get(e, k); r = cycle.solve(e, 1.0)
bore, S, rod, n, N = g('geometry.bore'), g('geometry.stroke'), g('geometry.rod_length'), g('rating.speed') / 60, g('geometry.cylinders')
A = math.pi / 4 * bore ** 2; Vd = A * S; P = g('rating.power_per_cylinder') * 1e3; ps, pe, Ts = r['pscav'] * 1e5, r['pexh'] * 1e5, r['Tscav']
cp = lambda T: 995 + .11 * (T - 300) + 3e-5 * (T - 300) ** 2                                         # air, J/kg K, within 1 % from 300 to 1000 K
travel = lambda deg: S / 2 * (1 - math.cos(math.radians(deg))) + rod - math.sqrt(rod ** 2 - (S / 2 * math.sin(math.radians(deg))) ** 2)
rows = []


def row(what, hand, model, unit, how): rows.append(dict(what=what, hand=round(hand, 3), model=round(model, 3), unit=unit, gap_pct=round(100 * (hand / model - 1), 1), how=how))


# 1. Indicated pressure: the work of a turn over the volume swept, plus 1 bar the friction eats
row('indicated pressure', P / (Vd * n) / 1e5 + g('friction.fmep'), r['imep'], 'bar', f'{P / 1e3:.0f} kW over {Vd:.4f} m3 at {n:.2f} turns a second is {P / Vd / n / 1e5:.2f} bar at the coupling; friction adds {g("friction.fmep"):.1f}')
# 2. Trapped mass: the valve moves shut from 7.5 deg after its command at 223.5 deg, over 45 deg; by two thirds of that it no longer lets much out
seal = 360 - (231 + 2 / 3 * 43.5); Vc = Vd / (g('gas_exchange.compression_ratio') - 1); V1 = Vc + A * travel(seal); fresh = .95
T1 = fresh * (Ts + 12) + (1 - fresh) * r['TexhBeforeTurbine']; m = ps * V1 / (287 * T1)
row('trapped mass', m, r['trappedMass'], 'kg', f'{V1:.3f} m3 left when the valve seals {seal:.0f} deg before top, at {ps / 1e5:.2f} bar and {T1:.0f} K: 95 % air, warmed 12 K by the walls, 5 % burned gas')
# 3. Compression pressure: no heat lost, specific heat at the mean temperature
T2 = 900.0
for _ in range(20): c = cp((T1 + T2) / 2); k = c / (c - 287); T2 = T1 * (V1 / Vc) ** (k - 1)
row('compression pressure', ps * (V1 / Vc) ** k / 1e5, r['pcomp'], 'bar', f'ratio {V1 / Vc:.2f} from the moment the valve seals, exponent {k:.3f}, no heat lost')
# 4. Air flow: ports and valve as two holes in a row, open while the piston uncovers the ports
h = (g('liner.port_height') - g('liner.port_drop')) / 1000; seat = (g('valve.disc_diameter') - 25) / 1000
ports = g('gas_exchange.port_cd') * math.pi * bore * g('gas_exchange.port_width_share') * h; valve = g('gas_exchange.valve_cd') * min(math.pi * seat * g('gas_exchange.valve_lift') * .85, math.pi / 4 * .464 ** 2)
deg = [d / 4 for d in range(720) if travel(d / 4) > S - h]; Q = 0.0; rho = ps / (287 * Ts)
for d in deg:
    a = ports * (travel(d) - (S - h)) / h; Q += 2 * .25 / (360 * n) / math.sqrt(1 / a ** 2 + 1 / valve ** 2) * math.sqrt(2 * rho * (ps - pe)) if a > 0 else 0
row('air flow', Q * n * N, r['airFlow'], 'kg/s', f'{Q:.2f} kg a turn through {ports:.3f} m2 of ports and {valve:.3f} m2 of valve, {(ps - pe) / 1e5:.2f} bar apart, ports open {2 * (180 - deg[0]):.0f} deg; no blowdown, no suction')

steps = []
for load in (1.0, .5):
    for step in (1.0, .5, .25, .125):
        q = cycle.solve(e, load, step=step, trace=False); steps.append(dict(load=load, step_deg=step, **{k: round(q[k], 4) for k in ('pmax', 'imep', 'bsfc', 'pcomp', 'pscav')}))
worst = {k: max(abs(100 * (a[k] / b[k] - 1)) for a, b in ((next(s for s in steps if s['load'] == l and s['step_deg'] == .5), next(s for s in steps if s['load'] == l and s['step_deg'] == .125)) for l in (1.0, .5))) for k in ('pmax', 'imep', 'bsfc')}
for x in rows: print(f"{x['what']:22s} hand {x['hand']:8.2f}  model {x['model']:8.2f} {x['unit']:5s} {x['gap_pct']:+.1f} %   {x['how']}")
for s in steps: print(s)
print('0.5 against 0.125 deg, percent:', {k: round(v, 4) for k, v in worst.items()})
(cycle.ROOT / 'validation/hand_and_step.json').write_text(json.dumps(dict(hand=rows, steps=steps, half_degree_against_eighth_percent={k: round(v, 4) for k, v in worst.items()}), indent=1, ensure_ascii=False) + '\n')
if max(worst.values()) > .1: sys.exit('A finer crank step changes the answer by more than 0.1 %.')
