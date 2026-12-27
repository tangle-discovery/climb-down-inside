"""blender -b -P cad/dense/closeups.py -- OUTDIR shot[,shot] [--size 900] [--spp 64] [--th 27] [--ev 0] [--cams 'name:ex,ey,ez,ax,ay,az,mm;...']: pictures from where a person can stand on the engine.
Shots: tops (the row of arches at eye height), crankcase (on the rungs of one bay, doors shut), supply (from the middle platform), hot (between valves, drum and turbochargers). Metres here.
The whole machine, the camera, the metering and the room's light come from scenes.py, the materials from look.py. --cams tries other places for the first shot named, all from one loading."""
import bpy, sys, os, math, argparse, time, json
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import stage, look, scenes as C
from mathutils import Matrix, Vector
L = stage.L
HOT = ['jackets', 'covers', 'valves', 'fuel', 'turbos', 'air', 'exhaust', 'galleries', 'pipework', 'wiring']
BAY = ['bedplate', 'frames', 'crankshaft', 'running', 'jackets', 'pistons']
EYE = 1.62                                                                       # a tall person's eye above the floor
# box: only pieces that touch it are loaded. It may cut behind the camera or below a deck, never where the camera can see a pipe or beam end in the air
# files: which builders' files (None: all); only: which cylinders; lamps: (place, looks at, size, watts, colour) the photographer brings; hold: name parts left out
SHOTS = {
 'tops': dict(eye=(2.45, -1.35, 9.95), at=(6.6, -1.3, 9.6), mm=20, f=8, focus=3.0, ratio=.75, room=True, files=HOT, only=list(range(2, 15)), turbo=[1, 2, 3, 4], box=(1, 28, -7, 7, 4.5, 20), hall=.2,
    lamps=[((13, -7.0, 13), (6, -.5, 9.6), (6, 1.5), 4500, (.9, .95, 1)), ((1.0, -2.4, 11.8), (4.5, -.5, 9.4), (.9, .9), 110, (1, .9, .78))]),
 'crankcase': dict(eye=(3.36 - .46, -1.60, 1.35), at=(3.36 + .24, .3, 2.14), mm=16, f=5.6, focus=1.9, ratio=1.25, bay=3, th=86, files=BAY, only=[2, 3, 4], dark=True, oil=3, grey=.05,
    lamps=[((3.31, -1.78, .85), (3.36, .05, 2.75), (.10, .24), 60, (1, .74, .46), 55), ((3.86, -1.93, 1.45), (3.36, .1, 2.2), (.07, 1.25), 60, (.60, .80, 1), 40)], film_mm=12.5),
 'supply': dict(eye=(9.2, -4.6, 3.84 + EYE), at=(12.2, -2.3, 4.8), mm=28, f=8, focus=3.2, ratio=.7, room=True, files=['frames', 'jackets', 'covers', 'fuel', 'supply', 'galleries', 'pipework', 'wiring'], only=list(range(5, 15)), box=(6, 28, -7, -.6, -2.7, 9.6), hall=.25,
    lamps=[((17.5, -6.6, 8.2), (12, -2.6, 4.8), (3.2, 1.0), 1500, (.9, .95, 1)), ((8.2, -5.4, 6.9), (11.4, -2.4, 4.6), (.7, .7), 90, (1, .88, .74))]),
 'hot': dict(eye=(-1.5, 5.8, 11.35), at=(4.1, 2.95, 9.25), mm=22, f=8, focus=5.0, ratio=.7, room=True, files=HOT, only=list(range(1, 15)), turbo=[1, 2, 3, 4], box=(-5, 28, -2.8, 7.5, 4, 20), hall=.45, far=.75, haze=.4,
    lamps=[((-3, 11, 15), (3.5, 3, 9.5), (5, 1.5), 3000, (.95, .97, 1)), ((-2.8, 4.6, 12.6), (3, 3, 9), (.8, .8), 60, (1, .88, .74))])}
ap = argparse.ArgumentParser(); ap.add_argument('dir'); ap.add_argument('shots'); ap.add_argument('--size', type=int, default=900); ap.add_argument('--spp', type=int, default=64); ap.add_argument('--parts', default='/tmp/ship-dense'); ap.add_argument('--th', type=float, help='crank angle of cylinder 1, or of the bay that the shot stands in'); ap.add_argument('--ev', type=float, default=0); ap.add_argument('--cams', default=''); ap.add_argument('--files', default=''); ap.add_argument('--expo', type=float, help='set the exposure instead of metering it, so that a film made in several jobs is even'); ap.add_argument('--vary', default='', help='{"a": {"hall": .3}, ...}: the first shot named, once with each change'); ap.add_argument('--film', default='', help='from:to:degrees a frame, e.g. 1:72:2.5')
A = ap.parse_args(sys.argv[sys.argv.index('--') + 1:]) if '--' in sys.argv else ap.parse_args(['.', 'tops']); T0 = time.time(); C.A = argparse.Namespace(**{**vars(A), 'th': A.th or 27})
def say(*a): print(f'{time.time() - T0:.0f}s', *a, flush=True)
def crank(c, a): return a - L.ANGLE[c]                                           # where cylinder 1 stands when cylinder c is a degrees after its top
def staging(q):
    """Load what a shot needs into a fresh scene."""
    bpy.ops.wm.read_factory_settings(use_empty=True); look._m.clear(); EMPTY.clear(); sc = bpy.context.scene; names = q.get('files') or C.ENGINE; names = A.files.split(',') if A.files else names
    n = q.get('only'); only = {'cylinder': n, 'bearing': sorted({c + e + (c > L.GEAR_AFTER) for c in n for e in (0, 1)}), 'turbo': q.get('turbo', [1])} if n else None; th = crank(q['bay'], q['th'] if A.th is None else A.th) if 'bay' in q else 27 if A.th is None else A.th; k = 0; TH[0] = th; near(q, th)
    for p in C.have(names): t = time.time(); obs = stage.load(p, look.mat, th, only, skip=q.get('skip', ()))[0]; m = len(obs); k += m; A.film and say('moving', movers(p, obs, th, only, q.get('skip', ()))); say(os.path.basename(p)[:-4], m, f'{time.time() - t:.0f}s')
    if q.get('room') and C.have(['room']): k += len(stage.load(C.have(['room'])[0], look.mat, th, None)[0])
    look.quality(sc, A.spp); sc.render.use_persistent_data = True; say('placed', k); return sc
def movers(p, obs, th, only, skip=()):
    """Hang every moving piece of one builder's file on an empty that carries layout.motion for its cylinder, so a film only has to move those. Pairs pieces with rows by walking the file as stage.load does."""
    d = stage.read(p); i = 0; hung = 0; first = int(obs[0].name[:5]) - int(d['rows'][0]['name'][:5]) if obs else 0      # the running number has gone on since the first reading
    for r in d['rows']:
        if any(s in r['name'] for s in skip): continue
        for x, c in stage.units(r['per'], only):
            mv = L.motion(r['move'], c, th)
            for a in r['at']:
                if i >= len(obs): return hung
                m = np.eye(4); m[:3] = a; m = mv @ m; o = obs[i]
                if int(o.name[:5]) != int(r['name'][:5]) + first or abs((m[0, 3] + x) * .001 - o.matrix_basis[0][3]) + abs(m[1, 3] * .001 - o.matrix_basis[1][3]) + abs(m[2, 3] * .001 - o.matrix_basis[2][3]) > 1e-3: continue     # left out by stage.load
                i += 1
                if r['move'] == 'fixed': continue
                k = (r['move'], c if r['move'] != 'shaft' else 1, 0 if r['per'] == 'engine' else x)
                if k not in EMPTY: e = bpy.data.objects.new('move %s %s' % k[:2], None); bpy.context.scene.collection.objects.link(e); e.matrix_world = placed(k, th); EMPTY[k] = e
                o.parent = EMPTY[k]; o.matrix_parent_inverse = placed(k, th).inverted(); hung += 1
    if i != len(obs): say('Error: pieces and rows do not pair in', p, i, len(obs))
    return hung
def near(q, th):
    """Make stage.load bring only what this shot can see or feel: pieces that touch q['box'] (metres: x0, x1, y0, y1, z0, z1) and are not far smaller than a pixel. Rows get a running number before their name: Blender files objects by name and slows down badly when they come out of order."""
    box = np.array(q['box'], float).reshape(3, 2) * 1000 if 'box' in q else None; eye = np.array(q['eye']) * 1000; raw = stage.read if not hasattr(stage, 'raw_read') else stage.raw_read; stage.raw_read = raw; count = [0]
    def read(path):
        d = raw(path); size = {}; out = []; room = path.endswith('room.npz')
        for r in d['rows']:
            count[0] += 1; i = r['mesh']
            if i not in size: V = d['V'][d['vo'][i]:d['vo'][i + 1]]; size[i] = ((V.max(0) + V.min(0)) / 2, float(np.linalg.norm(V.max(0) - V.min(0)) / 2))
            c, h = size[i]; a = r['at']; p = a[:, :, :3] @ c + a[:, :, 3]; ok = np.ones(len(a), bool); x = p.copy()
            if r['per'] != 'engine': x[:, 0] = eye[0]                             # copies along the engine: `only` chooses them
            if box is not None and not room and r['move'] == 'fixed': ok &= ((x + h > box[:, 0]) & (x - h < box[:, 1])).all(1)
            ok &= 2 * h > np.linalg.norm(x - eye, axis=1) * q.get('tiny', .0012) * (3 if room else 1)
            if ok.any(): out.append(dict(r, at=a[ok], name='%05d %s' % (count[0], r['name'])))
        d['rows'] = out; return d
    stage.read = read
EMPTY, TH = {}, [27]
def placed(k, th): m = L.motion(k[0], k[1], th); m[0, 3] += k[2]; m[:3, 3] *= .001; return Matrix(m.tolist())
def run(sc, th0, step, n):
    """Key every empty for n frames, `step` degrees of crank apart. All motions are a push along y and z and a turn about x."""
    for k, e in EMPTY.items():
        e.rotation_mode = 'XYZ'; M = [L.motion(k[0], k[1], th0 + step * i) for i in range(-1, n + 1)]; ang = np.unwrap([math.atan2(m[2, 1], m[1, 1]) for m in M])
        if k[0] == 'rotor': ang = ang[0] + np.arange(len(M)) * math.radians(47)                       # far too fast to follow: only a blur
        for i, m in enumerate(M): e.location = (k[2] * .001, m[1, 3] * .001, m[2, 3] * .001); e.rotation_euler = (ang[i], 0, 0); e.keyframe_insert('location', frame=i); e.keyframe_insert('rotation_euler', frame=i)
        for f in e.animation_data.action.fcurves:
            for q in f.keyframe_points: q.interpolation = 'LINEAR'
def oil(sc, c, th, tau, seed=5, sites=9):
    """Oil that the crosshead bearing of cylinder c throws off, worked out from layout.motion with cylinder 1 at th degrees. Oil creeps out at both ends of the bearing and down to the lower lip of the rod's small end. When the crosshead brakes on its way down (72 to 288 degrees) the lip leaves the oil behind: every bit of oil flies on with the speed the lip had when it let go, plus gravity. While it still hangs on it is a thread; when that is stretched too far it parts and becomes drops of about 1.9 times its thickness.
    tau: exposure in seconds; a drop is drawn as long as the way it flies in that time. Assumed: which places drip, how thick a thread is (1.6 to 2.6 mm), where it parts (110 to 330 mm). The same in every turn, so a film closes."""
    rng = np.random.default_rng(seed); w = 102 * 6.0; T = 360 / w; now = th + L.ANGLE[c]; verts = []; faces = []; x0 = L.X(c); ROD = [L.motion('con_rod', c, k - L.ANGLE[c]) for k in range(360)]
    def lip(s, p):                                                               # the place p of the rod at crank angle s, metres
        i = int(math.floor(s)); f = s - i; m = ROD[i % 360] * (1 - f) + ROD[(i + 1) % 360] * f; return ((m @ np.array([p[0], p[1], p[2] + L.Z['crosshead_tdc'], 1]))[:3] + [x0, 0, 0]) * .001
    def fly(s, a, p, side): v = (lip(s + .5, p) - lip(s - .5, p)) * w; t = (a - s) / w; return lip(s, p) + (v + side) * t + np.array([0, 0, -4.905]) * t * t      # let go at crank angle s, seen at a
    def tube(P, R, n=10):
        P = np.array(P); b = len(verts); d = np.gradient(P, axis=0); d /= np.linalg.norm(d, axis=1)[:, None] + 1e-12; u = np.cross(d, [1, .02, 0]); u /= np.linalg.norm(u, axis=1)[:, None]; v = np.cross(d, u); q = np.linspace(0, 2 * math.pi, n, endpoint=False)
        for i in range(len(P)): verts.extend(P[i] + R[i] * (math.cos(k) * u[i] + math.sin(k) * v[i]) for k in q)
        faces.extend((b + i * n + k, b + i * n + (k + 1) % n, b + (i + 1) * n + (k + 1) % n, b + (i + 1) * n + k) for i in range(len(P) - 1) for k in range(n)); faces.append([b + k for k in range(n)][::-1]); faces.append([b + (len(P) - 1) * n + k for k in range(n)])
    drops = threads = 0
    for i in range(sites):
        e = 1 if i % 2 else -1; y = rng.uniform(-430, 430); r = math.hypot(440, y); p = (e * 441.5, y, -480 - 280 * (664 - r) / (664 - 180) + 3)
        for a0 in rng.uniform(74, 200, 2):
            d = rng.uniform(.0016, .0026); far = rng.uniform(.11, .33); side = np.array([e * rng.uniform(.02, .22), rng.normal(0, .08), 0]); a1 = a0
            while a1 < 285 and np.linalg.norm(fly(a0, a1, p, side) - lip(a1, p)) < far: a1 += 1.0
            a = a0 + (now - a0) % 360
            if a < a1:                                                           # still hanging
                S = np.linspace(a0, a, 26); P = [fly(s, a, p, side) for s in S]; ln = np.linalg.norm(P[0] - P[-1])
                if ln > .004: k = np.linspace(0, 1, 26); tube(P, d * (.35 + .45 * k ** 2 + .9 * np.exp(-((k - .02) / max(.03, d * 1.2 / ln)) ** 2)) * min(1, (.05 / ln) ** .25 + .35)); threads += 1
                continue
            n = int(rng.integers(3, 7)); S = a0 + (a1 - a0) * np.sort(np.append(rng.uniform(.1, .97, n - 1), 0)); D = d * 1.9 * rng.uniform(.6, 1.25, n) * .5
            for s, R in zip(S, D):
                P0, P1 = fly(s, a, p, side), fly(s, a + tau * w, p, side)
                if (a - a1) / w > .42 or P0[2] < .15 or abs(P0[1]) > L.col_y(max(400, P0[2] * 1000)) * .001 - .06: continue
                if any(fly(s, k, p, side)[2] > lip(k, p)[2] + .02 for k in np.arange(s + 15, a, 5)): continue        # the bearing caught it up
                ln = np.linalg.norm(P1 - P0); u = (P1 - P0) / ln; k = np.linspace(-1, 1, 9); g = np.sqrt(1 - (k * .98) ** 2); tube([(P0 + P1) / 2 + u * (ln / 2 * q + R * q) for q in k], R * (g if ln < 3 * R else g ** .55)); drops += 1
    old = bpy.data.objects.get('thrown oil')
    if old: me = old.data; bpy.data.objects.remove(old); bpy.data.meshes.remove(me)
    if verts:
        me = bpy.data.meshes.new('thrown oil'); me.from_pydata([tuple(v) for v in verts], [], faces); me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool)); me.materials.append(look.mat('oil')); sc.collection.objects.link(bpy.data.objects.new('thrown oil', me))
    return threads, drops
def haze(sc, q):
    """Warm oily air: with distance everything drifts toward the colour of the lamps. q['haze'] is how much of a thing 30 m away is lost. Done from the depth of the picture, after the exposure is known."""
    if not q.get('haze'): return
    sc.view_layers[0].use_pass_mist = True; w = sc.world.mist_settings; w.start = 3; w.depth = 30; w.falloff = 'LINEAR'; nt = sc.node_tree; N, L_ = nt.nodes, nt.links; rl = next(n for n in N if n.type == 'R_LAYERS'); mx = N.get('haze') or N.new('CompositorNodeMixRGB'); m = N.get('haze share') or N.new('CompositorNodeMath'); mx.name, m.name = 'haze', 'haze share'
    out = [l.to_socket for l in rl.outputs['Image'].links if l.to_node != mx]; m.operation = 'MULTIPLY'; m.inputs[1].default_value = q['haze']; L_.new(rl.outputs['Mist'], m.inputs[0]); L_.new(m.outputs[0], mx.inputs[0]); L_.new(rl.outputs['Image'], mx.inputs[1]); [L_.new(mx.outputs[0], o) for o in out]
    g = q.get('grey', .2) * 2 ** -sc.view_settings.exposure; mx.inputs[2].default_value = (g * 1.0, g * .80, g * .55, 1)
def light(sc, q):
    for o in [o for o in bpy.data.objects if o.type == 'LIGHT']: bpy.data.objects.remove(o)
    if q.get('room'): 
        look.surroundings(sc, .5 * q.get('hall', 1), 200); C.room_light(sc)       # hall: how strong the room's own light is beside the photographer's
        for o in bpy.data.objects:
            if o.type == 'LIGHT': t = min(1, max(0, (o.location.x - 6) / 18)) * q.get('far', 0); o.data.energy *= q.get('hall', 1) * (1 - .8 * t); o.data.color = [a * (1 - t) + b * t for a, b in zip(o.data.color, (1, .72, .42))]      # far: the far end darker and warmer
    for l in q.get('lamps', ()): o = look.area(sc, 'photo lamp', *l[:5]); o.data.spread = math.radians(l[5] if len(l) > 5 else 180)       # a sixth number narrows the beam
    if q.get('dark'):                                                            # the engine's own lamps are switched off
        for n in look.mat('lamp').node_tree.nodes:
            if 'Emission Strength' in n.inputs: n.inputs['Emission Strength'].default_value = 0
def shoot(sc, name, q):
    for o in [o for o in bpy.data.objects if o.type == 'CAMERA']: bpy.data.objects.remove(o)
    light(sc, q); cam = C.camera(sc, q); r = sc.render; r.resolution_x, r.resolution_y = A.size, int(A.size * q['ratio']); q.get('oil') and say('threads, drops', oil(sc, q['oil'], TH[0], 1 / 400))
    if q['ratio'] > 1: r.resolution_x, r.resolution_y = int(A.size / q['ratio']), A.size
    C.meter(sc, q.get('grey', .2), A.ev); haze(sc, q); r.image_settings.file_format = 'JPEG'; r.image_settings.quality = 93; r.filepath = f'{A.dir}/{name}.jpg'; bpy.ops.render.render(write_still=True); say('shot', name, q['eye'], q['at'], q['mm'])
def film(sc, name, q):
    """Frames from a to b of one shot as JPEGs in OUTDIR/name/0001.jpg; the exposure is metered once, the noise pattern stands still."""
    a, b, step = A.film.split(':'); a, b, step = int(a), int(b), float(step); th = TH[0]; run(sc, th, step, 2000 if b > 1000 else max(b, 400)); light(sc, q); cam = C.camera(sc, dict(q, mm=q.get('film_mm', q['mm']))); r = sc.render
    r.resolution_x, r.resolution_y = A.size, int(A.size * q.get('film_ratio', .5625)) // 2 * 2; r.use_motion_blur = True; r.motion_blur_shutter = .5; sc.cycles.seed = 3; sc.frame_set(a)
    if 'to' in q:                                                                # a slow walk of the camera: (eye, at) at frame q['walk']
        n = q.get('walk', 240)
        for f, e, t in ((1, q['eye'], q['at']), (n, *q['to'])): cam.location = e; cam.rotation_euler = (Vector(t) - Vector(e)).to_track_quat('-Z', 'Y').to_euler('XYZ', cam.rotation_euler); cam.keyframe_insert('location', frame=f); cam.keyframe_insert('rotation_euler', frame=f)
        sc.frame_set(a)
    if A.expo is None: C.meter(sc, q.get('grey', .2), A.ev)
    else: sc.view_settings.exposure = A.expo
    os.makedirs(f'{A.dir}/{name}', exist_ok=True); r.image_settings.file_format = 'JPEG'; r.image_settings.quality = 95
    for f in range(a, b + 1): t = time.time(); sc.frame_set(f); q.get('oil') and oil(sc, q['oil'], th + step * f, .5 * step / 612); r.filepath = f'{A.dir}/{name}/{f:04d}.jpg'; bpy.ops.render.render(write_still=True); (f - a < 4 or f % 24 == 0) and say('frame', f, f'{time.time() - t:.1f}s')
    say('film', name, b - a + 1)
def main():
    now = None
    for name in A.shots.split(','):
        q = SHOTS[name]; key = json.dumps([q.get(k) for k in ('files', 'only', 'bay', 'th', 'room', 'skip')])
        if key != now: sc = staging(q); now = key
        if A.film: film(sc, name, q); continue
        if A.cams and name == A.shots.split(',')[0]:
            for c in A.cams.split(';'): nm, v = c.split(':'); v = [float(x) for x in v.split(',')]; shoot(sc, f'{name}_{nm}', dict(q, eye=v[:3], at=v[3:6], mm=v[6], **({'focus': v[7]} if len(v) > 7 else {})))
        elif A.vary and name == A.shots.split(',')[0]:
            for k, d in json.loads(A.vary).items(): shoot(sc, f'{name}_{k}', {**q, **d})
        else: shoot(sc, name, q)
if __name__ == '__main__': main()
