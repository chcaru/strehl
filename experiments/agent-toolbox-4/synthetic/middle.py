"""Known answer: the right middle foot is covered whole, claw too, and laid in from the left one, mirrored."""
from lay import *
A=lambda *p:np.array(p,float)
SB=(420,3700,1300,5000); TB=(4850,4200,6050,5400)
S,T=cut(SB),cut(TB)
from_=[(955,3984),(985,3982),(1015,3985),(1042,3976),(1051,3970),(1050,3988),(1036,4003),(1030,4030),(1034,4062),(1200,4080),(1200,4960),(440,4960),(440,4000),(900,3985)]
hole=[(5085,4388),(5110,4393),(5140,4386),(5168,4380),(5185,4380),(5215,4390),(6040,4390),(6040,5390),(5085,5390)]
# joints read by eye at full size: neck, 1|2, 2|3, 3|4, 4|5, end of the last segment, tip of the lower claw
L=A((1033,3990),(885,4120),(825,4300),(760,4445),(745,4490),(600,4805),(665,4897))
R=A((5105,4402),(5278,4488),(5378,4645),(5490,4755),(5545,4810),(5905,5015),(5787,5103))
kneeL,kneeR=A((1592,2934))[0],A((4603,3203))[0]
print('segment lengths L',np.linalg.norm(np.diff(L,axis=0),axis=1).round(),'R',np.linalg.norm(np.diff(R,axis=0),axis=1).round(),'tibia',np.linalg.norm(L[0]-kneeL).round(),np.linalg.norm(R[0]-kneeR).round())
H=poly(TB,hole); Sm=S*poly(SB,from_)[...,None]
covered=T*(1-H[...,None])
within=poly(TB,hole,0)>.5
def put(mx,my,gain=1.,src=Sm,sb=SB): return covered+fetch(src,sb,mx,my)*H[...,None]*gain
out={}
A1,s,d=similarity(np.stack([kneeR,R[0]]),np.stack([kneeL,L[0]]),True); print('stump only: scale %.3f'%s)
out['stump']=put(*plain_map(TB,A1))
A2,s,d=similarity(np.stack([R[0],R[5]]),np.stack([L[0],L[5]]),True); print('two points: scale %.3f'%s)
out['two points']=put(*plain_map(TB,A2))
f=bones(None); q,p=f(R[:6],R),f(L[:6],R); 
mx,my,sc=bend_map(TB,q,p,True); out['joints']=put(mx,my)
np.savez('mid-map.npz',mx=mx,my=my)
q,p=np.vstack([q,f(R[5:],R)]),np.vstack([p,f(L[5:],R)]); mx,my,_=bend_map(TB,q,p,True); out['joints+claw']=put(mx,my)
# light: what the captured stumps say, last 250 px of both tibiae
def tib(box,pts): 
    c=cut(box);m=(poly(box,pts,0)>.5)&(lum(c)>.0006); return c[m]
tl=tib((850,3600,1350,4000),[(1170,3640),(1290,3700),(1100,3930),(960,3910)]); tr=tib((4850,4000,5300,4400),[(4890,4110),(5040,4050),(5180,4320),(5030,4330)])
g=np.array([np.exp(np.log(tr[:,c]+1e-4).mean()-np.log(tl[:,c]+1e-4).mean()) for c in range(3)]); print('gain by the tibiae',g.round(2))
a=body(T)&within; b=body(out['joints'])&within
go=np.array([np.exp(np.log(T[...,c][a]+1e-4).mean()-np.log(out['joints'][...,c][b]+1e-4).mean()) for c in range(3)]); print('gain by the truth',go.round(2))
out['joints, tibia light']=put(mx,my,g.astype('f4')); out['joints, true light']=put(mx,my,go.astype('f4'))
# controls
sh=lambda n:covered+np.roll(T,(n,n),(0,1))*H[...,None]
show('covered, nothing drawn',score(T,covered,within))
for n in (1,3,10,30): show('truth moved %d px both ways'%n,score(T,sh(n),within))
for k,v in out.items(): show(k,score(T,v,within))
np.savez('mid.npz',T=T,covered=covered,**{k.replace(' ','_'):v for k,v in out.items()})
c=lambda v:v[130:1000,180:1160]
save('mid-a.png',np.hstack([c(T),c(out['stump'])])); save('mid-b.png',np.hstack([c(out['two points']),c(out['joints+claw'])]))
