# blender -b -P j_ao.py -- model.bin : how much of its near surroundings every corner of the live meshes can see (rays of 0.9 m), written back into the file
import bpy, sys, json, struct, time, numpy as np
f=sys.argv[sys.argv.index('--')+1]; b=bytearray(open(f,'rb').read()); l=struct.unpack('<I',b[:4])[0]; H=json.loads(b[4:4+l]); at=4+l
bpy.ops.wm.read_factory_settings(use_empty=True); SC=bpy.context.scene; COL=SC.collection; SC.render.engine='CYCLES'; cy=SC.cycles
pr=bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type='OPTIX'; pr.get_devices()
for d in pr.devices: d.use=d.type=='OPTIX'
cy.device='GPU'; SC.world=bpy.data.worlds.new('w'); SC.world.light_settings.distance=.9; math=__import__('math'); import os
src=open('lib.py').read(); exec(src)
def oct_(e):
    v=np.stack([e[:,0],e[:,1],1-np.abs(e[:,0])-np.abs(e[:,1])],1); n=v[:,2]<0; xy=v[:,:2].copy(); v[n,:2]=(1-np.abs(xy[n][:,[1,0]]))*np.where(xy[n]>=0,1,-1); return v/np.linalg.norm(v,axis=1,keepdims=True)
G={}
for n,h in H['groups'].items():
    q=np.frombuffer(b,'<u2',h['n']*4,at+h['pos']).reshape(-1,4); P=q[:,:3]/65535*np.array(h['size'])+np.array(h['lo']); N=oct_(np.frombuffer(b,'i1',h['n']*4,at+h['nor']).reshape(-1,4)[:,:2]/127.); I=np.frombuffer(b,'<u4' if h['i32'] else '<u2',h['t']*3,at+h['idx']).reshape(-1,3); G[n]=(P,N,I)
L=json.load(open('../layout.json')); X=L['cylinder_x_m']; XB=L['main_bearing_x_m']
def obj(n,x):
    P,N,I=G[n]
    if n not in ME: me=bpy.data.meshes.new(n); me.from_pydata((P@np.array([[1,0,0],[0,0,1],[0,-1,0]]).astype(float)).tolist(),[],I.tolist()); ME[n]=me
    o=bpy.data.objects.new(n,ME[n]); o.location=(x,0,0); COL.objects.link(o); return o
ME={}; cad=lambda v: np.stack([v[:,0],-v[:,2],v[:,1]],1); FIX=('top','frame','side')
i0=3; near={'top':X[2:5],'side':X[2:5],'frame':XB[2:6]}
for n,h in H['groups'].items():
    far=n.endswith('_far'); g=n.replace('_far','')
    for o in list(COL.objects): bpy.data.objects.remove(o)
    P,N,I=G[n]; x=0
    if g in FIX:
        for k in FIX:
            m=k+('_far' if far and k+'_far' in G else '')
            for q in near[k]: obj(m,q)
        x={'top':X[i0],'side':X[i0],'frame':XB[4] if abs(XB[4]-X[i0])<2 else XB[3]}[g]
    else: obj(n,0)
    r=bake(cad(P)+cad(N)*.004+[x,0,0],cad(N),96 if len(P)<2e4 else 64,kind='AO')
    a=np.clip(r[:,0],0,1); lit=np.frombuffer(b,'u1',h['n']*4,at+h['lit']).reshape(-1,4).copy(); lit[:,0]=np.round(a*255); lit[:,3]=lit[:,0]; b[at+h['lit']:at+h['lit']+h['n']*4]=lit.tobytes(); print('LI',n,'open',a.mean().round(3),'shut',(a<.02).mean().round(3),flush=True)
open(f,'wb').write(b)
