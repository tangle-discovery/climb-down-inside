#!/usr/bin/env python3
"""Tolerance stacks in units a person can feel: python3 tolerances/stacks.py writes the csv files and stacks.json here.
Every size comes from engine.json. worst = all errors one way; likely = root of the sum of squares, about 1 in 370 outside if each limit is three sigma."""
import csv, json, math, os, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent; sys.path.insert(0, str(ROOT)); OUT = ROOT / 'tolerances'
E = json.loads(Path(os.environ.get('ENGINE_JSON') or ROOT / 'engine.json').read_text()); HOME = E['name'] == '14RT-flex96C'          # the yard's readings below belong to the 960 x 2500
def v(k):
    n = E
    for q in k.split('.'): n = n[q]
    return n['v'] * {'m': 1000}.get(n['u'], 1)
def kind(k):
    n = E
    for q in k.split('.'): n = n[q]
    return n['kind']
def write(name, rows):
    with open(OUT / name, 'w', newline='') as f: w = csv.DictWriter(f, rows[0].keys(), lineterminator='\n'); w.writeheader(); w.writerows(rows)
SHEET = 0.1    # mm, a sheet of office paper
S = {}

# 1. piston in liner, on the diameter
B, bp = v('geometry.bore'), v('tol.liner_bore_plus'); ai, as_ = v('tol.alpha_cast_iron'), v('tol.alpha_steel'); T0 = 293.0; rows = []
top, mid, low = v('heat.liner_temperature'), v('tol.liner_mid_temperature'), v('tol.liner_low_temperature')
for name, d, minus, a, T, where, TL in (('top land', 'piston.top_land_diameter', 'tol.crown_minus', as_, 'tol.crown_land_temperature', 'top', top), ('ring lands', 'piston.crown_diameter', 'tol.crown_minus', as_, 'tol.crown_land_temperature', 'top', top),
                                       ('skirt', 'piston.skirt_diameter', 'tol.skirt_minus', ai, 'tol.skirt_temperature', 'middle', mid), ('rubbing band', 'piston.band_diameter', 'tol.band_minus', ai, 'tol.skirt_temperature', 'middle', mid), ('rubbing band', 'piston.band_diameter', 'tol.band_minus', ai, 'tol.skirt_temperature', 'low', low)):
    D = v(d); c0, c1 = B - D, B + bp - D + v(minus); g = B * ai * (TL - T0) - D * a * (v(T) - T0)
    rows.append(dict(place=name, liner_at=where, diameter_mm=round(D, 2), cold_min_mm=round(c0, 2), cold_max_mm=round(c1, 2), liner_K=TL, piston_K=v(T), hot_min_mm=round(c0 + g, 2), hot_max_mm=round(c1 + g, 2), hot_min_sheets_of_paper=round((c0 + g) / SHEET, 0), sizes=kind(d), temperatures='published liner top, rest assumed'))
write('piston_in_liner.csv', rows); band = rows[-1]; D = v('piston.band_diameter'); seize = (B - D + B * ai * (low - T0)) / (D * ai) + T0
S['piston_in_liner'] = dict(band_cold_mm=[band['cold_min_mm'], band['cold_max_mm']], band_hot_low_mm=[band['hot_min_mm'], band['hot_max_mm']], seizes_when_skirt_is_hotter_than_liner_by_K=round(seize - low, 0), wear_left_on_band_mm=round(D - v('tol.band_minus') - v('tol.band_wear_limit'), 1),
    said=f"Cold, the bronze band has {band['cold_min_mm']:.1f} to {band['cold_max_mm']:.1f} mm of play across {B:.0f} mm. Hot, in the coolest part of the liner, {band['hot_min_mm']:.1f} mm is left at worst: about {band['hot_min_mm'] / SHEET:.0f} sheets of paper. The play is gone when the skirt is {seize - low:.0f} degrees hotter than the liner round it.")

# 2. compression space: what one shim is worth
A = math.pi / 4 * B * B; Vs = A * v('geometry.stroke'); eps = v('gas_exchange.compression_ratio'); Vc = Vs / (eps - 1); n = v('tol.compression_exponent')
meas = [13.40, 13.30, 13.50, 13.30, 13.40, 13.40, 13.50, 13.50, 13.50, 13.40, 13.40]   # MPa gauge, eleven cylinders at 100 % load: FD11 PDF 51
pc = sum(meas) / len(meas) * 10 + 1.005; f_ = ROOT / 'analysis/headline_cycle.json'
if not HOME and f_.exists(): r_ = json.loads(f_.read_text())[0]; pc = r_['pcomp'] if r_['load'] == 1 and abs(r_['rpm'] - v('rating.speed')) < .01 else pc          # another engine: its own computed compression pressure
bar_mm = n * pc * A / Vc; h = Vc / A; shim = v('tol.shim')
items = [('crank radius', 'tol.throw_radius', 1), ('rod between centres', 'tol.rod_length', 1), ('crosshead pin to rod seat', 'tol.pin_to_foot', 1), ('piston rod foot to crown rim', 'tol.piston_height', 1), ('shaft centre to jacket top', 'tol.frame_height', 1), ('jacket top to liner joint', 'tol.liner_joint', 1), ('joint to cover face', 'tol.cover_depth', 1), ('three bearing shells', 'tol.shells', 3)]
rows = [dict(link=t, plus_minus_mm=v(k), count=c, worst_mm=round(v(k) * c, 3), square_mm2=round(v(k) ** 2 * c, 4), worth_bar=round(v(k) * c * bar_mm, 2), kind=kind(k)) for t, k, c in items]; worst = sum(r['worst_mm'] for r in rows); likely = math.sqrt(sum(r['square_mm2'] for r in rows))
rows += [dict(link='all, worst way', plus_minus_mm=round(worst, 2), count='', worst_mm=round(worst, 2), square_mm2='', worth_bar=round(worst * bar_mm, 1), kind='computed'), dict(link='all, likely', plus_minus_mm=round(likely, 2), count='', worst_mm='', square_mm2=round(likely ** 2, 3), worth_bar=round(likely * bar_mm, 1), kind='computed'), dict(link='one shim', plus_minus_mm=shim, count=1, worst_mm=shim, square_mm2='', worth_bar=round(shim * bar_mm, 2), kind='computed')]
write('compression_space.csv', rows)
gas = pc * 1e5 * A * 1e-6; d1, d2, b2 = v('con_rod.shank_diameter'), v('piston.rod_diameter'), v('piston.rod_bore'); El = 206e9; sq = gas / El * (v('geometry.rod_length') / 1e3 / (math.pi / 4 * d1 ** 2 * 1e-6) + (v('heights.crosshead_to_crown') - v('piston.height')) / 1e3 / (math.pi / 4 * (d2 ** 2 - b2 ** 2) * 1e-6)) * 1e3
b = v('tol.measured_b'); bm = sum(b) / len(b); sb = math.sqrt(sum((q - bm) ** 2 for q in b) / (len(b) - 1)); spread = (max(meas) - min(meas)) * 10; S['compression_space'] = dict(compression_ratio=eps, equivalent_height_mm=round(h, 1), bar_per_mm=round(bar_mm, 2), shim_mm=shim, one_shim_bar=round(shim * bar_mm, 2), worst_mm=round(worst, 2), likely_mm=round(likely, 2), likely_bar=round(likely * bar_mm, 1), ratio_lost_per_mm=round((eps - 1) * 1 / h, 3), rods_shorten_mm=round(sq, 1),
    measured_gap_mean_mm=round(bm, 2), measured_gap_range_mm=round(max(b) - min(b), 2), measured_gap_three_sigma_mm=round(3 * sb, 2), measured_gap_source='FD11 PDF 62: crown below the liner edge at top centre, 11 cylinders, shim 0',
    measured_pressure_range_bar=round(spread, 1), gap_explains_bar=round((max(b) - min(b)) * bar_mm, 1), measured_pressure_source='FD11 PDF 51, engine 3928, 11 cylinders at 100 % load, read to 1 bar',
said=f"The space above the piston at the top is worth a flat gap of {h:.0f} mm. A shim of {shim:.2g} mm under the piston rod changes the compression pressure by {shim * bar_mm:.1f} bar. Our tolerances let the gap wander by {likely:.1f} mm either way." + (f" The yard that built the 11-cylinder engine did better: its gaps lay within {max(b) - min(b):.1f} mm, {3 * sb:.2f} either way at three sigma, and not one shim was needed. Those gaps explain {(max(b) - min(b)) * bar_mm:.0f} bar of the {spread:.0f} bar between its cylinders; the gauge was read to 1 bar and the valve closing was trimmed cylinder by cylinder." if HOME else ' There are no yard readings to hold this against: the engine has never been built.'))
if not HOME: S['compression_space'] = {k: x for k, x in S['compression_space'].items() if not k.startswith(('measured_', 'gap_explains'))}

# 3. piston rings: play in the groove and gap at the ends
rows = []
for name, k in (('two upper rings', 'upper'), ('two lower rings', 'lower')):
    a, b = v(f'tol.ring_groove_{k}_min'), v(f'tol.ring_groove_{k}_max') + v('tol.ring_height_minus'); w = v(f'tol.ring_play_worn_{k}')
    rows.append(dict(ring=name, play_new_min_mm=round(a, 2), play_new_max_mm=round(b, 2), worn_out_at_mm=round(w, 2), sheets_of_paper_new=int(a / SHEET + .5), sheets_of_paper_worn=round(w / SHEET), wear_left_mm=round(w - b, 2), kind='published'))
write('ring_in_groove.csv', rows); g0, bw = v('piston.ring_gap_hot'), v('tol.liner_bore_worn') - B; g1 = g0 + math.pi * bw
S['rings'] = dict(play_new_mm=[rows[0]['play_new_min_mm'], rows[0]['play_new_max_mm']], play_worn_mm=rows[0]['worn_out_at_mm'], gap_opens_mm_per_mm_of_bore_wear=round(math.pi, 2), liner_worn_out_at_mm=round(B + bw, 1), gap_new_mm=g0, gap_in_a_worn_out_liner_mm=round(g1, 0), gap_kind=kind('piston.ring_gap_hot'),
    said=f"A top ring has {rows[0]['play_new_min_mm']:.2f} to {rows[0]['play_new_max_mm']:.2f} mm of play in its groove, about {rows[0]['sheets_of_paper_new']} sheets of paper. At {rows[0]['worn_out_at_mm']:.2f} it is worn out: {rows[0]['wear_left_mm']:.2f} mm decide. The gap at its ends tells the wear of the liner {math.pi:.1f} times enlarged: a bore 1 mm wider opens every gap by {math.pi:.1f} mm, and through a scavenge port you can read that with a feeler. In a liner at its limit, {bw:.1f} mm over size, a gap that was {g0:.0f} mm when new is {g1:.0f}, plus what the ring itself has lost.")

# 4. bearings: why the shells are picked after measuring
j, hb, sp = v('tol.journal_minus'), v('tol.bearing_housing'), v('tol.shell_spread'); p0, p1 = v('bearing.clearance_main_min'), v('bearing.clearance_main_max'); w_, l_ = j + hb + sp, math.sqrt(j * j + hb * hb + sp * sp)
rows = [dict(bearing=t, plan_or_new_min_mm=round(v(a), 2), new_max_mm=round(v(b), 2), worn_out_at_mm=round(v(c), 2), measured_min_mm=v(m)[0] if HOME else '', measured_max_mm=v(m)[1] if HOME else '', sheets_of_paper_new=round((v(a) + v(b)) / 2 / SHEET)) for t, a, b, c, m in
        (('main bearing', 'bearing.clearance_main_min', 'bearing.clearance_main_max', 'tol.main_play_worn', 'tol.measured_main_play'), ('bottom end', 'tol.crankpin_play_min', 'tol.crankpin_play_max', 'tol.crankpin_play_worn', 'tol.measured_crankpin_play'), ('crosshead', 'tol.crosshead_play_min', 'tol.crosshead_play_max', 'tol.crosshead_play_worn', 'tol.measured_crosshead_play'))]
write('bearing_play.csv', rows); chain = [sum(r[k] for r in rows[1:]) for k in ('plan_or_new_min_mm', 'new_max_mm', 'worn_out_at_mm')]
S['bearings'] = dict(plan_band_mm=round(p1 - p0, 3), journal_mm=round(j, 3), housing_mm=round(hb, 3), shells_mm=round(sp, 3), worst_mm=round(w_, 2), likely_mm=round(l_, 2), two_bearings_under_the_piston_mm=[round(c, 1) for c in chain], **({'measured_main_mm': v('tol.measured_main_play'), 'measured_source': 'FD11 PDF 63, engine 3928'} if HOME else {}),
    said=f"The plan leaves the play of a main bearing {p1 - p0:.2g} mm of room, {p0:.2g} to {p1:.2g}. The journal may use up {j:.2g} of it alone, the bore that holds the shells about as much again. Together the sizes wander by {l_:.2f} mm, more than the room, so no fitter takes a shell from the shelf: he measures the play and then picks the shell that puts it right." + (f" The yard did: twelve bearings came out between {v('tol.measured_main_play')[0]:.2f} and {v('tol.measured_main_play')[1]:.2f}." if HOME else '') + f" Lift the piston of a still engine and it moves {chain[0]:.1f} to {chain[1]:.1f} mm, through the crosshead and the bottom end, before it begins to lift the crankshaft.")

# 5. tie rods: what a turn of the nut is worth
from cad.labels import thread
import re
T_ = json.loads((ROOT / 'analysis/tie_rods.json').read_text()); same = abs(T_['rod']['diameter_m'] * 1000 - v('tie_rod.diameter')) < .01 * v('tie_rod.diameter')
if same:
    q = {float(k): x for k, x in T_['tension'].items()}; ks = sorted(q); lo, mid_, hi = q[ks[0]], q[ks[1]], q[ks[-1]]; per = (hi['force_left_MN'] - lo['force_left_MN']) / (ks[-1] - ks[0]); lose = T_['joint']['preload_that_may_be_lost_pct'] / 100 * mid_['force_left_MN']; t9 = 1e6 / 9.81e3
    pitch = 6 * v('tie_rod.thread_diameter') / 140; ang = 360 / pitch
    rows = [dict(stretch_mm=round(k, 1), force_left_in_one_rod_MN=round(q[k]['force_left_MN'], 2), tonnes=round(q[k]['force_left_MN'] * t9), stress_MPa=round(q[k]['stress_MPa']), against_the_middle_percent=round(100 * (q[k]['force_left_MN'] / mid_['force_left_MN'] - 1), 1), kind='computed') for k in ks]; write('tie_rod_stretch.csv', rows)
    S['tie_rods'] = dict(stretch_mm=ks[1], stretch_allowed_mm=[ks[0], ks[-1]], force_MN=round(mid_['force_left_MN'], 2), tonnes_per_mm=round(per * t9), degrees_of_nut_per_mm=round(ang), preload_that_may_be_lost_pct=round(T_['joint']['preload_that_may_be_lost_pct'], 1), stretch_that_may_be_lost_mm=round(lose / per, 1), **({'measured_stretch_mm': v('tol.measured_tie_rod_stretch'), 'measured_source': 'FD11 PDF 63, engine 3928'} if HOME else {}), source='analysis/tie_rods.json',
        said=f"Each tie rod is pulled {ks[1]:.1f} mm longer and holds {mid_['force_left_MN'] * t9:,.0f} tonnes. One millimetre more or less, {ang:.0f} degrees of its nut, is worth {per * t9:.0f} tonnes. The frame joints it clamps begin to open under full gas load when {lose / per:.1f} mm of the stretch are gone." + (f" The manual allows 1 mm either way. The yard's rods measured {v('tol.measured_tie_rod_stretch')[0]:.2f} to {v('tol.measured_tie_rod_stretch')[1]:.2f} mm on the 11-cylinder engine, below the manual's range; the sheet does not say between which pressures." if HOME else ''))
else: print('tie rods: analysis/tie_rods.json belongs to another engine, run ./build.sh numbers first')
(OUT / 'stacks.json').write_text(json.dumps(S, indent=1) + '\n')
for k, s in S.items(): print(k + ':', s['said'])
