# what one burning cylinder throws on everything round it: flood (direct, behind the moving gear, and bounced) and the bounce of its bore lamps, mean over the part of the turn when it glows
exec(open('lib.py').read()); nofire(); SC.render.use_persistent_data=True
for o in list(COL.objects):
    if o.type=='LIGHT' or o.name.startswith(('person','Sphere')): bpy.data.objects.remove(o)
SC.world.node_tree.nodes['Background'].inputs[1].default_value=0
g=np.load('vol_grid.npz'); _,ny,nz=[int(v) for v in g['n']]; nx=24; lo=g['lo'].copy(); hi=g['hi'].copy(); lo[0],hi[0]=-5,5; B0=4
q=np.stack(np.meshgrid(np.linspace(0,1,nx),np.linspace(0,1,ny),np.linspace(0,1,nz),indexing='ij'),-1).reshape(-1,3)*(hi-lo)+lo; AX=np.array([[1,0,0],[-1,0,0],[0,1,0],[0,-1,0],[0,0,1],[0,0,-1]],float)
P=np.repeat(q,6,0)+np.tile(AX,(len(q),1))*.02; N=np.tile(AX,(len(q),1)); cad=lambda v: np.stack([v[:,0],-v[:,2],v[:,1]],1); rng=np.random.default_rng(3); res=[]
for a in (4,12,20,30,42,55,70,85,100,115):
    CRANK_DEG=a+S['order'].index(B0)*360/len(S['order']); CYL=engine_at(CRANK_DEG); pose(); nofire(); c=CYL[B0]; J=np.repeat(rng.uniform(-.12,.12,(len(q),3)),6,0); p=cad(P+J)+[bay(B0),0,0]; n=cad(N); r=[]
    flood(B0,FLOOD_WATTS,(1,1,1)); r.append(bake(p,n,160)); nofire()
    zb=Z_CROWN-c['drop']; H=Z_VALVE+.02-zb; zt=Z_JOINT+.10; w=FIRE_WATTS*(.45+.55*min(1,H/.8)); lamp('fire.a',(bay(B0),-.40,(zb+zt)/2+.02),.65*w,(1,1,1),.12); lamp('fire.b',(bay(B0),.05,(zb+zt)/2+.02),.35*w,(1,1,1),.12); r.append(bake(p,n,160,('INDIRECT',))); nofire()
    res.append(np.stack(r))
np.save('fire.npy',np.array(res)); np.savez('fire_grid.npz',lo=lo,hi=hi,n=[nx,ny,nz]); o=np.array(res).mean((0,2)); print('LI flood',o[0],'bore bounce',o[1])
