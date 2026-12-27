"""Does the whole dense machine follow when engine.json asks for another number of cylinders? Reads the lists that `python3 -m cad.dense.export --parts NAME DIR` writes for both engines.
  python3 -m cad.dense.remix DIR OTHER       DIR: this engine's lists, OTHER: the same files built for the other engine. Prints file by file what stayed behind and stops with an error when anything did
A piece past the gear bay has to move when the engine gets shorter or longer. A row whose far end stands exactly where it stood has a typed number in it."""
import json, sys
from pathlib import Path
FILES = 'bedplate frames crankshaft running jackets pistons covers valves fuel supply turbos air exhaust galleries pipework wiring room'.split()
BAY = 10900                                                                       # mm: the last bearing before the gear bay of the 14; what stands further on has to move
def read(d): return {q['file']: q for q in (json.loads(p.read_text()) for p in sorted(Path(d).rglob('*.parts.json')))}
def rows(doc):
    out = {}
    for r in doc['rows']:
        if r['per'] != 'engine': continue
        q = out.setdefault(r['name'], [0, 1e9, -1e9]); q[0] += r['n']; q[1] = min(q[1], r['x'][0]); q[2] = max(q[2], r['x'][1])
    return out
def judge(a, b):
    """What is wrong in one file, in words."""
    say, A, B = [], rows(a), rows(b); na, nb = a['sets']['cylinder'], b['sets']['cylinder']
    if na == nb: return [f'both lists are for {na} cylinders']
    stuck = [n for n, q in A.items() if n in B and q[2] > BAY and abs(B[n][2] - q[2]) < 1]
    if stuck: say.append(f"{len(stuck)} of {sum(q[2] > BAY for q in A.values())} kinds past the gear bay did not move: " + ', '.join(f'{n} at x {A[n][2]:.0f}' for n in stuck[:12]) + (' ...' if len(stuck) > 12 else ''))
    return say
if __name__ == '__main__':
    A, B = read(sys.argv[1]), read(sys.argv[2]); bad = 0
    for f in FILES:
        if f not in A: print(f'{f:11s} not built for this engine'); bad += 1; continue
        if f not in B: print(f'{f:11s} does not build for the other engine'); bad += 1; continue
        s = judge(A[f], B[f]); bad += bool(s); n = lambda d: sum(r['n'] * d['sets'][r['per']] for r in d['rows']); print(f"{f:11s} {n(A[f])} pieces, {n(B[f])} in the other: " + ('; '.join(s) or 'follows'))
    print(f"{len(FILES) - bad} of {len(FILES)} files follow"); sys.exit(bool(bad))
