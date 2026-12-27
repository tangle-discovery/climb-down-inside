# blender -b -P dump.py -- a.exr b.exr ... : each becomes a.npy, half floats, top row first
import bpy, sys, numpy as np
for f in sys.argv[sys.argv.index('--')+1:]:
    im=bpy.data.images.load(f); im.colorspace_settings.name='Non-Color'; w,h=im.size; a=np.empty(w*h*4,np.float32); im.pixels.foreach_get(a); a=a.reshape(h,w,4)[::-1,:,:3]; np.save(f[:-4]+'.npy',a.astype(np.float16)); print('LI',f,a.shape,'mean',a.mean((0,1)).round(4),'p99',np.percentile(a,99).round(3),'max',a.max().round(2)); bpy.data.images.remove(im)
