#!/usr/bin/env python3
"""Recompute the headline numbers from source and fail when one has drifted.
Reads analysis/checks.json: {"engine": NAME, "checks": [...]}. Each check:
  {"id": "...", "cmd": "python3 analysis/x.py", "reads": {"analysis/x.json": {"path.to.key": {"expect": 1.0, "tol_pct": 1, "min": 0, "max": 2, "says": "what this number is"}}}}
expect holds for the engine NAME only. min and max are what any engine must keep to work, so they still fail a new engine made with tools/variant.py.
A check marked home_only runs for this engine only, after the others: it compares words with the files the others have just written.
A command runs once, two at a time, from the repository root, and must finish in 420 s (on an idle laptop each takes well under a minute).
--write   recompute and show what moved; fails only when a script stops or a limit is broken.
--accept  recompute and store what comes out as the new expected values. Look at the difference in git before you keep it."""
import json, os, re, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
root = Path(__file__).resolve().parent.parent; os.chdir(root)
bad = []; broken = []; t00 = time.time(); ACCEPT = '--accept' in sys.argv; WRITE = '--write' in sys.argv or ACCEPT
def say(ok, text, stop=False):
    print(('ok    ' if ok else 'FAIL  ') + text, flush=True)
    if not ok: bad.append(text)
    if not ok and stop: broken.append(text.split('\n')[0])   # wrong for any engine: a script that stopped, or a limit that is broken
def dig(d, path):
    for k in path.split('.'): d = d[int(k)] if isinstance(d, list) else d[k]
    return d['v'] if isinstance(d, dict) and 'v' in d else d
def run(c):
    t0 = time.time()
    try:
        r = subprocess.run(c['cmd'], shell=True, capture_output=True, text=True, timeout=c.get('timeout', 420), env={**os.environ, 'OMP_NUM_THREADS': '1'})
        return c, r.returncode, (r.stdout + r.stderr)[-600:], time.time() - t0
    except subprocess.TimeoutExpired: return c, 124, 'took longer than its limit', time.time() - t0

book = json.loads(Path('analysis/checks.json').read_text()); checks = book['checks']
name = json.loads(Path(os.environ.get('ENGINE_JSON') or 'engine.json').read_text())['name']; HOME = name == book['engine']
if not HOME: print(f"This is {name}, not {book['engine']}. Its numbers are shown and held to the limits any engine must keep.\n")
later = [c for c in checks if c.get('home_only')]; checks = [c for c in checks if c not in later]   # these read what the others write, so they run last
with ThreadPoolExecutor(int(os.environ.get('CHECK_JOBS', '2'))) as ex:
    for c, code, tail, dt in ex.map(run, checks):
        say(code == 0, f"{c['id']}: {c['cmd']} ({dt:.0f} s)" + ('' if code == 0 else f'\n{tail}'), stop=True)
        if code: continue
        for f, keys in c.get('reads', {}).items():
            try: data = json.loads(Path(f).read_text())
            except Exception as e: say(False, f'{f}: {e}'); continue
            for k, w in keys.items():
                try: got = dig(data, k)
                except Exception: say(False, f'{f} has no {k}'); continue
                e = w.get('expect'); num = isinstance(got, (int, float)) and not isinstance(got, bool)
                if ACCEPT and e is not None:
                    w['expect'] = float(f'{got:.5g}') if num else got; print(f"set      {w['says']}: {w['expect']}" + ('' if w['expect'] == e else f' (was {e})')); e = w['expect']
                text = f"{got:.5g}" if num else str(got)
                if num and not w.get('min', got) <= got <= w.get('max', got):
                    say(False, f"   {w['says']}: {text}, outside {w.get('min', '-')} to {w.get('max', '-')}. {w.get('else', '')}", stop=True); continue
                if e is None or not HOME: say(True, f"   {w['says']}: {text}"); continue
                if not num: say(got == e, f"   {w['says']}: {text}" + ('' if got == e else f' (was {e})')); continue
                off = abs(got - e) / (abs(e) or 1) * 100
                say(off <= w['tol_pct'], f"   {w['says']}: {text}" + ('' if off <= w['tol_pct'] else f' (was {e:.5g}, moved {off:.1f}%, allowed {w["tol_pct"]}%)'))
for c in later:
    if HOME: c, code, tail, dt = run(c); say(code == 0, f"{c['id']}: {c['cmd']} ({dt:.0f} s)" + ('' if code == 0 else f'\n{tail}'))
if ACCEPT: Path('analysis/checks.json').write_text(json.dumps(book, indent=1, ensure_ascii=False) + '\n')

if WRITE and broken:
    print('\nThis engine does not stand up. Turn the dials of tools/variant.py until these are gone:\n  ' + '\n  '.join(broken)); sys.exit(1)
if WRITE:
    print(f'\n{len(bad)} numbers moved from the committed engine; see the FAIL lines above.' if bad else '\nNothing moved.')
    sys.exit(0)

# Every file agrees with every other about the same number, and the deliverables are really there.
eng = json.loads(Path(os.environ.get('ENGINE_JSON') or 'engine.json').read_text()); src = json.loads(Path('refs/sources.json').read_text())
KINDS = {'published', 'measured', 'computed', 'assumed'}
def walk(d, p=''):
    for k, v in d.items():
        if isinstance(v, dict) and 'v' in v: yield p + k, v
        elif isinstance(v, dict): yield from walk(v, p + k + '.')
n = 0
for k, v in walk(eng):
    n += 1
    if v.get('kind') not in KINDS or not v.get('src'): say(False, f'engine.json {k} does not say where it comes from')
ref = eng.get('_ref', {})
for k, v in ref.items():
    if eng['geometry'][k]['v'] != v: say(False, f"engine.json: {k} was changed by hand from {v} to {eng['geometry'][k]['v']}, so every number that depends on it is stale. Run tools/variant.py --{k} {eng['geometry'][k]['v']} instead.")
say(True, f'engine.json: {n} numbers, each with a kind and a source')
for f in ('frontier.jsonl',):
    if not Path(f).exists(): say(False, f'{f} is missing'); continue
    rows = []
    for i, l in enumerate(Path(f).read_text().splitlines(), 1):
        if l.strip():
            try: rows.append(json.loads(l))
            except ValueError as e: say(False, f'{f} line {i} is not JSON: {e}')
    say(bool(rows), f'{f}: {len(rows)} rows read')
sys.path.insert(0, 'tools'); import numbers_in_prose as np_
nn, stale = np_.scan() if HOME else (0, [])
for x in stale: say(False, x)
if HOME: say(True, f'{nn} numbers in prose match their source files' if not stale else f'{nn} numbers in prose read')
page = Path('page/index.html')
if page.exists():
    t = page.read_text(errors='replace'); mb = page.stat().st_size / 2**20
    say(mb < 7, f'page/index.html is {mb:.2f} MB (limit 7)')
    ext = re.findall(r'<(?:script|link|img|iframe|source|video|audio)[^>]+(?:src|href)=["\']?(https?:[^"\' >]+)', t)
    say(not ext, 'page/index.html loads nothing from the network' + (f': {ext[:3]}' if ext else ''))
else: say(False, 'page/index.html is missing')
for f in 'README.md parts.csv build.json edge.md faults.md cad drawings validation tolerances'.split():
    if not Path(f).exists(): say(False, f'{f} is missing')
print(f'\n{"FAILED: " + str(len(bad)) + " checks" if bad else "All checks passed"} in {time.time() - t00:.0f} s'); sys.exit(bool(bad))
