#!/usr/bin/env python3
"""How much worse one of four turbochargers may get before it surges, when the other three hold the pressure. Writes one_weak_charger.json beside it.

  python3 refs/notes/one_weak_charger.py

All four stand between the same two receivers, so the weak one must reach the same pressure with the same gas. Its turbine gives less work, so it can lift less air:
flow times (work per kg over compressor efficiency) = turbine work, and turbine work falls with the efficiency lost.
Towards the surge line the compressor itself gets worse, so the flow falls faster than the efficiency that was lost. The flow at which it meets the surge line of analysis/turbo.py is the end.
Left out: the few per cent more air the other three then have to carry, and any change in the gas a worn turbine lets through.
Limits: for a worn turbine only (a dirty compressor moves the surge line, which is kept still here); the map is a MET83 read off a printed figure and resized, so the digits after the point mean nothing; steady flow, no pressure swings."""
import json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT / 'analysis'))
import turbo, cycle as C
J = json.loads((ROOT / 'engine.json').read_text()); E = J['turbo']; N = int(E['count']['v']); k = E['compressor_factor']['v']; T0 = 298.15
out = dict(about=__doc__.split('\n')[0], chargers=N, rows=[])
R = json.loads((ROOT / 'analysis/headline_cycle.json').read_text())
for r in R:
    m, pr = r['airFlow'] / N, r['pressureRatio']; size = R[0]['power'] / N / (62920 / 3) * E['size']['v']   # as analysis/cycle.py sizes it
    p0 = 1e5 - E['filter_loss']['v'] * (r['airFlow'] / R[0]['airFlow']) ** 2
    c = lambda q: turbo.compressor(q, T0, p0, pr, size, k)
    a = c(m); ms = m * turbo.surge_flow_at(pr) / a['V']; b = c(ms * 1.0005)
    assert abs(m / ms - 1 - r['surgeMarginAtPressure']) < .005, 'not the same charger as in the cycle model'
    keep = ms / m * a['eta'] / b['eta']                     # share of its efficiency it must keep
    out['rows'].append(dict(load=r['load'], pressure_ratio=round(pr, 3), kg_s_each=round(m, 2), margin_at_pressure_pct=round((m / ms - 1) * 100, 1), model_says_pct=round(r['surgeMarginAtPressure'] * 100, 1), flow_it_may_lose_pct=round((1 - ms / m) * 100, 1), efficiency_it_may_lose_pct=round((1 - keep) * 100, 1), overall_efficiency=round(r['turboEfficiencyTotal'], 3), points_it_may_lose=round((1 - keep) * r['turboEfficiencyTotal'] * 100, 1)))
e = json.loads((ROOT / 'engine.json').read_text()); w = out['rows'][0]['efficiency_it_may_lose_pct'] / 100
q = C.solve(e, load=1.0, turboEfficiency=1 - w, trace=False)   # the same loss in all four at once: the pressure falls with them
out['all_four_as_bad'] = dict(load=1.0, margin_at_pressure_pct=round(q['surgeMarginAtPressure'] * 100, 1), pressure_ratio=round(q['pressureRatio'], 3), exhaust_before_turbine_C=round(q['TexhBeforeTurbine'] - 273.15), it_was_C=round(R[0]['TexhBeforeTurbine'] - 273.15))
Path(__file__).with_suffix('.json').write_text(json.dumps(out, indent=1) + '\n'); print(json.dumps(out, indent=1))
