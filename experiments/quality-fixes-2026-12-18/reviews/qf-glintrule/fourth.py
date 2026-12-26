"""G. The idea for round 4, asked of the kept planes: does a plane show detail over its noise at the two finest sizes? Green mean of a site pair on the half-size grid; finest: the site less its 5 x 5 binomial blur; next: that blur less the same blur at twice the step. Each over its own noise: the kept noise of that site (as stored, a shorter exposure's where one filled) times the band's gain on white noise. A site shows detail when the root of the mean square over 3 x 3 sites is over 2 noises, at either size.
For the glints the finest size alone is told, since the second passes everywhere in bright light. Told: the share of filled sites (kept noise over 3 times the long exposure's) that show it: in the plane that lays a veil, over the veil's disc; and in each glint's own plane, over its core and over the 6 px round it.   python -B fourth.py"""
from lib4 import *
from mine import guard
guard(6); own=lambda l:.5*(1.78+.404*np.maximum(l,0)); b1=np.array([1,4,6,4,1],'f4')/16; b2=np.zeros(9,'f4'); b2[::2]=b1; bl=lambda a,b:cv2.sepFilter2D(a,-1,b,b)
r=np.random.default_rng(4).standard_normal((900,900)).astype('f4'); g1=(r-bl(r,b1)).std(); g2=(bl(r,b1)-bl(bl(r,b1),b2)).std()
def shows(n,p):
    h=head(n); w,hh=h['rect'][2:]; N=w*hh; f=next(f for f in h['frames'] if f['plane']==p); L=[]
    with open(B/'store3'/n/'planes.bin','rb') as s:
        for q in (f['blocks'][1],f['blocks'][2],f['blocks'][12]):
            s.seek(q[0]); l=q[1]
            if l>N: b=np.frombuffer(s.read(4*N),'<f4')
            else: b=np.frombuffer(s.read(2*N),'<u2').astype('f4'); i=np.frombuffer(s.read(4*l),'<u4'); b[i]=np.frombuffer(s.read(4*l),'<f4')
            L.append(np.ascontiguousarray(b.reshape(hh,w)))
    g=.5*(L[0]+L[1]); v=L[2]; sd=np.sqrt(np.maximum(cv2.blur(v,(3,3)),1e-3)); a=bl(g,b1); d=[np.sqrt(cv2.blur(x*x,(3,3)))/(k*sd) for x,k in ((g-a,g1),(a-bl(a,b2),g2))]; return [np.rot90(x) for x in (np.maximum(*d)>2,v>3*own(g),d[0]>2,g)]
x0,y0,_,_=frame('dragonfly')
for x,y,p in ((2826,3564,48),(1670,1956,40),(2720,3514,130)):
    s,f,s1,g=shows('dragonfly',p); i,j=(y-y0)//2,(x-x0)//2; d=np.hypot(*np.ogrid[-i:g.shape[0]-i,-j:g.shape[1]-j])<=8; k=d&f; print('veil %d,%d, plane %d: %.0f DN, filled %.0f %% of the disc; shows fine detail at %.0f %% of the filled sites (finest size alone %.0f %%), %.0f %% of all'%(x,y,p,np.median(g[d]),100*f[d].mean(),100*s[k].mean() if k.any() else -1,100*s1[k].mean() if k.any() else -1,100*s[d].mean()),flush=True)
    ring=f&(nd.distance_transform_edt(f)<=2); ins=f&(nd.distance_transform_edt(f)>4); print('    in that whole plane, finest size alone: within 2 sites of the edge of the filled light %.0f %% show it, deeper inside %.0f %%'%(100*s1[ring].mean(),100*s1[ins].mean()))
for n in ('scarab','dragonfly','beetle'):
    P=glints(n)[0]; x0,y0,_,_=frame(n); C,A,big=[],[],[]
    pl,ct=np.unique(P[:,2],return_counts=True); pl=pl[np.argsort(-ct)[:24]]
    z=np.load(R4/('thin-%s.npz'%n)); Q=np.where(z['S'][0]>z['S'][1],z['Q'][0],z['Q'][1])[0::2,0::2]; st=np.maximum(*z['S'])[0::2,0::2]; wide=[]
    for p in pl:
        _,f,s,g=shows(n,int(p))
        k=f&(np.abs(nd.median_filter(Q,5)-p)<=1)&(nd.distance_transform_edt(f)>4); wide.append((k.sum(),s[k].sum()))
        for x,y,_ in P[P[:,2]==p]:
            i,j=(y-y0)//2,(x-x0)//2
            if min(i,j,g.shape[0]-i,g.shape[1]-j)<12: continue
            c=np.s_[i-10:i+11,j-10:j+11]; G_=g[c]; t=G_[7:14,7:14].max(); lab,_=nd.label(G_>t/2); q=np.unravel_index(G_[7:14,7:14].argmax(),(7,7)); m=(lab==lab[q[0]+7,q[1]+7])&f[c]
            if m.sum()<4: continue
            C.append(s[c][m].mean()); big.append(m.sum()); u=nd.binary_dilation(m,iterations=3)&~m&f[c]; A.append(s[c][u].mean() if u.sum()>3 else np.nan)
    C,A,big=map(np.array,(C,A,big)); w=big>=np.percentile(big,80); print('%s: %d glints with a filled core; share of the core that shows fine detail in its own plane: middle %.2f, lowest tenth %.2f, under 0.9 at %d; the widest fifth (%d sites or more) middle %.2f, lowest %.2f; filled light round it, middle %.2f'%(n,len(C),np.median(C),np.quantile(C,.1),(C<.9).sum(),big[w].min(),np.median(C[w]),C[w].min(),np.nanmedian(A)),flush=True)
    k,t=np.sum(wide,0); print('    filled light of the planes in focus, over 4 sites inside its edge: %d sites, finest size shows detail at %.0f %%'%(k,100*t/max(k,1)),flush=True)
