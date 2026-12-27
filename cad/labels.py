"""How a size is written down for the engine in hand. A number typed in a text or on a drawing is a size on the 960 bore; it passes through here, so that no label stays behind when tools/variant.py makes another engine."""
import json, os, re
from pathlib import Path
ENGINE = Path(os.environ.get('ENGINE_JSON') or Path(__file__).resolve().parent.parent / 'engine.json')
E = json.loads(ENGINE.read_text()); _g = lambda k: E['geometry'][k]['v']
NAME, N = E['name'], int(_g('cylinders')); u = _g('bore') / .96; HOME = '14RT-flex96C'
AS_BUILT = NAME == HOME and abs(u - 1) < 1e-9 and abs(_g('stroke') - 2.5) < 1e-9
STD = [6, 8, 10, 12, 14, 16, 18, 20, 22, 24, 27, 30, 33, 36, 39, 42, 45, 48, 52, 56, 60, 64, 68, 72, 76, 80, 85, 90, 100, 110, 125, 140, 160]

def mm(v):
    """A length."""
    x = v * u; return f'{v:g}' if AS_BUILT else f'{x:.0f}' if x >= 100 else f'{x:.1f}'
def tol(v):
    """A tolerance or a small clearance: follows the bore, two figures."""
    return f'{v}' if AS_BUILT else f'{float(f"{v * u:.2g}"):g}'
def thread(d, pitch=None):
    """The maker's thread as built. On another engine the nearest standard thread, with the size the solid has."""
    if AS_BUILT or abs(u - 1) < 1e-9: return f'M{d}' + (f'x{pitch}' if pitch else '')
    x = d * u; return f'M{min(STD, key=lambda s: abs(s - x))} (solid {x:.1f})'
def text(t):
    """[25] in a text is a length on the 960 and M64x6 a thread of it. Both come out for this engine; everything else stays as written."""
    def num(m):
        s = m.group(1)
        if AS_BUILT: return s
        x = float(s.replace(',', '')); return f'{x * u:,.0f}' if x >= 100 else tol(x) if x < 5 else mm(x)
    if not AS_BUILT: t = re.sub(r'\bM(\d+)(?:x(\d+))?\b(?! \(solid)', lambda m: thread(int(m.group(1)), m.group(2)), t)
    return re.sub(r'\[([\d.,]+)\]', num, t)
def stretch(between_nuts=None):
    """Tie rod, 100 to 1000 bar on the jack (MM2014 1903-1: 15.5 to 17.5 mm). Same stress, so it follows the length between the nuts; without a length, the rule in engine.json's own number is used."""
    k = (between_nuts / 8890) if between_nuts else u; return f'{16.5 * k - k:.1f} to {16.5 * k + k:.1f}'
