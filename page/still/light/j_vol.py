exec(open('lib.py').read()); nofire(); cy.use_persistent_data=True if hasattr(cy,'use_persistent_data') else None; SC.render.use_persistent_data=True
nx,ny,nz=64,30,8; lo=np.array([-3.6,-2.45,-1.75]); hi=np.array([26.4,10.6,1.75])     # page axes: x, y up, z toward the viewer
g=np.stack(np.meshgrid(np.linspace(0,1,nx),np.linspace(0,1,ny),np.linspace(0,1,nz),indexing='ij'),-1).reshape(-1,3)*(hi-lo)+lo; AX=np.array([[1,0,0],[-1,0,0],[0,1,0],[0,-1,0],[0,0,1],[0,0,-1]],float)
P=np.repeat(g,6,0)+np.tile(AX,(len(g),1))*.02; N=np.tile(AX,(len(g),1)); cad=lambda v: np.stack([v[:,0],-v[:,2],v[:,1]],1); P,N=cad(P),cad(N)
rng=np.random.default_rng(1); keys=lights('key'); rest=lights('(sky|work|hand)'); res=[]
for k in range(int(os.environ.get('NA','10'))):
    CRANK_DEG=S['crank']+k*36; CYL=engine_at(CRANK_DEG); pose(); J=np.repeat(rng.uniform(-.12,.12,(len(g),3)),6,0); r=[]
    for o in rest: o.hide_render=True
    r.append(bake(P+J,N,64,('INDIRECT',))); r.append(bake(P+J,N,32,('DIRECT',)))
    for o in rest: o.hide_render=False
    for o in keys: o.hide_render=True
    r.append(bake(P+J,N,96)); 
    for o in keys: o.hide_render=False
    res.append(np.stack(r)); np.save('/tmp/ship-light/vol.npy',np.array(res)); print('LI angle',k,flush=True)
np.savez('/tmp/ship-light/vol_grid.npz',lo=lo,hi=hi,n=[nx,ny,nz])
