# python3 pack_light.py OUT : everything baked, in one small file for the page
import numpy as np, json, struct, io, sys
from PIL import Image
D='/tmp/ship-light/'; out=bytearray(); H={'engine':'14RT-flex96C'}
def put(b):
    while len(out)%4: out.append(0)
    o=len(out); out.extend(b); return [o,len(b)]
def webp(a,q): b=io.BytesIO(); Image.fromarray(np.clip(np.round(a*255),0,255).astype(np.uint8)).save(b,'WEBP',quality=q,method=6); return b.getvalue()
def fit(a,w,h): return np.stack([np.asarray(Image.fromarray(a[...,k].astype(np.float32),'F').resize((w,h),Image.BOX if a.shape[1]>w else Image.BICUBIC)) for k in range(3)],-1)
cub=lambda a,s: np.cbrt(np.clip(a,0,None)/s)
# the print
l=np.load(D+'lut32.npy'); q=np.round(l*255).astype(np.uint8); H['lut']=put(np.diff(q.astype(int),axis=2,prepend=0).astype(np.uint8).tobytes())
# mirrors
X7=json.load(open('../layout.json'))['cylinder_x_m'][6]; names=['a','b','c','high','in']; at=[[1.7,3.0,1.9],[11.3,3.0,1.9],[20.4,3.0,1.9],[6.7,8.6,1.3],[.15,2.5,1.05]]; e=np.concatenate([fit(np.load(D+f'env_{n}.npy').astype(np.float32),256,128) for n in names]); H['env']={'w':256,'h':128,'at':at,'scale':8,'webp':put(webp(cub(e,8),82))}
# light on grids: mean over the turn; points inside steel take their neighbours' light
def grid(E,g,key,ch,pct=99.9):
    n=[int(v) for v in g['n']]; E=E.reshape(len(E),*n,6,3); s=E.sum((-1,-2)); ok=s>1e-5; w=ok[...,None,None].astype(float); M=(E*w).sum(0)/np.maximum(w.sum(0),1e-9); good=ok.mean(0)>.25
    for _ in range(12):
        if good.all(): break
        A=np.zeros_like(M); C=np.zeros(good.shape)
        for ax in range(3):
            for d in (1,-1):
                gc=np.roll(good,d,ax).astype(float); i=[slice(None)]*3; i[ax]=0 if d==1 else -1; gc[tuple(i)]=0; A+=np.roll(M*good[...,None,None],d,ax)*gc[...,None,None]; C+=gc
        new=(~good)&(C>0); M[new]=A[new]/C[new][:,None,None]; good|=new
    if ch==1: M=M.mean(-1,keepdims=True)
    k=float(np.percentile(M,pct)); q=np.round(np.clip(np.sqrt(np.clip(M,0,None)/k),0,1)*255).astype(np.uint8).transpose(3,2,1,0,4); print(key,n,'scale',round(k,3),'mean',M.mean((0,1,2)).round(3).tolist())
    H[key]={'n':n,'lo':g['lo'].tolist(),'hi':g['hi'].tolist(),'scale':k,'at':put(np.diff(q.astype(int),axis=3,prepend=0).astype(np.uint8).transpose(4,0,1,2,3).tobytes())}
v=np.load(D+'vol.npy'); grid(v[:,0]+v[:,2],np.load(D+'vol_grid.npz'),'vol',3)      # bounce of the softboxes, all of sky and lamps
v=np.load(D+'fire.npy'); grid(v.sum(1),np.load(D+'fire_grid.npz'),'fire',1)
v=np.load(D+'in.npy'); grid(v.sum(1),np.load(D+'in_grid.npz'),'in',3)
# the hall
L=lambda f:np.load(D+f'room_{f}.npy').astype(np.float32); W=1024; parts=[('side',0,0,1024,410),('left',0,410,512,344),('right',512,410,512,344),('deck',0,754,1024,610),('floorM',0,1364,1024,566)]; A=np.zeros((1930,W,3)); K=[]
for nme,x,y,w,h in parts: A[y:y+h,x:x+w]=fit(L(nme),w,h); K.append([x/W,1-(y+h)/1930,w/W,h/1930])
H['room']={'atlas':K,'webp':put(webp(cub(A,2),62))}
o=L('oil'); o=fit(o,1024,566); H['oil']=put(webp(np.stack([o[...,0],o[...,1],np.zeros_like(o[...,0])],-1),45))
h=json.dumps(H,separators=(',',':')).encode(); h+=b' '*(-len(h)%4); open(sys.argv[1],'wb').write(struct.pack('<I',len(h))+h+bytes(out)); import zlib; print({k:(v if isinstance(v,list) else v.get('webp',v.get('at')))[1] for k,v in H.items() if k!='engine'},'deflated',len(zlib.compress(bytes(out),9)))
Image.fromarray((np.clip(cub(A,2),0,1)*255).astype(np.uint8)).save(D+'atlas.png'); Image.fromarray((np.clip(cub(e,8),0,1)*255).astype(np.uint8)).save(D+'envs.png')
