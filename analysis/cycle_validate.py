#!/usr/bin/env python3
"""Compare the cycle with everything published or measured that we could find. Writes validation/summary.json and validation/results.csv.

  python3 analysis/cycle_validate.py

Tuned: four numbers, all on the 100 % column of one test sheet (analysis/cycle_tune.py). Rows made from those four readings carry
tuned = true and are not evidence. Everything else is a prediction. No row is left out because it looks bad."""
import csv, json, re, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
import cycle, shoptest

V = cycle.ROOT / 'validation'
TUNED = 'the 100 % load column of one shop test: 11RT-flex96C, engine 3928, 5 July 2007 (FD11 PDF 50). Four numbers: compression ratio, injection start, turbine area, factor on the wall film coefficient. The compressor efficiency and speed factors come from the same column.'
rows, air, asked = [], [], []        # air, asked: how far off the governor's two readings are, see governor_band()


def add(what, load, model, published, unit, source, engine, tuned=False, error=None):
    """Percent of the published value; for a temperature the difference in K, because percent of a temperature means nothing."""
    r = dict(what=what, engine=engine, load=load, model=round(model, 4), published=round(published, 4), unit=unit, tuned=tuned, source=source)
    if unit in ('C', 'K'): r['miss_K'] = round(model - published, 1)
    elif unit in ('deg', '% of fuel', 'points'): r['miss'] = round(model - published, 2)
    else: r['miss_pct'] = round(100 * (model / published - 1), 1)
    if error: r['reading_error'] = error
    rows.append(r)


QUANT = [('firing pressure', 'pmax', 'bar abs'), ('compression pressure', 'pcomp', 'bar abs'), ('scavenge pressure', 'pscav', 'bar abs'), ('fuel rate at 42.7 MJ/kg', 'bsfc', 'g/kWh'), ('turbocharger speed', 'tcRpm', 'rpm'),
         ('exhaust before turbine', 'TexhBeforeTurbine', 'K'), ('exhaust after turbine', 'TexhAfterTurbine', 'K'), ('compressor outlet', 'TcompressorOut', 'K'), ('scavenge air', 'Tscav', 'K')]
NAME = {k: (n, u) for n, k, u in QUANT}


def shop():
    e = shoptest.engine11()
    for r in shoptest.rows():
        q, m = cycle.solve(e, trace=False, **shoptest.settings(r)), shoptest.measured(r); against_the_governor(e, r, q)
        for name, k, u in QUANT:
            if m[k] is None: continue
            tuned = r['run'] == 'R100' and k in ('pmax', 'pcomp', 'pscav', 'bsfc', 'tcRpm', 'TcompressorOut')
            add(name, r['load_pct'], q[k], m[k], u, f"FD11 PDF {int(r['page']) + 1}, engine {r['engine_no']}" + ('' if r['condition'] in ('normal', None) else f", {r['condition']}"), '11RT-flex96C' + ('' if r['condition'] in ('normal', None) else f" ({r['condition']})"), tuned)
    for r in csv.DictReader((V / 'emissiontest_11RTflex96C.csv').open()):                               # exhaust flow, from the carbon balance of the emission test
        r = {k: float(v) if k not in ('low_nox_mode', 'date') else v for k, v in r.items()}
        q = cycle.solve(e, r['load_pct'] / 100, rpm=r['speed_rpm'], ambientT=r['intake_C'] + 273.15, ambientP=r['ambient_kPa'] / 100, coolerWaterT=r['intake_C'] + 273.15 if r['after_cooler_C'] > r['intake_C'] + 2 else r['after_cooler_C'] + 271, trace=False)
        if r['low_nox_mode'] == 'off':
            add('exhaust gas flow', r['load_pct'], q['exhaustFlow'], r['exhaust_kg_h'] / 3600, 'kg/s', 'FD11 PDF 82, engine 3925, carbon balance', '11RT-flex96C')
            add('scavenge pressure', r['load_pct'], q['pscav'], (r['pscav_kPa_g'] + r['ambient_kPa']) / 100, 'bar abs', 'FD11 PDF 82, engine 3925, another day and engine', '11RT-flex96C, sister engine')
            air.append((r['load_pct'], r['pscav_kPa_g'] / 100 / (q['pscav'] - r['ambient_kPa'] / 100), 'engine 3925, another day'))


def against_the_governor(e, r, q):
    """One run of the shop test: the fuel asked for, measured over computed, and the air pressure that would put our fuel as far below the governor's scavenge limit as
    the engine's own fuel was. So a run that needed more fuel than we say counts for less air. The command is turned into heat with the fuel of the day; the two runs
    with something cut print none, and take the 42.2 MJ/kg of the same engine's other runs in the same week. Full load is 88 % command (FD11 PDF 62)."""
    if 'full' not in globals(): globals()['full'] = cycle.solve(e, 1.0, trace=False)['fuelPerCycle']
    S = cycle.Design(e).v['scavenge_limit']; g, ours = r['pscav_MPa_g'] * 10, q['pscav'] - r['baro_hPa'] / 1000
    want, have = q['fuelPerCycle'] / full, r['fuel_command_pct'] / 88 * (r['fuel_lcv_kJ_kg'] or 42200) / 42700
    asked.append((r['load_pct'], have / want, r['condition'], 100 * have / cycle.table(S, g), 100 * want / cycle.table(S, ours)))
    x = (want * cycle.table(S, g) / have - S[1][0]) / (S[1][1] - S[1][0]) * S[0][1] / ours
    if r['load_pct'] >= 50 and 'turbocharger' not in r['condition'] and r['run'] != 'R100': air.append((r['load_pct'], x, f"engine {r['engine_no']}, {r['condition']}"))   # at 25 % the limit is out of reach; R100 was tuned


def governor_band():
    """How wrong our air is where the governor looks at it: lowest, middle and highest by load, for governor.air_band and governor.fuel_band in engine.json."""
    for r in rows:
        if r['engine'] == 'Sulzer 11RTA96C, 1997' and r['what'] == 'scavenge pressure': air.append((r['load'], (r['published'] - 1) / (r['model'] - 1), 'the 11RTA96C of 1997'))
    near = lambda l: min((50, 75, 85, 100), key=lambda b: abs(b - l)); T = [[.5, .75, .85, 1.0], [], [], []]
    for b in (50, 75, 85, 100):
        v = [x for l, x, _ in air if l >= 50 and near(l) == b]
        for c, x in zip(T[1:], (min(v), float(np.median(v)), max(v))): c.append(round(x, 2))
    f = [x for l, x, w, *_ in asked if l >= 50 and 'turbocharger' not in w]; F = [round(max(f), 2), round(float(np.median(f)), 2), round(min(f), 2)]
    e = cycle.load_engine(); same = cycle.get(e, 'governor.air_band') == T and cycle.get(e, 'governor.fuel_band') == F
    print('governor bands ' + ('agree with engine.json' if same else f'DIFFER from engine.json: set governor.air_band {json.dumps(T)}, governor.fuel_band {json.dumps(F)} with tools/param.py'))
    cut = {}
    for n in (1, 2, 3):
        r = cycle.governed(e, 1.0, cylindersCut=n, trace=False); lo, hi = (r['band'] or dict(rpm=[r['rpm']] * 2))['rpm']; mw = (r['band'] or dict(power=[r['power']] * 2))['power']
        cut[str(n)] = dict(rpm=round(r['rpm'], 1), lowest_rpm=round(lo, 1), highest_rpm=round(hi, 1), MW=round(r['power'] / 1e3, 1), lowest_MW=round(mw[0] / 1e3, 1), highest_MW=round(mw[1] / 1e3, 1))
    test = next(v for v in asked if 'cylinder' in v[2])
    show = lambda o: [dict(load=l, over_ours=round(x, 3), which=w) for l, x, w, *_ in sorted(o)]
    return dict(what='Scavenge pressure (gauge) and fuel asked for, measured over computed, as the governor sees them. Where the fuel command was printed, a run that asked more than ours counts for less air.', air_band=T, fuel_band=F, full_ahead_with_cylinders_cut=cut,
                share_of_the_allowed_fuel_used_with_one_of_eleven_cut=dict(measured=round(test[3], 1), ours=round(test[4], 1)), air=show(air), fuel=show(asked))


def curve():
    e = cycle.load_engine()
    for r in csv.DictReader(l for l in (V / 'pmax_curve_OPS11.csv').open() if l[0] != '#'):
        l = float(r['load_pct']); q = cycle.solve(e, l / 100, trace=False)
        add('firing pressure', l, q['pmax'], float(r['pmax_bar_gauge']) + 1, 'bar abs', 'OPS11 printed p. 31, curve, +/-0.3 bar', '14RT-flex96C against the RT-flex96C curve')
    q = cycle.solve(e, 1.0, trace=False)
    add('fuel rate at 42.7 MJ/kg', 100, q['bsfc'], 171, 'g/kWh', 'RTA14, guarantee point at 5,720 kW a cylinder, tolerance +5 %', '14RT-flex96C')
    add('injection start', 100, q['injectionStart'], .6, 'deg', 'FD11 PDF 79, static injection timing in the NOx file, engine 3925', '11RT-flex96C')
    add('injection start', 100, q['injectionStart'], .5, 'deg', 'FD11 PDF 62, setting table, injection begin standard value, engine 3928; tuned from the firing pressure before this page was read', '11RT-flex96C')


# name: file, cylinders, bore, stroke, kW, rpm, rated firing pressure, turbochargers, crank radius over rod, source, camshaft engine or not
BRANDS = {'MAN B&W 7K98MC': ('trial_7K98MC.csv', 7, .98, 2.66, 40100, 94, 140, 3, .413, 'GUAN2015 fig 3, shop trial', True),
          'MAN B&W 12K98ME-C': ('trial_12K98MEC.csv', 12, .98, 2.40, 68500, 104, 145, 4, .42, 'GUAN2014 fig 9, shop trial', False),
          'Sulzer 11RTA96C, 1997': ('trial_11RTA96C_1997.csv', 11, .96, 2.5, 54340, 90, 144, 4, .434, 'WNSD1997 fig 58, shop trial, heating value and ambient not printed', True)}
# tried after everything above was written, for analysis/README.md. Kept apart so that cycle_sensitivity.py still speaks of the engines it was run on. Rod ratio not known: ours
LATER = {'MAN B&W 6S60ME-C8.5': ('sheet_6S60ME-C8.csv', 6, .60, 2.40, 9930, 90.4, 162, 1, .434, 'HOSSEINI2026 figs 2 to 6, shop test, fuel correction and ambient not stated', False)}
LOOK = {'pmax_bar': 'pmax', 'pcomp_bar': 'pcomp', 'pscav_bar': 'pscav', 'pexh_bar': 'pexh', 'pscav_bar_gauge': 'pscav', 'bsfc_g_kWh': 'bsfc', 'tc_rpm': 'tcRpm', 'T_before_turbine_K': 'TexhBeforeTurbine', 'T_after_turbine_K': 'TexhAfterTurbine', 'T_before_turbine_C': 'TexhBeforeTurbine', 'T_after_turbine_C': 'TexhAfterTurbine', 'T_scav_K': 'Tscav', 'T_compressor_out_K': 'TcompressorOut'}


def brand_engine(name, base=None):
    """Our engine with another engine's bore, stroke, rod ratio, cylinder and turbocharger count, speed, power and rated firing pressure. Nothing else."""
    _, ncyl, bore, stroke, kw, rpm, pmax, ntc, ratio, _, cam = {**BRANDS, **LATER}[name]
    more = {'gas_exchange.valve_drive': 'cam', 'gas_exchange.valve_close': -84.0} if cam else {}
    e = cycle.rated(cycle.with_values(base or cycle.load_engine(), **{'geometry.bore': bore, 'geometry.stroke': stroke, 'geometry.cylinders': ncyl, 'geometry.rod_length': stroke / 2 / ratio, 'rating.power_per_cylinder': kw / ncyl, 'rating.speed': rpm, 'rating.pmax_full': pmax,
                              'turbo.count': ntc, 'liner.port_height': 57.6 * stroke, 'liner.port_drop': 0, 'valve.disc_diameter': 515 * bore / .96, 'gas_exchange.valve_lift': .118 * bore / .96, **more}))
    e['name'] = name
    return e


def brand_rows(name):
    """[(load percent, {result name: measured value})]"""
    out = []
    for r in csv.DictReader(l for l in (V / {**BRANDS, **LATER}[name][0]).open() if l[0] != '#'):
        out.append((float(r['load_pct']), {k: float(r[c]) + (1.0 if c.endswith('gauge') else 273.15 if c.endswith('_C') else 0) for c, k in LOOK.items() if r.get(c)}))
    return out


def brand(name):
    e = brand_engine(name)
    for l, m in brand_rows(name):
        q = cycle.solve(e, l / 100, trace=False)
        for k, v in m.items():
            n, u = NAME.get(k, ('exhaust receiver pressure', 'bar abs'))
            add(n, l, q[k], v, u, {**BRANDS, **LATER}[name][9], name, tuned=k == 'pmax' and l == 100)


def turbocharger_sheet():
    """The running line of a sister engine on its own compressor map: flow, margin to surge at the same pressure ratio, efficiency."""
    rs = [r for r in csv.DictReader(l for l in (V / 'compressor_map_FD11.csv').open() if l[0] != '#')]; sl = [(float(r['pressure_ratio']), float(r['flow_m3s'])) for r in rs if r['kind'] == 'surge']
    e = shoptest.engine11(); src = 'FD11 PDF 65, turbocharger sheet of engine 3925'; name = '11RT-flex96C, sister engine'
    for r in rs:
        if r['kind'] != 'running': continue
        l, v, pr = float(r['load_pct']), float(r['flow_m3s']), float(r['pressure_ratio']); (a, fa), (b, fb) = next((x, y) for x, y in zip(sl, sl[1:]) if x[0] <= pr <= y[0]); surge = fa + (fb - fa) * (pr - a) / (b - a)
        q = cycle.solve(e, l / 100, ambientT=305.3, ambientP=1.0, coolerWaterT=305.3, trace=False); flow = q['airFlow'] / 3 * 287 * 305.3 / (1e5 - 670) * (293.15 / 305.3) ** .5
        add('compressor flow, one of three, at 20 C', l, flow, v, 'm3/s', src + '. The carbon balance of the same engine gives about 10 % less', name)
        add('margin to surge at the same pressure ratio', l, 100 * q['surgeMarginAtPressure'], 100 * (v / surge - 1), 'points', src + (', prints 19.4' if l == 100 else ''), name)
        if r['efficiency_pct']: add('compressor efficiency', l, 100 * q['compressorEfficiency'], float(r['efficiency_pct']), 'points', src, name)


def cut_fuel():
    """No fuel was measured with something cut out, only the governor's fuel command. Eight runs print both; one straight line through them gives grams a stroke within 2 %."""
    R = shoptest.rows(); have = [r for r in R if r['fuel_kg_h'] and r['fuel_command_pct']]; b, a = np.polyfit([r['fuel_command_pct'] for r in have], [r['fuel_kg_h'] * r['fuel_lcv_kJ_kg'] / 42700 / r['speed_rpm'] / 60 / 11 * 1000 for r in have], 1); g = lambda r: a + b * r['fuel_command_pct']
    e = shoptest.engine11(); src = 'FD11 PDF 54, fuel command turned into fuel with the line through eight runs that print both, within 2 %'
    for name in ('R50C', 'R66T'):
        r = shoptest.run(name); q = cycle.solve(e, trace=False, **shoptest.settings(r)); add('fuel in a stroke of a live cylinder', r['load_pct'], q['fuelPerCycle'] * 1000, g(r), 'g', src, f"11RT-flex96C ({r['condition']})")
    r, whole = shoptest.run('R50C'), shoptest.run('R50'); s = shoptest.settings(r); x, y = (cycle.solve(e, trace=False, **{**s, 'cylindersCut': n})['fuelPerCycle'] for n in (1, 0))
    add('extra fuel in each live cylinder with one of eleven cut', 50, 100 * (x / y - 1), 100 * (g(r) / g(whole) - 1), 'points', src + '; the two tests are eleven months and one engine apart', '11RT-flex96C (cylinder 7 cut out)')


def turbocharger_out():
    """The maker's limits with a turbocharger out: scavenge pressure, turbocharger speed and firing pressure must not pass their normal values. At which load does the model reach the first of them?"""
    A = cycle.get(cycle.load_engine(), 'turbo.turbine_area')
    for ncyl, ntc, p in ((11, 3, 66), (8, 2, 50)):
        e = cycle.with_values(cycle.load_engine(), **{'geometry.cylinders': ncyl, 'turbo.count': ntc, 'turbo.turbine_area': A * ncyl / 14}); d = cycle.Design(e); full = cycle.solve(e, 1.0, d=d, trace=False); lo, hi = .3, .8
        for _ in range(9):
            m = (lo + hi) / 2; q = cycle.solve(e, m, turbosCutOut=1, d=d, trace=False)
            if not q['settled'] or any(q[k] > full[k] for k in ('pmax', 'pscav', 'tcRpm')): hi = m
            else: lo = m
        add(f'highest load with 1 of {ntc} turbochargers out', 100, 100 * lo, p, '% load', 'OPS11 sheet 0590-1 (PDF 110), "about", guidance value', f'{ncyl}RT-flex96C')


def balance():
    """12RTA96C, 68,640 kW, 171 g/kWh, ISO: shares of the fuel, from the maker's paper on waste heat recovery."""
    e = cycle.with_values(cycle.load_engine(), **{'geometry.cylinders': 12, 'turbo.count': 3, 'turbo.turbine_area': cycle.get(cycle.load_engine(), 'turbo.turbine_area') * 12 / 14})
    q = cycle.solve(e, 1.0, trace=False); h = q['heat']; f = h['fuel'] / 100
    src = 'WHR2004, heat balance of the 12RTA96C at 68,640 kW, 171 g/kWh'
    for what, m, p in (('shaft power', h['brake'], 49.3), ('exhaust gas', h['exhaust'], 25.4), ('scavenge air cooler', h['cooler'], 14.1), ('jacket water, oil and radiation together', h['cover'] + h['liner'] + h['crown'] + h['friction'], 11.2)):
        add('heat balance: ' + what, 100, m / f, p, '% of fuel', src, '12RTA96C')
    return {k: round(v / f, 2) for k, v in h.items()}


def metal():
    """Heat into crown and liner by the maker's measured metal temperatures (analysis/cycle_heat_split.py writes the file). The cover is left out: its figure is a remainder."""
    f = V / 'heat_split.json'
    if not f.exists(): return
    for k, n in (('crown', 'heat into the piston crown'), ('liner', 'heat into the liner')):
        p = json.loads(f.read_text())['parts'][k]; add(n, 100, p['model_kW'], p['kW'][1], 'kW a cylinder', f"WNSD1997 fig 62, metal temperatures turned into heat by analysis/cycle_heat_split.py, band {p['kW'][0]} to {p['kW'][2]}", 'Sulzer 11RTA96C, 1997')


def misses_by_name():
    """Every miss under a name that prose can point at: miss.ENGINE.WHAT.LOAD, small letters, anything else an underscore (tools/numbers_in_prose.py)."""
    out, name = {}, lambda s: re.sub('[^a-z0-9]+', '_', s.lower()).strip('_')
    for r in rows: out.setdefault(name(r['engine']), {}).setdefault(name(r['what']), {}).setdefault(f"{r['load']:.0f}", round(100 * (r['model'] / r['published'] - 1) if 'miss_pct' in r else r['model'] - r['published'], 3))
    return out


if __name__ == '__main__':
    shop(); curve(); turbocharger_sheet(); turbocharger_out(); cut_fuel()
    for name in (*BRANDS, *LATER): brand(name)
    metal(); heat = balance(); band = governor_band()
    pct = [r for r in rows if 'miss_pct' in r and not r['tuned']]
    big = sorted((r for r in pct if abs(r['miss_pct']) > 10), key=lambda r: -abs(r['miss_pct']))
    hot = sorted((r for r in rows if 'miss_K' in r and abs(r['miss_K']) > 30), key=lambda r: -abs(r['miss_K']))
    off = [r for r in rows if r['unit'] == '% of fuel' and abs(r['miss']) > 2]; points = [r for r in rows if r['unit'] == 'points' and abs(r['miss']) > 3]
    fuel = [r for r in pct if r['what'].startswith('fuel rate')]
    for r in fuel: r['constant_171_miss_pct'] = round(100 * (171 / r['published'] - 1), 1)
    worst = max(fuel, key=lambda r: abs(r['miss_pct'])); flat = max(fuel, key=lambda r: abs(r['constant_171_miss_pct'])); rms = lambda x: round((sum(v * v for v in x) / len(x)) ** .5, 2)
    pick = lambda name: [r for r in fuel if name in r['engine']]; at = lambda r: f"{r['engine']}, {r['load']:.0f} %"
    both = {g: dict(readings=len(rs), model_rms=rms([r['miss_pct'] for r in rs]), constant_rms=rms([r['constant_171_miss_pct'] for r in rs]), model_worst=max((r['miss_pct'] for r in rs), key=abs), constant_worst=max((r['constant_171_miss_pct'] for r in rs), key=abs))
            for g, rs in (('all', fuel), ('maker, 11RT-flex96C shop test', pick('11RT-flex')), ('maker, 11RTA96C of 1997', pick('RTA96C')), ('MAN', pick('K98')), ('MAN 6S60ME-C8.5, tried last', pick('6S60')))}
    other = [f"{at(r)}: {r['what']}, {r['model']:.1f} against {r['published']:.1f} %" for r in points]
    out = dict(tuned_on=TUNED, predicted_rows=len([r for r in rows if not r['tuned']]), misses_over_10_percent=[f"{at(r)}: {r['what']} {r['miss_pct']:+.1f} %" for r in big],
               temperature_misses_over_30_K=[f"{at(r)}: {r['what']} {r['miss_K']:+.0f} K" for r in hot], heat_balance_misses=[f"{at(r)}: {r['what']} {r['model']:.1f} against {r['published']} % of fuel" for r in off],
               other_misses_in_points=other,
               fuel_against_a_constant=dict(what='A constant 171 g/kWh with no model at all, on the same untuned readings. It also passes the registered 5 % on the maker\'s own engines.', groups=both),
               registered_prediction=dict(words='Fuel consumption lands within 5 % of the published curve. Scavenging and turbocharger match cause most of the error.', worst_fuel_miss=f"{at(worst)}: {worst['miss_pct']:+.1f} %", worst_miss_of_the_constant=f"{at(flat)}: {flat['constant_171_miss_pct']:+.1f} %"),
               heat_balance_percent_of_fuel=heat, governor_band=band, miss=misses_by_name(), rows=rows)
    split = json.loads((V / 'heat_split.json').read_text()) if (V / 'heat_split.json').exists() else None
    if (V / 'sensitivity.json').exists():
        S = json.loads((V / 'sensitivity.json').read_text()); t = S['measured_put_in_place']['rms_percent']['scavenge_pressure_right']
        out['registered_prediction']['first_half'] = 'holds'
        late = [r for r in fuel if r['engine'] in LATER]; far = [r for r in fuel if abs(r['miss_pct']) > 5]; early = max((r for r in fuel if r['engine'] not in LATER), key=lambda r: abs(r['miss_pct']))
        out['registered_prediction']['first_half_elsewhere'] = f"On the engine it speaks of, and on three others, it holds: the worst reading is {early['miss_pct']:+.1f} %. A fifth engine was tried last, a MAN 6S60ME-C8.5 from its own test sheet: {len(late)} readings, {len([r for r in late if r in far])} of them outside, {max(late, key=lambda r: abs(r['miss_pct']))['miss_pct']:+.1f} % at {max(late, key=lambda r: abs(r['miss_pct']))['load']:.0f} % load."
        if split:
            f = split['fuel_if_used']; out['registered_prediction']['first_half_holds_only_because'] = f"This holds only because one number was tuned on fuel. With the heat that the metal's own temperatures ask for, and nothing tuned on fuel, full load burns {f['full_load_fuel']} g/kWh against {f['measured']} measured, and the worst of {f['readings']} readings is {f['worst'][2]:+.1f} %."
        out['registered_prediction']['second_half'] = f"fails: with the measured scavenge pressure put in place of the model's, the fuel error goes from {t['rms_before']} to {t['rms_after']} % rms on {t['readings']} readings"
        if 'one_at_a_time' in S:
            o = S['one_at_a_time']; out['registered_prediction']['what_moves_the_fuel_rms_percent'] = o['moves_fuel_rms_by_part']; w = o['wall_percent_of_fuel']
            out['wall_loss'] = dict(percent_of_fuel_at_full_load=w['used'], lowest=w['lowest'][0], highest=w['highest'][0], lowest_from=' '.join(w['lowest'][1:]), highest_from=' '.join(w['highest'][1:]),
                                    what='Heat into cover, liner and piston. The film factor is a closing number: it is tuned on the fuel reading, so an error elsewhere ends up in it. The band is what it becomes when one uncertain number at a time is moved to the end of its range and the engine is tuned again (validation/sensitivity.json).',
                                    against_the_maker=f"wall {heat['cover'] + heat['liner'] + heat['crown']:.1f} + friction into the oil {heat['friction']:.1f} = {heat['cover'] + heat['liner'] + heat['crown'] + heat['friction']:.1f} % of the fuel; the maker prints 11.2 for water, oil and radiation. " + (f"Set from measured metal temperatures instead of fuel (validation/heat_split.json) the walls take {split['wall_percent_of_fuel'][0]} to {split['wall_percent_of_fuel'][2]} %: the crown {split['parts']['crown']['over_the_model'][1]} times what the cycle gives it, the liner {split['parts']['liner']['over_the_model'][1]}." if split else ''))
    old = json.loads((V / 'summary.json').read_text()) if (V / 'summary.json').exists() else {}
    out = {**{k: v for k, v in old.items() if k not in out}, **out}
    body = ',\n '.join(json.dumps(r, ensure_ascii=False) for r in rows); head = {k: v for k, v in out.items() if k not in ('rows', 'miss')}; named = ',\n  '.join(json.dumps(k) + ': ' + json.dumps(v) for k, v in out['miss'].items())
    (V / 'summary.json').write_text(json.dumps(head, ensure_ascii=False, indent=1)[:-2] + ',\n "miss": {\n  ' + named + '},\n "rows": [\n ' + body + '\n]}\n')
    with (V / 'results.csv').open('w') as f:
        w = csv.writer(f); w.writerow(['engine', 'what', 'load_pct', 'model', 'published', 'unit', 'miss_pct', 'miss_absolute', 'constant_171_miss_pct', 'tuned', 'source'])
        for r in rows: w.writerow([r['engine'], r['what'], r['load'], r['model'], r['published'], r['unit'], r.get('miss_pct', ''), r.get('miss_K', r.get('miss', '')), r.get('constant_171_miss_pct', ''), r['tuned'], r['source']])
    for eng in dict.fromkeys(r['engine'] for r in rows):
        print('\n' + eng)
        for w in dict.fromkeys(r['what'] for r in rows if r['engine'] == eng):
            print(f'  {w[:44]:44s}', '  '.join(f"{r['load']:.0f}%: {r['model']:.4g}/{r['published']:.4g} ({r.get('miss_pct', r.get('miss_K', r.get('miss'))):+g}{'%' if 'miss_pct' in r else ''}{' T' if r['tuned'] else ''})" for r in rows if r['engine'] == eng and r['what'] == w))
    print(f"\n{len(rows)} rows. Worst fuel miss {out['registered_prediction']['worst_fuel_miss']}. Over 10 %:"); print('\n'.join('  ' + b for b in out['misses_over_10_percent']))
