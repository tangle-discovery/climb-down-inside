#!/usr/bin/env python3
"""parts.csv from the CAD volumes and cad/info.py: python3 cad/partslist.py. Prints the misses against every published mass."""
import csv, json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent; sys.path.insert(0, str(ROOT))
from cad import info, labels

# (parts of one published item, its key in engine.json, what the manual counts in it)
CHECK = [(['piston_crown'], 'piston_crown'), (['piston_skirt'], 'piston_skirt'), (['piston_rod'], 'piston_rod'), (['spray_plate'], 'spraying_plate'), (['piston_crown', 'piston_ring_1', 'piston_ring_2', 'piston_ring_3', 'piston_ring_4', 'piston_skirt', 'spray_plate', 'piston_rod', 'piston_bolt'], 'piston_with_rod'),
         (['crosshead_pin'], 'crosshead_pin'), (['crosshead_pin', 'crosshead_middle', 'guide_shoe', 'crosshead_retainer'], 'crosshead_with_shoes'), (['crosshead_middle', 'guide_shoe', 'crosshead_retainer'], 'guide_shoe'), (['con_rod'], 'con_rod_shank'), (['con_rod', 'crosshead_cover', 'crankpin_cover', 'con_rod_stud', 'crosshead_shell', 'crankpin_shell'], 'connecting_rod'), (['crosshead_cover'], 'crosshead_cover'), (['crosshead_shell'], 'crosshead_shell'), (['crankpin_shell'], 'crankpin_shell'),
         (['liner'], 'cylinder_liner'), (['support_ring'], 'supporting_ring'), (['cylinder_cover'], 'cylinder_cover'), (['exhaust_valve'], 'valve_spindle'), (['valve_cage', 'valve_seat', 'exhaust_valve', 'air_spring_piston', 'valve_actuator'], 'exhaust_valve_complete'), (['starting_valve'], 'starting_valve'), (['injector_1'], 'injection_valve'),
         (['main_bearing_cap'], 'main_bearing_cover'), (['main_bearing_shell'], 'main_bearing_shell'), (['tie_rod'], 'tie_rod'), (['flywheel'], 'flywheel')]

def main():
    M = json.loads((ROOT / 'cad/masses.json').read_text()); E = labels.E; from cad.pieces import PIECES
    pub = {}
    for names, key in CHECK:
        v = E['masses'][key]['v'] * (PIECES.get(names[0], 1) if key in ('tie_rod', 'guide_shoe') else 1); c = sum(M[n]['mass_kg'] for n in names); pub[key] = (v, c, c / v - 1)
    single = {n[0]: k for n, k in CHECK if len(n) == 1}; rows = []
    for n, m in M.items():
        t = info.T[n]; pc = PIECES.get(n, 1); k = single.get(n); note = []
        if n in info.ENVELOPE: note.append(f"drawn as an envelope; {m['fill']:.0%} of the volume counted as metal, assumed")
        rows.append({'id': n, 'name': n.replace('_', ' '), 'copies': m['copies'], 'pieces_per_copy': pc, 'pieces_in_engine': m['copies'] * pc, 'material': t['material'].replace('(a)', '(assumed)').replace('(a;', '(assumed;'), 'process': t['process'].replace('(a)', '(assumed)'), 'mass_kg_per_copy': round(m['mass_kg'], 1), 'mass_t_in_engine': round(m['mass_kg'] * m['copies'] / 1000, 2),
                     'published_kg': round(pub[k][0], 1) if k else 'not on file', 'miss_percent': f'{100 * pub[k][2]:+.0f}' if k else 'not on file', 'located_by': t['locates'], 'held_by': t['holds'], 'room_for_the_tool': t['room'], 'provenance': t['provenance'], 'note': '; '.join(note) or 'mass is CAD volume times density'})
    for r in rows:
        if any(v in ('', None) for v in r.values()): raise SystemExit(f'parts.csv: {r["id"]} has an empty field')
    with open(ROOT / 'parts.csv', 'w', newline='') as f: w = csv.DictWriter(f, rows[0].keys(), lineterminator='\n'); w.writeheader(); w.writerows(rows)
    tot = sum(r['mass_t_in_engine'] for r in rows); dry = E['geometry']['mass_dry']['v']; env = sum(M[n]['mass_kg'] * M[n]['copies'] for n in info.ENVELOPE) / 1000
    out = {'engine_t': {'computed': round(tot, 1), 'published': dry, 'miss_percent': round(100 * (tot / dry - 1), 1), 'of_which_envelopes_with_an_assumed_fill': round(env, 1)}, 'parts_kg': {k: {'published': round(a, 1), 'computed': round(b, 1), 'miss_percent': round(100 * c, 1)} for k, (a, b, c) in pub.items()}}
    (ROOT / 'cad/mass_check.json').write_text(json.dumps(out, indent=1) + '\n')
    print(f'parts.csv: {len(rows)} parts, {sum(r["pieces_in_engine"] for r in rows)} pieces drawn. {tot:.0f} t computed against {dry:.0f} t {'published' if labels.AS_BUILT else 'scaled from the published 14RT-flex96C'} ({100 * (tot / dry - 1):+.0f} %); {env:.0f} t of it rests on assumed fill.')
    for k, (a, b, c) in sorted(pub.items(), key=lambda x: -abs(x[1][2])): print(f'  {k:24s} {a:8.0f} published {b:8.0f} computed {100 * c:+6.0f} %')
if __name__ == '__main__': main()
