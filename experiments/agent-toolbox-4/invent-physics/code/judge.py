from lib import *
d=np.load(M+'fd.npy',mmap_mode='r'); H=np.load(M+'fH.npy',mmap_mode='r'); P=np.load(M+'fP.npy',mmap_mode='r'); B=np.load(M+'fB.npy',mmap_mode='r')
n,lab,st,c=cv2.connectedComponentsWithStats((np.asarray(d)>.5).astype(np.uint8)); a=st[1:,4]; print('things',n-1,'area pct',np.percentile(a,[10,50,90,99]),'over 30 px',(a>30).sum())
i=np.flatnonzero(a>30)+1; rng=np.random.default_rng(7); i=rng.choice(i,48,replace=False); R=32; T=[]
for j in i:
    x,y=c[j].astype(int); s=np.s_[y-R:y+R,x-R:x+R]; T.append(np.concatenate([cv2.resize(tone(np.asarray(q[s])),(128,128),interpolation=cv2.INTER_CUBIC) for q in (H,B,P)]+[np.zeros((128,8,3))],1))
save(W+'see/judge.jpg',np.concatenate([np.concatenate(T[k:k+5]+([np.zeros_like(T[0])]*(5-len(T[k:k+5]))),1) for k in range(0,48,5)],0))
