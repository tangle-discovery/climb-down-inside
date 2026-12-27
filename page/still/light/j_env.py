exec(open('lib.py').read()); nofire(); cy.use_adaptive_sampling=True; cy.sample_clamp_indirect=4
def pano(name,at,w=512,spp=256):
    c,o=camera(type='PANO'); c.panorama_type='EQUIRECTANGULAR'; c.clip_start=.02; o.location=at; o.rotation_euler=(math.radians(90),0,0); shot(f'/tmp/ship-light/env_{name}.exr',w,w//2,spp)
pano('a',(1.7,-1.9,3.0)); pano('b',(11.3,-1.9,3.0)); pano('c',(20.4,-1.9,3.0)); pano('low',(6.7,-1.7,-.6)); pano('high',(6.7,-1.3,8.6))
