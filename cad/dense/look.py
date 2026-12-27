"""Materials and light in Cycles.
mat(word) turns a word of kit.MATERIALS into a full material at true scale (metres). workshop(sc, c, r, floor) puts a part into a machine shop. quality(sc, spp) sets the render, the film look and the lens.
Nothing is painted as a picture: every surface is worked out from the place on the piece, its own random number, how near an edge or a corner is, and what sits above it (dirt runs down from there).
Before each render tag() looks at every mesh once and writes on it the axis it was turned about (tc, ta, tk), so tool marks run round the right centre, and for hoses and lagged pipes how far along and round the pipe a point lies.
The shop round the part is 'Machine Shop 02' from polyhaven.com, free for any use (CC0)."""
import bpy, math, re, ast, os, sys, urllib.request
import numpy as np
from mathutils import Vector
_src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'kit.py')).read(); MATERIALS = ast.literal_eval(re.search(r'^MATERIALS = (\{.*?^ ?.*?\})\s*$', _src, re.S | re.M).group(1))
TUNE = {'cast_painted_green': (.155, .30, .215), 'steel_painted_green': (.155, .30, .215), 'cast_painted_grey': (.36, .40, .39), 'steel_painted_grey': (.36, .40, .39)}   # the engine's one green, from the photographs of the Korean build
_m = {}

# ------------------------------------------------------------------ a small language for shader nodes
class S:
    """A value inside a material. Calculate with it as with a number."""
    def __init__(s, g, o): s.g, s.o = g, o
    def __add__(a, b): return a.g.m('ADD', a, b)
    def __sub__(a, b): return a.g.m('SUBTRACT', a, b)
    def __mul__(a, b): return a.g.m('MULTIPLY', a, b)
    def __truediv__(a, b): return a.g.m('DIVIDE', a, b)
    def __pow__(a, b): return a.g.m('POWER', a, b)
    def __rsub__(a, b): return a.g.m('SUBTRACT', b, a)
    __radd__ = __add__; __rmul__ = __mul__
class G:
    def __init__(s, nt): s.nt = nt; s.c = {}
    def put(s, i, v):
        if isinstance(v, S): s.nt.links.new(v.o, i)
        elif isinstance(v, (tuple, list)) and i.type == 'RGBA': i.default_value = (*v[:3], 1)
        else: i.default_value = v
    def n(s, kind, props=None, out=0, **ins):
        q = s.nt.nodes.new('ShaderNode' + kind)
        for k, v in (props or {}).items(): setattr(q, k, v)
        for k, v in ins.items(): s.put(q.inputs[int(k[1:]) if k[0] == '_' else k.replace('_', ' ')], v)
        return S(s, q.outputs[out])
    def m(s, op, a, b=0.0, c=0.0): return s.n('Math', dict(operation=op), _0=a, _1=b, _2=c)
    def v(s, op, a, b=None, out=0, scale=None):
        k = dict(_0=a)
        if b is not None: k['_1'] = b
        if scale is not None: k['Scale'] = scale
        return s.n('VectorMath', dict(operation=op), out, **k)
    def once(s, key, f):
        if key not in s.c: s.c[key] = f()
        return s.c[key]
    # what a point knows about itself
    @property
    def rnd(s): return s.once('rnd', lambda: s.n('ObjectInfo', out='Random'))
    def rand(s, k): return s.m('FRACT', s.rnd * k)
    @property
    def P(s): return s.once('P', lambda: s.n('NewGeometry', out='Position'))
    @property
    def N(s): return s.once('N', lambda: s.n('NewGeometry', out='Normal'))
    @property
    def raw(s): return s.once('raw', lambda: s.n('TexCoord', out='Object'))
    @property
    def O(s): return s.once('O', lambda: s.v('ADD', s.raw, s.n('CombineXYZ', X=s.rnd * 31, Y=s.rnd * 57, Z=s.rnd * 23)))    # the piece's own place in the texture: no two castings match
    def xyz(s, v): q = s.nt.nodes.new('ShaderNodeSeparateXYZ'); s.nt.links.new(v.o, q.inputs[0]); return [S(s, o) for o in q.outputs]
    def vec(s, x, y, z): return s.n('CombineXYZ', X=x, Y=y, Z=z)
    @property
    def nz(s): return s.once('nz', lambda: s.xyz(s.N)[2])
    @property
    def far(s): return s.once('far', lambda: s.n('CameraData', out='View Distance'))
    def near(s, d): return s.step(s.far, d * 2.5, d * .6)                          # 1 close by, 0 far away: detail finer than a pixel is noise
    # patterns
    def noise(s, v, scale, detail=3.0, rough=.55, dist=0.0, dim='3D'):
        k = dict(Scale=float(scale), Detail=float(detail), Roughness=rough, Distortion=dist); k['W' if dim == '1D' else 'Vector'] = v; return s.n('TexNoise', dict(noise_dimensions=dim), 0, **k)
    def cells(s, v, scale, feature='F1', out='Distance'): return s.n('TexVoronoi', dict(feature=feature), out, Vector=v, Scale=float(scale))
    def step(s, x, a, b, lo=0.0, hi=1.0): return s.n('MapRange', dict(interpolation_type='SMOOTHSTEP'), 0, Value=x, From_Min=a, From_Max=b, To_Min=lo, To_Max=hi)
    def lin(s, x, a, b, lo=0.0, hi=1.0): return s.n('MapRange', None, 0, Value=x, From_Min=a, From_Max=b, To_Min=lo, To_Max=hi)
    def mix(s, f, a, b):
        q = s.nt.nodes.new('ShaderNodeMix'); q.data_type = 'RGBA'; s.put(q.inputs[0], f); s.put(q.inputs[6], a); s.put(q.inputs[7], b); return S(s, q.outputs[2])
    def mixf(s, f, a, b): return s.n('Mix', None, 0, Factor=f, A=a, B=b)
    def tint(s, c, h=.5, sat=1.0, val=1.0): return s.n('HueSaturation', None, 0, Color=c, Hue=h, Saturation=sat, Value=val)
    # shape
    def bevel(s, r): return s.once(('bev', r), lambda: s.n('Bevel', dict(samples=6), 0, Radius=r))
    def bump(s, h, dist, normal=None, strength=1.0):
        k = dict(Height=h, Distance=dist, Strength=strength)
        if normal is not None: k['Normal'] = normal
        return s.n('Bump', None, 0, **k)
    def ao(s, d, normal=None, inside=False, local=False):
        k = dict(Distance=d)
        if normal is not None: k['Normal'] = normal
        return s.n('AmbientOcclusion', dict(samples=6, inside=inside, only_local=local), 1, **k)
    @property
    def edge(s): return s.once('edge', lambda: s.step(s.ao(s.m('MAXIMUM', s.attr('te', 'Fac'), .0002), inside=True, local=True), .96, .55))      # 1 on a sharp outer edge. It looks 6 mm into the solid, less in thin pieces (te, from tag), or a whole plate would count as edge
    @property
    def corner(s): return s.once('corner', lambda: s.step(s.ao(.07), .8, .25))                              # 1 deep in a corner or beside another piece
    @property
    def runs(s):
        """Dirt that comes down from whatever sticks out above, in streaks."""
        def f():
            x, y, z = s.xyz(s.P); up = s.v('NORMALIZE', s.v('ADD', s.v('SCALE', s.N, scale=.55), (0, 0, 1))); above = s.step(s.ao(.32, normal=up), .97, .45)
            v = s.vec(x * 95, y * 95, z * 2.2 + s.rnd * 9); st = s.step(s.noise(v, 1, 3, .5), .5, .72) * s.step(s.noise(s.vec(x * 9, y * 9, s.rnd * 5), 1, 2), .42, .66); return above * st * s.step(s.m('ABSOLUTE', s.nz), .8, .3)
        return s.once('runs', f)
    def attr(s, name, out='Vector'): return s.n('Attribute', dict(attribute_type='OBJECT', attribute_name=name), out)

def finish(g, b, **k):
    for n, v in k.items(): g.put(b.inputs[n.replace('_', ' ')], v)
OILY, RUST, PRIMER = (.03, .017, .008), (.16, .055, .018), (.42, .08, .035)

# ------------------------------------------------------------------ families
def painted(g, b, col, rough, cast):
    """Thick gloss enamel by brush and spray gun: a cast or rolled skin below, sags, wear on edges and handled pieces down to primer and steel, oil below the joints, a darker tide line low down. Each piece has had its own coat: some old and chalky, a few fresh."""
    O = g.O; r1, r2, r3 = g.rand(7.13), g.rand(13.7), g.rand(23.9); big, mid = g.noise(O, 1.3, 3), g.noise(O, 26, 3)
    if cast: skin = g.noise(O, 13, 2) * 1.5 + g.noise(O, 95, 3, .6) * .5 * g.near(9) + g.noise(O, 620, 2) * .1 * g.near(2.2)
    else: skin = g.noise(O, 5, 2) * .9 + g.noise(O, 300, 1) * .035 * g.near(3)
    x, y, z = g.xyz(g.P); wall = g.step(g.m('ABSOLUTE', g.nz), .5, .2); sag = g.step(g.noise(g.vec(x * 42, y * 42, z * 3.1), 1, 1), .66, .8) * wall * g.near(7); skin = skin + sag * (.13 if cast else .1)
    hand = g.attr('wr', 'Fac'); rub = g.edge * (.62 + hand * .3 + (g.noise(O, 170, 4, .65) - .5) * 1.5 + (g.noise(O, 5, 2) - .5) * 1.9); touch = hand * g.step(g.noise(O, 21, 4, .6), .56, .68) * .85; wear = g.m('MAXIMUM', rub, touch); chip = g.step(wear, .74, .8); steel = g.step(wear, .92, .99)     # no edge and no hand: no wear
    fresh, old = g.step(r3, .86, .87), g.step(r3, .5, .0); c = g.tint(col, .5 + (r1 - .5) * .026, .95 + (r2 - .5) * .2 - old * .2 + fresh * .12, .93 + (r1 - .5) * .2 + (big - .5) * .22 + old * .07 - fresh * .05)
    tide = g.step(z + (g.noise(g.vec(x * 1.1, y * 1.1, z * .5), 1, 4, .6) - .5) * 1.5, .25, -1.5); ledge = g.step(g.nz, .75, .97); grime = g.m('MINIMUM', 1.0, g.corner * (.34 + big * .4) + g.runs * .55 + ledge * g.step(big, .5, .72) * .16 + tide * .42 + hand * mid * .3)
    c = g.mix(grime * .78, c, g.mix(big, OILY, (.075, .05, .026))); c = g.mix(chip, c, g.mix(g.step(r2, .3, .35), PRIMER, (.2, .2, .19))); c = g.mix(steel, c, (.3, .28, .26))
    ro = g.mixf(grime, rough * .8 + (mid - .5) * .12 + old * .2 - fresh * .08, .32); ro = g.mixf(chip, ro, .55)
    base = g.bump(skin, .0021 if cast else .0011, g.bevel(.005 if cast else .0022)); base = g.bump(chip, -.00022, base)
    finish(g, b, Base_Color=c, Roughness=ro, Metallic=steel, Normal=base, Coat_Weight=(1.0 - chip) * (.62 - old * .4), Coat_Roughness=.07 + old * .16 + mid * .06 + grime * .2, Coat_Normal=base, Specular_IOR_Level=.5)
def bare_dirt(g, amount=1.0): return g.m('MINIMUM', 1.0, (g.corner * .8 + g.runs * .6) * amount)
def cast(g, b, col, rough, alu=False):
    """Sand-cast skin left bare."""
    O = g.O; r = g.rand(7.1); mid = g.noise(O, 22, 4); sand = g.noise(O, 420, 2) * .22 * g.near(3) + g.noise(O, 85, 3) * .6 * g.near(10) + g.noise(O, 12, 2) * 1.5; d = bare_dirt(g)
    c = g.mix(mid, tuple(q * .72 for q in col), tuple(min(1, q * 1.22) for q in col)); c = g.mix(g.edge * .45 * g.step(g.noise(O, 60, 4), .4, .62), c, (.5, .5, .49)); c = c if alu else g.mix(g.step(g.noise(O, 7, 5, .62), .57, .78) * .45, c, RUST); c = g.mix(d * .75, c, OILY); c = g.tint(c, .5, 1.0, .85 + r * .3)
    finish(g, b, Base_Color=c, Metallic=.92 if alu else .7, Roughness=rough * .8 + mid * .3 - g.edge * .15, Normal=g.bump(sand, .0024, g.bevel(.004)))
def forged(g, b, col, rough):
    """Hammered and scaled: blue black oxide with paler flakes, soft hollows."""
    O = g.O; flake = g.step(g.noise(O, 17, 6, .7), .34, .72); hollow = g.noise(O, 5, 2) * 2.4 + g.noise(O, 24, 3) * .5 + flake * .1; d = bare_dirt(g)
    c = g.mix(flake, (.105, .10, .102), tuple(q * .92 for q in col)); c = g.mix(g.step(g.noise(O, 11, 4), .58, .8) * .5, c, RUST); c = g.mix(g.edge * .5 * g.step(g.noise(O, 60, 4), .4, .62), c, (.42, .41, .4)); c = g.mix(d * .7, c, OILY)
    finish(g, b, Base_Color=c, Metallic=g.mixf(flake, .55, .95), Roughness=rough * .8 + flake * .16, Normal=g.bump(hollow, .0022, g.bevel(.005)))
def turned_marks(g):
    """(tone, tangent, k): tool marks. Round parts: rings about the axis found by tag(). Others: overlapping sweeps of a face mill, as on the crank webs."""
    rel = g.v('SUBTRACT', g.raw, g.attr('tc')); ax = g.attr('ta'); k = g.attr('tk', 'Fac'); along = g.v('DOT_PRODUCT', rel, ax, 'Value'); out = g.v('SUBTRACT', rel, g.v('SCALE', ax, scale=along)); r = g.v('LENGTH', out, None, 'Value')
    s = along + r * 1.0 + g.rnd * 40; ring = g.noise(s, 300, 5, .62, dim='1D'); tr = g.v('CROSS_PRODUCT', ax, out)
    no = g.n('VectorTransform', dict(vector_type='NORMAL', convert_from='WORLD', convert_to='OBJECT'), 0, Vector=g.N); nx, ny, nzz = [g.m('ABSOLUTE', q) for q in g.xyz(no)]; X, Y, Z = g.xyz(g.raw)
    ix = g.m('GREATER_THAN', nx, .6); iy = g.m('GREATER_THAN', ny, .6) * (1.0 - ix); iz = (1.0 - ix) * (1.0 - iy)
    u = Y * ix + X * iy + X * iz; v = Z * ix + Z * iy + Y * iz; w, R = .11, .085; q = v / w + g.rnd * 5; row = g.m('FLOOR', q); vl = (g.m('FRACT', q) - .5) * w; root = g.m('SQRT', R * R - vl * vl)
    arc = g.noise(u + root + row * 3.37, 190, 6, .72, dim='1D'); lean = vl / root; tu = g.vec(iy * lean + iz * lean, ix * lean + iz, ix + iy)
    tone = g.mixf(k, arc, ring); t = g.n('Mix', dict(data_type='VECTOR'), 1, _0=k, _4=tu, _5=tr); return tone, g.n('VectorTransform', dict(vector_type='VECTOR', convert_from='OBJECT', convert_to='WORLD'), 0, Vector=t), k
def machined(g, b, col, rough, fine):
    """Turned, milled (fine = 1) or ground (fine = .25) metal with a film of oil: never a mirror."""
    O = g.O; r1, r2 = g.rand(7.1), g.rand(19.3); tone, tan, k = turned_marks(g); film = g.noise(O, 9, 4, .6); d = bare_dirt(g, .8); scr = g.step(g.noise(g.v('MULTIPLY', O, (1, 14, 3)), 60, 3), .68, .72) * .12
    c = g.mix(tone, tuple(q * (1 - .3 * fine) for q in col), tuple(min(1, q * (1 + .2 * fine)) for q in col)); c = g.mix(g.step(film, .5, .8) * (.3 + r1 * .3), c, tuple(a * q for a, q in zip((.62, .5, .36), col))); c = g.mix(d, c, OILY); c = g.mix(g.step(g.noise(O, 38, 5, .7), .66, .8) * .3 * r2 * fine, c, RUST)
    ro = rough * (.85 + r1 * .3) + (tone - .5) * .28 * fine + (film - .5) * .16 + scr + .045
    finish(g, b, Base_Color=g.tint(c, .5, 1.0, .88 + r2 * .2), Metallic=1.0, Roughness=ro, Anisotropic=.35 + .4 * fine, Anisotropic_Rotation=.25, Tangent=tan, Normal=g.bump(tone * g.near(5), .00016 * fine, g.bevel(.0022)))
def bright(g, b, col, rough):
    """Bolts, nuts and brass fittings: drawn or milled, handled, knocked at the corners, a little oil in the corners."""
    O = g.O; r1, r2 = g.rand(7.1), g.rand(19.3); mid = g.noise(O, 34, 4, .55); fine = g.noise(g.v('MULTIPLY', O, (1, 1, 9)), 420, 3) * g.near(3); d = bare_dirt(g)
    c = g.mix(mid, tuple(q * .7 for q in col), tuple(min(1, q * 1.12) for q in col)); c = g.mix(g.step(mid, .55, .8) * r1 * .6, c, tuple(a * q for a, q in zip((.5, .36, .24), col))); c = g.mix(d * .9, c, OILY)
    finish(g, b, Base_Color=g.tint(c, .5, 1.0, .72 + r2 * .4), Metallic=1.0, Roughness=rough + (mid - .5) * .3 + r1 * .14, Normal=g.bump(fine * .6 + g.noise(O, 130, 2), .00025, g.bevel(.0013)))
def zinc(g, b, col, rough, spangle):
    """Zinc plate (grey, a few yellow) or hot-dip galvanised with its frost flowers."""
    O = g.O; r1 = g.rand(7.1); d = bare_dirt(g); mid = g.noise(O, 40, 4)
    if spangle:
        q = g.xyz(g.cells(g.v('ADD', O, g.v('SCALE', g.n('TexNoise', None, 1, Vector=O, Scale=70.0), scale=.012)), 85, out='Color'))[0]; c = g.mix(q, tuple(a * .86 for a in col), tuple(min(1, a * 1.1) for a in col)); c = g.mix(g.step(g.noise(O, 6, 4), .42, .7) * .7, c, (.5, .51, .5)); ro = rough + (q - .5) * .16; h = q * .2 + mid
    else: c = g.mix(g.step(r1, .9, .92) * .35, g.mix(mid, tuple(a * .75 for a in col), col), (.5, .4, .2)); ro = rough + (mid - .5) * .3; h = mid
    finish(g, b, Base_Color=g.tint(g.mix(d * .85, c, OILY), .5, 1.0, .8 + r1 * .3), Metallic=.9, Roughness=ro, Normal=g.bump(h, .0003, g.bevel(.0013)))
def blackened(g, b, col, rough):
    """Drawn or oil-blacked steel: even dark blue black. On pipes fine lines run along the length (tag() says how); a thin film of oil, rubbed only where a clamp or a neighbour touches."""
    O = g.O; k = g.attr('hk', 'Fac'); c0, s0, _ = g.xyz(g.n('Attribute', dict(attribute_name='hc'), 'Vector')); along = g.n('Attribute', dict(attribute_name='hs'), 'Fac'); ln = g.noise(g.vec(c0 * 21, s0 * 21, along * 1.1 + g.rnd * 9), 1, 4, .6); tone = g.mixf(k, g.noise(O, 160, 2), ln); film = g.noise(O, 2.1, 2, .4)
    c = g.mix(tone, (.020, .0235, .030), (.036, .041, .050)); c = g.mix(g.corner * g.step(g.noise(O, 130, 3), .42, .62) * .3, c, (.17, .17, .17)); c = g.mix(g.edge * g.step(g.noise(O, 70, 3), .5, .7) * .4, c, (.3, .3, .3))
    finish(g, b, Base_Color=g.tint(c, .5, 1.0, .85 + g.rand(7.1) * .3), Metallic=.55, Roughness=rough * .92 + (tone - .5) * .1 - g.step(film, .45, .7) * .1, Normal=g.bump(tone * g.near(3), .00012, g.bevel(.0013)))
def mill(g, b, col, rough):
    """Rolled plate with its scale: grey blue, long smears, rust freckles."""
    O = g.O; m = g.noise(g.v('MULTIPLY', O, (1, 5, 5)), 6, 5, .62); c = g.mix(m, tuple(q * .6 for q in col), tuple(q * 1.35 for q in col)); c = g.mix(g.step(g.noise(O, 24, 5, .68), .58, .74) * .65, c, RUST); c = g.mix(bare_dirt(g) * .7, c, OILY); finish(g, b, Base_Color=c, Metallic=.65, Roughness=rough * .75 + m * .3, Normal=g.bump(g.noise(O, 90, 4) * .4 + g.noise(O, 5, 2), .0012, g.bevel(.002)))
def heat(g, b, col, rough):
    """Steel that has been hot: straw, brown, purple and blue bands wandering over it."""
    O = g.O; tone, tan, k = turned_marks(g); h = g.noise(O, 3.4, 4, .55, .4) + (g.noise(O, 40, 3) - .5) * .12; c = g.mix(g.step(h, .3, .44), (.42, .38, .33), (.36, .27, .17)); c = g.mix(g.step(h, .44, .56), c, (.22, .15, .12)); c = g.mix(g.step(h, .56, .66) * .8, c, (.12, .125, .16)); c = g.mix(g.step(h, .64, .78), c, (.15, .135, .125)); c = g.mix(bare_dirt(g) * .8, c, (.02, .018, .016)); finish(g, b, Base_Color=c, Metallic=.95, Roughness=rough + (tone - .5) * .2, Anisotropic=.4, Anisotropic_Rotation=.25, Tangent=tan, Normal=g.bump(tone * g.near(5) * .5 + g.noise(O, 30, 3), .0003, g.bevel(.002)))
def copper(g, b, col, rough):
    """Pink where it was bent last week, brown elsewhere."""
    O = g.O; m = g.noise(O, 3.2, 3, .45) * .85 + g.noise(O, 40, 2) * .08 + g.rand(7.1) * .34 - .1; c = g.mix(g.step(m, .2, .85), (.50, .23, .14), (.27, .13, .075)); c = g.mix(g.step(g.noise(O, 55, 4), .7, .8) * .12, c, (.08, .2, .16)); c = g.mix(bare_dirt(g) * .8, c, OILY); finish(g, b, Base_Color=c, Metallic=.95, Roughness=rough + g.step(m, .2, .85) * .16, Normal=g.bump(g.noise(O, 60, 3), .0004, g.bevel(.0013)))
def lagging(g, b, col, rough):
    """Thin polished sheet over wool: it bulges between its screws, has dents and wiping marks."""
    O = g.O; dent = g.step(g.cells(O, 2.6), .0, .16); wave = g.noise(O, 3.1, 2) * 2.0 + g.noise(O, 9, 2) * .55 - dent * .3; wipe = g.noise(g.v('MULTIPLY', O, (6, 1, 1)), 40, 4, .7); blot = g.noise(O, 5, 5, .6); c = g.mix(blot, tuple(q * .8 for q in col), tuple(min(1, q * 1.12) for q in col)); c = g.mix(g.step(g.noise(O, 1.7, 4), .6, .8) * .45, c, (.36, .25, .13)); c = g.mix(bare_dirt(g) * .8, c, (.05, .035, .022))
    finish(g, b, Base_Color=g.tint(c, .5, 1.0, .85 + g.rnd * .2), Metallic=1.0, Roughness=rough * .7 + (wipe - .5) * .2 + blot * .16, Normal=g.bump(wave, .011, g.bevel(.002)))
def woven(g, turns, step_m):
    """Height of a plain weave laid round a hose: tag() has written how far along (hs) and which way round (hc) each point is."""
    a = g.n('Attribute', dict(attribute_name='hs'), 'Fac'); hc = g.n('Attribute', dict(attribute_name='hc'), 'Vector'); c, s, _ = g.xyz(hc); th = g.m('ARCTAN2', s, c) / (2 * math.pi) * turns; p = a / step_m
    u, v = th + p, th - p; pu, pv = g.m('PINGPONG', u, .5) * 2, g.m('PINGPONG', v, .5) * 2; over = g.m('SINE', u * math.pi) * g.m('SINE', v * math.pi); over = g.step(over, -.25, .25); f = lambda q: g.m('SQRT', g.m('MAXIMUM', 1.0 - (q * 2 - 1.0) * (q * 2 - 1.0) * .9, 0.0))
    return g.mixf(over, g.m('ABSOLUTE', g.m('SINE', u * math.pi)), g.m('ABSOLUTE', g.m('SINE', v * math.pi))), u, v, over
def braid(g, b, col, rough):
    h, u, v, over = woven(g, 24.0, .0085); wires = g.mixf(over, g.m('SINE', v * math.pi * 14), g.m('SINE', u * math.pi * 14)); d = 1.0 - g.step(h, .05, .55); c = g.mix(g.noise(g.O, 14, 4), tuple(q * .8 for q in col), tuple(min(1, q * 1.3) for q in col)); c = g.mix(d * .85, c, (.03, .025, .02)); c = g.mix(bare_dirt(g) * .6, c, OILY)
    finish(g, b, Base_Color=c, Metallic=1.0, Roughness=rough + g.noise(g.O, 60, 2) * .12, Normal=g.bump((h * 1.0 + wires * .07) * g.near(8), .0011))
def cloth(g, b, col, rough):
    """Glass cloth, sewn tight and brushed with sealer; grey and brown where hands and oil have been."""
    O = g.O; x, y, z = g.xyz(O); w = g.m('SINE', (x + z) * 2600) * g.m('SINE', (y - z) * 2600); wr = g.noise(g.v('MULTIPLY', O, (1, 1, 1.7)), 11, 4, .5, .6) * 2; m = g.noise(O, 6, 5, .6); c = g.mix(g.step(m, .35, .75), col, tuple(a * q for a, q in zip((.62, .56, .45), col))); c = g.mix(bare_dirt(g) * .8, c, (.1, .065, .035)); finish(g, b, Base_Color=c, Roughness=rough, Sheen_Weight=.15, Normal=g.bump(wr + w * .05 * g.near(2), .006, g.bevel(.006)))
def rubber(g, b, col, rough):
    O = g.O; m = g.noise(O, 35, 4); dust = g.step(g.nz, .2, 1.0) * g.step(m, .3, .7) * .22; finish(g, b, Base_Color=g.tint(g.mix(dust, col, (.22, .2, .17)), .5, 1.0, .8 + g.rnd * .5), Roughness=rough * .8 + m * .25, Normal=g.bump(m, .0004, g.bevel(.0012)))
def plane(g):
    """(u, v) in the plane a face lies in, from the piece's own axes, and the three switches x, y, z."""
    no = g.n('VectorTransform', dict(vector_type='NORMAL', convert_from='WORLD', convert_to='OBJECT'), 0, Vector=g.N); nx, ny, _ = [g.m('ABSOLUTE', q) for q in g.xyz(no)]; X, Y, Z = g.xyz(g.raw); ix = g.m('GREATER_THAN', nx, .6); iy = g.m('GREATER_THAN', ny, .6) * (1.0 - ix); iz = (1.0 - ix) * (1.0 - iy); return Y * ix + X * iy + X * iz, Z * ix + Z * iy + Y * iz, ix, iy, iz
def checker(g, b, col, rough, metal):
    """Checker plate: tears 28 mm long, 7 wide, 2 high, each at right angles to its neighbours. Worn bright where people walk, oil between them."""
    O = g.O; u, v, *_ = plane(g); p, q = (u + v) / (.030 * 1.414), (u - v) / (.030 * 1.414); odd = g.m('FLOORED_MODULO', g.m('FLOOR', p) + g.m('FLOOR', q), 2.0); fp, fq = g.m('FRACT', p) - .5, g.m('FRACT', q) - .5; a, w = g.mixf(odd, fp, fq), g.m('ABSOLUTE', g.mixf(odd, fq, fp)); tear = g.step(.118 * (1.0 - (a / .47) * (a / .47)) - w, -.012, .05)
    walk, oil = g.step(g.noise(g.P, .9, 4, .55), .4, .66), g.step(g.noise(g.P, 1.7, 5, .6), .46, .68); fine = g.noise(O, 55, 4); worn = tear * walk * g.step(fine, .3, .6); d = g.m('MINIMUM', 1.0, (1.0 - tear) * (oil * .75 + .15) + g.corner * .5)
    c = g.tint(g.mix(fine, tuple(k * .82 for k in col), tuple(min(1, k * 1.2) for k in col)), .5, 1.0, .85 + g.rnd * .3); c = g.mix(worn * (.8 if metal else .55), c, (.36, .36, .35)); c = g.mix(d * .8, c, (.022, .018, .014))
    finish(g, b, Base_Color=c, Metallic=.85 if metal else worn * .8, Roughness=rough + (fine - .5) * .2 - oil * (1.0 - tear) * .16 - worn * .06, Normal=g.bump(tear * g.near(11) + fine * .04, .002, g.bevel(.0015)))
def wood(g, b, col, rough): O = g.O; m = g.noise(g.v('MULTIPLY', O, (1, 12, 12)), 9, 6, .65, .5); finish(g, b, Base_Color=g.mix(m, tuple(q * .5 for q in col), tuple(q * 1.35 for q in col)), Roughness=rough + m * .2, Normal=g.bump(m, .001, g.bevel(.002)))
def soot(g, b, col, rough): O = g.O; m = g.noise(O, 40, 6, .7); finish(g, b, Base_Color=g.mix(g.step(m, .4, .7), col, (.075, .06, .05)), Roughness=rough, Normal=g.bump(m, .0016, g.bevel(.002)))
def cutface(g, b, col, rough):
    """A sawn face brushed over with matt paint; every piece its own shade, so that neighbours part."""
    O = g.O; u, v, *_ = plane(g); st = g.noise(g.vec(u * 9, v * 210, g.rnd * 40), 1, 4, .6); c = g.tint(col, .5 + (g.rand(5.3) - .5) * .014, .95 + g.rand(9.7) * .1, .80 + g.rnd * .40); c = g.tint(c, .5, 1.0, .93 + st * .14); finish(g, b, Base_Color=c, Roughness=.62 + st * .16, Normal=g.bump(st * g.near(3), .00025, g.bevel(.0014)))
CUT = dict(steel=(.36, .03, .022), iron=(.17, .018, .016), ochre=(.46, .25, .045), black=(.017, .017, .018), pale=(.42, .38, .29))        # paint on a cut face: steel red, cast iron dark red, bronze and white metal ochre, rubber black, lagging pale
def cut_kind(word):
    fam = MATERIALS.get(word, ('paint',))[0]; return 'ochre' if word in ('bronze', 'brass', 'copper', 'white_metal', 'plate_brass') else 'iron' if fam in ('cast', 'cast_paint', 'cast_alu') else 'black' if fam in ('rubber', 'braid') else 'pale' if fam in ('cloth', 'wood') else 'steel'
def cut_mat(kind):
    k = 'cut ' + kind
    if k not in _m: m = bpy.data.materials.new(k); m.use_nodes = True; cutface(G(m.node_tree), m.node_tree.nodes['Principled BSDF'], CUT[kind], .6); _m[k] = m
    return _m[k]
def mat(word):
    if word in _m: return _m[word]
    fam, col, rough, metal = MATERIALS[word]; col = TUNE.get(word, col); m = bpy.data.materials.new(word); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; g = G(nt); b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if word == 'cut_face': cutface(g, b, col, rough)
    elif fam == 'glass':        # light must reach what lies behind it, so shadows pass
        finish(g, b, Transmission_Weight=1.0, IOR=1.46, Roughness=g.step(g.noise(g.O, 25, 4), .55, .8) * .07); tr, mx = nt.nodes.new('ShaderNodeBsdfTransparent'), nt.nodes.new('ShaderNodeMixShader'); tr.inputs[0].default_value = (.93, .96, .95, 1); g.put(mx.inputs[0], g.n('LightPath', out='Is Shadow Ray')); nt.links.new(b.outputs[0], mx.inputs[1]); nt.links.new(tr.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], nt.nodes['Material Output'].inputs[0])
    elif word == 'dial': finish(g, b, Base_Color=g.tint(col, .5, 1.0, .9 + g.noise(g.O, 30, 3) * .12), Roughness=.6)
    elif fam == 'lamp': finish(g, b, Emission_Color=col, Emission_Strength=14.0)
    elif fam == 'oil': finish(g, b, Transmission_Weight=.85, IOR=1.47)
    else: dict(checker=lambda: checker(g, b, col, rough, metal), cast_paint=lambda: painted(g, b, col, rough, True), paint=lambda: painted(g, b, col, rough, False), cast=lambda: cast(g, b, col, rough), cast_alu=lambda: cast(g, b, col, rough, True), forged=lambda: forged(g, b, col, rough), turned=lambda: machined(g, b, col, rough, 1.0), ground=lambda: machined(g, b, col, rough, .25),
        bright=lambda: bright(g, b, col, rough), zinc=lambda: zinc(g, b, col, rough, False), galv=lambda: zinc(g, b, col, rough, True), blackened=lambda: blackened(g, b, col, rough), mill=lambda: mill(g, b, col, rough), heat=lambda: heat(g, b, col, rough), copper=lambda: copper(g, b, col, rough),
        lagging=lambda: lagging(g, b, col, rough), cloth=lambda: cloth(g, b, col, rough), braid=lambda: braid(g, b, col, rough), rubber=lambda: rubber(g, b, col, rough), wood=lambda: wood(g, b, col, rough), soot=lambda: soot(g, b, col, rough)).get(fam, lambda: (print('look.py: no such family', fam, 'taken as paint'), painted(g, b, col, rough, False)))()
    _m[word] = m; return m

# ------------------------------------------------------------------ what each mesh is
def _axis(C, F, A):
    """The line that the normals of a turned part all pass through: (centre, axis, how well it fits)."""
    best = (9, C.mean(0), np.array([0, 0, 1.])); size = np.linalg.norm(np.ptp(C, 0)) + 1e-9
    try: pc = np.linalg.eigh(np.cov(C.T))[1].T if len(C) > 8 else []
    except Exception: pc = []
    for a in [np.array([0, 0, 1.]), np.array([1., 0, 0]), np.array([0, 1., 0]), *pc]:
        q = F - np.outer(F @ a, a); l = np.linalg.norm(q, axis=1); k = l > .4
        if k.sum() < 6 or A[k].sum() < .04 * A.sum(): continue
        q = q[k] / l[k, None]; w = A[k]; M = np.einsum('n,nij->ij', w, np.eye(3) - np.einsum('ni,nj->nij', q, q)) + np.outer(a, a) * w.sum() * 1e-3; p = C[k]; rhs = np.einsum('n,ni->i', w, p - q * (q * p).sum(1)[:, None]) + a * (a @ C.mean(0)) * w.sum() * 1e-3
        if np.linalg.cond(M) > 1e6: continue
        c = np.linalg.solve(M, rhs); e = p - c; e -= np.outer(e @ a, a); e -= q * (e * q).sum(1)[:, None]; err = math.sqrt((w * (e ** 2).sum(1)).sum() / w.sum()) / size
        if err < best[0] - .004: best = (err, c, a)
    return best[1], best[2], best[0]
def _hose(me, V):
    """Writes along (hs) and round (hc) on a bent round pipe, solid or hollow. Its radius comes from neighbouring points of the skin: how far apart they lie over how much their normals differ. False when the piece is no pipe."""
    n = np.zeros(len(V) * 3, 'f4'); me.vertices.foreach_get('normal', n); n = n.reshape(-1, 3).astype(float); E = np.zeros(len(me.edges) * 2, 'i4'); me.edges.foreach_get('vertices', E); E = E.reshape(-1, 2); dv, dn = V[E[:, 0]] - V[E[:, 1]], n[E[:, 0]] - n[E[:, 1]]; ln = np.linalg.norm(dn, axis=1); k = (ln > .04) & (ln < .8) & ((dv * dn).sum(1) > 0)
    if k.sum() < 24: return False
    R = float(np.quantile(np.linalg.norm(dv[k], axis=1) / ln[k], .12)); m = V - n * R; key = np.unique(np.round(m / (R * .3)).astype(int), axis=0, return_inverse=True)[1].reshape(-1); q = key.max() + 1; cen = np.zeros((q, 3)); np.add.at(cen, key, m); cnt = np.bincount(key, minlength=q); cen /= cnt[:, None]; good = np.where(cnt >= 7)[0]
    if not 2 <= len(good) <= 3000: return False
    left = cen[good]; i = int(np.argmax(((left - left.mean(0)) ** 2).sum(1))); order = []; free = np.ones(len(left), bool); p = left[i]
    for _ in range(len(left)): d = ((left - p) ** 2).sum(1); d[~free] = 1e9; i = int(np.argmin(d)); free[i] = False; order.append(i); p = left[i]
    P = left[order]; keep = np.concatenate([[True], np.linalg.norm(np.diff(P, axis=0), axis=1) > R * .15]); P = P[keep]
    if len(P) < 2 or np.linalg.norm(P[-1] - P[0]) + np.linalg.norm(np.ptp(P, 0)) < R * 2: return False
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]); T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1)[:, None] + 1e-12; X = [np.cross(T[0], [0, 0, 1.] if abs(T[0][2]) < .9 else [1., 0, 0])]; X[0] /= np.linalg.norm(X[0]) + 1e-12
    for t in T[1:]: x = X[-1] - t * (X[-1] @ t); X.append(x / (np.linalg.norm(x) + 1e-12))
    X = np.array(X); Y = np.cross(T, X); hs = np.zeros(len(V), 'f4'); hc = np.zeros((len(V), 3), 'f4')
    for a in range(0, len(V), 2000):
        d = V[a:a + 2000]; u = P[:-1][None] ; w = (P[1:] - P[:-1])[None]; t = np.clip(((d[:, None] - u) * w).sum(2) / ((w ** 2).sum(2) + 1e-15), 0, 1); f = u + w * t[:, :, None]; j = ((d[:, None] - f) ** 2).sum(2).argmin(1); i = np.arange(len(d)); e = d - f[i, j]; near = j + (t[i, j] > .5); hs[a:a + 2000] = s[j] + t[i, j] * (s[j + 1] - s[j]); hc[a:a + 2000, 0] = (e * X[near]).sum(1) / R; hc[a:a + 2000, 1] = (e * Y[near]).sum(1) / R
    ok = np.abs(np.hypot(hc[:, 0], hc[:, 1]) - 1) < .12
    if ok.mean() < .4: return False
    me.attributes.new('hs', 'FLOAT', 'POINT').data.foreach_set('value', hs); me.attributes.new('hc', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', hc.ravel()); return True
HANDLED = ('handle', 'handrail', 'hand rail', 'rung', 'tread', 'lever', 'dog', 'latch', 'wing nut', 'thumb', 'knob', 'cock')
def tag(*_):
    for me in bpy.data.meshes:
        if 'tk' in me or not len(me.polygons): continue
        n = len(me.polygons); C = np.zeros(n * 3, 'f4'); F = np.zeros(n * 3, 'f4'); A = np.zeros(n, 'f4'); me.polygons.foreach_get('center', C); me.polygons.foreach_get('normal', F); me.polygons.foreach_get('area', A); C, F = C.reshape(-1, 3).astype(float), F.reshape(-1, 3).astype(float); k = slice(None, None, max(1, n // 3000)); word = me.materials[0].name.split('.')[0] if me.materials and me.materials[0] else ''; nm = me.name.split(':')[-1].lower()
        try: c, a, e = _axis(C[k], F[k], A[k].astype(float) + 1e-12)
        except Exception as x: print('tag', me.name, x); c, a, e = C.mean(0), (0, 0, 1), 1
        me['te'] = float(min(.006, 1.5 * abs((C * F * A[:, None]).sum()) / 3 / max(A.sum(), 1e-12)))      # three quarters of the thickness, for a plate twice its volume over its area
        me['tc'] = [float(q) for q in c]; me['ta'] = [float(q) for q in a]; me['tk'] = 1.0 if e < .05 else 0.0; me['wr'] = 1.0 if any(q in nm for q in HANDLED) else .35 if any(q in nm for q in ('bolt', 'nut', 'screw')) else 0.0; me['hk'] = 0.0
        if len(me.materials) > 1 and me.materials[1] and me.materials[1].name.startswith('cut_face'): me.materials[1] = cut_mat(cut_kind(word))
        if word in ('braid', 'steel_black') and len(me.vertices) < 60000:
            V = np.zeros(len(me.vertices) * 3, 'f4'); me.vertices.foreach_get('co', V)
            try: me['hk'] = 1.0 if _hose(me, V.reshape(-1, 3).astype(float)) else 0.0
            except Exception as x: print('hose', me.name, x)

# ------------------------------------------------------------------ the shop and the camera
def area(sc, name, loc, at, size, power, col=(1, .96, .9), seen=False):
    l = bpy.data.lights.new(name, 'AREA'); l.shape = 'RECTANGLE'; l.size, l.size_y = size; l.energy = power; l.color = col; o = bpy.data.objects.new(name, l); o.location = loc; o.rotation_euler = (Vector(at) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); o.visible_camera = seen; sc.collection.objects.link(o); return o
def shop_picture():
    """The surroundings: kept beside the meshes on every box, fetched once."""
    p = os.environ.get('SHOP_HDR', 'machine_shop_02_4k.hdr')
    if not os.path.isfile(p):
        try: q = p + f'.{os.getpid()}'; urllib.request.urlretrieve('https://dl.polyhaven.org/file/ph-assets/HDRIs/hdr/4k/machine_shop_02_4k.hdr', q); os.replace(q, p)
        except Exception as e: print('Error: no surroundings', e); return None
    return p
def surroundings(sc, strength=1.0, turn=0.0):
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; nt = w.node_tree; bg = nt.nodes['Background']; p = shop_picture()
    if not p: bg.inputs[0].default_value = (.5, .54, .58, 1); bg.inputs[1].default_value = .45; return
    e = nt.nodes.new('ShaderNodeTexEnvironment'); e.image = bpy.data.images.load(p); mp = nt.nodes.new('ShaderNodeMapping'); tc = nt.nodes.new('ShaderNodeTexCoord'); mp.inputs['Rotation'].default_value[2] = math.radians(turn); nt.links.new(tc.outputs['Generated'], mp.inputs['Vector']); nt.links.new(mp.outputs[0], e.inputs[0]); nt.links.new(e.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = strength
def concrete(r):
    """Shop floor: worn grey paint over concrete, joints, oil stains; it fades into the surroundings far out."""
    m = bpy.data.materials.new('floor'); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; g = G(nt); P = g.P; x, y, z = g.xyz(P); big, mid = g.noise(P, .7, 5, .6), g.noise(P, 7, 5, .65); fine = g.noise(P, 120, 3); joint = g.m('MINIMUM', g.m('ABSOLUTE', g.m('FRACT', x / 3) - .5), g.m('ABSOLUTE', g.m('FRACT', y / 3) - .5)) * 3; cut = g.step(joint, .012, .004)
    stain = g.step(g.noise(P, 1.3, 5, .62), .56, .7); c = g.mix(big, (.13, .125, .115), (.25, .24, .22)); c = g.mix(mid * .5, c, (.14, .135, .125)); c = g.mix(stain * .75, c, (.035, .03, .026)); c = g.mix(cut, c, (.03, .028, .025)); finish(g, b, Base_Color=c, Roughness=.34 + mid * .35 - stain * .12, Normal=g.bump(mid + fine * .15 * g.near(5) - cut * 1.5, .0016))
    o = nt.nodes['Material Output']; tr = nt.nodes.new('ShaderNodeBsdfTransparent'); mx = nt.nodes.new('ShaderNodeMixShader'); cen = g.n('TexCoord', out='Object'); g.put(mx.inputs[0], g.step(g.v('LENGTH', cen, None, 'Value'), r * 4.2, r * 2.4)); nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(b.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], o.inputs[0]); return m
def workshop(sc, c, r, floor):
    surroundings(sc, .8, 200); q = max(r, .3); p = q * q * 30
    for i in range(3): area(sc, f'tube {i}', (c[0] + (i - 1) * q * 1.5, c[1] - q * (1.1 + .5 * i), c[2] + q * 2.1), c, (q * 1.25, q * .09), p * .5, (1, .97, .92))
    area(sc, 'window', (c[0] - q * 2.3, c[1] - q * 1.7, c[2] + q * 1.0), c, (q * 1.2, q * 1.5), p * .9, (.88, .94, 1)); area(sc, 'rim', (c[0] + q * .9, c[1] + q * 2.2, c[2] + q * 1.7), c, (q * 1.8, q * .3), p * .9, (1, .93, .82))
    bpy.ops.mesh.primitive_plane_add(size=q * 12, location=(c[0], c[1], floor - .004)); bpy.context.object.data.materials.append(concrete(q))
def lens(sc, *_):
    """Before a render: tag new meshes, focus on what the camera looks at."""
    tag(); cam = sc.camera
    if not cam or cam.data.dof.use_dof or cam.get('own_focus'): return
    dg = bpy.context.evaluated_depsgraph_get(); m = cam.matrix_world; d = []
    for u, v in ((0, 0), (.05, 0), (-.05, 0), (0, .05), (0, -.05)):
        hit, loc, *_r = sc.ray_cast(dg, m.translation, (m.to_quaternion() @ Vector((u, v, -1))).normalized())
        if hit: d.append((loc - m.translation).length)
    if d: f = sorted(d)[len(d) // 2]; cam.data.dof.use_dof = True; cam.data.dof.focus_distance = f; cam.data.dof.aperture_fstop = max(2.0, cam.data.lens / 1000 * cam.data.lens / 36 / max(f, .2) * 210); cam['auto_focus'] = 1; print('focus', round(f, 2), 'f/', round(cam.data.dof.aperture_fstop, 1))
def unlens(sc, *_):
    cam = sc.camera
    if cam and cam.get('auto_focus'): cam.data.dof.use_dof = False; del cam['auto_focus']
def film(sc, bloom=.10, fall=.34):
    """Light fall-off to the corners and a little glow round lamps, as a lens gives."""
    sc.use_nodes = True; nt = sc.node_tree; nt.nodes.clear(); n = nt.nodes.new; rl = n('CompositorNodeRLayers'); gl = n('CompositorNodeGlare'); gl.glare_type = 'FOG_GLOW'; gl.quality = 'MEDIUM'; gl.threshold = 1.6; gl.size = 7; gl.mix = bloom - 1 if bloom < 1 else 0; el = n('CompositorNodeEllipseMask'); el.width = .92; el.height = .92; bl = n('CompositorNodeBlur'); bl.filter_type = 'FAST_GAUSS'; bl.use_relative = True; bl.factor_x = bl.factor_y = 32; bl.aspect_correction = 'NONE'
    mr = n('CompositorNodeMapRange'); mr.inputs[3].default_value = 1 - fall; mr.inputs[4].default_value = 1; mx = n('CompositorNodeMixRGB'); mx.blend_type = 'MULTIPLY'; out = n('CompositorNodeComposite'); L = nt.links.new
    L(rl.outputs[0], gl.inputs[0]); L(el.outputs[0], bl.inputs[0]); L(bl.outputs[0], mr.inputs[0]); L(gl.outputs[0], mx.inputs[1]); L(mr.outputs[0], mx.inputs[2]); L(mx.outputs[0], out.inputs[0])
def quality(sc, spp):
    sc.render.engine = 'CYCLES'; pr = bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type = 'OPTIX'; pr.get_devices()
    for d in pr.devices: d.use = d.type == 'OPTIX'
    y = sc.cycles; y.device = 'GPU'; y.samples = spp; y.use_adaptive_sampling = True; y.adaptive_threshold = .02; y.use_denoising = True; y.denoiser = 'OPENIMAGEDENOISE'; y.denoising_use_gpu = True; y.max_bounces = 7; y.glossy_bounces = 4; y.diffuse_bounces = 3; y.transmission_bounces = 6; y.sample_clamp_indirect = 6; y.blur_glossy = .6; y.caustics_reflective = False; y.caustics_refractive = False
    v = sc.view_settings; v.view_transform = 'AgX'; v.look = 'AgX - Medium High Contrast'; v.exposure = 0; film(sc)
    for h, f in ((bpy.app.handlers.render_init, lens), (bpy.app.handlers.render_complete, unlens)):
        if f not in h: h.append(f)
