#!/usr/bin/env python3
"""The numbers marked "computed" in page/notes/hot.jsonl, each worked out in one line. Run from the top folder: python3 refs/notes/note_numbers.py"""
import json, math, sys
from pathlib import Path
root = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(root / 'analysis'))
import cycle as C
e = C.load_engine(); full = C.solve(e, 1.0, trace=False)
bore = C.get(e, 'geometry.bore.v'); rpm = C.get(e, 'rating.speed.v') or 102

print(f"cover: firing pressure 144.9 bar (FD11 PDF 50) on the bore lifts it with {144.9e5 * math.pi / 4 * bore ** 2 / 9.80665e3:.0f} tonnes")
print(f"exhaust drum: 12 m of steel, 370 K warmer, at 12.5 millionths a degree, grows {12e3 * 370 * 12.5e-6:.0f} mm")
rise = 214.3 - (37.5 + 36.0 + 33.0) / 3                                        # FD11 PDF 50 at 100 %: air before the cooler less air going in
print(f"turbocharger: {full['airFlow'] / 4:.1f} kg/s of air (model, four turbochargers) warmed {rise:.0f} K takes {full['airFlow'] / 4 * 1.007 * rise:.0f} kW on each shaft")
steam = lambda t: .61094 * math.exp(17.625 * t / (t + 243.04))                  # kPa over water, Magnus formula
wet = lambda pv, p: .622 * pv / (p - pv)
for t, rh, after in ((35, .7, 42), (30, .8, 42), (20, .7, 42)):
    w = wet(steam(t) * rh, 101.3) - wet(steam(after), full['pscav'] * 100)
    print(f"rain: air of {t} C and {100 * rh:.0f} % humidity, {full['airFlow']:.0f} kg/s, cooled to {after} C at {full['pscav']:.2f} bar, drops {max(0, w) * full['airFlow'] * 86.4:.0f} tonnes a day")
print(f"exhaust branch: {rpm / 60:.1f} times a second at {rpm:g} rpm")
print(f"exhaust drum end: {full['pexh']:.2f} bar (model, before the turbines) less the air outside, on the 1760 mm the builder drew, leans with {(full['pexh'] - 1.013) * 1e5 * math.pi / 4 * 1.76 ** 2 / 9.80665e3:.0f} tonnes")
oil = 103.97                                                                    # litres an hour, eleven cylinders at 100 % (FD11 PDF 50); 1.51 g/kWh there gives its density
dens = 1.51 * 62920 / oil / 1000
print(f"cylinder oil: {oil} l/h of density {dens:.2f} is {oil * dens * 24 / 1000:.1f} tonnes a day in eleven cylinders, {oil * 1000 / 11 / (102 * 60) / 10:.2f} ml a turn from each of ten holes, or {oil * 1000 / 11 / (102 * 60) / 10 / .05:.0f} drops")
print(f"scavenge air: 0.289 MPa over the engine room (FD11 PDF 50) is {0.289e6 / 9806.65:.1f} tonnes on every square metre")
