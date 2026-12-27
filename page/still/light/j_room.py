exec(open('lib.py').read()); nofire(); cy.use_adaptive_sampling=True
Y0=FLOOR
keep=[o for o in COL.objects if o.type=='MESH' and not o.name.startswith(HALL)]
for o in keep: o.visible_camera=False
def ortho(name,at,rot,w,h,px,only=None,clip=60):
    c,o=camera(type='ORTHO'); c.sensor_fit='HORIZONTAL'; c.ortho_scale=w; c.clip_start=.01; c.clip_end=clip; o.location=at; o.rotation_euler=[math.radians(q) for q in rot]; shot(f'/tmp/ship-light/room_{name}.exr',px,int(round(px*h/w)),192)
H=23.0-Y0; yc=(23.0+Y0)/2
ortho('side',(12.5,9.0,yc),(90,0,0),47,H,1536)
ortho('left',(-6,0.0,yc),(90,0,90),28,H,768)       # looks to -x; right of the picture is +y
ortho('right',(28,0.0,yc),(90,0,-90),28,H,768)
ortho('deck',(12.5,0.0,20.0),(180,0,0),47,28,1536)     # looks up
ortho('floor',(12.5,-6.0,-2.3),(0,0,0),47,26,1536)
for o in keep: o.visible_camera=True
# floor: where the oil lies (white), as a mask
m=M_floor=bpy.data.materials['floor']; nt=m.node_tree; b=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED'); pool=b.inputs['Coat Weight'].links[0].from_socket; rg=b.inputs['Roughness'].links[0].from_socket; col=b.inputs['Base Color'].links[0].from_socket
e=nt.nodes.new('ShaderNodeEmission'); cb=nt.nodes.new('ShaderNodeCombineRGB') if hasattr(bpy.types,'ShaderNodeCombineRGB') else nt.nodes.new('ShaderNodeCombineColor'); nt.links.new(pool,cb.inputs[0]); nt.links.new(rg,cb.inputs[1]); nt.links.new(cb.outputs[0],e.inputs[0]); out=next(n for n in nt.nodes if n.type=='OUTPUT_MATERIAL'); nt.links.new(e.outputs[0],out.inputs['Surface'])
for o in COL.objects:
    if o.type=='MESH' and o.name!='floor': o.visible_camera=False
c,o=camera(type='ORTHO'); c.sensor_fit='HORIZONTAL'; c.ortho_scale=47; o.location=(12.5,-6.0,0); shot('/tmp/ship-light/room_oil.exr',1536,850,16,False)
