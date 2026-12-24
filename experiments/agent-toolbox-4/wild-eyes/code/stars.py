from gain import *; from pair import tone,u8; from cap import strip
for n,g in (('scar',1.),('stern',1.)):
    V=np.load(f'../m/{n}-first.npy'); C=np.load(f'../m/{n}-M.npy').astype(np.float32); E={'scar':3.,'stern':7.}[n]/3.
    f=lambda q:cv2.resize(u8(tone(np.maximum(cv2.GaussianBlur(q,(0,0),.5)@C,0)*E)),(1192,round(q.shape[0]*1192/q.shape[1])),interpolation=cv2.INTER_CUBIC); a,b=f(V[2]),f(V[0]); p=np.concatenate([a,np.zeros((len(a),16,3),np.uint8),b],1)
    cv2.imwrite(f'../out/{n}-straight-from-planes-2400.jpg',np.concatenate([p,strip(2400,[(.248,'mm','right eye'),(.752,'mm','left eye'),(.01,'lm','cross your eyes'),(.99,'rm','no depth map, no merge')])],0),[1,90])
