"""The opening picture and film: the engine closed but for cylinder 1, which is sawn open along the shaft. Path traced.

  page/still/film.sh OUT cad/engine.glb OPTIX        all of it, from engine.json to page/assets
  blender -b -P page/still/render.py -- --state state.json --crop slice-wide --film 0:90:1 --out f/wide.png

The crops wide and tall show the same engine with all fourteen cylinders cut open.

Metres, Blender axes = CAD axes: X along the shaft from cylinder 1, Y toward the exhaust side, Z up.
page/assets/poster.json holds the camera in page axes (x = X, y = Z, z = -Y).

What is computed and what is exaggerated
  Computed: crank angles (running.firing_order), piston, rod and valve positions, gas temperature, flame side
  temperature, burn rate, gas density, port opening: all from page/src/physics/cycle.js through state.mjs.
  Colour of the glow: Planck's law at the flame side temperature, through the CIE 1931 curves.
  Brightness of the glow: visible luminance of a grey body at that temperature times an emissivity from soot,
  then raised to the power GAMMA_EYE. Luminance falls ten million times between 2600 K and 1000 K; no film or
  screen holds that, so the power 0.25 folds it into about two hundred. THIS IS THE ONE LARGE EXAGGERATION.
  A camera set for the fire would see every other cylinder black.
  Compressed air does not glow, so nothing marks it but the bare liner.
  In the sliced picture only one bay burns: its gas is printed lower, and goes to full white only above nine tenths
  of the peak burning rate; the light on the wall and the floor follows the radiated heat, soot times T to the fourth.
  The small windows of the closed bays show no fire, for none reaches the crankcase: each bay has one lamp at its
  back, and its own guide shoes sweep past it.
  FLOOD, the second exaggeration: the light of the firing bay that comes down past the running gear is given a fall
  with distance instead of with its square, and stands a little in front of the cut. In truth the piston crown
  would hide the fire from anybody on the floor; what reaches the floor here is what an open bore would throw.
"""
import argparse, json, math, os, random, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent)); import kit as kitmod
import bpy, bmesh
import numpy as np
from mathutils import Matrix, Vector, noise as mnoise

HERE = Path(__file__).resolve().parent
ap = argparse.ArgumentParser()
ap.add_argument('--state', required=True); ap.add_argument('--glb', default=str(HERE / '../../cad/engine.glb'))
ap.add_argument('--layout', default=str(HERE / '../../cad/layout.json'))
ap.add_argument('--person', default=str(HERE / '../assets/person.glb'))
ap.add_argument('--crop', default='wide'); ap.add_argument('--out', default='out.png')
ap.add_argument('--samples', type=int, default=64); ap.add_argument('--scale', type=float, default=1)
ap.add_argument('--device', default='CPU'); ap.add_argument('--threads', type=int, default=0)
ap.add_argument('--haze', type=float, default=0.0); ap.add_argument('--region', default='')
ap.add_argument('--cam', default=''); ap.add_argument('--noise', type=float, default=0.02)
ap.add_argument('--layer', default='base'); ap.add_argument('--stage', type=float, default=8.0)   # base: all but the firing bay's own light; fire: that light alone, burning as it does at --stage degrees
ap.add_argument('--slot', action='store_true')      # thirteen bays closed, only the firing bay sliced (the slice-* crops set it)
ap.add_argument('--film', default='')                # first:last:step of frame numbers; --turn degrees a frame, from --state's crank
ap.add_argument('--mist', type=float, default=0.006)
ap.add_argument('--turn', type=float, default=4.0)
ap.add_argument('--blend', default=''); ap.add_argument('--clay', action='store_true')
A = ap.parse_args(sys.argv[sys.argv.index('--') + 1:])
S = json.loads(Path(A.state).read_text()); E = S['engine']
def engine_at(crank):
    """Every cylinder at one crank angle: slider crank for the steel, the computed cycle for the gas."""
    out = {}; n = len(S['order']); t = S['table']
    for i in range(1, n + 1):
        a = (crank - S['order'].index(i) * 360 / n + 180) % 360 - 180; k = a + 180; j = min(359, int(k)); w = math.radians(a); q = S['R'] / S['L'] * math.sin(w)
        out[i] = {'cyl': i, 'angle': a, 'drop': S['R'] * (1 - math.cos(w)) + S['L'] * (1 - math.sqrt(1 - q * q)), 'rod': -math.asin(q), **{m: v[j] + (v[j + 1] - v[j]) * (k - j) for m, v in t.items()}}
    return out
CYL = engine_at(S['crank']); CRANK_DEG = S['crank']
random.seed(4)

# ---------------------------------------------------------------- layout, as cad/build.py wrote it
B, R, L = E['geometry.bore'], S['R'], S['L']
LAY = json.loads(Path(A.layout).read_text()); HT = LAY['heights_m']; BAYS = LAY['cylinder_x_m']; N = len(BAYS)
def bay(i): return BAYS[i - 1]
Z_XH, Z_CROWN, Z_COL, Z_JOINT, Z_VALVE, FLOOR = HT['crosshead_pin_tdc'], HT['crown_rim_tdc'], HT['column_top'], HT['liner_top'], HT['valve_face_closed'], HT['oil_pan_bottom']
Z_PORT = (HT['port_bottom'] + HT['port_top']) / 2; X_MID = (BAYS[0] + BAYS[-1]) / 2

# ---------------------------------------------------------------- cameras (Blender axes; target; vertical fov)
CAMS = {
    'wide': dict(pos=(1.2, -13.2, -0.9), target=(6.67, 0.0, 3.45), fov=57.5, res=(1920, 1080), man=(1.30, -3.45, 97)),
    'tall': dict(pos=(-2.85, -6.1, -1.65), target=(1.95, 0.5, 2.95), fov=81.0, res=(1080, 2340), man=(0.95, -2.62, 97)),
    'slice-tall': dict(pos=(-6.35, -12.2, -1.15), target=(0.58, 0.0, 3.80), fov=61.5, res=(780, 1690), man=(0.75, -3.55, 60)),
    'slice-wide': dict(pos=(-6.2, -12.6, -1.1), target=(4.6, 0.0, 3.75), fov=56.0, res=(1600, 900), man=(0.35, -3.9, 60)),
}
MAN = CAMS[A.crop]['man']; PERSON = dict(at=(*MAN[:2], -2.594), turn=MAN[2]) if MAN else None       # turn: 0 faces the exhaust side, 90 the driving end. The big end cap sweeps 1.95 m from the shaft; he stays 0.4 m clear of it
if A.crop.startswith('slice'): A.slot = True
CUT_Y = 0.0
FIRE = 1                                                # the bay that lights while the visitor looks

# ---------------------------------------------------------------- light of hot gas
def planck(lam, T): return lam ** -5 / (np.exp(0.0143877 / (lam * T)) - 1)
def cie(l):  # Wyman, Sloan and Shirley 2013, fit to CIE 1931, nm
    g = lambda m, s1, s2: np.exp(-0.5 * ((l - m) * np.where(l < m, s1, s2)) ** 2)
    x = 0.362 * g(442.0, .0624, .0374) + 1.056 * g(599.8, .0264, .0323) - 0.065 * g(501.1, .0490, .0382)
    y = 0.821 * g(568.8, .0213, .0247) + 0.286 * g(530.9, .0613, .0322)
    z = 1.217 * g(437.0, .0845, .0278) + 0.681 * g(459.0, .0385, .0725)
    return x, y, z
LAM = np.arange(380, 781, 2.0)
def glow(T):
    """(luminance relative to 2600 K, linear sRGB colour of unit luminance)"""
    w = planck(LAM * 1e-9, T); X, Y, Z = [(w * c).sum() for c in cie(LAM)]
    rgb = np.array([[3.2406, -1.5372, -.4986], [-.9689, 1.8758, .0415], [.0557, -.2040, 1.0570]]) @ np.array([X, Y, Z]) / Y
    rgb = np.clip(rgb, 0, None); rgb[1] += 0.05 * rgb[0]; rgb[2] += 0.006 * rgb[0]     # film: red spills a little into the green layer, or 1200 K prints as pure red ink
    return Y / GLOW0, rgb
GLOW0 = 1.0; GLOW0 = glow(2600.0)[0]
GAMMA_EYE = 0.25
def soot(c):
    """Emissivity of the soot cloud over the bore: optical depth follows the burn rate, then burns out."""
    if phase(c) < 0 or c['xb'] <= 0: return 0.0
    kl = 2.5 * c['burn'] + 0.35 * math.exp(-phase(c) / 45)
    return 1 - math.exp(-kl)
def fire(c):
    """(brightness for the eye 0..1, colour)"""
    T = max(c['T'], c['Tb']); lum, rgb = glow(T)
    e = max(soot(c), 0.02)                      # hot CO2, water and walls: a small grey floor
    grow = min(1.0, c['xb'] / 0.22) ** 0.7 if phase(c) < 60 else 1.0      # the flame has to spread before it fills the bore
    return grow * (e * lum) ** GAMMA_EYE if T > 700 and phase(c) >= 0 else 0.0, rgb
if A.layer == 'fire':
    q = min(S['trace'], key=lambda t: abs(t['angle'] - A.stage)); CYL[FIRE].update({k: q[k] for k in ('burn', 'inj', 'T', 'Tb', 'xb')}, burning=q['angle'])      # its steel stays where the poster shows it
def phase(c): return c.get('burning', c['angle'])

# ---------------------------------------------------------------- scene
bpy.ops.wm.read_factory_settings(use_empty=True)
SC = bpy.context.scene; COL = SC.collection

# ---------------------------------------------------------------- shader writing helper
class Tree:
    def __init__(s, mat): s.t = mat.node_tree; s.t.nodes.clear(); s.out = s.t.nodes.new('ShaderNodeOutputMaterial'); s._v = None
    def n(s, kind, *ins, **kw):
        d = s.t.nodes.new('ShaderNode' + kind); names = {}
        for k, v in kw.items():
            if hasattr(d, k) and k not in d.inputs: setattr(d, k, v)
            else: names[k] = v
        for k, v in list(enumerate(ins)) + list(names.items()):
            if v is None: continue
            s.put(d.inputs[k.replace('_', ' ')] if isinstance(k, str) else d.inputs[k], v)
        return d
    def put(s, sock, v):
        if isinstance(v, bpy.types.NodeSocket): s.t.links.new(v, sock)
        elif isinstance(v, bpy.types.Node): s.t.links.new(v.outputs[0], sock)
        elif sock.type == 'RGBA' and not isinstance(v, (int, float)): sock.default_value = (*v[:3], 1)
        else: sock.default_value = v
    def m(s, op, a, b=0.0, c=0.0, clamp=False): return s.n('Math', a, b, c, operation=op, use_clamp=clamp).outputs[0]
    def vm(s, op, a, b=(0, 0, 0)): return s.n('VectorMath', a, b, operation=op).outputs[0]
    def ramp(s, v, lo, hi, a=0.0, b=1.0): return s.n('MapRange', v, lo, hi, a, b, interpolation_type='SMOOTHSTEP').outputs[0]
    def mix(s, f, a, b):
        d = s.t.nodes.new('ShaderNodeMix'); d.data_type = 'RGBA'; s.put(d.inputs[0], f); s.put(d.inputs[6], a); s.put(d.inputs[7], b); return d.outputs[2]
    def noise(s, vec, scale, detail=4, rough=0.55, dist=0.0): return s.n('TexNoise', Vector=vec, Scale=scale, Detail=detail, Roughness=rough, Distortion=dist).outputs[0]
    def xyz(s, v): return s.n('SeparateXYZ', v).outputs
    @property
    def pos(s):  # object space, offset per instance so no two bays carry the same stain
        if s._v is None:
            tc = s.t.nodes.new('ShaderNodeTexCoord').outputs['Object']; r = s.t.nodes.new('ShaderNodeObjectInfo').outputs['Random']
            s._v = s.vm('ADD', tc, s.n('CombineXYZ', s.m('MULTIPLY', r, 91.7), s.m('MULTIPLY', r, 37.1), 0.0).outputs[0])
        return s._v
    @property
    def world(s): return s.t.nodes.new('ShaderNodeNewGeometry').outputs['Position']

def newmat(name):
    m = bpy.data.materials.new(name); m.use_nodes = True; return m, Tree(m)

OIL = (0.020, 0.0105, 0.004)
def painted(name, col, rough=0.42, oil=0.5, chip=0.35, grain=0.0, metal=0.0, run=1.0, bevel=0.006, under=(0.18, 0.17, 0.16)):
    """Paint on steel: slow colour drift, runs of oil down the plate, dirt in corners, paint worn off the edges."""
    m, t = newmat(name); p = t.pos; x, y, z = t.xyz(p); wz = t.xyz(t.world)[2]
    big = t.noise(p, 0.9, 5); mid = t.noise(p, 7, 6, 0.65); fine = t.noise(p, 60, 4)
    streak = t.noise(t.n('CombineXYZ', t.m('MULTIPLY', x, 5.0), t.m('MULTIPLY', y, 5.0), t.m('MULTIPLY', z, 0.30)).outputs[0], 1.0, 6, 0.7)
    ao = t.n('AmbientOcclusion', samples=6, Distance=0.30).outputs['AO']
    low = t.ramp(wz, 3.2, -2.4)
    st = t.ramp(t.m('ADD', t.m('MULTIPLY', streak, run), t.m('ADD', t.m('MULTIPLY', big, 0.5), t.m('MULTIPLY', low, 0.22))), 0.92, 1.30)
    corner = t.ramp(t.m('ADD', ao, t.m('MULTIPLY', mid, 0.5)), 1.12, 0.55)
    dirt = t.m('MULTIPLY', t.m('MAXIMUM', t.m('MULTIPLY', st, 0.75), corner), oil, clamp=True)
    c = t.mix(t.ramp(big, 0.3, 0.7), [v * 0.82 for v in col], [min(1, v * 1.10) for v in col])
    c = t.mix(t.m('MULTIPLY', t.ramp(mid, 0.45, 0.75), 0.25), c, [v * 0.55 for v in col])
    bev = t.n('Bevel', samples=4, Radius=bevel).outputs[0]
    geo = t.t.nodes.new('ShaderNodeNewGeometry')
    edge = t.ramp(t.n('VectorMath', bev, geo.outputs['Normal'], operation='DOT_PRODUCT').outputs['Value'], 0.995, 0.86)
    worn = t.m('MULTIPLY', t.m('MULTIPLY', edge, t.ramp(fine, 0.35, 0.6)), chip, clamp=True)
    c = t.mix(worn, c, under); c = t.mix(dirt, c, OIL)
    r = t.m('ADD', t.m('ADD', rough, t.m('MULTIPLY', t.m('SUBTRACT', mid, 0.5), 0.35)), t.m('MULTIPLY', dirt, -0.22), clamp=True)
    h = t.m('ADD', t.m('MULTIPLY', fine, 0.15 + grain), t.m('ADD', t.m('MULTIPLY', mid, 0.5), t.m('MULTIPLY', st, 0.5)))
    bump = t.n('Bump', Strength=0.25 + grain * 0.5, Distance=0.004 + 0.006 * grain, Height=h, Normal=bev)
    b = t.n('BsdfPrincipled', Base_Color=c, Roughness=r, Metallic=t.m('MAXIMUM', metal, t.m('MULTIPLY', worn, 0.8)), Normal=bump.outputs[0], Coat_Weight=t.m('MULTIPLY', dirt, 0.6), Coat_Roughness=0.12)
    t.put(t.out.inputs['Surface'], b); return m

def steel(name, col=(0.56, 0.555, 0.55), rough=0.28, axis=None, lines=0.3, oil=0.5, bevel=0.004, coat=0.6):
    """Machined or ground steel under an oil film. axis: direction the tool marks run round (0 x, 2 z)."""
    m, t = newmat(name); p = t.pos; x, y, z = t.xyz(p); a = [x, y, z]
    big = t.noise(p, 1.6, 5); mid = t.noise(p, 9, 5, 0.6)
    if axis is None: tool = t.noise(p, 120, 3)
    else:
        k = [2.0, 2.0, 2.0]; k[axis] = 260.0
        tool = t.noise(t.n('CombineXYZ', *[t.m('MULTIPLY', q, w) for q, w in zip(a, k)]).outputs[0], 1.0, 3)
    ao = t.n('AmbientOcclusion', samples=4, Distance=0.2).outputs['AO']
    film = t.ramp(t.m('ADD', t.m('MULTIPLY', mid, 0.35), t.m('MULTIPLY', big, 1.0)), 0.62, 0.86)
    dirt = t.m('MULTIPLY', t.m('MAXIMUM', t.m('MULTIPLY', film, 0.55), t.ramp(ao, 0.75, 0.2)), oil, clamp=True)
    c = t.mix(dirt, t.mix(t.ramp(big, 0.35, 0.65), [v * 0.86 for v in col], col), (0.045, 0.030, 0.018))
    r = t.m('ADD', rough, t.m('ADD', t.m('MULTIPLY', t.m('SUBTRACT', tool, 0.5), 0.25), t.m('MULTIPLY', mid, 0.12)), clamp=True)
    bev = t.n('Bevel', samples=4, Radius=bevel).outputs[0]
    bump = t.n('Bump', Strength=lines, Distance=0.0008, Height=tool, Normal=bev)
    wet = t.n('Bump', Strength=0.35, Distance=0.004, Height=t.noise(p, 5, 3, 0.5, 1.0), Normal=bev)
    b = t.n('BsdfPrincipled', Base_Color=c, Roughness=r, Metallic=1.0, Normal=bump.outputs[0], Coat_Weight=coat, Coat_Roughness=0.06, Coat_Normal=wet.outputs[0], Coat_IOR=1.47)
    t.put(t.out.inputs['Surface'], b); return m

def forged(name, col=(0.33, 0.33, 0.335)):
    """Crank web: faced on a big lathe, so the tool marks run round the shaft; black oil hangs on it in broad sheets, thin where it is flung off."""
    m, t = newmat(name); o = t.n('TexCoord').outputs['Object']; p = t.pos; x, y, z = t.xyz(o)
    rad = t.m('SQRT', t.m('ADD', t.m('MULTIPLY', y, y), t.m('MULTIPLY', z, z)))
    rings = t.noise(t.n('CombineXYZ', t.m('MULTIPLY', rad, 170.0), 0.0, 0.0).outputs[0], 1.0, 2); step = t.noise(t.n('CombineXYZ', t.m('MULTIPLY', rad, 9.0), 3.3, 0.0).outputs[0], 1.0, 1)
    sheet = t.noise(p, 1.1, 3, 0.45, 1.8); run = t.noise(t.n('CombineXYZ', t.m('MULTIPLY', t.m('ARCTAN2', y, z), 5.0), t.m('MULTIPLY', rad, 0.8), t.m('MULTIPLY', x, 2.0)).outputs[0], 1.0, 4, 0.55)
    film = t.ramp(t.m('ADD', t.m('MULTIPLY', sheet, 0.65), t.m('MULTIPLY', run, 0.45)), 0.46, 0.68); ao = t.n('AmbientOcclusion', samples=4, Distance=0.25).outputs['AO']
    black = t.m('MAXIMUM', t.m('MULTIPLY', film, 0.86), t.ramp(ao, 0.7, 0.25), clamp=True)
    c = t.mix(black, t.mix(step, [v * 0.8 for v in col], col), (0.022, 0.017, 0.013))
    rgh = t.m('ADD', t.m('ADD', 0.24, t.m('MULTIPLY', rings, 0.16)), t.m('MULTIPLY', step, 0.08))
    bev = t.n('Bevel', samples=4, Radius=0.010).outputs[0]
    b1 = t.n('Bump', Strength=0.35, Distance=0.0010, Height=rings, Normal=bev); b2 = t.n('Bump', Strength=0.6, Distance=0.010, Height=t.m('ADD', film, t.m('MULTIPLY', run, 0.4)), Normal=bev)
    b = t.n('BsdfPrincipled', Base_Color=c, Roughness=rgh, Metallic=t.m('SUBTRACT', 1.0, t.m('MULTIPLY', black, 0.6)), Normal=b1.outputs[0], Coat_Weight=t.m('ADD', 0.35, t.m('MULTIPLY', film, 0.65)), Coat_Roughness=0.045, Coat_Normal=b2.outputs[0], Coat_IOR=1.48)
    t.put(t.out.inputs['Surface'], b); return m

def crown(name):
    """Crown and valve head: temper colours at the rim, soot and ash toward the middle, no paint."""
    m, t = newmat(name); p = t.pos; x, y, z = t.xyz(t.n('TexCoord').outputs['Object'])
    rad = t.m('SQRT', t.m('ADD', t.m('MULTIPLY', x, x), t.m('MULTIPLY', y, y)))
    n1 = t.noise(p, 5, 6, 0.65); n2 = t.noise(p, 40, 5)
    q = t.m('ADD', t.m('DIVIDE', rad, B / 2), t.m('MULTIPLY', t.m('SUBTRACT', n1, 0.5), 0.35))
    rampn = t.n('ValToRGB', q); cr = rampn.color_ramp
    stops = [(0.0, (0.16, 0.13, 0.11)), (0.35, (0.09, 0.075, 0.065)), (0.62, (0.22, 0.13, 0.06)), (0.76, (0.24, 0.10, 0.12)), (0.86, (0.07, 0.10, 0.26)), (0.97, (0.20, 0.22, 0.26))]
    while len(cr.elements) < len(stops): cr.elements.new(0.5)
    for e, (o, c) in zip(cr.elements, stops): e.position = o; e.color = (*c, 1)
    s = t.ramp(t.m('ADD', n1, t.m('MULTIPLY', n2, 0.3)), 0.62, 0.82)
    c = t.mix(s, rampn.outputs[0], (0.012, 0.011, 0.010))
    b = t.n('BsdfPrincipled', Base_Color=c, Roughness=t.m('ADD', 0.38, t.m('MULTIPLY', s, 0.5)), Metallic=t.m('SUBTRACT', 0.9, t.m('MULTIPLY', s, 0.9)),
            Normal=t.n('Bump', Strength=0.35, Distance=0.004, Height=t.m('ADD', n1, t.m('MULTIPLY', n2, 0.4))).outputs[0])
    t.put(t.out.inputs['Surface'], b); return m

def section(name, col=(0.25, 0.024, 0.015), flip=1):
    """The cut: dull red lead brushed on sawn iron, the draughtsman's hatch scribed faintly through it, bare metal along the edge."""
    m, t = newmat(name); p = t.pos; x, y, z = t.xyz(p)
    d = t.m('FRACT', t.m('MULTIPLY', t.m('ADD', x, t.m('MULTIPLY', z, flip)), 13.0)); line = t.ramp(t.m('ABSOLUTE', t.m('SUBTRACT', d, 0.5)), 0.05, 0.02)
    big = t.noise(p, 2.2, 5); brush = t.noise(t.n('CombineXYZ', t.m('MULTIPLY', x, 70.0), y, t.m('MULTIPLY', z, 7.0)).outputs[0], 1.0, 5, .65); saw = t.noise(t.n('CombineXYZ', t.m('MULTIPLY', x, 1.5), y, t.m('MULTIPLY', z, 240.0)).outputs[0], 1.0, 2); grit = t.noise(p, 90, 4, .7)
    geo = t.t.nodes.new('ShaderNodeNewGeometry'); bev = t.n('Bevel', samples=6, Radius=0.007).outputs[0]
    edge = t.ramp(t.n('VectorMath', bev, geo.outputs['Normal'], operation='DOT_PRODUCT').outputs['Value'], 0.985, 0.90)
    c = t.mix(t.ramp(t.m('ADD', t.m('MULTIPLY', big, .6), t.m('MULTIPLY', brush, .4)), 0.35, 0.65), [v * 0.62 for v in col], [v * 1.25 for v in col])
    c = t.mix(t.m('MULTIPLY', line, 0.40), c, [v * 0.35 for v in col]); thin = t.ramp(t.m('ADD', t.m('MULTIPLY', brush, .7), t.m('MULTIPLY', grit, .3)), 0.60, 0.70); c = t.mix(t.m('MULTIPLY', thin, 0.55), c, (0.13, 0.11, 0.10))
    c = t.mix(t.m('MULTIPLY', t.ramp(t.noise(p, 6, 6, .7), 0.58, 0.80), 0.65), c, OIL); c = t.mix(edge, c, (0.62, 0.60, 0.57))
    b = t.n('BsdfPrincipled', Base_Color=c, Roughness=t.m('ADD', t.m('SUBTRACT', 0.70, t.m('MULTIPLY', edge, 0.38)), t.m('MULTIPLY', t.m('SUBTRACT', brush, 0.5), 0.3)), Metallic=t.m('MAXIMUM', edge, t.m('MULTIPLY', thin, 0.4)), Specular_IOR_Level=0.35,
            Normal=t.n('Bump', Strength=0.55, Distance=0.0018, Height=t.m('ADD', t.m('ADD', t.m('MULTIPLY', brush, .6), t.m('MULTIPLY', saw, .5)), t.m('MULTIPLY', grit, .3)), Normal=bev).outputs[0])
    t.put(t.out.inputs['Surface'], b); return m

def flat(name, col, rough=0.6, metal=0.0, emit=None):
    m, t = newmat(name); b = t.n('BsdfPrincipled', Base_Color=col, Roughness=rough, Metallic=metal)
    if emit: t.put(b.inputs['Emission Color'], col); t.put(b.inputs['Emission Strength'], emit)
    t.put(t.out.inputs['Surface'], b); return m

CREAM = (0.56, 0.50, 0.38); GREEN = (0.150, 0.215, 0.175); GREY = (0.30, 0.32, 0.31)
M = dict(
    cream=painted('cream', CREAM, 0.40, oil=0.85, chip=0.5, run=1.05),
    green=painted('green', GREEN, 0.45, oil=0.55, chip=0.5),
    jacket=painted('jacket', GREEN, 0.5, oil=0.5, grain=0.9, chip=0.3),
    cast=painted('cast', (0.115, 0.115, 0.112), 0.55, oil=0.6, grain=1.0, chip=0.3, metal=0.35),
    lag=painted('lagging', (0.42, 0.42, 0.40), 0.36, oil=0.35, grain=0.3, chip=0.0, metal=0.85),
    machined=steel('machined', rough=0.33, lines=0.25), ground_z=steel('ground_z', (0.62, 0.62, 0.615), 0.13, axis=2, oil=0.35),
    journal=steel('journal', (0.60, 0.60, 0.595), 0.12, axis=0, oil=0.35, coat=1.0),
    web=forged('web'), bore=steel('bore', (0.30, 0.295, 0.285), 0.22, axis=2, oil=0.45, coat=0.8),
    white_metal=steel('white_metal', (0.62, 0.62, 0.60), 0.34, oil=0.5), bronze=steel('bronze', (0.58, 0.36, 0.16), 0.3, oil=0.5),
    hot=crown('crown'), red=section('red'), red2=section('red2', flip=-1), redwm=section('red_bright', (0.36, 0.16, 0.05)),
    crownwall=steel('crownwall', (0.20, 0.16, 0.14), 0.42, axis=2, oil=0.9, coat=0.3), rung=steel('rung', (0.42, 0.41, 0.40), 0.35, oil=0.8), rail=painted('rail', (0.62, 0.40, 0.03), 0.45, oil=0.5, chip=0.6),
    pipe=steel('pipe', (0.44, 0.43, 0.41), 0.35, oil=0.6), shoe=painted('shoe', (0.30, 0.31, 0.30), 0.5, oil=0.8, grain=0.8, chip=0.6, metal=0.5), rod=steel('rod', (0.50, 0.49, 0.475), 0.30, oil=0.65, coat=0.9),
    grating=steel('grating', (0.22, 0.22, 0.21), 0.5, oil=0.8, coat=0.2), black=flat('black', (0.015, 0.015, 0.015), 0.5), oil=flat('oil', (0.45, 0.24, 0.06), 0.04),
    iron=flat('iron', (0.10, 0.10, 0.10), 0.45, 0.8), weld=steel('weld', (0.28, 0.265, 0.24), 0.45, oil=0.8, coat=0.5),
)
def mat_for(part, fin):
    p = part
    if p in ('piston_crown', 'exhaust_valve', 'injector_1', 'injector_2', 'injector_3', 'cylinder_cover', 'anti_polishing_ring') and fin == 'hot': return M['hot']
    if p == 'piston_crown' and fin == 'wall': return M['crownwall']
    if fin == 'weld': return M['weld']
    if fin == 'rung': return M['rung']
    if p == 'crank_throw': return M['journal'] if fin in ('pin', 'fillet') else M['web']
    if fin in ('ground', 'shank', 'chrome'): return M['ground_z']
    if fin in ('journal', 'pin', 'collar') and p != 'liner': return M['journal']
    if p == 'liner': return M['bore'] if fin in ('bore', 'port') else M['cast']
    if fin in ('white_metal', 'bearing'): return M['white_metal']
    if fin in ('bronze', 'band'): return M['bronze']
    if fin == 'guide': return M['ground_z'] if p == 'column_frame' else M['machined']
    if fin == 'grating': return M['grating']
    if fin == 'rail': return M['rail']
    if fin == 'pipe': return M['pipe']
    if p == 'ladder': return M['rail']
    if p in ('column_door', 'cylinder_jacket', 'column_door_side', 'bedplate_side') and fin == 'painted': return M['green'] if p != 'cylinder_jacket' else M['jacket']
    if A.slot and p == 'column_door_side': return M['green']
    if p.startswith(('column', 'bedplate', 'main_bearing_cap')) and fin in ('plate', 'cast', 'painted'): return M['cream']
    if p in ('exhaust_manifold', 'exhaust_pipe'): return M['lag']
    if p == 'turbocharger': return M['green'] if fin == 'painted' else M['cast']
    if p == 'guide_shoe' and fin == 'cast': return M['shoe']
    if fin in ('painted', 'plate'): return M['green']
    if fin in ('cast', 'outside', 'water', 'inside'): return M['jacket'] if p == 'cylinder_jacket' and fin == 'cast' else M['cast']
    if p in ('con_rod', 'crosshead_cover', 'crankpin_cover', 'crosshead_pin'): return M['rod']
    return M['machined']

# ---------------------------------------------------------------- the engine, from the CAD file
KIT, PLACES = kitmod.read(A.glb)
def gather(part):
    """One bmesh in the part's own frame, with a material slot for each finish."""
    bm = bmesh.new(); mats = []
    for fin, (P, _, I) in KIT[part]['meshes'].items():
        mt = mat_for(part, fin); vs = [bm.verts.new(p) for p in P.tolist()]
        if mt not in mats: mats.append(mt)
        k = mats.index(mt)
        for a, b, c in I.tolist():
            try: f = bm.faces.new((vs[a], vs[b], vs[c])); f.material_index = k; f.smooth = True
            except ValueError: pass
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=2e-5); return bm, mats
def cut(bm, mats, red, y=0.0, axis=1, near=True):
    """Take away everything on one side of a plane (near side of y by default) and paint the cut. False: nothing is left."""
    sgn = -1 if near else 1; no = [0, 0, 0]; no[axis] = sgn; co = [0, 0, 0]; co[axis] = y
    ys = [v.co[axis] * sgn for v in bm.verts]; lim = y * sgn
    if not ys or min(ys) >= lim - 1e-4: return False
    if max(ys) <= lim + 1e-4: return True
    r = bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], dist=1e-5, plane_co=co, plane_no=no, clear_outer=True)
    ed = [e for e in r['geom_cut'] if isinstance(e, bmesh.types.BMEdge) and len(e.link_faces) <= 1]
    if ed:
        if red not in mats: mats.append(red)
        k = mats.index(red); f = bmesh.ops.triangle_fill(bm, use_beauty=True, use_dissolve=False, edges=ed, normal=no)
        for q in f['geom']:
            if isinstance(q, bmesh.types.BMFace):
                q.material_index = k; q.smooth = False
                if q.normal.dot(Vector(no)) < 0: q.normal_flip()
    return True
def finish_mesh(bm, mats, name):
    me = bpy.data.meshes.new(name); bm.normal_update(); bm.to_mesh(me)
    for m in mats: me.materials.append(m)
    me.set_sharp_from_angle(angle=math.radians(32)); return me
def put(name, me, at=(0, 0, 0), rx=0.0, M=None):
    o = bpy.data.objects.new(name, me); o.matrix_world = Matrix(M) if M is not None else Matrix.Translation(at) @ Matrix.Rotation(rx, 4, 'X'); COL.objects.link(o); return o
HIDE = () if A.slot else ('ladder',)
WHOLE = ('exhaust_manifold', 'turbocharger', 'exhaust_pipe', 'axial_detuner')      # stand behind the cut
X1 = bay(FIRE) + E['geometry.pitch'] / 2; MOVERS = []
if abs(KIT['turbocharger']['meshes']['cast'][0][:, 2].mean()) < 1:       # stand-in until the CAD puts it beside the manifold
    for _, W in PLACES['turbocharger']: W[1, 3] += 4.1; W[2, 3] += 8.2
RX = lambda a: np.array(Matrix.Rotation(a, 4, 'X'))
def levers():
    """The swinging oil pipe: lower arm on the column, upper arm on the crosshead, joint where their two circles meet."""
    lo, up = KIT['oil_lever_lower'], KIT['oil_lever_upper']; a, c0 = lo['origin'][1:3, 3], up['origin'][1:3, 3]; l1, l2 = lo['extras']['length_m'], up['extras']['length_m']
    def joint(c):
        d = c - a; n = np.linalg.norm(d); k = (l1 * l1 - l2 * l2 + n * n) / (2 * n); h = math.sqrt(max(l1 * l1 - k * k, 0)); u = d / n; return [a + u * k + s_ * h * np.array([-u[1], u[0]]) for s_ in (1, -1)]
    side = int(np.argmax([q[0] for q in joint(c0)])); j0 = joint(c0)[side]; ang = lambda v: math.atan2(v[1], v[0])
    def pose(drop): c = c0 - [0, drop]; j = joint(c)[side]; return ang(j - a) - ang(j0 - a), ang(j - c) - ang(j0 - c)
    return pose
LEVER = levers() if 'oil_lever_lower' in KIT else None
def pose():
    for o, kind, i, W in MOVERS:
        c = CYL.get(i); M = W.copy(); cr = math.radians(CRANK_DEG)
        if kind in ('piston', 'con_rod'): M[2, 3] -= c['drop']
        if kind == 'valve': M[2, 3] -= c['lift']
        if kind == 'con_rod': M = M @ RX(c['rod'])
        if kind == 'throw': M = W @ RX(math.radians(c['angle']))
        if kind == 'crank': M = RX(cr) @ W
        if kind.startswith('gear'): M = W @ RX(cr * KIT[o.name.split('.')[0]]['extras'].get('ratio', 1))
        if kind == 'oil_lever_lower': M = M @ RX(LEVER(c['drop'])[0])
        if kind == 'oil_lever_upper': M[2, 3] -= c['drop']; M = M @ RX(LEVER(c['drop'])[1])
        o.matrix_world = Matrix(M)
def mover(part, me, kind, i, W): MOVERS.append((put(f'{part}.{i}', me), kind, i, np.array(W, float)))
for ci, (part, q) in enumerate(KIT.items()):
    if part.startswith(HIDE): continue
    bm, mats = gather(part); T0 = q['origin'][:3, 3]; ride = q['ride']; red = M['red'] if ci % 2 else M['red2']
    if ride in ('piston', 'con_rod', 'valve', 'lever') or part == 'crank_throw':
        me = finish_mesh(bm, mats, part)
        for i in range(1, N + 1): W = q['origin'].copy(); W[0, 3] += bay(i); mover(part, me, 'throw' if part == 'crank_throw' else part if ride == 'lever' else ride, i, W)
    elif ride != 'fixed':
        me = finish_mesh(bm, mats, part)
        for k, (name, W) in enumerate(PLACES[part]): mover(part, me, ride, k, W)
    elif part.startswith(WHOLE):
        me = finish_mesh(bm, mats, part)
        for name, W in PLACES[part]: put(name, me, M=W)
    elif not A.slot:
        if cut(bm, mats, red, CUT_Y - T0[1]):
            me = finish_mesh(bm, mats, part)
            for name, W in PLACES[part]: put(name, me, M=W)
    else:            # everything closed but the firing bay
        whole = finish_mesh(bm.copy(), list(mats), part + '.whole'); b2 = bm.copy(); half = None; m2 = list(mats)
        if cut(b2, m2, red, CUT_Y - T0[1]): half = finish_mesh(b2, m2, part + '.cut')
        x = [v.co.x for v in bm.verts]
        for name, W in PLACES[part]:
            lo, hi = W[0, 3] + min(x), W[0, 3] + max(x)
            if hi <= X1 + 0.12:
                if half: put(name, half, M=W)
            elif lo >= X1 - 0.12 or hi - lo < 1.0: put(name, whole, M=W)
            else:
                b3 = bm.copy(); m3 = list(mats); b4 = bm.copy(); m4 = list(mats)
                if cut(b3, m3, red, X1 - W[0, 3], axis=0): put(name + '.r', finish_mesh(b3, m3, part), M=W)
                if cut(b4, m4, red, X1 - W[0, 3], axis=0, near=False) and cut(b4, m4, red, CUT_Y - T0[1]): put(name + '.s', finish_mesh(b4, m4, part), M=W)
    bm.free()
pose()

def tube_mesh(name, segs, mat, sides=6):
    """Many short round bars in one mesh: (a, b, radius)."""
    vs, fs = [], []
    for a, b, r in segs:
        a, b = Vector(a), Vector(b); d = b - a
        if d.length < 1e-6: continue
        q = d.to_track_quat('Z', 'Y'); k = len(vs)
        for e in (a, b):
            for i in range(sides): vs.append(e + q @ Vector((r * math.cos(2 * math.pi * i / sides), r * math.sin(2 * math.pi * i / sides), 0)))
        for i in range(sides): j = (i + 1) % sides; fs.append((k + i, k + j, k + sides + j, k + sides + i))
        fs.append(tuple(range(k + sides - 1, k - 1, -1))); fs.append(tuple(range(k + sides, k + 2 * sides)))
    me = bpy.data.meshes.new(name); me.from_pydata(vs, [], fs); me.materials.append(mat)
    for p in me.polygons: p.use_smooth = len(p.vertices) == 4
    return put(name, me)
# ---------------------------------------------------------------- the gas
def gas(i):
    """The gas of one bay. Like the piston it stays whole where the liner is cut, so its light can leave over the edge of the crown."""
    c = CYL[i]; bright, rgb = fire(c)
    if bright <= 0 or (A.layer == 'fire' or A.slot) and i != FIRE: return
    g_gas, g_lamp, _ = gains(c); zb = Z_CROWN - c['drop']; r = B / 2 - 0.003; top = Z_VALVE + 0.02; H = top - zb
    prof = [(0, zb - 0.05), (r, zb - 0.05), (r, Z_JOINT + 0.01), (0.28, top), (0, top)]
    bm = bmesh.new(); vs = [bm.verts.new((x, 0, z)) for x, z in prof]
    es = [bm.edges.new((vs[k], vs[k + 1])) for k in range(len(vs) - 1)]
    bmesh.ops.spin(bm, geom=vs + es, cent=(0, 0, 0), axis=(0, 0, 1), angle=2 * math.pi, steps=48, use_merge=True)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    m, t = newmat(f'gas{i}'); pos = t.n('TexCoord').outputs['Object']; x, y, z = t.xyz(pos)
    pv = t.vm('ADD', t.n('VectorRotate', pos, None, None, math.radians(phase(c) * 1.5), rotation_type='Z_AXIS').outputs[0], (i * 7.3, i * 5.1, -phase(c) * 0.004)); burning = min(1.0, c['burn'] * 1.6)
    big = t.noise(pv, 2.4, 6, 0.62, 1.4); small = t.noise(pv, 9, 6, 0.65, 0.8)
    f = t.m('ADD', t.m('MULTIPLY', big, 0.65), t.m('MULTIPLY', small, 0.35))
    rad = t.m('DIVIDE', t.m('SQRT', t.m('ADD', t.m('MULTIPLY', x, x), t.m('MULTIPLY', y, y))), r)
    # ragged edge: flame in the middle, soot and cooler gas against the wall
    body = t.ramp(t.m('ADD', rad, t.m('MULTIPLY', t.m('SUBTRACT', f, 0.5), -2.4)), 1.02, 0.45)
    down = t.m('DIVIDE', t.m('SUBTRACT', top, z), 0.20 + 0.55 * (1 - burning) + 0.35 * H)       # how far below the cover, against the reach of the flame
    core = t.m('EXPONENT', t.m('MULTIPLY', t.m('POWER', down, 1.4), -1.0))
    hot = t.m('MULTIPLY', body, t.m('ADD', t.m('MULTIPLY', core, 0.45 + 0.55 * burning), 0.55 * (1 - burning)))
    inner = np.array(rgb) / max(rgb); outer = np.array(glow(max(950, 0.68 * max(c['T'], c['Tb'])))[1]); outer /= max(outer)
    em = t.m('MULTIPLY', t.m('POWER', hot, 1.35), g_gas)
    tone = t.ramp(hot, 0.05, 0.7)
    if A.slot:      # near enough to see tongues, and dark soot between them
        lick = t.m('MULTIPLY', t.ramp(big, 0.40, 0.62, 0.04, 1.5), t.ramp(small, 0.40, 0.62, 0.20, 1.9)); em = t.m('MULTIPLY', em, lick); tone = t.ramp(t.m('MULTIPLY', lick, hot), 0.7, 2.6)
    dens = t.m('MULTIPLY', t.m('ADD', t.m('MULTIPLY', t.ramp(f, 0.42, 0.62), 0.6), t.m('MULTIPLY', t.ramp(rad, 0.6, 0.98), 0.7)), 0.15 + 3.2 * soot(c))
    t.put(t.out.inputs['Volume'], t.n('VolumePrincipled', Color=(0.10, 0.08, 0.065), Density=dens, Emission_Strength=em, Emission_Color=t.mix(tone, list(outer), list(inner))))
    me = finish_mesh(bm, [m], f'gas{i}'); bm.free(); put(f'gas.{i}', me, (bay(i), 0, 0))
    # Cycles cannot aim at a volume, so invisible lamps of the same colour carry its light out: over the crown's edge at the front, and onto the liner behind
    zt = Z_JOINT + 0.10; w = g_lamp * (0.45 + 0.55 * min(1, H / 0.8)); k = max(1, round((zt - zb) / 0.7))
    for j in range(k):
        h = zb + 0.03 + (zt - zb - 0.03) * (j + 0.5) / k
        lamp(f'fire{i}.{j}', (bay(i), -0.56 if A.slot else -0.40, h), 0.65 * w / k, inner, 0.10 if H < 0.4 else 0.16); lamp(f'fireback{i}.{j}', (bay(i), 0.05, h), (0.03 if A.slot else 0.35) * w / k, inner, 0.06 if H < 0.4 else 0.16)
    if A.slot and c['inj'] > 0.02 and phase(c) < 40: jets(i, c, inner)
def white(c):
    """1 while more than nine tenths of the peak rate burns: about 11 to 19 degrees, three frames of the film."""
    q = min(1.0, max(0.0, (c['burn'] - 0.78) / 0.17)); return q * q * (3 - 2 * q)
def heat(c):
    """Radiated heat, 1 for a black flame at 2684 K: emissivity of the soot times temperature to the fourth. What it throws on the wall is not bent by GAMMA_EYE."""
    return max(soot(c), 0.02) * (max(c['T'], c['Tb']) / 2684) ** 4 if phase(c) >= 0 and c['xb'] > 0 else 0.0
def gains(c):
    """(gas, lamps, flood). One open cylinder stands alone in the dark, so its fire is printed lower than fourteen are, and goes to full white only at the peak."""
    b = fire(c)[0] ** 1.6
    if not A.slot: return GAS_STRENGTH * b, FIRE_WATTS * b, FLOOD_WATTS * b
    w = white(c); q = heat(c); return 3.0 * b + 24 * w, 330 * q + 1350 * w, 720 * q
def jets(i, c, col):
    """The sprays: three injectors near the rim, five holes each, throwing along the swirl and a little down, burning from a hand's breadth off the nozzle."""
    w = white(c); reach = 0.46 * min(1.0, 0.35 + phase(c) / 9); rn = random.Random(11); m, t = newmat(f'gasjet{i}'); em = 3.5 + 9.0 * w
    d = t.n('Attribute', attribute_name='run').outputs['Fac']; o = t.n('TexCoord').outputs['Object']; n = t.noise(t.vm('ADD', o, (0, 0, phase(c) * 0.31)), 22, 4, .65)
    a = t.m('MULTIPLY', t.ramp(d, 1.0, 0.35), t.m('MULTIPLY', t.ramp(t.m('ADD', n, t.m('MULTIPLY', d, -0.20)), 0.22, 0.52), t.m('POWER', t.m('SUBTRACT', 1.0, t.n('LayerWeight', 0.5).outputs['Facing']), 3.0))); mixs = t.n('MixShader', a, t.n('BsdfTransparent'), t.n('Emission', Color=t.mix(d, [1.0, 0.80, 0.52], list(col)), Strength=em)); t.put(t.out.inputs['Surface'], mixs)
    vs, fs, run = [], [], []; K = 10
    for k in range(3):
        a0 = math.pi / 2 + k * 2 * math.pi / 3; nz = Vector((0.45 * math.cos(a0), 0.45 * math.sin(a0), Z_JOINT + 0.062))
        for h in range(5):
            q = a0 + math.pi - 1.40 + 0.40 * h; dr = Vector((math.cos(q), math.sin(q), -0.01 - 0.05 * (h % 2) - 0.25 * min(1, c['drop'] / 0.4))).normalized(); L_ = reach * rn.uniform(0.8, 1.05); u = dr.to_track_quat('Z', 'Y')
            for j in range(9):
                f = j / 8; ce = nz + dr * L_ * f; ra = 0.004 + 0.042 * f ** 0.9 * L_ / 0.46; kk = len(vs)
                for e in range(K): vs.append(ce + u @ Vector((ra * math.cos(2 * math.pi * e / K), ra * math.sin(2 * math.pi * e / K), 0))); run.append(f)
                if j: fs += [(kk - K + e, kk - K + (e + 1) % K, kk + (e + 1) % K, kk + e) for e in range(K)]
    me = bpy.data.meshes.new(f'gasjet{i}'); me.from_pydata(vs, [], fs); me.materials.append(m); me.attributes.new('run', 'FLOAT', 'POINT').data.foreach_set('value', run); put(f'gas.jet{i}', me, (bay(i), 0, 0))
def lamp(name, at, watts, col, radius=0.05, kind='POINT', aim=None, size=None, spot=None, cam=False):
    if A.layer == 'fire' and not name.startswith('fire'): return
    l = bpy.data.lights.new(name, kind); l.energy = watts; l.color = tuple(float(v) for v in col[:3])
    if kind == 'AREA': l.size = size or 1
    else: l.shadow_soft_size = radius
    if spot: l.spot_size = math.radians(spot); l.spot_blend = 0.6
    o = bpy.data.objects.new(name, l); o.location = at
    if aim is not None: o.rotation_euler = (Vector(aim) - Vector(at)).to_track_quat('-Z', 'Y').to_euler()
    o.visible_camera = cam; COL.objects.link(o); return o
def flood(i, watts, col):
    """See FLOOD at the top. Linear fall with distance, so the floor eleven metres down still gets its share."""
    o = lamp(f'fireflood{i}', (bay(i), -0.98, Z_JOINT + 0.15), watts, col, kind='AREA', aim=(bay(i) + 0.3, -1.5, FLOOR), size=0.55)
    l = o.data; l.shape = 'DISK'; l.spread = math.radians(105); l.use_nodes = True; nt = l.node_tree; em = next(n for n in nt.nodes if n.type == 'EMISSION'); f = nt.nodes.new('ShaderNodeLightFalloff'); f.inputs['Strength'].default_value = 1.0; nt.links.new(f.outputs['Linear'], em.inputs['Strength'])
    if A.slot and 'floor' in bpy.data.objects:      # the wet floor would mirror this invisible lamp as one brown sheet; it shall mirror the lit bay itself
        k = bpy.data.collections.get('dry') or bpy.data.collections.new('dry')
        if not k.objects: k.objects.link(bpy.data.objects['floor']); k.collection_objects[0].light_linking.link_state = 'EXCLUDE'
        o.light_linking.receiver_collection = k
GAS_STRENGTH, FIRE_WATTS, FLOOD_WATTS = 90.0, 6000.0, 900.0
WARM = glow(2850)[1] / max(glow(2850)[1]); COOL = np.array((0.80, 0.92, 1.0))
def light_fires():
    """Throw away the last instant's gas and lamps and light this one's."""
    for o in [o for o in COL.objects if o.name.startswith(('gas.', 'fire'))]: bpy.data.objects.remove(o)
    for d in (bpy.data.meshes, bpy.data.materials, bpy.data.lights):
        for q in [q for q in d if q.users == 0 and q.name.startswith(('gas', 'fire'))]: d.remove(q)
    for i in range(1, N + 1):
        gas(i); b, c = fire(CYL[i])
        if A.slot and i != FIRE: continue
        if CYL[i]['port'] > 0.02 and A.layer != 'fire': lamp(f'fireport{i}', (bay(i), 0.80, Z_PORT), 70 * CYL[i]['port'], (0.80, 0.92, 1.0), 0.06)      # a lamp left in the scavenge receiver shines in through the uncovered ports
        if b > 0.05 and (A.layer != 'fire' or i == FIRE): flood(i, gains(CYL[i])[2], np.array(c) / max(c))
light_fires()

# ---------------------------------------------------------------- caged work lamps
ON = 0.0 if A.layer == 'fire' else 1.0
M['bulb'] = flat('bulb', list(WARM), emit=60.0 * ON); M['bulbcool'] = flat('bulbcool', list(COOL), emit=90.0 * ON)
def caged(at, watts=55, hang=0.8, col=None, bulb='bulb'):
    at = Vector(at); segs = []
    for k in range(6):
        a = k * math.pi / 3; pr = [(0.03, 0.07), (0.052, 0.02), (0.052, -0.07), (0.03, -0.115), (0.0, -0.125)]
        pts = [at + Vector((r * math.cos(a), r * math.sin(a), h)) for r, h in pr]
        segs += [(p, q, 0.0022) for p, q in zip(pts, pts[1:])]
    for h, r in ((0.02, .052), (-0.07, .052)):
        ring = [at + Vector((r * math.cos(k * math.pi / 6), r * math.sin(k * math.pi / 6), h)) for k in range(13)]
        segs += [(p, q, 0.0022) for p, q in zip(ring, ring[1:])]
    tube_mesh('cage', segs, M['iron'], 5)
    cab = [at + Vector((0.03 * math.sin(5 * s), 0.02 * s, 0.15 + hang * s)) for s in np.linspace(0, 1, 8)]
    tube_mesh('cable', [(at + Vector((0, 0, .06)), at + Vector((0, 0, .16)), 0.022)] + [(p, q, 0.006) for p, q in zip(cab, cab[1:])], M['black'], 8)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.028, location=at + Vector((0, 0, -0.03)), segments=16, ring_count=10)
    o = bpy.context.object; o.scale.z = 1.5; o.data.materials.append(M[bulb]); o.visible_shadow = False
    lamp('work', at + Vector((0, 0, -0.03)), watts, WARM if col is None else col, 0.045)
# bay lamps where the live page has them, hung in front of the cut; not every bay
if A.slot:       # one lamp at the back of every closed bay. The guide shoes sweep past it, so each small window goes dark once a turn, about its own top, in firing order
    for i in range(1, N + 1):
        if i != FIRE: caged((bay(i) - 0.34, 0.98, 4.32), 46, 0.25)
else:
    for i, w in {3: 60, 6: 60, 9: 60, 12: 60}.items(): caged((bay(i) - 0.58, -1.02, 3.55), w, 1.0)
    for i, w in {2: 60, 5: 60, 9: 60, 13: 60}.items(): caged((bay(i) + 0.70, 1.30, Z_COL + 5.0), w, 1.4)
# ---------------------------------------------------------------- the place: an engine room, dark, never empty
def boxes(name, bs, mat):
    vs, fs = [], []
    for x0, x1, y0, y1, z0, z1 in bs:
        k = len(vs); vs += [(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]
        fs += [tuple(k + q for q in f) for f in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3))]
    me = bpy.data.meshes.new(name); me.from_pydata(vs, [], fs); me.materials.append(mat); return put(name, me)
M['hull'] = painted('hull', (0.13, 0.155, 0.150), 0.5, oil=0.5, chip=0.2); M['deckhead'] = painted('deckhead', (0.014, 0.017, 0.018), 0.75, oil=0.6, chip=0.0)
def floor():
    m, t = newmat('floor'); p = t.world; x, y, z = t.xyz(p)
    big = t.noise(p, 0.30, 4, 0.5, 0.4); mid = t.noise(p, 3.0, 6, 0.6)
    near = t.ramp(y, -5.5, -0.5)          # oil gathers along the engine
    wet = t.ramp(t.m('ADD', big, t.m('MULTIPLY', near, 0.20)), 0.30, 0.66)      # one thin film over all of it, only deeper or shallower: no dry islands with an edge
    sx = t.m('ABSOLUTE', t.m('SUBTRACT', t.m('FRACT', t.m('DIVIDE', x, 2.4)), 0.5)); sy = t.m('ABSOLUTE', t.m('SUBTRACT', t.m('FRACT', t.m('DIVIDE', y, 1.5)), 0.5))   # plate seams
    seam = t.m('MAXIMUM', t.ramp(sx, 0.4965, 0.4985), t.ramp(sy, 0.4945, 0.4975))
    c = t.mix(t.ramp(mid, 0.3, 0.7), (0.012, 0.012, 0.011), (0.020, 0.019, 0.017)); c = t.mix(wet, c, (0.0035, 0.0027, 0.002)); c = t.mix(t.m('MULTIPLY', seam, 0.6), c, (0.004, 0.003, 0.002))
    # long slow ripples, and plates that lie a hair out of level: they break a reflection into strips
    rip = t.noise(t.n('CombineXYZ', t.m('MULTIPLY', x, 0.9), t.m('MULTIPLY', y, 2.6), 0.0).outputs[0], 1.0, 3, 0.5, 0.5); small = t.noise(t.n('CombineXYZ', t.m('MULTIPLY', x, 5.0), t.m('MULTIPLY', y, 13.0), 0.0).outputs[0], 1.0, 3, 0.5)
    h = t.m('ADD', t.m('ADD', rip, t.m('MULTIPLY', small, 0.10)), t.m('MULTIPLY', seam, t.m('MULTIPLY', t.m('SUBTRACT', 1.0, wet), -0.10)))
    rgh = t.m('ADD', 0.022, t.m('MULTIPLY', t.m('SUBTRACT', 1.0, wet), 0.13))
    b = t.n('BsdfPrincipled', Base_Color=c, Roughness=rgh, Normal=t.n('Bump', Strength=0.55, Distance=0.010, Height=h).outputs[0], IOR=1.5)
    t.put(t.out.inputs['Surface'], b)
    me = bpy.data.meshes.new('floor'); me.from_pydata([(-40, -40, FLOOR), (70, -40, FLOOR), (70, 16, FLOOR), (-40, 16, FLOOR)], [], [(0, 1, 2, 3)]); me.materials.append(m); put('floor', me)
floor()
bs = [(-14, 40, 13.0, 13.1, FLOOR, 24)]
for k in range(17): bs.append((-13 + 3.2 * k - .012, -13 + 3.2 * k + .012, 12.2, 13.0, FLOOR, 24)); bs.append((-13 + 3.2 * k - .12, -13 + 3.2 * k + .12, 12.18, 12.2, FLOOR, 24))
for z in (1.2, 4.6, 8.0, 11.4, 14.8): bs += [(-14, 40, 12.45, 13.0, z, z + .015), (-14, 40, 12.43, 12.45, z - .08, z + .08)]
boxes('side_shell', bs, M['hull'])
bs = [(-11.1, -11.0, -14, 13, FLOOR, 24), (36, 36.1, -14, 13, FLOOR, 24)] + [(-11, -10.75, -12 + 1.1 * k, -12 + 1.1 * k + .015, FLOOR, 24) for k in range(24)] + [(35.75, 36, -12 + 1.1 * k, -12 + 1.1 * k + .015, FLOOR, 24) for k in range(24)]
boxes('bulkheads', bs, M['deckhead'])
bs = [(-12, 38, -14, 13, 23.0, 23.05)] + [(-12 + 3.6 * k, -12 + 3.6 * k + .02, -14, 13, 22.0, 23.0) for k in range(14)] + [(-12 + 3.6 * k - .12, -12 + 3.6 * k + .14, -14, 13, 21.98, 22.0) for k in range(14)]
boxes('deckhead', bs, M['deckhead'])
pipes = [((-12, 11.4, z), (38, 11.4, z), r) for z, r in ((2.2, .16), (2.75, .11), (3.2, .11), (9.0, .28), (9.7, .14), (12.6, .2))]
pipes += [((x, 11.7, FLOOR), (x, 11.7, 14.5), .13) for x in (-6, -5.4, 27, 28.1, 29)]
tube_mesh('pipes', pipes, M['green'], 14)
for x, y, z, w in ((-7.5, 11.5, 7.0, 110), (3.0, 11.2, 7.0, 60), (13, 11.2, 7.0, 60), (27.5, 11.0, 7.2, 130), (31, 5, 2.0, 60), (-8, 6, 1.5, 60)):
    caged((x, y, z), w, 1.5)
# the shop at night: four big soft lamps on the left, high, raking along the section, so every plate has a lit face, an edge and a shadow
KEY = np.array((0.86, 0.94, 1.0))
for x, w in ((-9.0, 330), (-1.0, 210), (7.0, 110), (15.0, 70)): lamp(f'key{x}', (x, -8.5, 10.5), w * (1.7 if A.slot else 1), KEY, kind='AREA', aim=(x + 9.5, 0, 3.0), size=2.6)      # cold lamp white, so the fire is the only warm thing that moves
lamp('sky', (X_MID - 4, -20, 13.0), 620, (0.42, 0.62, 1.0), kind='AREA', aim=(X_MID, 0, 2), size=16)      # night sky through the casing: lifts the shadows, cool
SC.world = bpy.data.worlds.new('w'); SC.world.use_nodes = True
SC.world.node_tree.nodes['Background'].inputs[0].default_value = (0.35, 0.5, 0.8, 1); SC.world.node_tree.nodes['Background'].inputs[1].default_value = 0.004 * ON

if A.slot:       # number one's enamel plate, wired to the slice
    M['enamel'] = flat('enamel', (0.80, 0.79, 0.73), 0.18); M['ink'] = flat('ink', (0.012, 0.012, 0.014), 0.3); at = Vector((bay(FIRE) + 0.70, -0.06, Z_COL + 1.55))
    tube_mesh('tag', [(at, at + Vector((0, -0.012, 0)), 0.20), (at + Vector((0, 0.002, 0)), at + Vector((0, -0.006, 0)), 0.215)], M['enamel'], 40)
    cu = bpy.data.curves.new('one', 'FONT'); cu.body = str(FIRE); cu.size = 0.36; cu.extrude = 0.002; cu.align_x = 'CENTER'; cu.align_y = 'CENTER'; cu.materials.append(M['ink']); o = bpy.data.objects.new('one', cu); o.location = at + Vector((0, -0.0135, 0)); o.rotation_euler = (math.pi / 2, 0, 0); COL.objects.link(o)
# ---------------------------------------------------------------- the person
def dress(obs):
    """Worn cloth: oil at the thighs, cuffs and belly, sweat and rubbing elsewhere."""
    def cloth(name, col, rough=0.85, stain=1.0):
        m, t = newmat(name); p = t.n('TexCoord').outputs['Object']; x, y, z = t.xyz(p); a = t.noise(p, 5, 6, .65); b = t.noise(p, 22, 5, .6); w = t.noise(p, 700, 2)
        low = t.ramp(z, 1.15, 0.2); g = t.m('MULTIPLY', t.ramp(t.m('ADD', t.m('ADD', a, t.m('MULTIPLY', b, 0.35)), t.m('MULTIPLY', low, 0.16)), 0.66, 0.92), stain, clamp=True)
        c = t.mix(t.ramp(b, .3, .7), [v * .82 for v in col], col); c = t.mix(t.m('MULTIPLY', g, 0.85), c, (0.045, 0.030, 0.018))
        t.put(t.out.inputs['Surface'], t.n('BsdfPrincipled', Base_Color=c, Roughness=t.m('SUBTRACT', rough, t.m('MULTIPLY', g, 0.3)), Sheen_Weight=0.25, Normal=t.n('Bump', Strength=0.25, Distance=0.002, Height=t.m('ADD', w, b)).outputs[0])); return m
    def skin():
        m, t = newmat('skin2'); p = t.n('TexCoord').outputs['Object']; a = t.noise(p, 14, 5); g = t.ramp(t.noise(p, 9, 6, .7), .55, .75)
        c = t.mix(a, (0.50, 0.27, 0.18), (0.62, 0.36, 0.25)); c = t.mix(t.m('MULTIPLY', g, 0.45), c, (0.06, 0.035, 0.02))
        b = t.n('BsdfPrincipled', Base_Color=c, Roughness=0.42, Subsurface_Weight=0.15, Subsurface_Scale=0.01); t.put(t.out.inputs['Surface'], b); return m
    new = {'suit': cloth('suit2', (0.60, 0.57, 0.49)), 'vest': cloth('vest2', (0.95, 0.20, 0.010), 0.7, 0.8), 'band': flat('band', (0.85, 0.87, 0.88), 0.25, 0.3), 'skin': skin(), 'helmet': flat('helmet2', (0.86, 0.85, 0.80), 0.25)}
    for o in obs:
        if o.type == 'MESH':
            for k in o.material_slots:
                b = k.material.name.split('.')[0] if k.material else ''
                if b in new: k.material = new[b]
def person():
    at = Vector(PERSON['at']); f = Path(A.person)
    if f.exists():
        before = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=str(f)); new = [o for o in bpy.data.objects if o not in before]
        dress(new); top = next(o for o in new if o.name.startswith('person_lamp')); keep = {top, *top.children_recursive}
        for o in new:
            if o not in keep: bpy.data.objects.remove(o)
        top.parent = None; top.rotation_mode = 'XYZ'; top.matrix_world = Matrix.Translation(at) @ Matrix.Rotation(math.radians(PERSON['turn']), 4, 'Z')
        bpy.context.view_layer.update()
        lp = [o for o in keep if o.name.startswith('lamp_at')]
        return lp[0].matrix_world.translation.copy() if lp else at + Vector((.3, -.3, 1.3))
    # stand-in until page/still/person.py has run
    suit = painted('suit', (0.42, 0.13, 0.025), 0.8, oil=0.4, chip=0); skin = flat('skin', (0.35, 0.19, 0.12), 0.5); hat = flat('hat', (0.75, 0.75, 0.72), 0.3)
    tube_mesh('p1', [(at + Vector((s * .1, 0, .06)), at + Vector((s * .09, 0, .9)), .085) for s in (-1, 1)] + [(at + Vector((0, 0, .85)), at + Vector((0, 0, 1.45)), .17), (at + Vector((.2, 0, 1.42)), at + Vector((.42, -.25, 1.25)), .055), (at + Vector((-.2, 0, 1.42)), at + Vector((-.24, 0, .85)), .055)], suit, 12)
    for r, z, m in ((.105, 1.62, skin), (.13, 1.69, hat)):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=at + Vector((0, 0, z))); bpy.context.object.data.materials.append(m)
    return at + Vector((.45, -.30, 1.22))
if PERSON:
    hand = person(); lamp('hand', hand, 260, COOL, 0.05)
    # falling oil and a breath of mist in the light of his lamp. A turn lasts 0.588 s and the drops fall by it, so the film loops
    DROPS = [(Vector((bay(FIRE) + random.uniform(-0.75, 0.75), random.uniform(-0.75, 0.1), 0)) if A.slot else hand + Vector((random.uniform(-1.3, 1.6), random.uniform(0.15, 1.5), 0)), random.random(), random.uniform(0.2, 1.2), random.uniform(0.0035, 0.006)) for _ in range(70)]
    dm, dt_ = newmat('mist'); q = dt_.pos; x, y, z = dt_.xyz(q); far = dt_.n('VectorMath', dt_.world, tuple(hand), operation='DISTANCE').outputs['Value']
    dt_.put(dt_.out.inputs['Volume'], dt_.n('VolumeScatter', Color=(0.93, 0.96, 1.0), Density=dt_.m('MULTIPLY', dt_.ramp(far, 2.6, 0.3), dt_.m('MULTIPLY', dt_.ramp(dt_.noise(q, 1.4, 4, .55, 1.0), .35, .7), A.mist)), Anisotropy=0.45))
    if A.mist > 0: boxes('mistbox', [(hand.x - 2.6, hand.x + 2.6, hand.y - 1.4, hand.y + 2.4, FLOOR + 0.002, hand.z + 2.4)], dm)
def rain():
    for o in [o for o in COL.objects if o.name.startswith('drops')]: bpy.data.objects.remove(o)
    if not PERSON or A.layer == 'fire': return
    T = 60 / E['rating.speed']; segs = []
    for at, ph, v0, rad in DROPS:
        t = ((CRANK_DEG / 360 + ph) % 1) * T; z = 0.9 - v0 * t - 4.905 * t * t; v = v0 + 9.81 * t
        if z > FLOOR: segs.append((Vector((at.x, at.y, z)), Vector((at.x, at.y, z - 0.012 - 0.0045 * v)), rad))
    tube_mesh('drops', segs, M['oil'], 6)
if PERSON:
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.045, location=hand); bpy.context.object.data.materials.append(M['bulbcool']); bpy.context.object.visible_shadow = False
rain()
if A.slot: light_fires()          # again, now that there is a floor to keep the flood off

if A.haze > 0:
    m, t = newmat('haze'); t.put(t.out.inputs['Volume'], t.n('VolumeScatter', Color=(0.9, 0.92, 1.0), Density=A.haze, Anisotropy=0.35))
    o = boxes('haze', [(-10.9, 35.9, -24, 12.1, FLOOR + 0.001, 15.4)], m)
if A.clay:
    m = flat('clay', (.5, .5, .5)); SC.view_layers[0].material_override = m; lamp('clay', (0, -20, 20), 9000, (1, 1, 1), kind='AREA', aim=(10, 0, 3), size=20)

# ---------------------------------------------------------------- camera
C = dict(CAMS[A.crop])
if A.cam: C.update(json.loads(A.cam))
cam = bpy.data.cameras.new('cam'); co = bpy.data.objects.new('cam', cam); COL.objects.link(co); SC.camera = co
pos, tgt = Vector(C['pos']), Vector(C['target'])
co.location = pos; co.rotation_euler = (tgt - pos).to_track_quat('-Z', 'Y').to_euler()
cam.sensor_fit = 'VERTICAL'; cam.angle_y = math.radians(C['fov']); cam.clip_start = 0.05; cam.clip_end = 200
SC.render.resolution_x, SC.render.resolution_y = [int(round(v * A.scale)) for v in C['res']]
if A.region:
    q = [float(v) for v in A.region.split(',')]; r = SC.render; r.use_border = r.use_crop_to_border = True
    r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = q
page = lambda v: [round(v[0], 4), round(v[2], 4), round(-v[1], 4)]
Path(A.out).with_suffix('.json').write_text(json.dumps(dict(position=page(pos), target=page(tgt), fov=C['fov'], crank=S['crank'], size=C['res'])))

# ---------------------------------------------------------------- render
SC.render.engine = 'CYCLES'; cy = SC.cycles
if A.device != 'CPU':
    pr = bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type = A.device; pr.get_devices()
    for d in pr.devices: d.use = d.type == A.device; print('device', d.name, d.type, d.use)
    cy.device = 'GPU'
elif A.threads: SC.render.threads_mode = 'FIXED'; SC.render.threads = A.threads
cy.samples = A.samples; cy.use_adaptive_sampling = True; cy.adaptive_threshold = A.noise
cy.use_denoising = True; cy.denoising_use_gpu = A.device != 'CPU'; cy.denoiser = 'OPENIMAGEDENOISE'; cy.denoising_input_passes = 'RGB_ALBEDO_NORMAL'
cy.max_bounces = 8; cy.diffuse_bounces = 4; cy.glossy_bounces = 4; cy.volume_bounces = 1; cy.transparent_max_bounces = 16
cy.sample_clamp_indirect = 6; cy.sample_clamp_direct = 60; cy.caustics_reflective = cy.caustics_refractive = False
cy.use_light_tree = True; cy.volume_step_rate = 1.5; cy.volume_max_steps = 256
SC.view_settings.view_transform = 'AgX'; SC.view_settings.look = 'AgX - Medium High Contrast'; SC.view_settings.exposure = C.get('ev', 0.0)
im = SC.render.image_settings; im.file_format = 'PNG'; im.color_depth = '8' if A.film else '16'; im.color_mode = 'RGB'; im.compression = 40
if A.out.endswith('.exr'): im.file_format = 'OPEN_EXR'; im.color_depth = '16'; im.exr_codec = 'ZIP'       # scene light, for develop.py
SC.render.filepath = str(Path(A.out).resolve())
if not A.out.endswith('.exr'):
  SC.use_nodes = True; nt = SC.node_tree; nt.nodes.clear()
  rl = nt.nodes.new('CompositorNodeRLayers'); gl = nt.nodes.new('CompositorNodeGlare'); gl.glare_type = 'FOG_GLOW'; gl.quality = 'HIGH'; gl.threshold = 1.2; gl.size = 8; gl.mix = -0.82
  cp = nt.nodes.new('CompositorNodeComposite'); nt.links.new(rl.outputs['Image'], gl.inputs[0]); nt.links.new(gl.outputs[0], cp.inputs[0])
if A.blend: bpy.ops.wm.save_as_mainfile(filepath=str(Path(A.blend).resolve()))
elif A.film:
    SC.render.use_persistent_data = True; f0, f1, df = [int(v) for v in A.film.split(':')]; o = Path(A.out).resolve()
    for f in range(f0, f1, df):
        CRANK_DEG = S['crank'] + f * A.turn; CYL = engine_at(CRANK_DEG); pose(); light_fires(); rain()
        SC.render.filepath = str(o.with_name(f'{o.stem}-{f:03d}{o.suffix}')); bpy.ops.render.render(write_still=True); print('frame', f, flush=True)
else: bpy.ops.render.render(write_still=True); print('wrote', A.out)
