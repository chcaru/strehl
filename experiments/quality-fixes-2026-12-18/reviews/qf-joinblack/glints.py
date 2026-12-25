"""Question 9, first half: the areas of glints against the sharp plane's, by the rule of reviews/qf-glintshape/judge.py (brightest 3 x 3 px of each 64 px cell over all planes, over 8 times the lit middle; area joined to the top over half of it).
Two sharp planes are held against: the plane as today joins it, and as the mend does.   python -B glints.py"""
import cv2
from scipy import ndimage as nd
from mine import *
from win import *
guard()
b3=lambda g: cv2.blur(np.ascontiguousarray(g),(3,3))
A={k:fold(k) for k in ('today','mend')}
g=A['today'][...,1]; lit=np.median(g[g>40]); H,V=g.shape; e=200
print('window',V,H,'lit middle %.0f'%lit)
def told(c):
    m=b3(c); s=m[43:54,43:54]; a,b=np.unravel_index(s.argmax(),s.shape); t=s.max(); lab,_=nd.label(m>=t/2); return t,(lab==lab[43+a,43+b]).sum()
res={}
for ref in ('today','mend'):
    top=np.zeros((H,V),'f4'); at=np.zeros((H,V),'i2')
    for q,p in planes(ref,colour=1):
        m=b3(p); k=m>top; top[k]=m[k]; at[k]=q
    P=[]
    for i in range(e,H-e-63,64):
        for j in range(e,V-e-63,64):
            a,b=np.unravel_index(top[i:i+64,j:j+64].argmax(),(64,64)); a+=i; b+=j
            if top[a,b]>8*lit and top[a,b]>=top[a-8:a+9,b-8:b+9].max(): P.append((a,b,at[a,b]))
    P=np.array(P); own=np.zeros((len(P),96,96),'f4')
    for q,p in planes(ref,only=set(P[:,2].tolist()),colour=1):
        for k in np.flatnonzero(P[:,2]==q): own[k]=p[P[k,0]-48:P[k,0]+48,P[k,1]-48:P[k,1]+48]
    base=np.array([told(c) for c in own]); print('sharp plane as %s joins it: %d glints'%(ref,len(P)))
    for arm,v in A.items():
        r=np.array([told(v[i-48:i+48,j-48:j+48,1]) for i,j,_ in P]); x=r[:,1]/base[:,1]
        print('   the fold of %-6s area over the sharp plane\'s, 5 50 90 99 %%: %s; over 1.5 at %4.1f %%, under 0.5 at %.1f %% | top over the sharp top %s'%(arm,np.quantile(x,(.05,.5,.9,.99)).round(2).tolist(),100*(x>1.5).mean(),100*(x<.5).mean(),np.quantile(r[:,0]/base[:,0],(.05,.5,.95)).round(2).tolist()),flush=True)
    np.save('G:/strehl-work/qf-review-joinblack/glints-%s.npy'%ref,P)
# specks, this review's count: a value under 0.4 of the least, or over 2.5 times the most, of its four next ones of the colour; those over 500 DN (dark) or the px over 1,500 DN (bright)
for arm,v in A.items():
    s='%-6s specks inside 200 px: '%arm
    for c in range(3):
        a=v[...,c]; n=np.stack([np.roll(a,1,0),np.roll(a,-1,0),np.roll(a,1,1),np.roll(a,-1,1)]); lo,hi=n.min(0),n.max(0); inn=np.s_[e:-e,e:-e]
        s+=' %s dark %5d bright %5d'%('RGB'[c],((a<.4*lo)&(lo>500))[inn].sum(),((a>2.5*np.maximum(hi,1))&(a>1500))[inn].sum())
    print(s)
print('peak %.2f GB'%guard.peak)
