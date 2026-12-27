"""The shop test of the 11RT-flex96C as settings (what the crew chose) and results (what came out). Used by cycle_tune.py and cycle_validate.py."""
import csv
from pathlib import Path
import cycle

FILE = Path(__file__).resolve().parent.parent / 'validation/shoptest_11RTflex96C.csv'


def rows():
    out = []
    for r in csv.DictReader(FILE.open()):
        out.append({k: (float(v) if v and k not in ('run', 'condition', 'date', 'aux_blower', 'confidence', 'engine_no', 'page') else v or None) for k, v in r.items()})
    return out


def run(name): return next(r for r in rows() if r['run'] == name)


def mean(r, k): v = [r[k % i] for i in (1, 2, 3) if r[k % i] is not None]; return sum(v) / len(v)


def engine11(base=None):
    """The test engine: the 14-cylinder engine with 11 cylinders and its 3 turbochargers."""
    e = base or cycle.load_engine()
    a = cycle.get(e, 'turbo.turbine_area')
    kv = {'geometry.cylinders': 11, 'turbo.count': 3}
    if a: kv['turbo.turbine_area'] = a * 11 / cycle.get(e, 'geometry.cylinders')
    e = cycle.with_values(e, **kv)
    e['name'] = '11RT-flex96C'
    return e


def settings(r):
    """What the test bed set: load, speed, air and water temperature, timing, rail pressure, and what was cut out."""
    base = cycle.load_engine()
    return dict(load=r['power_kW'] / 62920, rpm=r['speed_rpm'], ambientT=mean(r, 'suction%d_C') + 273.15, ambientP=r['baro_hPa'] / 1000, coolerWaterT=r['water_in_C'] + 273.15,
                railPressure=r['rail_MPa'] * 10, injectionOffset=r['vit_deg'] + r['fqs_deg'] - cycle.table(cycle.get(base, 'combustion.timing_offset'), r['power_kW'] / 62920),
                turbosCutOut=1 if 'turbocharger' in r['condition'] else 0, cylindersCut=1 if 'cylinder' in r['condition'] else 0)


def measured(r):
    p0 = r['baro_hPa'] / 1000
    return dict(pmax=r['pmax_MPa_g'] * 10 + p0, pcomp=r['pcomp_MPa_g'] * 10 + p0, pscav=r['pscav_MPa_g'] * 10 + p0, bsfc=r['bsfc_42700_g_kWh'], tcRpm=mean(r, 'tc%d_rpm'), Tscav=r['receiver_C'] + 273.15,
                TexhBeforeTurbine=mean(r, 'before_turbine%d_C') + 273.15, TexhAfterTurbine=mean(r, 'after_turbine%d_C') + 273.15, TcompressorOut=mean(r, 'before_cooler%d_C') + 273.15)
