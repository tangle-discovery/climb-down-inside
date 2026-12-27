"""blender -b -P cad/dense/shoot.py -- NAME DIR [--only 1] [--size 900] [--spp 48] [--shots a,b]: pictures of one builder's file with real materials in a plain bright workshop light.
Shots: 'front' (from the fuel side, driving end), 'back' (exhaust side, free end) and every entry of the file's own SHOTS = {'name': dict(eye=(x, y, z), at=(x, y, z), fov=30)} in millimetres of the engine."""
import bpy, sys, math, os, json, argparse
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import stage, look
from mathutils import Vector
ap = argparse.ArgumentParser(); ap.add_argument('name'); ap.add_argument('dir'); ap.add_argument('--only', default='1'); ap.add_argument('--size', type=int, default=900); ap.add_argument('--spp', type=int, default=48); ap.add_argument('--shots', default=''); ap.add_argument('--th', type=float, default=27); ap.add_argument('--with', dest='others', default='')
A = ap.parse_args(sys.argv[sys.argv.index('--') + 1:]); bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
n = [int(q) for q in A.only.split(',')]; only = None if A.only == 'all' else {'cylinder': n, 'bearing': n + [n[-1] + 1], 'turbo': [1]}
obs, shots = stage.load(f'{A.dir}/{A.name}.npz', look.mat, A.th, only)
others = [o for o in A.others.split(',') if o]
def find(o): return next((q for q in (f'{A.dir}/{o}.npz', f'/tmp/ship-dense/{o}.npz') if os.path.isfile(q)), None)
for o in others:
    if find(o): stage.load(find(o), look.mat, A.th, only)
    else: print('Error: nobody has built', o, 'yet')
print('placed', len(obs)); lo, hi = stage.bounds(obs); c = (lo + hi) / 2; r = float(np.linalg.norm(hi - lo)) / 2
look.workshop(sc, c, r, float(lo[2])); look.quality(sc, A.spp)
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.sensor_fit = 'VERTICAL'
def aim(eye, at, fov): cam.location = Vector(eye); cam.rotation_euler = (Vector(at) - Vector(eye)).to_track_quat('-Z', 'Y').to_euler(); cam.data.angle = math.radians(fov); cam.data.clip_start = .02; cam.data.clip_end = 500
want = [s for s in A.shots.split(',') if s]; ext = hi - lo; k = r / math.tan(math.radians(14)) * .86
for nm, q in {'front': dict(d=(-.62, -.95, .5)), 'back': dict(d=(.7, .9, .42)), **shots}.items():
    if want and nm not in want: continue
    if 'd' in q: v = Vector(q['d']).normalized(); aim(Vector(c) + v * k, c, 28); w, h = A.size, int(A.size * min(1.25, max(.55, (ext[2] + .35 * math.hypot(ext[0], ext[1])) / max(math.hypot(ext[0], ext[1]) * .95, 1e-3))))
    else: aim([a * .001 for a in q['eye']], [a * .001 for a in q['at']], q.get('fov', 30)); w, h = A.size, int(A.size * q.get('ratio', .75))
    if 'cut' in q:
        for o in bpy.data.collections: o.hide_render = True
        if not bpy.data.collections.get('cut ' + nm): stage.load_cut([find(o) for o in [A.name] + others if find(o)], q['cut'], look.mat, A.th, only, f'{A.dir}/cut_{nm}', 'cut ' + nm)
    sc.render.resolution_x, sc.render.resolution_y = w, h; sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 88; sc.render.filepath = f'{A.dir}/{A.name}_{nm}.jpg'; bpy.ops.render.render(write_still=True); print('shot', nm, flush=True)
    if 'cut' in q:
        for o in bpy.data.collections: o.hide_render = o.name.startswith('cut ')
