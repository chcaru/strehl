"""A beetle for one evening: circles for a hand compass, on a sheet of A4. The centres are pricked, the arcs are scratched."""
import sys,numpy as np,cv2
sys.path.insert(0,'G:/strehl-work/tb4-wild-frontier/code')
from holo import *; from test import see
from scipy.spatial import cKDTree
z=np.load('points.npz');D=np.load('depth4.npy');M=(np.load('mask4.npy')>.5).astype('u1')
mm=float(z['mm'])*.72; near,far=float(z['near']),float(z['far'])
# the outline, evenly walked, plus the seam and the rim of the shield
m=cv2.morphologyEx(M,cv2.MORPH_OPEN,np.ones((5,5),'u1')); cs,_=cv2.findContours(m,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE); c=max(cs,key=len)[:,0].astype('f8')
s=np.r_[0,np.cumsum(np.hypot(*np.diff(c,axis=0).T))]; n=150; u=np.linspace(0,s[-1],n,endpoint=False); o=np.c_[np.interp(u,s,c[:,0]),np.interp(u,s,c[:,1])]
C=np.load('C4.npy').max(2); T=np.load('T4.npy')
line=lambda a,b,k:np.linspace(a,b,k)
cx=z['cx'];seam=line((cx-0,795),(cx-6,2020),16)
shield=np.array([[np.interp(t,[0,.5,1],[545,770,1010]),np.interp(t,[0,.5,1],[765,790,765])] for t in np.linspace(.05,.95,10)])
q=np.r_[o,seam,shield]; keep=[]                      # two arcs from points closer than 2.2 mm help nobody
for p in q:
    if all(np.hypot(*(p-k))*mm>2.2 for k in keep): keep.append(p)
q=np.array(keep); r0=6
yy,xx=np.mgrid[-r0:r0+1,-r0:r0+1]
d=[]
for x,y in q:                                        # depth just inside the outline
    x0,y0=int(round(x)),int(round(y)); a=D[y0-r0:y0+r0+1,x0-r0:x0+r0+1]; w=M[y0-r0:y0+r0+1,x0-r0:x0+r0+1]; d.append((a*w).sum()/max(w.sum(),1))
d=8+24*np.clip((near-np.array(d))/(near-far),0,1)
P=np.c_[(q[:,0]-cx)*mm,(z['cy']-q[:,1])*mm,d]; G=grooves(P)
cen=[];rad=[]
for g in G:
    A=np.c_[2*g,np.ones(len(g))]; s1=np.linalg.lstsq(A,(g**2).sum(1),rcond=None)[0]; cen.append(s1[:2]); rad.append(np.sqrt(s1[2]+s1[0]**2+s1[1]**2))
cen=np.array(cen);rad=np.array(rad)
r=np.round(rad); R={k:k for k in np.unique(r)}; mid=G[:,G.shape[1]//2]; cen[:,1]=mid[:,1]-np.sqrt(r**2-(mid[:,0]-cen[:,0])**2)
a0=np.arctan2(G[:,0,1]-cen[:,1],G[:,0,0]-cen[:,0]);a1=np.arctan2(G[:,-1,1]-cen[:,1],G[:,-1,0]-cen[:,0])
t=np.linspace(0,1,73); H=np.stack([np.stack([cen[i]+r[i]*np.array([np.cos(a),np.sin(a)]) for a in a0[i]+(a1[i]-a0[i])*t]) for i in range(len(P))])
p,gap,ok=see(H); print(len(P),'arcs; compass settings, mm',[int(k) for k in R]); print('by hand compass, two eyes: seen',ok.mean(),'depth error median, 95th mm',np.percentile(np.abs(-p[ok,2]-d[ok]),[50,95]).round(2),'r',np.corrcoef(-p[ok,2],d[ok])[0,1].round(3))
# a hand that slips: the needle 0.3 mm off, the radius 0.3 mm off
rng=np.random.default_rng(0); J=H+rng.normal(0,.3,(len(P),1,2)); p,gap,ok=see(J); print('needle 0.3 mm off: depth error',np.percentile(np.abs(-p[ok,2]-d[ok]),[50,95]).round(2))
np.save('hand.npy',H); np.save('hand-d.npy',d)
f=open('../compass-a4.svg','w'); W,Hh=210,297; X=lambda v:v+105; Y=lambda v:Hh/2-4-v
f.write(f'<svg xmlns="http://www.w3.org/2000/svg" width="210mm" height="297mm" viewBox="0 0 210 297" font-family="Bahnschrift,Arial"><rect width="210" height="297" fill="#fff"/>')
ks=list(R); 
for i in range(len(P)):
    f.write('<path fill="none" stroke="#000" stroke-width=".12" d="M'+' '.join(f'{X(a):.2f},{Y(b):.2f}' for a,b in H[i][::6])+'"/>')
    f.write(f'<circle cx="{X(cen[i,0]):.2f}" cy="{Y(cen[i,1]):.2f}" r=".28" fill="#c00"/><text x="{X(cen[i,0])+.5:.2f}" y="{Y(cen[i,1])+.4:.2f}" font-size="1.5" fill="#c00">{chr(65+ks.index(r[i]))}</text>')
f.write('<text x="12" y="13" font-size="4">A beetle in %d scratches</text>'%len(P))
f.write('<text x="12" y="18.5" font-size="2.6">Print at 100 %, tape on black acrylic, prick each red centre through it. Take the paper off. Set the compass, scratch each arc lightly.</text><text x="12" y="22.5" font-size="2.6">Then one small lamp 45° above, all other lights out, eyes at 60 cm; sway. Computed; nobody has made it.</text>')
f.write('<text x="12" y="285" font-size="2.6">Compass, mm:  '+'   '.join(f'{chr(65+i)} {v:.0f}' for i,v in enumerate(R.values()))+'</text>')
f.write('<path d="M12 290h50M12 289v2M62 289v2" stroke="#000" stroke-width=".2"/><text x="64" y="291" font-size="2.6">50 mm: check this with a ruler</text></svg>'); f.close()
