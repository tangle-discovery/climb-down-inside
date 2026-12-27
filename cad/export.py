"""Everything cad/ hands to the others: the page model, STEP for each part and for the whole engine, prints, flat patterns, layout and masses."""
import json, re, time
from cad.lib import *
from cad.layout import Layout
from cad import info
from cad.assembly import places, BEARING, BAY, BLOWER
from OCP.TDocStd import TDocStd_Document
from OCP.TCollection import TCollection_ExtendedString, TCollection_AsciiString
from OCP.XCAFDoc import XCAFDoc_DocumentTool, XCAFDoc_ColorType
from OCP.TDataStd import TDataStd_Name
from OCP.STEPCAFControl import STEPCAFControl_Writer
from OCP.STEPControl import STEPControl_StepModelType
from OCP.Interface import Interface_Static
from OCP.IFSelect import IFSelect_ReturnStatus
from OCP.Quantity import Quantity_Color, Quantity_TypeOfColor
from OCP.TopLoc import TopLoc_Location
from OCP.Message import Message, Message_Gravity
for _p in Message.DefaultMessenger_s().Printers(): _p.SetTraceLevel(Message_Gravity.Message_Fail)      # the STEP writer talks a lot

OUT = ROOT / 'cad'
# chord error (mm) and turn (rad) of the page model: coarse on small repeats, fine on what a visitor stands next to
MESH = {'liner': 1.0, 'crank_throw': 1.2, 'con_rod': 1.0, 'crosshead_pin': 1.0, 'crosshead_middle': 1.0, 'guide_shoe': 1.0, 'piston_rod': .6, 'piston_skirt': 1.0, 'piston_crown': 1.2, 'crankshaft_journal': 1.0, 'cylinder_cover': 1.5, 'exhaust_valve': .8, 'piston_ring_1': 1.0, 'piston_ring_2': 1.0, 'piston_ring_3': 1.0, 'piston_ring_4': 1.0,
        'gland_box': 4, 'spray_plate': 4, 'platform': 5, 'ladder': 5, 'exhaust_manifold': 4, 'turbocharger': 3, 'supply_unit': 3, 'gear_drive_1': 3, 'gear_drive_2': 3, 'scavenge_receiver': 4, 'lube_quill': 3, 'grating': 8}
# The chord error sets the count: a big bore gets many flats, a bolt gets eight. The turn only stops the smallest from collapsing.
def mesh_of(n): return MESH.get(n, 2.0), (1.1 if n in ('gland_box', 'spray_plate') else .8)
STEP_SKIP = {'grating'}


def rotx(loc):
    """Translation (mm) and turn about X (rad) of a location made only of moves and turns about X."""
    t = loc.wrapped.Transformation(); return [t.Value(i, 4) for i in (1, 2, 3)], math.atan2(t.Value(3, 2), t.Value(2, 2))

HERO = ['crank_throw', 'crankshaft_journal', 'crosshead_pin', 'crosshead_middle', 'guide_shoe', 'crosshead_retainer', 'piston_rod', 'piston_rod_stud', 'con_rod', 'crosshead_cover', 'crankpin_cover', 'con_rod_stud', 'crosshead_shell', 'crankpin_shell', 'locking_segment', 'gland_box', 'column_frame', 'column_door_side', 'column_door',
        'oil_lever_lower', 'oil_lever_upper', 'oil_pipes', 'main_bearing_cap', 'main_bearing_stud', 'bedplate_girder', 'piston_skirt', 'tie_rod']
def hero(P, path):
    """The same engine with the parts a visitor passes at arm's length cut fine, threads and all. For renders; not kept in git."""
    G = Layout(P); parts = {n: make(n, P, Layout) for n in REG}
    tris, size = glb(parts, P, G, path, fine=True); print(f'{path}: {size / 1e6:.1f} MB, {sum(tris.values())} triangles in one of each')

def glb(parts, P, G, path, light=False, fine=False):
    """Scene 0 is the kit the page reads: one of each part. Scene 1, the default, is the whole engine: every copy points at the same meshes."""
    g = Glb(); tris = {}; mid = {}
    for n, q in parts.items():
        lin, ang = mesh_of(n)
        if fine: lin, ang = (.25, .12) if n in HERO else (lin * .5, .4)
        if fine and n in ('gland_box', 'con_rod_stud', 'piston_rod_stud', 'main_bearing_stud'): ang = .35
        if light: lin, ang = lin * 7, 1.6
        BRepTools.Clean_s(q.shape.wrapped); ms = part_meshes(q, lin, ang)
        # a bearing face touches its journal: drawn 1.2 mm back, or the two meshes flicker through each other
        if 'white_metal' in ms: p_, n_, t_ = ms['white_metal']; ms['white_metal'] = (p_ - 1.2 * G.u * n_ / np.maximum(np.linalg.norm(n_, axis=1, keepdims=True), 1e-9), n_, t_)
        mid[n] = {s: g.mesh(f'{n}__{s}', *m, s) for s, m in ms.items()}; tris[n] = sum(len(m[2]) for m in ms.values())
    kit, whole = [], []; g.j['scene'] = 1; g.j['scenes'] = [{'name': 'kit', 'nodes': kit}, {'name': 'engine', 'nodes': whole}]
    g.j['scenes'][0]['nodes'] = kit; root = lambda nm, into: (lambda i: (into.append(i), i)[1])(len(g.j['nodes']))
    def group(nm, into):
        g.j['nodes'].append({'name': nm, 'children': []}); into.append(len(g.j['nodes']) - 1); return len(g.j['nodes']) - 1
    heads = {}
    for n, q in parts.items():
        pl = places(n, q, P, G); base = REG[n]['group']
        for scene, use in ((kit, pl[:1]), (whole, pl)):
            for i, (par, loc) in enumerate(use):
                key = (id(scene), par)
                if key not in heads: heads[key] = group(par, scene)
                nm = n if base == 'cylinder' or n in ('main_bearing_cap', 'main_bearing_shell', 'main_bearing_stud', 'tie_rod') or (len(pl) == 1) or n in BLOWER and scene is kit else f'{n}_{i + 1}'
                if scene is kit and n in BLOWER: nm = n
                t, rx = rotx(loc * Pos(*q.origin)); ex = {'part': n, 'material': info.T[n]['material'], **q.extras, 'count': len(pl)} if scene is kit else {'part': n}
                nd = g.node(nm, heads[key], t=t, rx=rx if abs(rx) > 1e-9 else 0, extras=ex)
                for s, m in mid[n].items(): g.node(f'{n}__{s}', nd, m, extras={'finish': s} if scene is kit else None)
    size = g.save(path); return tris, size

from OCP.BRepTools import BRepTools

def _doc():
    d = TDocStd_Document(TCollection_ExtendedString('XmlOcaf')); return d, XCAFDoc_DocumentTool.ShapeTool_s(d.Main()), XCAFDoc_DocumentTool.ColorTool_s(d.Main())
def _name(lab, s): TDataStd_Name.Set_s(lab, TCollection_ExtendedString(s))
def _color(ct, lab, fin):
    c = FIN.get(fin, FIN['machined'])[0]; ct.SetColor(lab, Quantity_Color(*c, Quantity_TypeOfColor.Quantity_TOC_RGB), XCAFDoc_ColorType.XCAFDoc_ColorSurf)
def _write(d, path):
    Interface_Static.SetCVal_s('write.step.schema', 'AP214IS'); Interface_Static.SetCVal_s('write.step.unit', 'MM'); Interface_Static.SetIVal_s('write.surfacecurve.mode', 0); Interface_Static.SetIVal_s('write.precision.mode', 1); Interface_Static.SetRVal_s('write.precision.val', .001)
    w = STEPCAFControl_Writer(); w.SetNameMode(True); w.SetColorMode(True)
    if not w.Transfer(d, STEPControl_StepModelType.STEPControl_AsIs) or w.Write(str(path)) != IFSelect_ReturnStatus.IFSelect_RetDone: raise SystemExit(f'STEP could not be written: {path}')
    # the header carries the date and the machine's name: keep neither, so that the same numbers give the same file
    s = Path(path).read_text(errors='replace'); h, b = s.split('ENDSEC;', 1); fn = f"/* open engine model, cad/build.py */\nFILE_DESCRIPTION(('{Path(path).stem}'),'2;1');\nFILE_NAME('{Path(path).name}','2026-12-24T00:00:00',(''),(''),'cad/build.py','cad/build.py','');\nFILE_SCHEMA(('AUTOMOTIVE_DESIGN {{ 1 0 10303 214 1 1 1 1 }}'));\n"
    Path(path).write_text('ISO-10303-21;\nHEADER;\n' + fn + 'ENDSEC;' + compact(b))
def compact(b):
    """Same geometry in fewer bytes: a micrometre for points, and one line for each point, direction and axis that is used many times."""
    b = re.sub(r'\n\s+', '', b).replace(' = ', '=')
    b = re.sub(r"(?<=CARTESIAN_POINT\('',\()[^)]*", lambda m: ','.join(_num(v, 4) for v in m.group(0).split(',')), b); b = re.sub(r"(?<=DIRECTION\('',\()[^)]*", lambda m: ','.join(_num(v, 8) for v in m.group(0).split(',')), b)
    L = b.split('\n')
    for kinds in ('CARTESIAN_POINT|DIRECTION', 'VECTOR|AXIS2_PLACEMENT_3D', 'LINE|CIRCLE|PLANE|CYLINDRICAL_SURFACE'):
        pat = re.compile(r'(#\d+)=((?:' + kinds + r")\(.*)"); seen, to, keep = {}, {}, []
        for l in L:
            m = pat.match(l)
            if m:
                k = seen.setdefault(m.group(2), m.group(1))
                if k != m.group(1): to[m.group(1)] = k; continue
            keep.append(l)
        L = re.sub(r'#\d+', lambda m: to.get(m.group(0), m.group(0)), '\n'.join(keep)).split('\n')
    return '\n'.join(L)
def _num(v, n):
    r = f'{float(v):.{n}f}'.rstrip('0'); return '0.' if r in ('-0.', '0.') else r

def step_part(n, q, path):
    d, st, ct = _doc(); lab = st.AddShape(q.shape.moved(Location((-q.origin[0], -q.origin[1], -q.origin[2]))).wrapped, False); _name(lab, n); _color(ct, lab, q.default); _write(d, path)

def step_assembly(parts, P, G, path):
    """One master of each part; everything else is a placed copy."""
    d, st, ct = _doc(); top = st.NewShape(); _name(top, P.name if len(P.name) < 60 else 'engine'); heads = {}
    for n, q in parts.items():
        if n in STEP_SKIP: continue
        m = st.AddShape(q.shape.wrapped, False); _name(m, n); _color(ct, m, q.default)
        for par, loc in places(n, q, P, G):
            if par not in heads: heads[par] = st.NewShape(); _name(heads[par], par)
            _name(st.AddComponent(heads[par], m, loc.wrapped), n)
    for par, h in heads.items(): _name(st.AddComponent(top, h, TopLoc_Location()), par)
    st.UpdateAssemblies(); _write(d, path)

# ---------- prints ----------
PRINT = {'piston_crown': (10, (180, 0, 0)), 'crosshead_pin': (20, (0, 90, 0)), 'con_rod': (20, (0, 0, 0)), 'crank_throw': (20, (0, 90, 0)), 'exhaust_valve': (10, (180, 0, 0)), 'cylinder_jacket': (20, (0, 0, 0))}
def stl(n, q, scale, turn, path):
    """Binary STL in printed millimetres, standing on the plate."""
    BRepTools.Clean_s(q.shape.wrapped); s = Rot(*turn) * Pos(*[-o for o in q.origin]) * q.shape; mesh_shape(s, .05 * scale, .5); tr = []
    for f in s.faces():
        m = face_mesh(f)
        if m is not None: tr.append(m[0][m[2]] / scale)
    T = np.vstack(tr); lo, hi = T.reshape(-1, 3).min(0), T.reshape(-1, 3).max(0); T = T - [(lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, lo[2]]
    nr = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); L = np.linalg.norm(nr, axis=1); T, nr = T[L > 1e-9], nr[L > 1e-9] / L[L > 1e-9][:, None]
    a = np.zeros(len(T), dtype=[('n', '<f4', 3), ('v', '<f4', (3, 3)), ('a', '<u2')]); a['n'], a['v'] = nr, T
    Path(path).write_bytes(f'{n} 1:{scale}, millimetres'.encode().ljust(80) + struct.pack('<I', len(T)) + a.tobytes()); return dict(part=n, scale=f'1:{scale}', triangles=len(T), size_mm=[round(float(v), 1) for v in hi - lo])

# ---------- flat patterns ----------
def dxf_face(face, u_, v_, path, note):
    """True outline of a flat face as arcs and lines, in millimetres."""
    import ezdxf
    from OCP.BRepAdaptor import BRepAdaptor_Curve
    from OCP.GeomAbs import GeomAbs_CurveType
    doc = ezdxf.new('R2010', setup=True); doc.units = 4; ms = doc.modelspace(); doc.layers.add('CUT', color=7); doc.layers.add('NOTE', color=3); o = face.center(); p2 = lambda p: ((p - o).dot(u_), (p - o).dot(v_)); lens = 0
    for w in face.wires():
        for e in w.edges():
            k = BRepAdaptor_Curve(e.wrapped).GetType(); lens += e.length
            if k == GeomAbs_CurveType.GeomAbs_Line: ms.add_line(p2(e @ 0), p2(e @ 1), dxfattribs={'layer': 'CUT'})
            elif k == GeomAbs_CurveType.GeomAbs_Circle:
                c, r = p2(e.arc_center), e.radius
                if (e @ 0 - e @ 1).length < 1e-6: ms.add_circle(c, r, dxfattribs={'layer': 'CUT'})
                else: ms.add_lwpolyline([(*p2(e @ 0), 0, 0, _bulge(p2(e @ 0), p2(e @ .5), p2(e @ 1))), (*p2(e @ 1), 0, 0, 0)], dxfattribs={'layer': 'CUT'})
            else: ms.add_spline([(*p2(e @ t), 0) for t in np.linspace(0, 1, 25)], dxfattribs={'layer': 'CUT'})
    b = face.bounding_box(); ms.add_text(note, height=max(face.area ** .5 * .02, 3), dxfattribs={'layer': 'NOTE'}).set_placement((-face.area ** .5 * .5, -face.area ** .5 * .75))
    doc.header['$TDCREATE'] = doc.header['$TDUPDATE'] = 2461400.0; doc.header['$FINGERPRINTGUID'] = doc.header['$VERSIONGUID'] = '{00000000-0000-0000-0000-000000000000}'; doc.saveas(path); return round(lens)
def _bulge(a, m, b):
    c = math.dist(a, b); s = ((b[0] - a[0]) * (m[1] - a[1]) - (b[1] - a[1]) * (m[0] - a[0])) / c; return -s * 2 / c

def flats(parts, P, G):
    X, Y, Z = Vector(1, 0, 0), Vector(0, 1, 0), Vector(0, 0, 1); out = []; (OUT / 'dxf').mkdir(exist_ok=True)
    big = lambda n, axis, test=lambda f: True: max((f for f in parts[n].shape.faces() if is_plane(f) and abs(f.normal_at().dot(axis)) > .999 and test(f)), key=lambda f: f.area)
    for n, axis, u_, v_, t, qty in (('crosshead_retainer', X, Y, Z, 'thickness from the STEP file', 2), ('locking_segment', X, Y, Z, 'thickness from the STEP file', 2), ('column_frame', X, Y, Z, f"{P('column.wall_thickness'):.0f} mm S275, one of four walls a frame", 4)):
        f = big(n, axis); nm = {'column_frame': 'column_wall_plate'}.get(n, n); L = dxf_face(f, u_, v_, OUT / 'dxf' / f'{nm}.dxf', f'{nm}, {t}'); out.append(dict(part=nm, cut_length_mm=L, area_m2=round(f.area / 1e6, 4)))
    return out

def masses(parts, P, G):
    out = {}
    for n, q in parts.items():
        fill = P(f'fill.{n}') if n in info.ENVELOPE else 1.0; v = q.meta['volume_m3']; out[n] = dict(volume_m3=round(v, 6), density=info.density(n), fill=fill, mass_kg=round(v * info.density(n) * fill, 2), copies=len(places(n, q, P, G)), cg_mm=q.meta['cg_mm'], solids=q.meta['solids'])
    return out

def everything(P, force=False, glb_only=False):
    t0 = time.time(); G = Layout(P); parts = {}
    for n in REG: parts[n] = make(n, P, Layout, force)
    bad = [n for n, q in parts.items() if not q.meta['valid']]
    if bad: raise SystemExit(f"These solids are not closed: {', '.join(bad)}")
    print(f'{len(parts)} parts, {time.time() - t0:.0f} s')
    tris, size = glb(parts, P, G, OUT / 'engine.glb'); print(f'engine.glb {size / 1e6:.2f} MB, {sum(tris.values())} triangles in one of each; most: ' + ', '.join(f'{k} {v}' for k, v in sorted(tris.items(), key=lambda x: -x[1])[:8]))
    (OUT / 'layout.json').write_text(json.dumps(G.table(), indent=1) + '\n'); M = masses(parts, P, G); (OUT / 'masses.json').write_text(json.dumps(M, indent=1) + '\n')
    tot = sum(m['mass_kg'] * m['copies'] for m in M.values()); print(f'computed mass {tot / 1000:.0f} t')
    tris, size = glb(parts, P, G, OUT / 'engine_light.glb', True); print(f'engine_light.glb {size / 1e6:.2f} MB, {sum(tris.values())} triangles')      # the page packs this one: page/model/pack.py
    if glb_only: return parts
    (OUT / 'step').mkdir(exist_ok=True); (OUT / 'print').mkdir(exist_ok=True); idx = CACHE / 'step.json'; done = json.loads(idx.read_text()) if idx.exists() else {}
    for n, q in parts.items():
        f = OUT / 'step' / f'{n}.step'
        if n in STEP_SKIP or not force and done.get(n) == q.key and f.exists(): continue
        step_part(n, q, f); done[n] = q.key
    idx.write_text(json.dumps(done)); a = _sha_all(parts, G)
    if force or done.get('_engine') != a or not (OUT / 'step/engine.step').exists(): step_assembly(parts, P, G, OUT / 'step/engine.step'); done['_engine'] = a; idx.write_text(json.dumps(done))
    print(f"STEP {sum(f.stat().st_size for f in (OUT / 'step').glob('*.step')) / 1e6:.1f} MB, engine.step {(OUT / 'step/engine.step').stat().st_size / 1e6:.1f} MB, {time.time() - t0:.0f} s")
    pr = [stl(n, parts[n], s, turn, OUT / 'print' / f'{n}_1to{s}.stl') for n, (s, turn) in PRINT.items()]; (OUT / 'print/prints.json').write_text(json.dumps(pr, indent=1) + '\n')
    fl = flats(parts, P, G); (OUT / 'dxf/flats.json').write_text(json.dumps(fl, indent=1) + '\n'); print(f'{len(pr)} prints, {len(fl)} flat patterns, {time.time() - t0:.0f} s in all'); return parts

def _sha_all(parts, G):
    import hashlib; return hashlib.sha256(json.dumps([[n, q.key] for n, q in parts.items()] + [G.table()]).encode()).hexdigest()[:16]
