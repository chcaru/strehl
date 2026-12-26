"""C. What the picture loses without the layer: each glint's top over the single shot's, today and with the rule and no layer; the colour of its brightest 3 x 3 px (red and blue over green, each over the shot's); its size.
    python -B price.py <scarab|dragonfly>"""
from lib3 import *
n=sys.argv[1]; P,C,d=glints(n); x0,y0,w,h=frame(n); b3=lambda v:cv2.blur(np.ascontiguousarray(v),(3,3))
arms=('today','today, no layer','rule','rule, no layer'); V={a:arm(n,a) for a in arms}
rows=[]
for (x,y,q),c in zip(P,C):
    def look(v):
        m=b3(v)[42:54,42:54]; g=m[...,1]; i,j=np.unravel_index(g.argmax(),g.shape); s=m.sum(2); a=b3(v)[...,1]; lab,_=nd.label(a>=g.max()/2); return g[i,j],m[i,j]/max(m[i,j,1],1e-6),(lab==lab[42+i,42+j]).sum()
    r=[look(c)]+[look(np.asarray(V[a][y-y0-47:y-y0+49,x-x0-48:x-x0+48])) for a in arms]; rows.append(r)
top=np.array([[r[k][0] for k in range(5)] for r in rows]); col=np.array([[r[k][1] for k in range(5)] for r in rows]); size=np.array([[r[k][2] for k in range(5)] for r in rows]); np.savez('price-%s.npz'%n,P=P,top=top,col=col,size=size)
t=top[:,1:]/top[:,:1]; shift=np.abs(np.log2(np.maximum(col[:,1:],.02)/np.maximum(col[:,:1],.02))).max(2)
print(n,len(P),'glints')
for k,a in enumerate(arms): print('  %-16s top over the shot: middle %.2f, under 0.7 at %d | colour of the core off the shot by over a stop in red or blue against green at %d, middle %.2f stops | size over the shot, middle %.2f, under a half at %d'%(a,np.median(t[:,k]),(t[:,k]<.7).sum(),(shift[:,k]>1).sum(),np.median(shift[:,k]),np.median(size[:,k+1]/size[:,0]),(size[:,k+1]/size[:,0]<.5).sum()))
dim=t[:,3]<.9*t[:,0]; up=t[:,3]>1.1*t[:,0]; print('without the layer against today: dimmer by over a tenth',dim.sum(),'brighter',up.sum())
print('   the dimmer ones: of the shot today %.2f, without %.2f (middles); today over the shot by over a tenth at %d'%(np.median(t[dim,0]),np.median(t[dim,3]),(t[dim,0]>1.1).sum()))
for k in np.argsort(t[:,3])[:14]: print('   %d,%d plane %d edge %d | top %s | colour off, stops %s | size %s of %d px | level %.0f of 65535'%(*P[k],cut_edge(n,*P[k,:2]),np.round(t[k],2),np.round(shift[k],1),size[k,1:],size[k,0],65535*top[k,0]))
big=dim&(size[:,0]>=np.quantile(size[:,0],.5)); print('dimmer and larger than the middle glint:',[tuple(map(int,P[k,:2]))+(round(float(t[k,0]),2),round(float(t[k,3]),2)) for k in np.flatnonzero(big)][:20])
