#!/usr/bin/env python3
"""Read and write the shared number files without losing anybody's edit.
param.py [--results] get a.b | set a.b VALUE UNIT KIND "SOURCE" [SCALE] | list [prefix]
SCALE says how the number moves when tools/variant.py changes the engine, for example B, S, B2S, P, none. Left out, the unit decides."""
import fcntl, hashlib, json, os, sys, tempfile
from pathlib import Path
root = Path(__file__).resolve().parent.parent
a = sys.argv[1:]
path = Path(os.environ.get('ENGINE_JSON') or root / 'engine.json')
if a and a[0] == '--results':
    path, a = root / 'analysis/results.json', a[1:]
if not a: sys.exit(__doc__)
KINDS = ('published', 'measured', 'computed', 'assumed')
def walk(d, pre=''):
    for k, v in d.items():
        if isinstance(v, dict) and 'v' in v: yield pre + k, v
        elif isinstance(v, dict): yield from walk(v, pre + k + '.')
def load(): return json.loads(path.read_text()) if path.exists() else {}
if a[0] == 'list':
    for k, v in walk(load()):
        if len(a) < 2 or k.startswith(a[1]): print(f"{k} = {v['v']} {v['u']}  [{v['kind']}: {v['src']}]")
elif a[0] == 'get':
    d = dict(walk(load()))
    if a[1] not in d: sys.exit(f'{a[1]} is not in {path.name}')
    v = d[a[1]]; print(v['v'], v['u'], v['kind'], v['src'], sep='\t')
elif a[0] == 'set':
    if len(a) not in (6, 7): sys.exit(__doc__)
    _, key, val, unit, kind, src = a[:6]; scale = a[6] if len(a) == 7 else None
    if kind not in KINDS: sys.exit(f'kind must be one of {KINDS}')
    try: val = json.loads(val)
    except ValueError: pass
    with open(Path(tempfile.gettempdir()) / f"param-{hashlib.md5(str(path.resolve()).encode()).hexdigest()[:10]}.lock", 'w') as lock:      # not in .git: a downloaded copy has none
        fcntl.flock(lock, fcntl.LOCK_EX)
        d = load(); node = d; ks = key.split('.')
        for k in ks[:-1]: node = node.setdefault(k, {})
        old = node.get(ks[-1]); node[ks[-1]] = {'v': val, 'u': unit, 'kind': kind, 'src': src}
        scale = scale or (old or {}).get('scale')
        if scale: node[ks[-1]]['scale'] = scale
        def dump(o, ind=0):
            if isinstance(o, dict) and 'v' in o: return json.dumps(o, ensure_ascii=False)
            if isinstance(o, dict):
                if not o: return '{}'
                pad = ' ' * (ind + 2)
                return '{\n' + ',\n'.join(f'{pad}{json.dumps(k)}: {dump(v, ind + 2)}' for k, v in o.items()) + '\n' + ' ' * ind + '}'
            return json.dumps(o, ensure_ascii=False)
        fd, tmp = tempfile.mkstemp(dir=path.parent); os.write(fd, (dump(d) + '\n').encode()); os.close(fd); os.chmod(tmp, 0o644); os.replace(tmp, path)
    print(key, (old or {}).get('v'), '->', val, unit)
else: sys.exit(__doc__)
