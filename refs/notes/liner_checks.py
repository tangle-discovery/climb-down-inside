#!/usr/bin/env python3
"""Two questions the frontier rows put to analysis/liner.py. Changes nothing in analysis/; its cache goes to a temporary folder.

  python3 refs/notes/liner_checks.py          writes refs/notes/liner_checks.json, about five minutes

run_in  what turning the jacket water down does to a new liner, by sulphur, with the oil the manual asks for in the first hours; and the depth
        of iron the acid on the top 100 mm could take in the manual's 48 hours if no alkali met it                               (new-liner-wants-dirty-fuel)
pumps   the two eras again, with the cylinder oil following the load the way printed sources say it did                          (slow-steaming-reversed)
        by turns           a lubricator geared to the engine and left alone: M.A.N. 1964 (IMarE vol. 76, PDF p. 11), MAN2011SL p. 3
        turned down        what B&W allowed the K90GF's owners to do by hand below 80 % load: oil a day with the square of speed (SL90-261, February 1990)
        mode 2             this engine as Mitsubishi tested it: 1.51, 1.58, 1.66 and 1.84 g/kWh at 100, 85, 70 and 50 % load (FD11 PDF p. 50)"""
import json, math, sys, tempfile
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT / 'analysis'))
import liner as N

r = lambda x, n=3: float(f'{float(x):.{n}g}')
TEST = {.5: 1.84, .7: 1.66, .85: 1.58, 1.0: 1.51}; MODE2 = float(np.polyfit([math.log(q) for q in TEST], [math.log(g) for g in TEST.values()], 1)[0])


def run_in(G, L):
    t = N.tune_wear(G, L); out = []
    for load in (.5, .73):                                                                   # 80 and 90 % of the turns, OPS11 printed p. 71
        for film in (.62, .83):
            for T in (None, 70.0, 60.0):
                a = N.wall(L, G(load), film, outlet=T and T + N.C0)
                for S in (2.7, 1.0, .5):
                    w = N.wear_rate(L, G(load), a, S, 1.75, 70, t, film=film)
                    z = a['z']; top = (z >= L.ring) & (z <= L.ring + .1); turns = G(load)['rpm'] * 60 * 48; um = float(w['s']['acid'][top].mean()) * turns * 55.85 / 98.08 / 7200 * 1e6   # iron lost if every molecule of acid finds iron
                    out.append(dict(load=load, film=film, outlet_C=T or 'normal, 75', ring_wall_C=r(a['ring'] - N.C0), sulphur_pct=S, acid_mg_a_turn=r(w['s']['acid_mg']), alkali_over_acid=r(w['R']), wear_mm_1000h=r(w['worst']), iron_um_in_48h_if_no_oil_met_the_acid=r(um)))
    return out


def pumps(G, L):
    turns, down, load_, mode2 = (lambda l: l ** (-2 / 3)), (lambda l: l ** (-1 / 3)), (lambda l: 1.0), (lambda l: l ** MODE2); out = []; keep = N.OLD['ring']
    with tempfile.TemporaryDirectory() as d:
        for ring in (157.5, 175.0):
            N.OLD['ring'] = ring
            for a, old in (('by turns', turns), ('turned down', down), ('by load', load_)):
                for b, new in (('by load', load_), ('mode 2', mode2)):
                    q = N.step_eras(G, L, Path(d) / 'eras.json', brief=True, dose=lambda o, l: N.NEW['feed'] * new(l) if o else N.OLD['feed'] * old(l))['slope']
                    out.append(dict(old_wall_C=ring, old_pump=a, new_pump=b, slowing_multiplies_acid_over_alkali=dict(old=r(q['old']), new=r(q['new'])), pressure_held_share_pct=r(q['pct']['a'], 2)))
    N.OLD['ring'] = keep; return out


if __name__ == '__main__':
    G = N.Gas(); L = N.Liner(G.e)
    res = dict(about='refs/notes/liner_checks.py; computed with analysis/liner.py, whose misses apply here too: by its count of alkali none of the ten corroded ships should have worn', mode2_exponent=r(MODE2), run_in=run_in(G, L), pumps=pumps(G, L))
    (ROOT / 'refs/notes/liner_checks.json').write_text(json.dumps(res, indent=1) + '\n'); print(res['mode2_exponent'], *res['pumps'], sep='\n')
