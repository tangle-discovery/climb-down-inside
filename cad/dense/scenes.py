"""blender -b -P cad/dense/scenes.py -- OUTDIR shot[,shot] [--round r2] [--fresh] [--size 900] [--spp 64] [--parts /tmp/ship-dense] [--th 27]: pictures of the whole machine from every file built by run.py.
How it is loaded: machine(round) opens /tmp/ship-dense/machine_ROUND.blend, or builds it once from the .npz files. In it every mesh stands once (collection 'sources', never drawn itself) and one point object per kind of piece carries all its places: point = place, attribute rot = turn, attribute show = drawn or not. One collection per crew file.
Then per shot: pose(th) turns the running gear, part(files...) and hide(words...) choose what is seen, camera(sc, q), meter(sc), cull(sc) leaves out what is smaller than 2 pixels. closeups.py uses the same.
Shots: hero, cutaway, exploded, tops, crankcase, supply, valve_side, and what else stands in SHOTS. Metres here, as on the stage. Light and materials come from look.py.
Exposure is metered like a camera does: a small first picture, then its middle grey is set."""
import bpy, sys, os, math, argparse, time, json, fcntl
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import stage, look
from mathutils import Vector
L = stage.L
ENGINE = ['bedplate', 'frames', 'crankshaft', 'running', 'jackets', 'pistons', 'covers', 'valves', 'fuel', 'supply', 'turbos', 'air', 'exhaust', 'galleries', 'pipework', 'wiring']
# eye, at: where the camera stands and what it looks at; mm: focal length on a 36 mm wide picture; f: aperture; skip: names left out; cut: box taken away (mm); grey: how bright the middle comes out
SHOTS = {
 'hero': dict(eye=(-9.6, -12.4, 8.2), at=(8.0, -.6, 4.4), mm=26, f=8, ratio=.62, room=True),
 'open-wide': dict(eye=(-9.6, -12.4, 8.2), at=(8.0, -.6, 4.4), mm=26, f=8, size=(1920, 1190), room=True),          # the page's first picture; the live engine takes over from the same place
 'open-tall': dict(eye=(-9.6, -12.4, 8.2), at=(4.6, -.6, 3.6), high=62, f=8, size=(900, 1950), room=True),
 'side': dict(eye=(-14, -36, 11), at=(10.8, 0, 4.6), mm=42, f=11, ratio=.5, room=True, near=False),
 'cutaway': dict(eye=(-.6, -19.5, 7.4), at=(6.0, 0, 3.9), mm=31, f=11, ratio=.75, cut=(840, 4200, -7000, 0, -3000, 13000)),          # cylinders 2 and 3 open on the fuel side from crown to pan
 'exploded': dict(eye=(-44, -29, 34), at=(11, -.5, 19.8), mm=47, f=.35, focus=60, ratio=1.25, grey=.17, apart=True),
 'tops': dict(eye=(-1.9, -4.7, 9.9), at=(4.2, -.4, 9.2), mm=28, f=5.6, ratio=.66, room=True),
 'crankcase': dict(eye=(1.68, -1.7, 1.9), at=(2.0, .4, .5), mm=24, f=5.6, ratio=.75, room=True, lamp=(1.3, -1.4, 3.0)),
 'supply': dict(eye=(8.0, -5.2, 5.9), at=(11.4, -2.2, 4.9), mm=30, f=5.6, ratio=.7, room=True),
 'valve_side': dict(eye=(-3.2, 7.2, 11.2), at=(4.5, 2.6, 9.0), mm=26, f=6.3, ratio=.66, room=True)}
# the machine floating apart, in the order it is put together: (x, y, z) in mm that each file is moved. In the middle the engine itself from the bedplate up, each group straight above the last; behind it what hangs on the exhaust side, in front what hangs on the fuel side.
APART = dict(bedplate=(0, 0, 0), crankshaft=(0, 0, 4300), frames=(0, 0, 7600), running=(0, 0, 15500), jackets=(0, 0, 16700), pistons=(0, 0, 25200), covers=(0, 0, 28000), valves=(0, 0, 29500),
 air=(0, 15000, 0), turbos=(0, 15000, 3000), exhaust=(0, 15000, 6500), galleries=(0, 15000, 22000), supply=(0, -15000, -1500), fuel=(0, -15000, 2000), pipework=(0, -15000, 18000), wiring=(0, -15000, 31000))
ap = argparse.ArgumentParser(); ap.add_argument('dir'); ap.add_argument('shots'); ap.add_argument('--size', type=int, default=900); ap.add_argument('--spp', type=int, default=64); ap.add_argument('--parts', default='/tmp/ship-dense'); ap.add_argument('--th', type=float, default=27); ap.add_argument('--ev', type=float, default=0); ap.add_argument('--round', default='r2'); ap.add_argument('--fresh', action='store_true'); ap.add_argument('--cams', default='', help='name:ex,ey,ez,ax,ay,az,mm+... other places for the first shot named')
A = None; T0 = time.time()          # set below, or by whoever imports this file (closeups.py): dir, shots, size, spp, parts, th, ev
def say(*a): print(f'{time.time() - T0:.0f}s', *a, flush=True)
def have(names): return [f'{A.parts}/{n}.npz' for n in names if os.path.isfile(f'{A.parts}/{n}.npz')]
SERVICE = (('fuel', 'steel_painted_olive'), ('water', 'steel_painted_blue'), ('starting air', 'steel_painted_silver'), ('drain', 'steel_painted_grey'), ('oil', 'steel_painted_orange'))      # LOOK.md's colours for each service; only where a pipe still wears the engine's green
def services():
    for me in bpy.data.meshes:
        f, _, n = me.name.lower().partition(':')
        if f == 'pipework' and me.materials and me.materials[0] and me.materials[0].name in ('steel_painted_green', 'cast_painted_green'):
            w = next((m for k, m in SERVICE if k in n), None)
            if w: me.materials[0] = look.mat(w)
def camera(sc, q):
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam; cam.location = q['eye']; cam.rotation_euler = (Vector(q['at']) - Vector(q['eye'])).to_track_quat('-Z', 'Y').to_euler(); c = cam.data; c.clip_start = .05; c.clip_end = 400
    if 'high' in q: c.sensor_fit = 'VERTICAL'; c.sensor_height = 36; c.angle = math.radians(q['high'])      # opening angle from bottom to top
    else: c.sensor_fit = 'HORIZONTAL'; c.sensor_width = 36; c.lens = q['mm']
    c.dof.use_dof = True; c.dof.focus_distance = q.get('focus') or (Vector(q['at']) - Vector(q['eye'])).length * .8; c.dof.aperture_fstop = q['f']; c.dof.aperture_blades = 7; cam['own_focus'] = 1; return cam
def room_light(sc):
    """The hall is dim, the engine is lit. The fittings burn (their glass is far brighter than what they light); warm floodlights hang along both sides and are turned to the engine, some old and weak; the white walls get only what spills; cool daylight falls through a hatch at the far end on one side. Nothing shines into the pit but what comes past the engine and two weak lamps by the ladder."""
    rng = np.random.default_rng(4); m = look._m.get('lamp')
    if m: m.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = 40
    def flood(x, y, z, at, w, col, size=(1.1, .4), spread=95): o = look.area(sc, 'flood', (x, y, z), at, size, w, col); o.data.spread = math.radians(spread)
    for i, x in enumerate(np.arange(-6.5, 30, 5.2)):
        k = rng.choice([1.25, 1, 1, .75, .35]); flood(x, -8.6, 13.4, (x + rng.uniform(-.8, 1.6), -.6, 4.6), 620 * k, (1, .84, .62)); k = rng.choice([1.2, 1, .8, .4]); flood(x + 2, 8.8, 15.2, (x + 2, 2.4, 8.6), 520 * k, (1, .80, .56))
    for x in np.arange(-8.5, 33, 8.2):
        for y in (-10.8, 10.8): look.area(sc, 'roof lamp', (x, y, 18.2), (x, y, 0), (1.3, .35), 240 * rng.choice([1.1, 1, .6]), (.97, 1, .93))
    for i, x in enumerate(np.arange(-1.6, 24.5, 3.36)):         # strip lamps under the two fuel side platforms, on the crankcase doors and the jackets
        k = (1, 1.1, .9, 1, .5, 1.05, 1, .85)[i % 8]; look.area(sc, 'strip low', (x, -3.5, 4.0), (x, -1.7, 1.0), (1.2, .12), 85 * k, (1, .95, .84)); look.area(sc, 'strip middle', (x, -4.3, 6.72), (x, -1.2, 5.2), (1.2, .12), 60 * k, (1, .95, .84))
    flood(31.5, -7.5, 17.2, (14, -5, 0), 2600, (.70, .85, 1), (5, 3.4), 80)
    for x in (-3.4, 25.4): look.area(sc, 'pit lamp', (x, -4.6, -.35), (x + (2 if x < 0 else -2), -3.6, -1.8), (.6, .1), 10, (1, .8, .55))
def boxes(name, mat, bs):
    """Many plain boxes (x0, x1, y0, y1, z0, z1) as one object, for scenery far away."""
    V, F = [], []
    for x0, x1, y0, y1, z0, z1 in bs: i = len(V); V += [(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]; F += [tuple(i + k for k in f) for f in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3))]
    me = bpy.data.meshes.new(name); me.from_pydata(V, [], F); me.materials.append(mat); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); return o
def hall(sc, f=-3.0):
    """An erection hall at the engine's own size for the exploded view, in metres: floor f, columns every 12 m, crane runway above the stack (it is 43 m tall, so the runway hangs at 47, not at the usual 25), high windows on one side, a hook over the top group, and a door, a ladder and a pallet truck to measure by."""
    x0, x1, y0, y1, top = -74, 74, -40, 34, 56; steel, wall, yellow, dark, glass = look.mat('steel_painted_grey'), look.mat('steel_plate_raw'), look.mat('steel_painted_yellow'), look.mat('steel_black'), look.mat('lamp')
    bpy.ops.mesh.primitive_plane_add(size=160, location=(0, 0, f)); bpy.context.object.data.materials.append(look.concrete(80))
    cols = [x0 + 1 + 12 * i for i in range(13)]; b = []
    for x in cols: b += [(x - .45, x + .45, y1 - 1.1, y1 - 1.06, f, top), (x - .45, x + .45, y1 - .14, y1 - .1, f, top), (x - .03, x + .03, y1 - 1.1, y1 - .1, f, top), (x - .9, x + .9, y1 - 2.0, y1 - 1.1, 45.2, 46.0)]
    for y in range(y0 + 2, y1, 12): b += [(x1 - 1.1, x1 - 1.06, y - .45, y + .45, f, top), (x1 - 1.1, x1 - .1, y - .03, y + .03, f, top)]
    b += [(x0, x1, y1 - .6, y1 - .3, z, z + .35) for z in (8, 17, 26, 35)] + [(x1 - .6, x1 - .3, y0, y1, z, z + .35) for z in (8, 17, 26, 35)]; boxes('hall columns and girts', steel, b)
    boxes('hall runway', yellow, [(x0, x1, y1 - 2.2, y1 - 1.5, 46, 48), (6.4, 7.6, y0, y1 - 1.2, 48.2, 50.4), (14.4, 15.6, y0, y1 - 1.2, 48.2, 50.4), (8, 14, -2, 2, 50.4, 51.8)])
    boxes('hall hook', yellow, [(10.4, 11.6, -.5, .5, 43.6, 45.2)]); boxes('hall ropes', dark, [(11 + a, 11.04 + a, b_, b_ + .04, 45.2, 50.4) for a in (-.4, -.15, .1, .35) for b_ in (-.2, .2)] + [(10.9, 11.1, -.12, .12, 42.7, 43.6), (10.9, 11.5, -.12, .12, 42.6, 42.8)])
    boxes('hall walls', wall, [(x0, x1, y1, y1 + .2, f, 30), (x0, x1, y1, y1 + .2, 44, top), (x1, x1 + .2, y0, y1, f, top), (x0, x1, y0, y1, top, top + .2)] + [(x0 + 6 * i, x0 + 6 * i + .5, y1, y1 + .2, 30, 44) for i in range(26)] + [(x0, x1, y1, y1 + .2, z, z + .3) for z in (34.5, 39.2)])
    boxes('hall rails', look.mat('steel_bright'), [(x0, x1, y, y + .07, f, f + .02) for y in (-9.5, -8.065, 9.0, 10.435)]); boxes('hall lines', yellow, [(x0, x1, y, y + .12, f, f + .004) for y in (-23.5, 23.5)] + [(x, x + .12, -23.5, 23.5, f, f + .004) for x in (-14, 36)])
    boxes('hall door', look.mat('steel_painted_blue'), [(x1 - .08, x1, 20, 24, f, f + 4.4)]); boxes('hall small door', look.mat('steel_painted_green'), [(x1 - .08, x1, 15.6, 16.5, f, f + 2.1)]); boxes('hall ladder', yellow, [(27.0, 27.06, 31.6, 31.7, f, f + 6), (27.44, 27.5, 31.6, 31.7, f, f + 6)] + [(27.0, 27.5, 31.63, 31.67, f + .3 * i, f + .3 * i + .03) for i in range(1, 20)])
    boxes('hall pallet truck', look.mat('steel_painted_red'), [(-12.2, -11.0, -13.4, -13.24, f + .06, f + .14), (-12.2, -11.0, -13.0, -12.84, f + .06, f + .14), (-12.5, -12.2, -13.4, -12.84, f + .06, f + .6), (-12.75, -12.7, -13.15, -13.1, f + .5, f + 1.25), (-12.8, -12.65, -13.32, -12.92, f + 1.2, f + 1.25)])
    look.surroundings(sc, .10, 200)
    for i in range(6): o = look.area(sc, 'hall window', (x0 + 14 + 24 * i, y1 + .6, 37), (x0 + 14 + 24 * i, 0, 14), (22, 13), 9000, (.78, .89, 1), True); o.data.spread = 2.6
    for i, x in enumerate((-40, -20, 0, 20, 40)):
        for y in (-22, 4): look.area(sc, 'hall lamp', (x, y, 54), (x * .7 + 3, y * .3, 10), (1.6, 1.0), 5200 * (1, .8, 1.1, .5, .9)[i], (1, .86, .66), True)
    look.area(sc, 'key', (-34, -36, 50), (11, 0, 18), (9, 5), 15000, (1, .95, .88))
def meter(sc, grey=.2, ev=0.0):
    r = sc.render; keep = (r.resolution_x, r.resolution_y, sc.cycles.samples, r.filepath, r.image_settings.file_format, sc.use_nodes); k = 200 / r.resolution_x; r.resolution_x, r.resolution_y = 200, int(r.resolution_y * k); sc.cycles.samples = 24; sc.use_nodes = False; r.image_settings.file_format = 'OPEN_EXR'; r.filepath = f'{A.dir}/meter.exr'; bpy.ops.render.render(write_still=True)
    im = bpy.data.images.load(r.filepath); p = np.array(im.pixels[:], 'f4').reshape(im.size[1], im.size[0], -1)[:, :, :3]; bpy.data.images.remove(im); os.remove(r.filepath); y = p @ np.array([.21, .72, .07]); h, w = y.shape; g = np.exp(-(((np.arange(w) - w / 2) / w * 2.2) ** 2)[None] - (((np.arange(h) - h / 2) / h * 2.2) ** 2)[:, None])
    m = math.exp((np.log(np.clip(y, 1e-4, 4)) * g).sum() / g.sum()); r.resolution_x, r.resolution_y, sc.cycles.samples, r.filepath, r.image_settings.file_format, sc.use_nodes = keep; sc.view_settings.exposure = max(-6, min(8, math.log2(grey / max(m, 1e-5)))) + ev; say('metered', round(m, 4), 'exposure', round(sc.view_settings.exposure, 2))
# ------------------------------------------------------------------ the machine as points
def _group():
    ng = bpy.data.node_groups.get('places')
    if ng: return ng
    ng = bpy.data.node_groups.new('places', 'GeometryNodeTree'); ng.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry'); ng.interface.new_socket('Piece', in_out='INPUT', socket_type='NodeSocketObject'); ng.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    n = ng.nodes.new; a, z, o, i = n('NodeGroupInput'), n('NodeGroupOutput'), n('GeometryNodeObjectInfo'), n('GeometryNodeInstanceOnPoints'); rot, show = n('GeometryNodeInputNamedAttribute'), n('GeometryNodeInputNamedAttribute'); rot.data_type = 'QUATERNION'; rot.inputs['Name'].default_value = 'rot'; show.data_type = 'BOOLEAN'; show.inputs['Name'].default_value = 'show'
    o.inputs['As Instance'].default_value = True; L = ng.links.new; L(a.outputs[0], i.inputs['Points']); L(a.outputs[1], o.inputs['Object']); L(o.outputs['Geometry'], i.inputs['Instance']); L(next(q for q in rot.outputs if q.enabled), i.inputs['Rotation']); L(next(q for q in show.outputs if q.enabled), i.inputs['Selection']); L(i.outputs[0], z.inputs[0]); return ng
def quat(R):
    """Unit quaternions (w, x, y, z) of n turns, (n, 3, 3)."""
    m = R.transpose(0, 2, 1); d = np.stack([1 + m[:, 0, 0] - m[:, 1, 1] - m[:, 2, 2], 1 - m[:, 0, 0] + m[:, 1, 1] - m[:, 2, 2], 1 - m[:, 0, 0] - m[:, 1, 1] + m[:, 2, 2], 1 + m[:, 0, 0] + m[:, 1, 1] + m[:, 2, 2]], 1); k = d.argmax(1); q = np.zeros((len(R), 4)); a, b, c = m[:, 1, 2] - m[:, 2, 1], m[:, 2, 0] - m[:, 0, 2], m[:, 0, 1] - m[:, 1, 0]; e, f, g = m[:, 0, 1] + m[:, 1, 0], m[:, 0, 2] + m[:, 2, 0], m[:, 1, 2] + m[:, 2, 1]
    for i, cols in enumerate(((a, d[:, 0], e, f), (b, e, d[:, 1], g), (c, f, g, d[:, 2]), (d[:, 3], a, b, c))): j = k == i; q[j] = np.stack(cols, 1)[j]
    return q / np.linalg.norm(q, axis=1)[:, None]
def places(per, move, at, th, only=None):
    """All 3 x 4 places of a row of pieces, in metres."""
    out = []; H = np.zeros((len(at), 4, 4)); H[:, :3] = at; H[:, 3, 3] = 1
    for x, c in stage.units(per, only): M = stage.motion(move, c, th) @ H; M[:, 0, 3] += x; out.append(M[:, :3])
    M = np.concatenate(out) if out else np.zeros((0, 3, 4)); M[:, :, 3] *= stage.S; return M
def _put(me, M):
    me.vertices.foreach_set('co', M[:, :, 3].astype('f4').ravel()); me.attributes['rot'].data.foreach_set('value', quat(M[:, :, :3]).astype('f4').ravel()); me.update()
def place(path, th, name=None, only=None, skip=(), boxes_=None):
    """One crew file into the scene. only: {'cylinder': [1, 2], ...} keeps some copies; skip: names left out; boxes_: a list that gets the bounding box of every piece (n, 2, 3). Collections are hung into the scene only when they are full: that is what made it slow."""
    d = stage.read(path); name = name or os.path.basename(path)[:-4]; ng = _group(); sock = next(q.identifier for q in ng.interface.items_tree if q.name == 'Piece'); src = bpy.data.collections.get('sources') or bpy.data.collections.new('sources'); src.use_fake_user = True; col = bpy.data.collections.new(name); cache = {}; total = 0; fc = d.get('cutface'); near = stage.window(d, only)
    for r in d['rows']:
        if any(w in r['name'] for w in skip): continue
        key = (r['mesh'], r['mat'])
        if key not in cache:
            V, T, N = stage.piece(d, r['mesh']); me = bpy.data.meshes.new(f"{name}:{r['name']}"); me.vertices.add(len(V)); me.vertices.foreach_set('co', (V * stage.S).astype('f4').ravel()); me.loops.add(len(T) * 3); me.loops.foreach_set('vertex_index', T.astype('i4').ravel()); me.polygons.add(len(T)); me.polygons.foreach_set('loop_start', np.arange(0, len(T) * 3, 3, dtype='i4')); me.update(calc_edges=True); me.polygons.foreach_set('use_smooth', np.ones(len(T), bool)); me.normals_split_custom_set_from_vertices(N.astype('f4')); me.materials.append(look.mat(r['mat']))
            if fc is not None: me.materials.append(look.mat('cut_face')); me.polygons.foreach_set('material_index', fc[d['to'][r['mesh']]:d['to'][r['mesh'] + 1]].astype('i4'))
            o = bpy.data.objects.new(me.name, me); src.objects.link(o); cache[key] = (o, float(np.linalg.norm(np.ptp(V, 0))) * stage.S, np.ptp(V, 0) / 2 * stage.S, (V.max(0) + V.min(0)) / 2 * stage.S)
        o, size, half, mid = cache[key]; at = np.asarray(r['at'], float); M = places(r['per'], r['move'], at, th, only); h = np.abs(M[:, :, :3]) @ half; m = M[:, :, :3] @ mid + M[:, :, 3]
        if near and r['per'] == 'engine': k = (m[:, 0] + h[:, 0] > near[0] * stage.S) & (m[:, 0] - h[:, 0] < near[1] * stage.S); at, M, h, m = at[k], M[k], h[k], m[k]
        if not len(M): continue
        if boxes_ is not None: boxes_.append(np.stack([m - h, m + h], 1))
        pm = bpy.data.meshes.new('at ' + r['name']); pm.vertices.add(len(M)); pm.attributes.new('rot', 'QUATERNION', 'POINT'); pm.attributes.new('show', 'BOOLEAN', 'POINT').data.foreach_set('value', np.ones(len(M), bool)); _put(pm, M)
        q = bpy.data.objects.new(r['name'], pm); md = q.modifiers.new('places', 'NODES'); md.node_group = ng; md[sock] = o; q['size'] = size; q['file'] = name; q['move'] = r['move']; total += len(M)
        if r['move'] != 'fixed': q['per'] = r['per']; q['at'] = [float(v) for v in at.ravel()]
        col.objects.link(q)
    bpy.context.scene.collection.children.link(col); return total
def pose(th):
    """Turn the engine: cylinder 1 stands th degrees after its top. Only what moves is touched."""
    for o in bpy.data.objects:
        if 'at' in o: _put(o.data, places(o['per'], o['move'], np.array(o['at'][:]).reshape(-1, 3, 4), th))
def cull(sc, px=2.0):
    """Leaves out pieces smaller than px pixels in this picture."""
    cam = sc.camera; c = np.array(cam.matrix_world.translation); r = sc.render; k = r.resolution_x / (2 * math.tan(cam.data.angle_x / 2)) if cam.data.sensor_fit != 'VERTICAL' else r.resolution_y / (2 * math.tan(cam.data.angle_y / 2)); gone = 0
    for o in bpy.data.objects:
        if 'size' not in o: continue
        me = o.data; P = np.zeros(len(me.vertices) * 3, 'f4'); me.vertices.foreach_get('co', P); d = np.linalg.norm(P.reshape(-1, 3) + np.array(o.location) - c, axis=1); show = o['size'] * k / np.maximum(d, .05) >= px; gone += int((~show).sum()); me.attributes['show'].data.foreach_set('value', show); me.update()
    say('left out as too small', gone)
def materials(words=None):
    """Make the materials while the file is still empty. Every node that is added makes Blender look through all objects there are: among 16,000 objects the same work takes two minutes instead of two seconds."""
    for w in words or [k for k in look.MATERIALS if k != 'cut_face']: look.mat(w)
    if not words: [look.cut_mat(k) for k in look.CUT]
def words_of(paths): return sorted({r['mat'] for p in paths for r in json.loads(str(np.load(p)['rows']))})
def cut_files(parts, box, th, folder, jobs=6, only=None):
    """The box taken out of every crew file, each file its own process, a few at a time; the results stay in `folder` for the round and load like any other file."""
    import subprocess
    os.makedirs(folder, exist_ok=True); todo = list(parts); run = []; out = []
    while todo or run:
        while todo and len(run) < jobs: p = todo.pop(0); t = f'{folder}/{os.path.basename(p)}'; out.append(t); run.append((p, subprocess.Popen([os.environ.get('CAD_PYTHON', 'python3'), '-m', 'cad.dense.cut', json.dumps(dict(paths=[p], box=box, th=th, only=only, whole=[])), t], cwd=os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)))
        for q in [q for q in run if q[1].poll() is not None]:
            run.remove(q); say('cut', os.path.basename(q[0]), q[1].stdout.read().strip()[-160:])
            if q[1].returncode: raise SystemExit(f'cutting {q[0]} failed')
        time.sleep(.2)
    return out
def machine(name, th=27.0, cut=None, fresh=False):
    """The scene of this round, opened or built. cut: box taken away (mm); it gets its own file. Materials are made anew from look.py each time, so a change there needs no new build."""
    f = f'/tmp/ship-dense/machine_{name}{"_cut" if cut else ""}.blend'
    with open(f + '.lock', 'w') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if fresh or not os.path.isfile(f):
            bpy.ops.wm.read_factory_settings(use_empty=True); look._m.clear(); parts = have(ENGINE); materials(); say('building from', ' '.join(os.path.basename(p)[:-4] for p in parts), '| missing:', ' '.join(n for n in ENGINE if not have([n])) or 'nothing'); n = 0
            if cut: parts = cut_files(parts, cut, th, f'/tmp/ship-dense/cut_{name}')
            for p in parts: k = place(p, th); n += k; say(os.path.basename(p), k)
            if not cut and have(['room']): k = place(have(['room'])[0], th); n += k; say('room', k)
            services(); look.tag(); say('tagged'); bpy.context.scene['pieces'] = n; bpy.context.scene['th'] = th; bpy.ops.wm.save_as_mainfile(filepath=f + '.new', copy=True, compress=False); os.replace(f + '.new', f); say('saved', f, round(os.path.getsize(f) / 1e6), 'MB')
    bpy.ops.wm.read_factory_settings(use_empty=True); look._m.clear(); materials(); t = f'{A.dir}/materials.blend'; bpy.data.libraries.write(t, set(bpy.data.materials) | set(bpy.data.images), fake_user=True); say('materials made')
    bpy.ops.wm.open_mainfile(filepath=f, load_ui=False); look._m.clear(); say('file read')
    old = {m.name: m for m in bpy.data.materials}
    for m in old.values(): m.name = 'old ' + m.name
    with bpy.data.libraries.load(t, link=False) as (src, dst): dst.materials = list(src.materials)
    for m in dst.materials:
        w = m.name; look._m[w] = m
        if w in old: old[w].user_remap(m); bpy.data.materials.remove(old[w])
    os.remove(t)
    sc = bpy.context.scene; say('opened', sc['pieces'], 'pieces')
    if abs(sc['th'] - th) > 1e-6 and not cut: pose(th)
    return sc
def part(*files):
    """Show only these crew files (none given: all)."""
    for c in bpy.context.scene.collection.children: c.hide_render = bool(files) and c.name not in files
def hide(*words):
    for o in bpy.data.objects:
        if 'size' in o: o.hide_render = any(w in o.name for w in words)
def stand(q):
    """Everything a picture needs but the camera."""
    sc = machine(A.round, A.th, q.get('cut'), A.fresh); A.fresh = False; hide(*q.get('skip', ()), *(() if q.get('near', True) else ('near side',)))
    if q.get('room'): look.surroundings(sc, .12, 200); room_light(sc)
    else:
        part(*[c.name for c in sc.collection.children if c.name != 'room'])
        if q.get('apart'):
            for o in bpy.data.objects:
                if 'size' in o: o.location = [v * .001 for v in APART.get(o['file'], (0, 0, 0))]
            hall(sc)
        else: look.workshop(sc, (10.8, 0, 4), 9, -2.65)
    look.quality(sc, A.spp); sc.render.use_persistent_data = True; say('standing'); return sc
def picture(sc, name):
    q = SHOTS[name]; old = sc.camera; camera(sc, q); r = sc.render; r.resolution_x, r.resolution_y = q.get('size') or (A.size, int(A.size * q['ratio']))
    if old: bpy.data.objects.remove(old)
    cull(sc); meter(sc, q.get('grey', .2), A.ev); r.image_settings.file_format = 'JPEG'; r.image_settings.quality = 95; r.filepath = f'{A.dir}/{name}.jpg'; bpy.ops.render.render(write_still=True); say('shot', name)
if __name__ == '__main__':
    A = ap.parse_args(sys.argv[sys.argv.index('--') + 1:]); sets = {}
    for s in A.shots.split(','): q = SHOTS[s]; sets.setdefault((q.get('cut'), q.get('room'), q.get('near', True), q.get('apart')), []).append(s)
    for names in sets.values():
        sc = stand(SHOTS[names[0]])
        for c in [q for q in A.cams.split('+') if q]:
            nm, v = c.split(':'); v = [float(x) for x in v.split(',')]; SHOTS[f'{names[0]}_{nm}'] = dict(SHOTS[names[0]], eye=v[:3], at=v[3:6], mm=v[6], **({'ratio': v[7]} if len(v) > 7 else {}))
            picture(sc, f'{names[0]}_{nm}')
        if not A.cams:
            for n in names: picture(sc, n)
