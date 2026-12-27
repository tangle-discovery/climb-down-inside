# blender -b -P lut.py -- N out.npy : the still's own print (AgX, medium high contrast) as a cube of display values; axis = log2(linear/0.18) from -10 to 6.5
import bpy, sys, numpy as np
N=int(sys.argv[sys.argv.index('--')+1]); out=sys.argv[sys.argv.index('--')+2]
bpy.ops.wm.read_factory_settings(use_empty=True); S=bpy.context.scene
ax=0.18*2.0**np.linspace(-10,6.5,N); b,g,r=np.meshgrid(ax,ax,ax,indexing='ij')
px=np.stack([r,g,b,np.ones_like(r)],-1).reshape(N*N,N,4).astype(np.float32)
im=bpy.data.images.new('l',N,N*N,float_buffer=True,alpha=False); im.colorspace_settings.name='Linear Rec.709'; im.pixels.foreach_set(px.ravel()); im.update()
S.view_settings.view_transform='AgX'; S.view_settings.look='AgX - Medium High Contrast'; S.view_settings.exposure=0
s=S.render.image_settings; s.file_format='PNG'; s.color_depth='16'; s.color_mode='RGB'; im.save_render(out+'.png',scene=S)
j=bpy.data.images.load(out+'.png'); j.colorspace_settings.name='Non-Color'; q=np.empty(N*N*N*4,np.float32); j.pixels.foreach_get(q); q=q.reshape(N,N,N,4)[...,:3]
np.save(out,q); print('grey 0.18 ->',np.interp(0,np.linspace(-10,6.5,N),q[range(N),range(N),range(N),0]),'max',q.max(),'min',q.min())
