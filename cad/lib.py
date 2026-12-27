"""Shared CAD helpers: numbers from engine.json, simple solids, face finishes, GLB writer.
CAD is in millimetres: X along the shaft toward the free end, Y toward the exhaust side, Z up."""
import json, math, os, struct, hashlib, sys
from pathlib import Path
import numpy as np
from build123d import *
from build123d.topology import Shape        # the star import leaves it out
from OCP.BRepMesh import BRepMesh_IncrementalMesh
from OCP.BRep import BRep_Tool
from OCP.BRepLib import BRepLib_ToolTriangulatedShape
from OCP.TopLoc import TopLoc_Location
from OCP.BRepAdaptor import BRepAdaptor_Surface
from OCP.GeomAbs import GeomAbs_SurfaceType
from OCP.BRepBuilderAPI import BRepBuilderAPI_Transform
from OCP.gp import gp_Trsf, gp_Pnt
from OCP.TopAbs import TopAbs_Orientation

ROOT = Path(__file__).resolve().parent.parent
UNIT = {'m': 1000.0, 'mm': 1.0, 'cm': 10.0}


class Params:
    """Reads engine.json, or the file ENGINE_JSON names. A length comes back in millimetres, anything else as it stands.
    The dial for a different engine is tools/variant.py, which moves every dependent number; nothing is scaled a second time here.
    Every read is remembered, so the cache knows which numbers a part depends on."""
    def __init__(self, path=None, nudge=1.0):
        self.nudge = 1.0
        self.path = Path(path or os.environ.get('ENGINE_JSON') or ROOT / 'engine.json')
        self.d = json.loads(self.path.read_text()); self.read = {}
        self.name = self.d.get('name', 'engine')
        r = (self.d.get('_ref') or {}).get('bore')
        self.kb = self('bore') / (r * 1000) if r else 1.0
        self.kbs = self('bore') / 960.0          # for lists in engine.json, which keep the numbers of the 960 engine
        if abs(self.kb - 1) > 1e-6: raise SystemExit(f"The bore in {self.path.name} was changed by hand: it is {self('bore'):.0f} mm but the other sizes still belong to {r*1000:.0f} mm. Use tools/variant.py --bore, which moves them all.")
        self.nudge = nudge          # see make(): a length a few hundredths of a millimetre off gets the modeller past a size it cannot cut

    def __call__(self, key):
        if '.' not in key: key = 'geometry.' + key
        n = self.d
        for k in key.split('.'):
            if k not in n: raise SystemExit(f'{self.path.name} has no {key}')
            n = n[k]
        v, f = n['v'], UNIT.get(n['u'])
        if f and isinstance(v, (int, float)): v = v * f
        self.read[key] = v
        return v * self.nudge if f and isinstance(v, float) else v


# ---------- simple solids ----------
def rev(pts, axis='z', arc=360):
    """Solid of revolution about Z from (r, z) points."""
    f = make_face(Polyline(*[(max(r, 0), 0, z) for r, z in pts], close=True))
    s = revolve(f, Axis.Z, arc)
    if axis == 'x': s = Rot(0, 90, 0) * s
    if axis == 'y': s = Rot(-90, 0, 0) * s
    return s

def cyl(r, z0, z1, x=0, y=0): return Pos(x, y, (z0 + z1) / 2) * Cylinder(r, abs(z1 - z0))
def xcyl(r, x0, x1, y=0, z=0): return Pos((x0 + x1) / 2, y, z) * Rot(0, 90, 0) * Cylinder(r, abs(x1 - x0))
def ycyl(r, y0, y1, x=0, z=0): return Pos(x, (y0 + y1) / 2, z) * Rot(90, 0, 0) * Cylinder(r, abs(y1 - y0))
def box(x0, x1, y0, y1, z0, z1): return Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * Box(abs(x1 - x0), abs(y1 - y0), abs(z1 - z0))
def tube(r0, r1, z0, z1): return cyl(r1, z0, z1) - cyl(r0, z0 - 1, z1 + 1)
def yz(pts, x0, x1):
    """Extrude a closed (y, z) outline along X."""
    f = make_face(Polyline(*[(x0, y, z) for y, z in pts], close=True))
    return extrude(f, amount=x1 - x0, dir=(1, 0, 0))
def xz(pts, y0, y1):
    f = make_face(Polyline(*[(x, y0, z) for x, z in pts], close=True))
    return extrude(f, amount=y1 - y0, dir=(0, 1, 0))
def rod(p, q, r):
    """Round bar between two points."""
    p, q = Vector(*p), Vector(*q); d = q - p
    pl = Plane(origin=p, z_dir=d)
    return pl * (Pos(0, 0, d.length / 2) * Cylinder(r, d.length))
def pipe(pts, r, bend=None):
    """Round pipe along a polyline; corners are swept with balls so any angle closes."""
    out = [rod(a, b, r) for a, b in zip(pts, pts[1:])] + [Pos(*p) * Sphere(r) for p in pts[1:-1]]
    return union(out)
def union(ss):
    ss = [s for s in ss if s is not None]
    a = ss[0]
    return a.fuse(*ss[1:]) if len(ss) > 1 else a
def ring_of(s, n, start=0): return [Rot(0, 0, start + 360 * i / n) * s for i in range(n)]
def sized(s, u):
    """Uniform scale about the origin that keeps cylinders cylinders."""
    if abs(u - 1) < 1e-9: return s
    t = gp_Trsf(); t.SetScale(gp_Pnt(0, 0, 0), u)
    return Shape.cast(BRepBuilderAPI_Transform(s.wrapped, t, True).Shape())
def solids(s): return s.solids() if hasattr(s, 'solids') else [s]


class Part:
    """A solid (or compound) plus the finish of each face. finish(face) returns a suffix, or a dict of suffix: test."""
    def __init__(self, name, shape, finishes=None, default='machined', origin=(0, 0, 0), material='steel', extras=None, group='cylinder'):
        self.name, self.shape, self.default, self.origin = name, shape, default, origin
        self.finishes = finishes or {}
        self.material, self.extras, self.group = material, extras or {}, group

    def classify(self):
        """One finish name for each face, in face order."""
        out = []
        for f in self.shape.faces():
            tag = self.default
            for k, test in self.finishes.items():
                if test(f): tag = k; break
            out.append(tag)
        return out

    def measure(self):
        b = self.shape.bounding_box(); so = self.shape.solids(); v = sum(x.volume for x in so)
        c = sum((np.array(tuple(x.center(CenterOf.MASS))) * x.volume for x in so), np.zeros(3)) / max(v, 1e-9)
        return dict(volume_m3=v / 1e9, cg_mm=[round(float(x), 2) for x in c], bbox=[list(b.min), list(b.max)], solids=len(so), faces=len(self.shape.faces()), valid=bool(self.shape.is_valid))

    def face_groups(self):
        tags = getattr(self, 'tags', None) or self.classify(); g = {}
        for f, t in zip(self.shape.faces(), tags): g.setdefault(t, []).append(f)
        return g


# ---------- outlines with rounded corners ----------
def outline(pts, to3):
    """Closed outline from (a, b) or (a, b, r) corners; r rounds the corner with a true arc. to3 maps (a, b) to a point."""
    n = len(pts); segs = []; V = lambda p: np.array(p[:2], float)
    for i, p in enumerate(pts):
        c, r = V(p), (p[2] if len(p) > 2 else 0)
        if r <= 0: segs.append((c, None, c)); continue
        a, b = V(pts[i - 1]) - c, V(pts[(i + 1) % n]) - c; la, lb = np.linalg.norm(a), np.linalg.norm(b); a, b = a / la, b / lb
        ang = math.acos(max(-1, min(1, float(a @ b))))
        if ang > math.pi - 1e-3: segs.append((c, None, c)); continue
        t = min(r / math.tan(ang / 2), .49 * la, .49 * lb); r = t * math.tan(ang / 2)
        m = (a + b) / np.linalg.norm(a + b); ctr = c + m * (r / math.sin(ang / 2))
        segs.append((c + a * t, ctr - m * r, c + b * t))
    E = []
    for i, (s0, mid, s1) in enumerate(segs):
        if mid is not None: E.append(ThreePointArc(to3(*s0), to3(*mid), to3(*s1)))
        nx = segs[(i + 1) % n][0]
        if np.linalg.norm(nx - s1) > 1e-6: E.append(Line(to3(*s1), to3(*nx)))
    return Wire(E)

def revp(pts, arc=360):
    """Revolve (r, z[, corner radius]) about Z."""
    return revolve(make_face(outline([(max(p[0], 0), *p[1:]) for p in pts], lambda a, b: (a, 0, b))), Axis.Z, arc)
def revx(pts):
    """Revolve (r, x[, corner radius]) about the shaft axis X."""
    return revolve(make_face(outline([(max(p[0], 0), *p[1:]) for p in pts], lambda a, b: (b, 0, a))), Axis.X)
def yzp(pts, x0, x1):
    return extrude(make_face(outline(pts, lambda a, b: (x0, a, b))), amount=x1 - x0, dir=(1, 0, 0))
def xzp(pts, y0, y1):
    return extrude(make_face(outline(pts, lambda a, b: (a, y0, b))), amount=y1 - y0, dir=(0, 1, 0))
def xyp(pts, z0, z1):
    return extrude(make_face(outline(pts, lambda a, b: (a, b, z0))), amount=z1 - z0, dir=(0, 0, 1))
def rect(a0, a1, b0, b1, r=0): return [(a0, b0, r), (a1, b0, r), (a1, b1, r), (a0, b1, r)]
def hexnut(af, z0, z1, x=0, y=0):
    R = af / math.sqrt(3); return xyp([(x + R * math.cos(math.radians(60 * i)), y + R * math.sin(math.radians(60 * i))) for i in range(6)], z0, z1)
def roundnut(r, z0, z1, x=0, y=0, c=None):
    c = c or .08 * r; return Pos(x, y, 0) * revp([(0, z0), (r - c, z0), (r, z0 + c), (r, z1 - c), (r - c, z1), (0, z1)])
def rbox(x0, x1, y0, y1, z0, z1, r, pick=None):
    """Box with rounded edges; pick chooses which (default all)."""
    b = box(x0, x1, y0, y1, z0, z1).solids()[0]; return b.fillet(r, [e for e in b.edges() if pick is None or pick(e)])
FINE = os.environ.get('CAD_FINE') == '1'     # close-up model: real thread ridges. The STEP files and the page model carry plain cylinders at the thread's outer size
def threaded(r, z0, z1, pitch):
    """(r, z) outline up one side of a thread: ridges in the close-up model, a straight line otherwise."""
    if not FINE: return [(r, z0), (r, z1)]
    d, n = .61 * pitch, int((z1 - z0) / pitch); out = [(r - d, z0)]
    for i in range(n): z = z0 + i * pitch; out += [(r - d, z + .12 * pitch), (r, z + .44 * pitch), (r, z + .56 * pitch), (r - d, z + .88 * pitch)]
    return out + [(r - d, z1)]
def jacknut(r, bore, z0, z1, x=0, y=0, holes=6):
    """Round nut for a hydraulic jack: chamfered, with holes for the bar that runs it down."""
    n = roundnut(r, z0, z1) - cyl(bore, z0 - 5, z1 + 5); h = (z0 + z1) / 2
    return Pos(x, y, 0) * n.cut(*[Rot(0, 0, 360 / holes * k) * xcyl(.11 * r, .72 * r, 1.2 * r, 0, h) for k in range(holes)])
def cut(a, *tools):
    """Subtract a list in one boolean."""
    ts = []
    for t in tools: ts += t if isinstance(t, (list, tuple)) else [t]
    return a.cut(*ts) if ts else a


# face tests
def crad(f):
    """Radius of a cylindrical face, 0 for any other face."""
    a = BRepAdaptor_Surface(f.wrapped)
    return a.Cylinder().Radius() if a.GetType() == GeomAbs_SurfaceType.GeomAbs_Cylinder else 0.0
def is_cyl(f): return crad(f) > 0
def is_plane(f): return f.geom_type == GeomType.PLANE
def cyl_r(r, tol=0.6): return lambda f: abs(crad(f) - r) < tol
def at(f): c = f.center(); return c.X, c.Y, c.Z
def rad(f): c = f.center(); return math.hypot(c.X, c.Y)


# ---------- tessellation and GLB ----------
def mesh_shape(shape, lin, ang):
    BRepMesh_IncrementalMesh(shape.wrapped, lin, False, ang, False)

def face_mesh(face):
    loc = TopLoc_Location()
    tri = BRep_Tool.Triangulation_s(face.wrapped, loc)
    if tri is None: return None
    BRepLib_ToolTriangulatedShape.ComputeNormals_s(face.wrapped, tri)
    trsf = loc.Transformation(); rev_ = face.wrapped.Orientation() == TopAbs_Orientation.TopAbs_REVERSED
    n = tri.NbNodes(); P = np.empty((n, 3)); N = np.empty((n, 3))
    for i in range(1, n + 1):
        p = tri.Node(i).Transformed(trsf); d = tri.Normal(i).Transformed(trsf)
        P[i - 1] = (p.X(), p.Y(), p.Z()); N[i - 1] = (d.X(), d.Y(), d.Z())
    T = np.empty((tri.NbTriangles(), 3), int)
    for i in range(1, tri.NbTriangles() + 1): T[i - 1] = tri.Triangle(i).Get()
    T -= 1
    if rev_: T = T[:, ::-1]
    # ComputeNormals already honours orientation; make sure normals agree with winding
    g = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]])
    if (np.einsum('ij,ij->i', g, N[T[:, 0]]) < 0).sum() > len(T) / 2: N = -N
    return P, N, T

def part_meshes(part, lin=3.0, ang=0.35):
    """Return {suffix: (positions, normals, triangles)} in CAD millimetres about the part origin."""
    mesh_shape(part.shape, lin, ang)
    out = {}
    for tag, faces in part.face_groups().items():
        ps, ns, ts, k = [], [], [], 0
        for f in faces:
            m = face_mesh(f)
            if m is None: continue
            ps.append(m[0]); ns.append(m[1]); ts.append(m[2] + k); k += len(m[0])
        if ps: out[tag] = (np.vstack(ps) - np.array(part.origin), np.vstack(ns), np.vstack(ts))
    return out

# ---------- registry and cache ----------
REG = {}
def part(name, group='cylinder', count=1):
    """Register a function (P, G, u) that returns a Part. count may be a function of G."""
    def w(f): REG[name] = dict(fn=f, group=group, count=count, src=f.__code__.co_filename); return f
    return w

CACHE = ROOT / 'cad/build'
def _sha(*a): return hashlib.sha256('|'.join(map(str, a)).encode()).hexdigest()[:16]

def make(name, P, G_cls, force=False, log=print):
    """Build a part or fetch it. The key is the text of its function, of the shared helpers, and the numbers it read last time."""
    import inspect, pickle, time
    e = REG[name]; mod = sys.modules[e['fn'].__module__]
    code = _sha(FINE, inspect.getsource(e['fn']), getattr(mod, 'COMMON', ''), (ROOT / 'cad/lib.py').read_text().split('# ---------- registry and cache')[0], (ROOT / 'cad/layout.py').read_text())
    CACHE.mkdir(exist_ok=True); idx = CACHE / f'{name}.{code}.json'
    if idx.exists() and not force:
        for rec in json.loads(idx.read_text()):
            try: ok = all(P(k) == v for k, v in rec['read'].items())
            except SystemExit: ok = False
            f = CACHE / f"{rec['key']}.pkl"
            if ok and f.exists():
                m = pickle.loads(f.read_bytes()); b = import_brep(str(CACHE / f"{rec['key']}.brep"))
                q = Part(name, b, origin=m['origin'], material=m['material'], extras=m['extras'], group=e['group']); q.tags = m['tags']; q.meta = m['meta']; q.key = rec['key']; q.fresh = False
                return q
    t = time.time(); why = ''
    for nudge in (1, 1 + 2e-5, 1 - 3e-5, 1 + 7e-5):                 # at a few sizes the solid modeller trips over faces that just touch. The same part 0.02 mm to the metre larger or smaller goes through
        try:
            q0 = Params(P.path, nudge); G = G_cls(q0); q = e['fn'](q0, G, G.u); q.group = e['group']; q.tags = q.classify(); q.meta = q.measure()
            if q.meta['valid'] and q.meta['volume_m3'] > 0: break
            why = 'the solid does not close'
        except Exception as x: why = f'{type(x).__name__}: {str(x)[:120]}'; q = None
        log(f'  {name}: {why} at scale {nudge:.5f}, trying a hair beside it')
    else: raise RuntimeError(f'{name} cannot be built at bore {G.B:.0f}, stroke {G.S:.0f}: {why}')
    q.key = _sha(name, code, json.dumps(q0.read, sort_keys=True)); q.fresh = True
    export_brep(q.shape, str(CACHE / f'{q.key}.brep'))
    (CACHE / f'{q.key}.pkl').write_bytes(pickle.dumps(dict(origin=q.origin, material=q.material, extras=q.extras, tags=q.tags, meta=q.meta)))
    recs = json.loads(idx.read_text()) if idx.exists() else []
    recs = [r for r in recs if r['key'] != q.key] + [{'key': q.key, 'read': q0.read}]; idx.write_text(json.dumps(recs[-12:]))
    log(f"  {name:22s} {time.time() - t:5.1f} s  {q.meta['volume_m3'] * 7850:9.0f} kg as steel  {len(q.tags)} faces{'' if q.meta['valid'] else '  NOT VALID'}")
    return q


FIN = {  # placeholder look; the page replaces it. base colour, metallic, roughness
    'cast': ((.33, .35, .36), .6, .75), 'machined': ((.62, .63, .64), 1, .35), 'ground': ((.78, .79, .80), 1, .15),
    'painted': ((.42, .50, .47), 0, .5), 'hot': ((.35, .24, .19), .9, .6), 'chrome': ((.85, .86, .88), 1, .08),
    'bronze': ((.70, .50, .28), 1, .35), 'white_metal': ((.72, .72, .70), 1, .3), 'plate': ((.45, .47, .47), .7, .6), 'grating': ((.4, .4, .38), .8, .6)}

def yup(a): return np.stack([a[:, 0], a[:, 2], -a[:, 1]], 1)


class Glb:
    def __init__(self):
        self.bin = bytearray(); self.j = {'asset': {'version': '2.0', 'generator': 'cad/build.py'}, 'scene': 0, 'scenes': [{'nodes': []}],
                  'nodes': [], 'meshes': [], 'accessors': [], 'bufferViews': [], 'materials': [], 'buffers': []}
        self.mat = {}
    def _acc(self, arr, ctype, typ, target, minmax=False):
        while len(self.bin) % 4: self.bin.append(0)
        off = len(self.bin); b = arr.tobytes(); self.bin += b
        self.j['bufferViews'].append({'buffer': 0, 'byteOffset': off, 'byteLength': len(b), 'target': target})
        a = {'bufferView': len(self.j['bufferViews']) - 1, 'componentType': ctype, 'count': len(arr) if typ != 'SCALAR' else arr.size, 'type': typ}
        if minmax: a['min'], a['max'] = arr.min(0).tolist(), arr.max(0).tolist()
        self.j['accessors'].append(a); return len(self.j['accessors']) - 1
    def material(self, fin):
        if fin not in self.mat:
            c, m, r = FIN.get(fin, FIN['machined'])
            self.j['materials'].append({'name': fin, 'pbrMetallicRoughness': {'baseColorFactor': [*c, 1], 'metallicFactor': m, 'roughnessFactor': r}})
            self.mat[fin] = len(self.j['materials']) - 1
        return self.mat[fin]
    def mesh(self, name, P, N, T, fin):
        P = yup(P / 1000).astype('<f4'); N = yup(N); N = (N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)).astype('<f4')
        idx = T.astype('<u2' if len(P) < 65535 else '<u4').ravel()
        prim = {'attributes': {'POSITION': self._acc(P, 5126, 'VEC3', 34962, True), 'NORMAL': self._acc(N, 5126, 'VEC3', 34962)},
                'indices': self._acc(idx, 5123 if idx.dtype.itemsize == 2 else 5125, 'SCALAR', 34963), 'material': self.material(fin)}
        self.j['meshes'].append({'name': name, 'primitives': [prim]}); return len(self.j['meshes']) - 1
    def node(self, name, parent=None, mesh=None, t=None, rx=0, extras=None):
        n = {'name': name}
        if mesh is not None: n['mesh'] = mesh
        if t is not None and any(t): n['translation'] = [t[0] / 1000, t[2] / 1000, -t[1] / 1000]
        if rx: n['rotation'] = [math.sin(rx / 2), 0, 0, math.cos(rx / 2)]
        if extras: n['extras'] = extras
        self.j['nodes'].append(n); i = len(self.j['nodes']) - 1
        if parent is None: self.j['scenes'][0]['nodes'].append(i)
        else: self.j['nodes'][parent].setdefault('children', []).append(i)
        return i
    def save(self, path):
        while len(self.bin) % 4: self.bin.append(0)
        self.j['buffers'] = [{'byteLength': len(self.bin)}]
        js = json.dumps(self.j, separators=(',', ':')).encode(); js += b' ' * (-len(js) % 4)
        with open(path, 'wb') as f:
            f.write(struct.pack('<4sII', b'glTF', 2, 28 + len(js) + len(self.bin)))
            f.write(struct.pack('<I4s', len(js), b'JSON') + js + struct.pack('<I4s', len(self.bin), b'BIN\0') + self.bin)
        return Path(path).stat().st_size
