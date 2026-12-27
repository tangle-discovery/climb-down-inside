"""blender -b -P cad/dense/swatch.py -- OUTDIR [words]: every material on a shaft, a block and a bent pipe, for the picture-maker's own checks beside the photographs."""
import bpy, sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import look
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]; out = a[0]; sets = [q.split(',') for q in a[1:]] or [['cast_painted_green', 'steel_painted_grey', 'cast_iron', 'steel_forged'], ['steel_turned', 'steel_ground', 'steel_bright', 'steel_zinc'], ['steel_galv', 'steel_black', 'steel_hot', 'steel_plate_raw'], ['brass', 'copper', 'lagging', 'lagging_cloth'], ['braid', 'rubber', 'bronze', 'aluminium']]
for n, words in enumerate(sets):
    bpy.ops.wm.read_factory_settings(use_empty=True); look._m.clear(); sc = bpy.context.scene
    for i, w in enumerate(words):
        x = (i - 1.5) * .62; m = look.mat(w)
        def done(o, smooth=True):
            o.data.materials.append(m)
            if smooth: bpy.ops.object.shade_smooth_by_angle(angle=.6)
        bpy.ops.mesh.primitive_cube_add(size=1, location=(x, 0, .15)); o = bpy.context.object; o.scale = (.42, .42, .3); bpy.ops.object.transform_apply(location=False, rotation=False); done(o)
        bpy.ops.mesh.primitive_cylinder_add(vertices=160, radius=.1, depth=.34, location=(x - .06, .04, .47)); done(bpy.context.object); bpy.ops.mesh.primitive_cylinder_add(vertices=160, radius=.16, depth=.05, location=(x - .06, .04, .325)); done(bpy.context.object)
        k = 60; V = []; R = .035
        for j in range(k + 1):
            t = j / k * math.pi; c = Vector((x + .13, -.02 - .12 * math.cos(t), .3 + .2 * math.sin(t))); d = Vector((0, .12 * math.sin(t), .2 * math.cos(t))).normalized(); u = Vector((1, 0, 0)); v = d.cross(u); V += [c + (u * math.cos(q / 32 * 2 * math.pi) + v * math.sin(q / 32 * 2 * math.pi)) * R for q in range(32)]
        F = [(j * 32 + q, j * 32 + (q + 1) % 32, (j + 1) * 32 + (q + 1) % 32, (j + 1) * 32 + q) for j in range(k) for q in range(32)] + [tuple(range(32))[::-1], tuple(k * 32 + q for q in range(32))]
        me = bpy.data.meshes.new('pipe'); me.from_pydata(V, [], F); o = bpy.data.objects.new('pipe', me); sc.collection.objects.link(o); bpy.context.view_layer.objects.active = o; [q.select_set(q == o) for q in sc.objects]; done(o)
    look.workshop(sc, (0, 0, .3), .9, 0); look.quality(sc, 96); cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam; cam.location = (-.5, -2.5, 1.15); cam.rotation_euler = (Vector((0, 0, .26)) - cam.location).to_track_quat('-Z', 'Y').to_euler(); cam.data.lens = 38
    sc.render.resolution_x, sc.render.resolution_y = 1400, 620; sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 90; sc.render.filepath = f'{out}/swatch{n}.jpg'; bpy.ops.render.render(write_still=True); print('swatch', n, words, flush=True)
