"""Scene light to picture: adds the layers, blooms, and prints through AgX.

  blender -b -P page/still/develop.py -- --base base.exr --fire fire8.exr --out lit.png [--gain 1] [--ev 0]

The page adds (lit - base) on top of base, so at full strength it shows exactly what one exposure of both would have shown.
"""
import argparse, sys
from pathlib import Path
import bpy
ap = argparse.ArgumentParser(); ap.add_argument('--base', required=True); ap.add_argument('--fire', default=''); ap.add_argument('--out', required=True)
ap.add_argument('--gain', type=float, default=1); ap.add_argument('--ev', type=float, default=0); ap.add_argument('--look', default='AgX - Medium High Contrast')
A = ap.parse_args(sys.argv[sys.argv.index('--') + 1:])
bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene
c = bpy.data.objects.new('c', bpy.data.cameras.new('c')); S.collection.objects.link(c); S.camera = c
def load(p): i = bpy.data.images.load(str(Path(p).resolve())); i.colorspace_settings.name = 'Linear Rec.709'; return i
S.use_nodes = True; t = S.node_tree; t.nodes.clear(); N = t.nodes.new; L = t.links.new
a = N('CompositorNodeImage'); a.image = load(A.base); S.render.resolution_x, S.render.resolution_y = a.image.size; out = a.outputs[0]
if A.fire:
    b = N('CompositorNodeImage'); b.image = load(A.fire); m = N('CompositorNodeMixRGB'); m.blend_type = 'ADD'; m.inputs[0].default_value = A.gain; L(out, m.inputs[1]); L(b.outputs[0], m.inputs[2]); out = m.outputs[0]
g = N('CompositorNodeGlare'); g.glare_type = 'FOG_GLOW'; g.quality = 'HIGH'; g.threshold = 1.2; g.size = 8; g.mix = -0.82; L(out, g.inputs[0])
o = N('CompositorNodeComposite'); L(g.outputs[0], o.inputs[0])
S.view_settings.view_transform = 'AgX'; S.view_settings.look = A.look; S.view_settings.exposure = A.ev
S.render.engine = 'BLENDER_WORKBENCH'; S.render.image_settings.file_format = 'PNG'; S.render.image_settings.color_mode = 'RGB'; S.render.image_settings.compression = 60; S.render.filepath = str(Path(A.out).resolve())
bpy.ops.render.render(write_still=True)
