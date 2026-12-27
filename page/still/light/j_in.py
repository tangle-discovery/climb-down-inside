# light inside the closed crankcase: one caged lamp a bay. Bounce on a grid one bay wide, and what polished steel sees there
exec(open('lib.py').read()); nofire(); SC.render.use_persistent_data=True
for o in list(COL.objects):
    if o.type=='LIGHT' or o.name.startswith(('cage','cable','Sphere','person','floor','side_shell','bulkheads','deckhead','pipes')): bpy.data.objects.remove(o)
SC.world.node_tree.nodes['Background'].inputs[1].default_value=0
B0=7; X7=bay(B0); mk=lambda i: caged((bay(i)-.58,-1.02,3.55),60,.3)
for i in (B0-1,B0,B0+1): mk(i)
own=[o for o in lights('work') if abs(o.location.x-(X7-.58))<.1]; other=[o for o in lights('work') if o not in own]; print('LI lamps',len(own),len(other))
nx,ny,nz=8,22,12; lo=np.array([-.80,-2.35,-1.95]); hi=np.array([.80,4.70,1.95])
g=np.stack(np.meshgrid(np.linspace(0,1,nx),np.linspace(0,1,ny),np.linspace(0,1,nz),indexing='ij'),-1).reshape(-1,3)*(hi-lo)+lo; AX=np.array([[1,0,0],[-1,0,0],[0,1,0],[0,-1,0],[0,0,1],[0,0,-1]],float)
P=np.repeat(g,6,0)+np.tile(AX,(len(g),1))*.015; N=np.tile(AX,(len(g),1)); cad=lambda v: np.stack([v[:,0],-v[:,2],v[:,1]],1); rng=np.random.default_rng(2); res=[]
for k in range(12):
    CRANK_DEG=S['crank']+k*30; CYL=engine_at(CRANK_DEG); pose(); J=np.repeat(rng.uniform(-.09,.09,(len(g),3)),6,0); p=cad(P+J)+[X7,0,0]; n=cad(N); r=[]
    for o in other: o.hide_render=True
    r.append(bake(p,n,192,('INDIRECT',)))
    for o in other: o.hide_render=False
    for o in own: o.hide_render=True
    r.append(bake(p,n,128))
    for o in own: o.hide_render=False
    res.append(np.stack(r))
np.save('in.npy',np.array(res)); np.savez('in_grid.npz',lo=lo,hi=hi,n=[nx,ny,nz])
CRANK_DEG=S['crank']+90; CYL=engine_at(CRANK_DEG); pose(); cy.use_adaptive_sampling=True; cy.sample_clamp_indirect=4
def pano(name,at,w=512,spp=384):
    c,o=camera(type='PANO'); c.panorama_type='EQUIRECTANGULAR'; c.clip_start=.02; o.location=at; o.rotation_euler=(math.radians(90),0,0); shot(f'/tmp/ship-light/env_{name}.exr',w,w//2,spp)
pano('in',(X7+.15,-1.05,2.5))
c,o=camera(type='PERSP'); c.sensor_fit='VERTICAL'; c.angle_y=math.radians(76); o.location=(X7+.22,-1.62,2.62); o.rotation_euler=(Vector((X7-.02,0,2.62))-o.location).to_track_quat('-Z','Y').to_euler(); shot('/tmp/ship-light/see_in.exr',960,540,128)
