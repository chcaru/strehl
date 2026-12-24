"""A failure, kept: dust on the scarab picked by touching eleven pieces and fourteen things that are not dust.   python dust.py"""
import kit,cv2,numpy as np; from like import *; from tree import *
g,k=kit.small('gs',2),kit.keep('gs',2)
g=np.maximum(np.rot90(g[90:3170,200:4520])-4.6e-4,0).copy(); k=np.rot90(k[90:3170,200:4520]).copy(); y=kit.lum(g)
T=Tree(y,stops=8,floor=3e-4); c=T.crisp(); R,N=table(T,g,c)
cand=T.best(np.where((T.area>=3)&(T.area<9000)&(c>.5)&T.canon,c,0),1.7); print('candidates',cand.sum())
W=T.w
def at(p,lo=3):
    # brightest pixel near the touch, then the crispest candidate over it
    ys,xs=np.mgrid[p[1]-3:p[1]+4,p[0]-3:p[0]+4]; i=int((ys*W+xs).ravel()[np.argmax(y[p[1]-3:p[1]+4,p[0]-3:p[0]+4])])
    best=None
    while True:
        if cand[i] and T.area[i]>=lo and (best is None or c[i]>c[best]): best=i
        if T.par[i]==i or T.area[i]>9000: break
        i=T.par[i]
    return best
dust=[at(p) for p in [(620,3005),(575,2950),(705,3065),(632,2964),(1204,500),(2538,2692),(2388,2720),(860,3245),(1200,590),(880,650),(2520,2305)]]
glnt=[at(p) for p in [(1850,1700),(1400,2000),(1500,770),(1520,700),(830,3400),(879,370),(2470,2560),(1700,2200),(1300,1500),(1600,1200),(690,3105),(850,2990),(1450,600),(1700,1600)]]
for n,q in (('dust',dust),('not',glnt)):
    for i in q: print(n,(i%W,i//W),int(T.area[i]),dict(zip(N,np.round(R[i],1).tolist()))) if i is not None else print(n,None)
dust=[i for i in dust if i is not None]; glnt=[i for i in glnt if i is not None]
rows=np.flatnonzero(cand); sc,dt=like_things(R,N,rows,dust,glnt)
ok=np.zeros(T.L.size,bool); ok[rows[(sc>.05)&(dt<1.6)]]=True
t,pk=T.pick(ok); print('dust things',len(pk)); 
D=(t>=0).astype(np.float32); D=cv2.GaussianBlur(cv2.dilate(D,np.ones((3,3),np.uint8)),(0,0),.8); np.save('gs-dust.npy',D.astype(np.float16))
im=kit.show(g,.12,k); M=im.copy(); M[(D>.5)&(k>0)]=[255,0,255]
P=[(200,2700),(700,0),(2300,2300),(1500,1500)]
kit.sheet([[(str(p),im[p[1]:p[1]+778,p[0]:p[0]+778]) for p in P],[('like dust',M[p[1]:p[1]+778,p[0]:p[0]+778]) for p in P]],'out/dust-failed.jpg',.7)
