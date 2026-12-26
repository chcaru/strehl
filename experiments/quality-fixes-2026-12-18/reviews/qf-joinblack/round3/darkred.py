"""D. The single dark pixels in red: the author's count (under 0.4 of the least of the four neighbours, that over 500 / 14,848) and where the new ones are.
    python -B darkred.py"""
from lib3 import *
n='scarab'; x0,y0,w,h=frame(n); sets={}
def dark(v,c=0):
    z=v[...,c]; k=np.stack([np.roll(z,1,0),np.roll(z,-1,0),np.roll(z,1,1),np.roll(z,-1,1)]).min(0); m=(z<.4*k)&(k>500/14848); m[:200]=m[-200:]=m[:,:200]=m[:,-200:]=False; return m
P=glints(n)[0]; V={a:np.ascontiguousarray(arm(n,a)) for a in ('today','today, no layer','rule','rule, no layer','round 2')}
for a,v in V.items():
    m=dark(v); sets[a]=m; at=np.argwhere(m); red=v[...,0][m]; k=np.array([np.roll(v[...,0],s,q)[m] for s,q in ((1,0),(-1,0),(1,1),(-1,1))]).min(0); d=[np.hypot(P[:,0]-x0-x,P[:,1]-y0-y).min() for y,x in at]
    print('%-16s red %d, green %d, blue %d | red ones: value under 0 at %d, neighbours, middle %.0f of 65535, green there over red neighbours, middle %.1f; within 12 px of a glint of the list %d'%(a,m.sum(),dark(v,1).sum(),dark(v,2).sum(),(red<0).sum(),65535*np.median(k),np.median(v[...,1][m]/k),(np.array(d)<12).sum()))
    s=[np.asarray(seen(n,a,t)).astype(int) for t in ('as-developed','dark','bright')]; TR=0
    def step(q): z=q[...,0]; return np.stack([np.roll(z,1,0),np.roll(z,-1,0),np.roll(z,1,1),np.roll(z,-1,1)]).min(0)-z
    st=[step(q)[m] for q in s]; print('      as shown, red under its least neighbour by over 20 of 255: as developed %d, darker %d, brighter %d; by over 60: %d, %d, %d'%(*[(q>20).sum() for q in st],*[(q>60).sum() for q in st]))
for a,b in (('today','rule'),('today','round 2'),('today, no layer','rule, no layer')): print(a,'and',b,': both',(sets[a]&sets[b]).sum(),'gone',(sets[a]&~sets[b]).sum(),'new',(sets[b]&~sets[a]).sum())
new=np.argwhere(sets['rule']&~sets['today']); z=V['rule']; gain=[max(np.roll(np.asarray(seen(n,'rule','as-developed'))[...,0].astype(int),0,0)[y-1:y+2,x-1:x+2].max()-int(seen(n,'rule','as-developed')[y,x,0]),0) for y,x in new]
order=np.argsort(-np.array(gain)); got=[]
for i in order:
    y,x=new[i]
    if all(np.hypot(y-a,x-b)>40 for a,b in got) and min(x,y,w-x,h-y)>260: got.append((y,x))
    if len(got)==6: break
S=photograph(n); rows=[]
for y,x in got:
    X,Y=x+x0,y+y0; k=np.hypot(P[:,0]-X,P[:,1]-Y).argmin(); g=shot(n,int(P[k,0]),int(P[k,1])) if np.hypot(*(P[k,:2]-(X,Y)))<30 else None; print((X,Y),'edge',cut_edge(n,X,Y),'red/green/blue there, today',np.round(65535*V['today'][y,x]),'rule',np.round(65535*z[y,x]),'no layer',np.round(65535*V['rule, no layer'][y,x]),'nearest glint',P[k,:2])
    im=[]
    for t in ('as-developed','bright'):
        c=np.zeros((192,192,3),'u1') if g is None else drawn(S,*g[:3],(X-16,Y-16,32,32),tones(n)[t]).repeat(6,0).repeat(6,1); im.append(np.hstack([c]+[np.pad(cutout(seen(n,a,t),n,X,Y,16,6),((0,0),(4,0),(0,0))) for a in ('today','rule','rule, no layer')]))
    im=np.vstack(im).copy(); cv2.putText(im,'%d,%d'%(X,Y),(4,14),0,.45,(255,255,0),1); rows.append(np.pad(im,((0,6),(0,6),(0,0)),constant_values=90))
cv2.imwrite('darkred.png',np.vstack([np.hstack(rows[i:i+2]) for i in (0,2,4)])[...,::-1])
