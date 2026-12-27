#!/usr/bin/env python3
"""Do the rows of frontier.jsonl still say what the files they cite say? Exit 1 and a list if not. Under a second; run it after any analysis is rerun.

  python3 refs/notes/row_numbers.py

Each line below is: row, the words the row must contain with the number left open, and where the number comes from."""
import json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
J = lambda p: json.loads((ROOT / p).read_text())
F, T, R, S, K = J('analysis/forces.json'), J('analysis/torsion.json'), J('analysis/tie_rods.json'), J('validation/summary.json'), J('refs/notes/frontier_checks.json')
shell = {q['rpm']: q for q in F['crosshead_at_top_centre']}; own = lambda n: shell[n]['own_pressure']['peak_MN']; held = lambda n: shell[n]['full_pressure_held']['peak_MN']
up = lambda n: shell[n]['relief_by_inertia_at_top_MN']; oil = lambda col: [T['damper_oil']['cases'][k][col]['MPa'] for k in ('0.01', '0.1', '1', '10', '100')]
lim95 = dict(zip(T['stress']['rpm'], T['stress']['crank_limit_per_order_MPa']))[95.0]; rt = R['test_RTA58T']; mid = R['tension']['16.5']
tc = lambda w: next(q['model'] for q in S['rows'] if q['what'] == 'turbocharger speed' and q['engine'] == f'11RT-flex96C ({w})' and q['load'] == 50)
held_, gov = K['surge']['speed_held'], K['surge']['governor_one_cut']; at = lambda t, L, n: next(q for q in t if q['load'] == L and q['cut'] == n); pr = 'margin_at_this_pressure_pct'
cost = K['cut_test']['extra_fuel_in_each_live_cylinder_pct']; blow = [1000 * q['blown_back_kg'] for q in K['ports']['healthy']]; late = 1000 * K['ports']['exhaust valve opens 10 deg late'][3]['blown_back_kg']
N, B = J('analysis/liner.json'), J('refs/notes/liner_checks.json'); H, W, by5 = N['headline'], N['wear']['checks'], N['wear']['acid_by_fifth']; slow = [q['slowing_multiplies_acid_over_alkali'] for q in B['pumps'] if q['old_wall_C'] == 157.5]
old = {q['old_pump']: q['slowing_multiplies_acid_over_alkali']['old'] for q in B['pumps'] if q['old_wall_C'] == 157.5}; new = [q['new'] for q in slow]; run = B['run_in']; col = lambda k, S: [q[k] for q in run if q['sulphur_pct'] == S]
X = next(q for q in J('refs/notes/cut_check.json')['rows'] if q['cylinders'] == 14 and q['cut'] == 2); two = [1.02 * v for v in (X['speed_pct'], *X['speed_band_pct'])]; free = 1.02 * X['released']['speed_pct']
WORDS = 'none one two three four five six seven eight nine ten eleven twelve'.split(); REV, WARM, CLIMB, NEWL = 'slow-steaming-reversed', 'warm-the-wall-found-three-times', 'acid-climbs-from-the-cold-end', 'new-liner-wants-dirty-fuel'
CUT, DAMP, SHELL, ROD, LIFT, SPARK = 'cut-one-listen-to-the-turbo', 'heavier-oil-in-the-damper', 'why-they-let-the-pressure-go', 'tie-rods-from-the-middle', 'lift-the-tie-rod-by-hand', 'sparks-in-the-scavenge-belt'
SAYS = [
    (SHELL, 'in a turn: {:.1f} MN at 102 rpm', own(102)), (SHELL, 'At 80 rpm it is {:.1f} if the pressure falls with load and {:.1f} if', own(80), held(80)), (SHELL, 'at 50 rpm {:.1f} against {:.1f}.', own(50), held(50)),
    (SHELL, 'back {:.1f} MN at 102 rpm and only {:.1f} at 50', up(102), up(50)),
    (DAMP, 'is {:.1f}, {:.1f}, {:.1f}, {:.1f} and {:.1f} N/mm2 with all', *oil('all_firing')), (DAMP, '{2:.0f} at ten times and {3:.0f} at a hundred, against {1:.1f} as designed', *oil('one_cut')[1:]), (DAMP, 'class limit, {:.1f} at 95 rpm', lim95),
    (ROD, '{:.1f} mm against {:.1f} mm of rod stretch', mid['frame_squeeze_mm'], mid['rod_stretch_mm']), (ROD, 'blind, gave {:.2f} mm', rt['first_run_blind']['stretch_mm']), (ROD, 'it gives {:.2f}, but', rt['second_run_not_blind']['stretch_mm']),
    (LIFT, 'of the {:.1f} MN the rod holds', mid['force_left_MN']), (LIFT, 'about {:.0f} per cent is gone', R['joint']['preload_that_may_be_lost_pct']),
    (CUT, 'from {:,.0f} to {:,.0f} rpm, up 3 %', tc('all firing'), tc('cylinder 7 cut out')), (CUT, 'speed held, gives {:,.0f} to {:,.0f} rpm', at(held_, .5, 0)['tc_rpm'], at(held_, .5, 1)['tc_rpm']),
    (CUT, 'drops to {:.1f} rpm and the turbocharger falls from {:,.0f} to {:,.0f}', gov[-1]['rpm'], at(held_, 1, 0)['tc_rpm'], gov[-1]['tc_rpm']), (CUT, 'from {:.1f} to {:.1f} % at half load', at(held_, .5, 0)[pr], at(gov, .5, 1)[pr]),
    (CUT, 'grows from {:.1f} to {:.1f} %', at(held_, 1, 0)[pr], gov[-1][pr]), (CUT, 'about {:.0f} % more, and the model says {:.0f}', cost['test'], cost['model']),
    (CUT, 'settles near {:.0f} rpm whatever you order, somewhere between {:.0f} and {:.0f} if', *two), (CUT, 'lifted, the model makes {:.0f}', free),
    (SPARK, 'each stroke is {:.0f}, {:.1f}, {:.0f} and {:.0f} g at', *blow), (SPARK, 'makes it {:.0f} g', late),
    (REV, 'by {:.1f} to {:.1f} on this engine', min(new), max(new)), (REV, 'crew: {:.2f}, so better', old['by turns']), (REV, '{:.2f} if they turned it down', old['turned down']), (REV, '{:.2f} if it had followed the load', old['by load']),
    (WARM, 'cuts the wear {:.1f} to {:.0f} times', *sorted(W['warm_15'])), (WARM, 'below {:.0f} C at the top ring', H['cliff_quarter']), (WARM, 'or {:.0f} with the gas of half load', H['cliff_half']), (WARM, 'our sum gives {:.2f}', W['rta84t_early']['ours']),
    (WARM, 'the wall is {:.0f} to {:.0f} C too cold', 5 * round((H['dew_quarter_s27'] - H['wall_quarter']) / 5), 5 * round((H['dew_quarter_s27'] - H['wall_quarter_one_point']) / 5)),
    (CLIMB, 'line is dry of acid, {:.0f} C against', H['wall_full']), (CLIMB, 'other fit has it, {:.0f} C', H['wall_full_one_point']), (CLIMB, '{:.0f} % of it between 20 and 40 % of the stroke and {:.0f} % in the top fifth', 100 * by5['1.0'][1], 100 * by5['1.0'][0]), (CLIMB, 'takes {:.0f} % of the acid', 100 * by5['0.25'][0]),
    (REV, 'in {} of the twelve cases', WORDS[sum(q['slowing_multiplies_acid_over_alkali']['new'] > q['slowing_multiplies_acid_over_alkali']['old'] for q in B['pumps'])]), (REV, 'more than {} parts in a hundred', WORDS[round(max(abs(q['pressure_held_share_pct']) for q in B['pumps']))]),
    (WARM, 'it is only {:.1f} to {:.1f} times', *sorted(D0 / D1 for D0, D1 in zip(N['way']['drier']['rows']['as she is']['wear'], N['way']['drier']['rows']['bypass: 85 % of the water goes round the liner']['wear']))),
    (NEWL, 'still eats less than a thousandth' if max(v for k, v in N['wear']['new_liner'].items() if k.startswith('70')) < 1 else 'MORE than a thousandth now'), (NEWL, 'carries about {} times the alkali', WORDS[round(min(col('alkali_over_acid', 2.7)))]), (NEWL, '{} times or more with 1 % sulphur', WORDS[int(min(col('alkali_over_acid', 1.0)))])]
if __name__ == '__main__':
    rows = {q['id']: json.dumps(q, ensure_ascii=False) for q in map(json.loads, (ROOT / 'frontier.jsonl').read_text().splitlines())}
    bad = [(i, w) for i, t, *v in SAYS for w in [t.format(*v)] if w not in rows[i]]
    for i, w in bad: print(f'STALE  {i} should say: {w}')
    print(f'{len(SAYS)} statements in {len({s[0] for s in SAYS})} rows, {len(bad)} stale'); sys.exit(bool(bad))
