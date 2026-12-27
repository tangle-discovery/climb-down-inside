#!/usr/bin/env python3
"""Numbers in prose that cannot go stale. In any .md file write
    <!--n engine.json geometry.bore *1000 .0f-->960<!--/n-->
that is: file, key, optional *factor, format. GitHub shows only the 960.
  tools/numbers_in_prose.py          fail and list every tagged number that no longer matches its source
  tools/numbers_in_prose.py --write  put the current values in"""
import json, re, sys
from pathlib import Path
root = Path(__file__).resolve().parent.parent
TAG = re.compile(r'<!--n (\S+) (\S+)(?: \*(\S+))? (\S+?)-->(.*?)<!--/n-->')
cache = {}
def value(f, key):
    d = cache.setdefault(f, json.loads((root / f).read_text()))
    for k in key.split('.'): d = d[int(k)] if isinstance(d, list) else d[k]
    return d['v'] if isinstance(d, dict) and 'v' in d else d
def scan(write=False):
    stale, n = [], 0
    for p in sorted(root.rglob('*.md')):
        if any(x in p.parts for x in ('node_modules', '.venv', '.web')): continue
        t = p.read_text(errors='replace')
        def sub(m):
            nonlocal n; n += 1; f, key, mul, fmt, old = m.groups()
            try: v = value(f, key)
            except Exception as e: stale.append(f'{p.relative_to(root)}: {f} {key} cannot be read ({type(e).__name__})'); return m.group(0)
            new = str(v) if isinstance(v, str) else format(v * float(mul or 1), fmt.lstrip(':'))
            if new != old:
                stale.append(f'{p.relative_to(root)}: says {old}, {f} {key} is {new}')
                return m.group(0).replace(f'-->{old}<!--/n-->', f'-->{new}<!--/n-->') if write else m.group(0)
            return m.group(0)
        t2 = TAG.sub(sub, t)
        if write and t2 != t: p.write_text(t2)
    return n, stale
if __name__ == '__main__':
    w = '--write' in sys.argv; n, stale = scan(w)
    for s in stale: print(('updated  ' if w else 'STALE  ') + s)
    print(f'{n} tagged numbers, {len(stale)} {"updated" if w else "stale"}'); sys.exit(bool(stale) and not w)
