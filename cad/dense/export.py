"""The dense machine as files for other people's programs.
  python3 -m cad.dense.export NAME OUT        build one builder's file: OUT/NAME.stp.gz (one unit of its repeated things and all its one-offs, each solid once, placed as an assembly, named and
                                             coloured), OUT/NAME.parts.json (every piece with its volume, for partslist.py) and OUT/NAME.x.npz (the solids and a light mesh, for the next two)
  python3 -m cad.dense.export --parts NAME OUT  only OUT/NAME.parts.json: build and weigh, no files to look at. For the checks
  python3 -m cad.dense.export --glb DIR OUT   OUT/machine.glb: the whole machine from every DIR/NAME.x.npz, 1 unit = 1 m, Y up; a piece that stands a hundred times is one mesh with a hundred places
  python3 -m cad.dense.export --step DIR OUT  OUT/machine.stp.gz: the whole machine as one STEP assembly; says on the console and in OUT/machine.json what is left out
Repeated things (per cylinder, bearing, turbocharger) stand in NAME.stp.gz as they are drawn: at local x = 0 and the piston at the top. In the whole they stand in all their places, cranks turned."""
import sys, json, re, gzip, time, math, os, io, importlib
from pathlib import Path
import numpy as np
from cad.dense import layout as L
from cad.dense.kit import Kit, MATERIALS
TH = 27.0                                                                         # degrees after top of cylinder 1 in the whole machine: as in the pictures
SETS = {'cylinder': L.CYL_X, 'bearing': L.BEARING_X, 'turbo': L.TURBO_X, 'engine': [0.0]}
ONE = {'cylinder': 'for one cylinder', 'bearing': 'for one main bearing', 'turbo': 'for one turbocharger set', 'engine': 'once in the engine'}

# ------------------------------------------------------------------ solids to and from bytes
def pack(shape):
    from OCP.BinTools import BinTools
    f = io.BytesIO(); BinTools.Write_s(shape, f); return np.frombuffer(f.getvalue(), 'u1')
def unpack(b):
    from OCP.BinTools import BinTools
    from OCP.TopoDS import TopoDS_Shape
    s = TopoDS_Shape(); BinTools.Read_s(s, io.BytesIO(b.tobytes())); return s

# ------------------------------------------------------------------ STEP
class Step:
    """An assembly document: a solid is stored once, everything else is a placed copy."""
    def __init__(s, name):
        from OCP.TDocStd import TDocStd_Document
        from OCP.TCollection import TCollection_ExtendedString
        from OCP.XCAFDoc import XCAFDoc_DocumentTool
        from OCP.Message import Message, Message_Gravity
        for p in Message.DefaultMessenger_s().Printers(): p.SetTraceLevel(Message_Gravity.Message_Fail)      # the STEP writer talks a lot
        s.doc = TDocStd_Document(TCollection_ExtendedString('XmlOcaf')); s.st, s.ct = XCAFDoc_DocumentTool.ShapeTool_s(s.doc.Main()), XCAFDoc_DocumentTool.ColorTool_s(s.doc.Main()); s.top = s.group(name)
    def name(s, lab, t):
        from OCP.TDataStd import TDataStd_Name
        from OCP.TCollection import TCollection_ExtendedString
        TDataStd_Name.Set_s(lab, TCollection_ExtendedString(t)); return lab
    def group(s, t): return s.name(s.st.NewShape(), t)
    def solid(s, shape, t, mat):
        from OCP.Quantity import Quantity_Color, Quantity_TypeOfColor
        from OCP.XCAFDoc import XCAFDoc_ColorType
        lab = s.name(s.st.AddShape(shape, False), t); s.ct.SetColor(lab, Quantity_Color(*MATERIALS[mat][1], Quantity_TypeOfColor.Quantity_TOC_RGB), XCAFDoc_ColorType.XCAFDoc_ColorSurf); return lab
    def put(s, into, lab, loc, t): return s.name(s.st.AddComponent(into, lab, loc), t)
    def write(s, path):
        from OCP.STEPCAFControl import STEPCAFControl_Writer
        from OCP.STEPControl import STEPControl_StepModelType
        from OCP.Interface import Interface_Static
        from OCP.IFSelect import IFSelect_ReturnStatus
        s.st.UpdateAssemblies(); Interface_Static.SetCVal_s('write.step.schema', 'AP214IS'); Interface_Static.SetCVal_s('write.step.unit', 'MM'); Interface_Static.SetIVal_s('write.surfacecurve.mode', 0)
        w = STEPCAFControl_Writer(); w.SetNameMode(True); w.SetColorMode(True); raw = str(path) + '.tmp'
        if not w.Transfer(s.doc, STEPControl_StepModelType.STEPControl_AsIs) or w.Write(raw) != IFSelect_ReturnStatus.IFSelect_RetDone: raise SystemExit(f'STEP could not be written: {path}')
        # the header would carry the date and the machine's name: neither, so that the same numbers give the same file
        b = compact(Path(raw).read_text(errors='replace').split('ENDSEC;', 1)[1]); os.remove(raw); n = Path(path).name.removesuffix('.gz')
        t = f"ISO-10303-21;\nHEADER;\nFILE_DESCRIPTION(('{n}'),'2;1');\nFILE_NAME('{n}','2026-12-24T00:00:00',(''),(''),'cad/dense/export.py','cad/dense','');\nFILE_SCHEMA(('AUTOMOTIVE_DESIGN {{ 1 0 10303 214 1 1 1 1 }}'));\nENDSEC;" + b
        with open(path, 'wb') as f, gzip.GzipFile(filename='', mode='wb', fileobj=f, mtime=0, compresslevel=9) as g: g.write(t.encode())
        return len(t), os.path.getsize(path)
def num(v, n): r = f'{float(v):.{n}f}'.rstrip('0'); return '0.' if r in ('-0.', '0.') else r
def compact(b):
    """The same geometry in fewer bytes: a tenth of a micrometre for points, and one line for each point, direction and axis that is used many times."""
    b = re.sub(r'\n\s+', '', b).replace(' = ', '=')
    b = re.sub(r"(?<=CARTESIAN_POINT\('',\()[^)]*", lambda m: ','.join(num(v, 4) for v in m.group(0).split(',')), b); b = re.sub(r"(?<=DIRECTION\('',\()[^)]*", lambda m: ','.join(num(v, 8) for v in m.group(0).split(',')), b); lines = b.split('\n')
    for kinds in ('CARTESIAN_POINT|DIRECTION', 'VECTOR|AXIS2_PLACEMENT_3D', 'LINE|CIRCLE|PLANE|CYLINDRICAL_SURFACE'):
        pat = re.compile(r'(#\d+)=((?:' + kinds + r")\(.*)"); seen, to, keep = {}, {}, []
        for l in lines:
            m = pat.match(l)
            if m:
                k = seen.setdefault(m.group(2), m.group(1))
                if k != m.group(1): to[m.group(1)] = k; continue
            keep.append(l)
        lines = re.sub(r'#\d+', lambda m: to.get(m.group(0), m.group(0)), '\n'.join(keep)).split('\n')
    return '\n'.join(lines)
def loc(m):
    from OCP.gp import gp_Trsf
    from OCP.TopLoc import TopLoc_Location
    t = gp_Trsf(); t.SetValues(*[float(x) for x in np.asarray(m)[:3].ravel()]); return TopLoc_Location(t)
def mat34(l): t = l.Transformation(); return np.array([[t.Value(i, j) for j in range(1, 5)] for i in range(1, 4)])
def mul(a, b): m = np.eye(4); m[:3] = a; n = np.eye(4); n[:3] = b; return (m @ n)[:3]
def copy(shape):
    from OCP.BRepBuilderAPI import BRepBuilderAPI_Copy
    return BRepBuilderAPI_Copy(shape).Shape()

# ------------------------------------------------------------------ one crew file
def one(name, out):
    from OCP.TopLoc import TopLoc_Location
    from cad.dense.run import mesh
    t0 = time.time(); K = Kit(name); importlib.import_module('cad.dense.' + name).build(K); t1 = time.time(); S, R, seen = [], [], {}
    for r in K.rows.values():                                                     # a solid may itself stand somewhere: keep the bare solid once and move the places
        w = r['solid'].wrapped; here = mat34(w.Location()); bare = w.Located(TopLoc_Location()); k = next((i for i, q in enumerate(seen.get(hash(w.TShape()), [])) if S[q]['shape'].IsEqual(bare)), None)
        if k is None:
            b = r['solid'].bounding_box(); V, T, _ = mesh(r['solid'], max(.5, min(8, b.diagonal * .006))); inv = np.linalg.inv(np.vstack([here, [0, 0, 0, 1]]))[:3]
            seen.setdefault(hash(w.TShape()), []).append(len(S)); s = len(S); S.append(dict(shape=bare, vol=float(r['solid'].volume), box=[round(q, 1) for q in (b.size.X, b.size.Y, b.size.Z)], V=(V @ inv[:, :3].T + inv[:, 3]).astype('f4'), T=T))
        else: s = seen[hash(w.TShape())][k]
        R.append(dict(name=r['name'], mat=r['mat'], per=r['per'], move=r['move'], fast=bool(r['fast']), solid=s, at=[mul(mat34(a.wrapped), here).round(6).tolist() for a in r['at']]))
    d = Step(name); lab, used, heads = {}, set(), {}
    for r in R:
        if r['per'] not in heads: heads[r['per']] = d.group(f'{name}, {ONE[r["per"]]}')
        k = (r['solid'], r['mat'], r['name'])
        if k not in lab: q = S[r['solid']]['shape']; lab[k] = d.solid(copy(q) if r['solid'] in used else q, r['name'], r['mat']); used.add(r['solid'])   # another name or colour needs a product of its own
        for a in r['at']: d.put(heads[r['per']], lab[k], loc(a), r['name'])
    for p, h in heads.items(): d.put(d.top, h, TopLoc_Location(), ONE[p])
    raw, gz = d.write(f'{out}/{name}.stp.gz'); t2 = time.time()
    rows = [dict(name=r['name'], mat=r['mat'], per=r['per'], move=r['move'], n=len(r['at']), solid=r['solid'], cm3=round(S[r['solid']]['vol'] / 1000, 3), box=S[r['solid']]['box'], middle=[round(float(x), 1) for x in np.mean([np.array(a)[:, 3] for a in r['at']], 0)]) for r in R]
    Path(f'{out}/{name}.parts.json').write_text(json.dumps(dict(file=name, sets={k: len(v) for k, v in SETS.items()}, step_bytes=[raw, gz], rows=rows))); B = [pack(s['shape']) for s in S]; cum = lambda q: np.cumsum([0] + [len(x) for x in q])
    np.savez_compressed(f'{out}/{name}.x.npz', brep=np.concatenate(B), bo=cum(B), V=np.concatenate([s['V'] for s in S]), vo=cum([s['V'] for s in S]), T=np.concatenate([s['T'] for s in S]), to=cum([s['T'] for s in S]), rows=json.dumps(R))
    print(f"{name}: {len(S)} solids, {sum(len(r['at']) for r in R)} places, {sum(len(r['at']) * len(SETS[r['per']]) for r in R)} pieces in the engine; STEP {raw / 1e6:.1f} MB, packed {gz / 1e6:.2f} MB; built {t1 - t0:.0f} s, written {t2 - t1:.0f} s")

def weigh(name, out):
    """The same NAME.parts.json without the STEP and the mesh."""
    K = Kit(name); importlib.import_module('cad.dense.' + name).build(K); seen, rows = {}, []
    for r in K.rows.values():
        i = id(r['solid'])
        if i not in seen: b = r['solid'].bounding_box(); seen[i] = len(seen), round(float(r['solid'].volume) / 1000, 3), [round(q, 1) for q in (b.size.X, b.size.Y, b.size.Z)]
        s, cm3, bx = seen[i]; rows.append(dict(name=r['name'], mat=r['mat'], per=r['per'], move=r['move'], n=len(r['at']), solid=s, cm3=cm3, box=bx))
    Path(f'{out}/{name}.parts.json').write_text(json.dumps(dict(file=name, sets={k: len(v) for k, v in SETS.items()}, rows=rows))); print(f"{name}: {sum(r['n'] * len(SETS[r['per']]) for r in rows)} pieces weighed")

# ------------------------------------------------------------------ the whole
def files(d): return sorted(Path(d).glob('*.x.npz'))
def places(rows):
    """Every row with the unit it stands in: (row, number of the unit, 4x4 of the unit)."""
    for r in rows:
        for c, x in enumerate(SETS[r['per']], 1): m = L.motion(r['move'], c, TH).copy(); m[0, 3] += x; yield r, c, m
def whole_step(d, out, limit=24e6):
    """Units are assemblies of their own and stand 14, 16 or 4 times, so the whole is hardly larger than its files. When those together pass `limit` bytes packed, screws and the smallest pieces stay out."""
    from OCP.TopLoc import TopLoc_Location
    left = {}; doc = Step(f'{L.E["name"]}, the dense machine'); info = {f.name[:-6]: json.loads(f.with_name(f.name[:-6] + '.parts.json').read_text()) for f in files(d)}; size = {k: q['step_bytes'][1] for k, q in info.items()}; tight = sum(size.values()) > limit
    print('files packed, MB:', {k: round(v / 1e6, 2) for k, v in size.items()}, 'together', round(sum(size.values()) / 1e6, 1))
    for f in files(d):
        name = f.name[:-6]; q = np.load(f); rows = json.loads(str(q['rows'])); bo, br = q['bo'], q['brep']; lab, unit = {}, {}; vol = [r['cm3'] for r in info[name]['rows']]; big = doc.group(name)
        for i, r in enumerate(rows):
            if tight and (r['fast'] or vol[i] < 60 or bo[r['solid'] + 1] - bo[r['solid']] > 400e3): g = left.setdefault(name, {}); g[r['name']] = g.get(r['name'], 0) + len(r['at']) * len(SETS[r['per']]); continue
            u = (r['per'], r['move'])
            if u not in unit: unit[u] = doc.group(f"{name}, {ONE[r['per']]}" + ('' if r['move'] == 'fixed' else ', moves with the ' + r['move'].replace('_', ' ')))
            k = (r['solid'], r['mat'], r['name'])
            if k not in lab: lab[k] = doc.solid(unpack(br[bo[r['solid']]:bo[r['solid'] + 1]]), r['name'], r['mat'])
            for a in r['at']: doc.put(unit[u], lab[k], loc(a), r['name'])
        for (per, move), lb in unit.items():
            for c, x in enumerate(SETS[per], 1): m = L.motion(move, c, TH).copy(); m[0, 3] += x; doc.put(big, lb, loc(m), f'{name} {per} {c}' if per != 'engine' else name)
        doc.put(doc.top, big, TopLoc_Location(), name)
    raw, gz = doc.write(f'{out}/machine.stp.gz'); gone = sum(sum(v.values()) for v in left.values())
    Path(f'{out}/machine.json').write_text(json.dumps(dict(step_mb=round(raw / 1e6, 1), step_gz_mb=round(gz / 1e6, 2), left_out=gone, left_out_by_file={k: dict(pieces=sum(v.values()), names=sorted(v)) for k, v in left.items()}), indent=1))
    print(f'whole machine: STEP {raw / 1e6:.0f} MB, packed {gz / 1e6:.1f} MB; {gone} small pieces left out' + (': screws, washers, nuts, what is smaller than 60 cm3 and a few very wavy ones' if gone else ''))
def whole_glb(d, out):
    """glTF 2.0: positions in 16 bits, one mesh for each solid and colour, places by the common extension for instances. No normals: a viewer shades it flat, as glTF asks."""
    from scipy.spatial.transform import Rotation
    g = dict(asset=dict(version='2.0', generator='cad/dense/export.py'), scene=0, scenes=[dict(nodes=[0])], nodes=[dict(name='machine', rotation=[-math.sqrt(.5), 0, 0, math.sqrt(.5)], children=[])], meshes=[], materials=[], accessors=[], bufferViews=[])
    g['extensionsUsed'] = g['extensionsRequired'] = ['KHR_mesh_quantization', 'EXT_mesh_gpu_instancing']; bin_, mats, n = [], {}, [0]; tri = pieces = 0
    def acc(a, comp, typ, target=None, stride=None, norm=False, lim=False):
        b = a.tobytes(); b += b'\0' * (-len(b) % 4); v = dict(buffer=0, byteOffset=n[0], byteLength=len(b))
        if target: v['target'] = target
        if stride: v['byteStride'] = stride
        g['bufferViews'].append(v); bin_.append(b); n[0] += len(b); q = dict(bufferView=len(g['bufferViews']) - 1, componentType=comp, count=len(a), type=typ)
        if norm: q['normalized'] = True
        if lim: q['min'], q['max'] = a[:, :3].min(0).tolist(), a[:, :3].max(0).tolist()
        g['accessors'].append(q); return len(g['accessors']) - 1
    def material(w):
        if w not in mats:
            _, col, rough, metal = MATERIALS[w]; mats[w] = len(g['materials']); m = dict(name=w, pbrMetallicRoughness=dict(baseColorFactor=[*col, .25 if w == 'glass' else 1], roughnessFactor=rough, metallicFactor=metal)); w == 'glass' and m.update(alphaMode='BLEND'); g['materials'].append(m)
        return mats[w]
    for f in files(d):
        name = f.name[:-6]; q = np.load(f); rows = json.loads(str(q['rows'])); V, vo, T, to = q['V'], q['vo'], q['T'], q['to']; head = len(g['nodes']); g['nodes'].append(dict(name=name, children=[])); g['nodes'][0]['children'].append(head); geo, group = {}, {}
        for r, c, m in places(rows): A = np.zeros((len(r['at']), 4, 4)); A[:, :3] = np.array(r['at']); A[:, 3, 3] = 1; group.setdefault((r['name'], r['solid'], r['mat']), []).append(m @ A)
        for (nm, s, mat), A in group.items():
            A = np.concatenate(A); pieces += len(A)
            if s not in geo:
                v, t = V[vo[s]:vo[s + 1]].astype('f8'), T[to[s]:to[s + 1]]; lo, hi = v.min(0), v.max(0); k = max((hi - lo).max(), 1e-6) / 65534; mid = (lo + hi) / 2; u, inv = np.unique(np.round((v - mid) / k).astype('i4'), axis=0, return_inverse=True); t = inv.reshape(-1)[t]
                t = t[(t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 0] != t[:, 2])]; P = np.zeros((len(u), 4), 'i2'); P[:, :3] = u; I = t.astype('u2' if len(u) < 65535 else 'u4').reshape(-1, 1)
                geo[s] = (acc(P, 5122, 'VEC3', 34962, 8, False, True), acc(I, 5123 if I.dtype == 'u2' else 5125, 'SCALAR', 34963), mid, k, len(t))
            pa, ia, mid, k, nt = geo[s]; tri += nt * len(A); g['meshes'].append(dict(name=f'{name}/{nm}', primitives=[dict(attributes=dict(POSITION=pa), indices=ia, material=material(mat))])); X = A[:, :3, :3]
            inst = dict(TRANSLATION=acc(((X @ mid + A[:, :3, 3]) / 1000).astype('f4'), 5126, 'VEC3'), ROTATION=acc(np.round(Rotation.from_matrix(X).as_quat() * 32767).astype('i2'), 5122, 'VEC4', norm=True), SCALE=acc(np.full((len(A), 3), k / 1000, 'f4'), 5126, 'VEC3'))
            g['nodes'][head]['children'].append(len(g['nodes'])); g['nodes'].append(dict(name=nm, mesh=len(g['meshes']) - 1, extensions=dict(EXT_mesh_gpu_instancing=dict(attributes=inst))))
    B = b''.join(bin_); g['buffers'] = [dict(byteLength=len(B))]; J = json.dumps(g, separators=(',', ':')).encode(); J += b' ' * (-len(J) % 4); u4 = lambda *a: np.array(a, '<u4').tobytes()
    Path(f'{out}/machine.glb').write_bytes(b'glTF' + u4(2, 28 + len(J) + len(B), len(J), 0x4E4F534A) + J + u4(len(B), 0x004E4942) + B); print(f'machine.glb: {pieces} pieces, {tri / 1e6:.1f} million triangles, {(28 + len(J) + len(B)) / 1e6:.1f} MB')

if __name__ == '__main__':
    if sys.argv[1] == '--glb': whole_glb(*sys.argv[2:4])
    elif sys.argv[1] == '--step': whole_step(*sys.argv[2:4])
    elif sys.argv[1] == '--parts': weigh(*sys.argv[2:4])
    else: one(*sys.argv[1:3])
