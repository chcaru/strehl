"""3b. The bound on real light that is coarse: every joined area of round 3 over the clip (green over 14,848 DN) of 150 px or more, 60 px inside. Its light in each arm over the light of the plane that is sharpest there (most structure of 1 to 4 px over the area and 6 px round it), and how smooth that plane is inside: its structure of 1 to 4 px over its light. Must fail: the area cut to 0.7.
    python -B broad5.py"""
from lib5 import *
from blind5 import planes
A5=('today','rule','bounded','today, no layer','rule, no layer','bounded, no layer'); res={}
for n in ('beetle','dragonfly','scarab'):
    x0,y0,w,h=frame(n); V={a:np.ascontiguousarray(arm(n,a)[...,1]).astype('f4')*14848 for a in A5}; lab,m=nd.label(V['rule']>14848); ar=np.bincount(lab.ravel()); ob=nd.find_objects(lab); L=[]
    for i in np.nonzero(ar>=150)[0]:
        if not i: continue
        s=ob[i-1]; Y0,Y1,X0,X1=s[0].start-14,s[0].stop+14,s[1].start-14,s[1].stop+14
        if min(Y0,X0)<46 or Y1>h-46 or X1>w-46: continue
        z=np.s_[Y0:Y1,X0:X1]; q=lab[z]==i; L.append((i,z,q,nd.binary_dilation(q,iterations=6)))
    E=np.zeros((len(L),400),'f4'); G=np.zeros((len(L),400),'f4'); U=np.zeros((len(L),400),'f4'); k=0; Q=[]
    for pl,o in planes(n):
        g=np.ascontiguousarray(o[...,1]).astype('f4')
        for j,(i,z,q,near) in enumerate(L): c=g[z]; d=cv2.GaussianBlur(c,(0,0),1)-cv2.GaussianBlur(c,(0,0),4); E[j,k]=np.sqrt((d[near]**2).mean()); G[j,k]=c[q].mean(); U[j,k]=np.sqrt((d[nd.binary_erosion(q,iterations=2)]**2).mean())/c[q].mean() if nd.binary_erosion(q,iterations=2).any() else 9
        Q.append(pl); k+=1
    R=[]
    for j,(i,z,q,near) in enumerate(L): b=int(E[j,:k].argmax()); X=z[1].start+x0+q.shape[1]//2; Y=z[0].start+y0+q.shape[0]//2; R.append(dict(x=X,y=Y,px=int(q.sum()),plane=Q[b],truth=float(G[j,b]),smooth=float(U[j,b]),**{a:float(V[a][z][q].mean()/G[j,b]) for a in A5}))
    res[n]=R; print(n,len(R),'areas; must fail, cut to 0.7:',sum(r['rule']*.7<.8*r['rule'] for r in R),'of',len(R))
    for lo,hi in ((150,400),(400,1500),(1500,1e9)):
        S=[r for r in R if lo<=r['px']<hi]
        if S: print('   %d to %s px: %d areas | light over the sharp plane\'s, middle and lowest tenth: '%(lo,'%d'%hi if hi<1e8 else 'any',len(S))+', '.join('%s %.2f %.2f'%(a,np.median([r[a] for r in S]),np.quantile([r[a] for r in S],.1)) for a in A5))
    for tag,a,b in (('with the layer','rule','bounded'),('no layer','rule, no layer','bounded, no layer')):
        D=sorted(R,key=lambda r:r[b]-r[a]); print('   %s: round 4 under round 3 by over 0.05 of the sharp plane at %d of %d, over it at %d; nearer to 1 by over 0.03: %d, farther: %d; the most lost: '%(tag,sum(r[b]-r[a]<-.05 for r in R),len(R),sum(r[b]-r[a]>.05 for r in R),sum(abs(r[b]-1)<abs(r[a]-1)-.03 for r in R),sum(abs(r[b]-1)>abs(r[a]-1)+.03 for r in R))+' | '.join('%d,%d %d px plane %d %.2f to %.2f (today %.2f, its fine structure %.2f)'%(r['x'],r['y'],r['px'],r['plane'],r[a],r[b],r['today'],r['smooth']) for r in D[:6]))
json.dump(res,open('broad5.json','w'))
E=json.load(open('table5.json'))
for n in ('scarab','dragonfly','beetle'):
    for a,b in (('rule','bounded'),('rule, no layer','bounded, no layer')): q=np.array(E[n+'|'+b]['kept'])-np.array(E[n+'|'+a]['kept']); print(n,'glint cores,',b,'less',a,': under by over 0.05 at',(q<-.05).sum(),'over at',(q>.05).sum(),'of',len(q))
