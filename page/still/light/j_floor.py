exec(open('lib.py').read()); nofire()
W,H=188,104; x=-11+(np.arange(W)+.5)/W*47; y=-19+(np.arange(H)+.5)/H*26; X,Y=np.meshgrid(x,y[::-1]); P=np.stack([X.ravel(),Y.ravel(),np.full(X.size,FLOOR+.004)],1); N=np.tile([0,0,1.],(len(P),1))
np.save('/tmp/ship-light/room_floorM.npy',bake(P,N,512).reshape(H,W,3))      # top row is the exhaust side
