#!/usr/bin/env python3
"""One and two cylinders cut, full speed ordered, on engines of 6 to 14 cylinders: what the model settles at, beside what MAN B&W prints as allowed. About two minutes.

  python3 refs/notes/cut_check.py          writes refs/notes/cut_check.json

ALLOWED is not REACHED. MAN's table (Instruction Book, Operation, Vol. I, 704-04 Edition 0003, p. 6 of 9) gives the speed and load that "may be obtained with a fixed pitch propeller given by
the thermal load of the cylinders" with ONE cylinder misfiring; for more than one "the engine builder must be contacted". The model gives where the governor's two fuel limits let the engine settle.
Those limits are the maker's own for an 11 cylinder engine (FD11 PDF 60 and 61). On older Sulzer types a button, held
down, lifts the smoke limit until the engine is out of the barred range (MSI2008 PDF 57); "released" below asks what the engine would do if it stayed lifted."""
import json, subprocess, sys, tempfile
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT / 'analysis'))
import cycle as C
MAN = {4: (83, 57), 5: (86, 63), 6: (88, 67), 7: (89, 71), 8: (90, 73), 9: (91, 75), 10: (91, 77), 11: (92, 78), 12: (92, 78), 14: (93, 80)}     # % speed, % load, one cylinder misfiring
rows = []
with tempfile.TemporaryDirectory() as d:
    for n in (6, 7, 11, 12, 14):
        f = Path(d) / f'{n}.json'
        if n != 14: subprocess.run([sys.executable, str(ROOT / 'tools/variant.py'), '--cylinders', str(n), '--out', str(f)], check=True, stdout=subprocess.DEVNULL)
        load = lambda: C.load_engine() if n == 14 else C.load_engine(str(f))
        e, free = load(), load(); free['governor']['scavenge_limit']['v'] = [[0, 2.9], [9, 9]]; full = C.solve(e, 1.0, trace=False); pc = lambda q, k: round(100 * float(q[k] / full[k]), 1)
        for cut in (1, 2):
            a, b = C.governed(e, 1.0, cylindersCut=cut, trace=False), C.governed(free, 1.0, cylindersCut=cut, trace=False); band = a['band'] and [round(100 * float(x) / full['rpm'], 1) for x in a['band']['rpm']]
            rows.append(dict(cylinders=n, cut=cut, speed_pct=pc(a, 'rpm'), speed_band_pct=band and [min(band), max(band)], load_pct=pc(a, 'power'), released=dict(speed_pct=pc(b, 'rpm'), load_pct=pc(b, 'power'), exhaust_before_turbine_K=round(float(b['TexhBeforeTurbine']))),
                             exhaust_before_turbine_all_firing_K=round(float(full['TexhBeforeTurbine'])), man_allows_pct=MAN[n] if cut == 1 else None)); print(json.dumps(rows[-1]), flush=True)
(ROOT / 'refs/notes/cut_check.json').write_text(json.dumps(dict(made_by='refs/notes/cut_check.py', ordered='100 % speed', man_table_pct_speed_and_load_one_misfiring=MAN, rows=rows), indent=1) + '\n')
