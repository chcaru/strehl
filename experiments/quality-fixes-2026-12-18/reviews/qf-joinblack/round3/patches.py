"""A/Q6. Patches whose COLOUR the rule changes over an area, both windows: the pictures as developed, smoothed by 2 px, the colour (each channel less the mean of three) of today against the rule without the layer and with it. Every patch of 25 px or more off by over 25 of 255 is listed, the largest first; where a sharp single shot's cut covers it, which arm lies nearer the shot (the median over the patch of the smoothed colour difference).
    python -B patches.py"""
from lib3 import *
from bench import develop
def sm(a): return cv2.GaussianBlur(np.asarray(a,'f4'),(0,0),2)
def col(a): a=sm(a); return a-a.mean(2,keepdims=True)
for n in ('scarab','dragonfly'):
    S=photograph(n); x0,y0,w,h=frame(n); P,C,_=glints(n); V={a:col(seen(n,a,'as-developed')) for a in ('today','rule','rule, no layer','round 2','today, no layer')}; print(n)
    for a in ('rule','rule, no layer'):
        d=np.abs(V[a]-V['today']).max(2); lab,m=nd.label(d>25); ar=np.bincount(lab.ravel()); ids=[i for i in np.argsort(-ar[1:])+1 if ar[i]>=25]; print(' %s against today: %d patches of 25 px or more, %d px in all'%(a,len(ids),sum(ar[i] for i in ids)))
        tally={}
        for r,i in enumerate(ids[:60]):
            sl=nd.find_objects((lab==i).astype(int))[0]; q=lab[sl]==i; yy,xx=np.nonzero(q); cy,cx=int(yy.mean())+sl[0].start+y0,int(xx.mean())+sl[1].start+x0
            k=np.hypot(P[:,0]-cx,P[:,1]-cy).argmin(); near='no shot'
            if np.hypot(*(P[k,:2]-(cx,cy)))<30:
                X,Y=int(P[k,0])-48,int(P[k,1])-47; im=col(drawn(S,X,Y,np.ascontiguousarray(C[k]),(X,Y,96,96),OWN[n])); M=lab[Y-y0:Y-y0+96,X-x0:X-x0+96]==i; M[:6]=M[-6:]=False; M[:,:6]=M[:,-6:]=False
                if M.sum()>=15:
                    e={b:float(np.median(np.abs(V[b][Y-y0:Y-y0+96,X-x0:X-x0+96][M]-im[M]).max(1))) for b in V}; near='off the shot: '+', '.join('%s %.0f'%z for z in e.items())
                    t='nearer the shot' if e[a]<e['today']-5 else 'farther' if e[a]>e['today']+5 else 'alike'; tally[t]=tally.get(t,0)+1; near=t+'; '+near
            if r<25: print('   %d,%d  %d px, most %.0f, from the cut %d | %s'%(cx,cy,ar[i],d[sl][q].max(),cut_edge(n,cx,cy),near))
        print('   of the 60 largest, with a shot:',tally,flush=True)
