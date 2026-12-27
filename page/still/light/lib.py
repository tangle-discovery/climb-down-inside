import re, time
def nofire():
    for o in list(COL.objects):
        if o.name.startswith(('gas.', 'fire')): bpy.data.objects.remove(o)
def shot(path, w, h, spp=128, denoise=True):
    r=SC.render; r.resolution_x, r.resolution_y=w,h; r.use_border=False; cy.samples=spp; cy.use_denoising=denoise; SC.use_nodes=False
    r.image_settings.file_format='OPEN_EXR'; r.image_settings.color_depth='32'; r.image_settings.exr_codec='ZIP'; r.filepath=path; t=time.time(); bpy.ops.render.render(write_still=True); print('LI', path, round(time.time()-t,1),'s',flush=True)
def camera(name='li', **k):
    c=bpy.data.cameras.new(name); o=bpy.data.objects.new(name,c); COL.objects.link(o)
    for a,b in k.items(): setattr(c,a,b)
    SC.camera=o; return c,o
BK={}
def bake(P, N, spp=128, filt=('DIRECT','INDIRECT'), kind='DIFFUSE', size=0.0015):
    """light falling on tiny faces at P (CAD axes) looking along N: what a white matt surface there would send back"""
    n=len(P); W=1024; H=max(1,-(-n//W)); P=np.asarray(P,float); N=np.asarray(N,float)
    a=np.where(np.abs(N[:,2:3])<.9,np.array([[0,0,1.]]),np.array([[1.,0,0]])); U=np.cross(a,N); U/=np.linalg.norm(U,axis=1,keepdims=True); V=np.cross(N,U)
    q=np.stack([P-U*size-V*size,P+U*size-V*size,P+U*size+V*size,P-U*size+V*size],1).reshape(-1,3)
    me=bpy.data.meshes.new('dust'); me.vertices.add(4*n); me.vertices.foreach_set('co',q.astype(np.float32).ravel()); me.loops.add(4*n); me.loops.foreach_set('vertex_index',np.arange(4*n,dtype=np.int32)); me.polygons.add(n); me.polygons.foreach_set('loop_start',np.arange(0,4*n,4,dtype=np.int32)); me.update(calc_edges=True)
    uv=me.uv_layers.new(name='u'); i=np.arange(n); x=(i%W); y=(i//W); e=.02; c=np.stack([np.stack([(x-e)/W,(y-e)/H],1),np.stack([(x+1+e)/W,(y-e)/H],1),np.stack([(x+1+e)/W,(y+1+e)/H],1),np.stack([(x-e)/W,(y+1+e)/H],1)],1); uv.data.foreach_set('uv',c.astype(np.float32).ravel())
    if 'im' in BK and tuple(BK['im'].size)!=(W,H): bpy.data.images.remove(BK.pop('im'))
    if 'im' not in BK: BK['im']=bpy.data.images.new('bk',W,H,float_buffer=True); BK['im'].colorspace_settings.name='Non-Color'
    m=bpy.data.materials.new('dustm'); m.use_nodes=True; nt=m.node_tree; nt.nodes.clear(); d=nt.nodes.new('ShaderNodeBsdfDiffuse'); d.inputs[0].default_value=(1,1,1,1); u=nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(d.outputs[0],u.inputs[0]); t=nt.nodes.new('ShaderNodeTexImage'); t.image=BK['im']; nt.nodes.active=t; t.select=True; me.materials.append(m)
    o=bpy.data.objects.new('dust',me); COL.objects.link(o); bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active=o
    cy.samples=spp; cy.use_adaptive_sampling=False; cy.use_denoising=False; SC.render.bake.margin=0; SC.render.bake.use_clear=True; t0=time.time()
    kw=dict(type=kind,margin=0,use_clear=True)
    if kind=='DIFFUSE': kw['pass_filter']=set(filt)
    bpy.ops.object.bake(**kw); r=np.empty(W*H*4,np.float32); BK['im'].pixels.foreach_get(r); r=r.reshape(-1,4)[:n,:3].copy()
    bpy.data.objects.remove(o); bpy.data.meshes.remove(me); bpy.data.materials.remove(m); print('LI bake',n,kind,filt,round(time.time()-t0,1),'s mean',r.mean(0),flush=True); return r
def lights(rx): return [o for o in COL.objects if o.type=='LIGHT' and re.match(rx,o.name)]
HALL=('side_shell','bulkheads','deckhead','pipes','floor','cage','cable','Sphere')
