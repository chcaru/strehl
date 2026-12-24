"""Six legs brought to one pose, left and right. Bones are turned at their joints and keep their own length; nothing is stretched. The torn foot is completed first."""
from lay import *
import json
A=lambda *p:np.array(p,float)
full=(np.asarray(pic()).astype(np.float32)/65535.)**G
z=np.load('left-front.npz'); full[700:1600,100:1350]=z['v']; np.save('completed-linear.npy',full)
drawn=np.zeros(full.shape[:2],np.float32); drawn[700:1600,100:1350]=z['m']
ax0,ax1=np.array([3150,2796.]),np.array([3105,7396.]); u=(ax1-ax0)/np.linalg.norm(ax1-ax0)
mir=lambda P:2*(ax0+((P-ax0)@u)[...,None]*u)-P
# base on the cut, knee, points along the shin, neck, joints 1|2 2|3 3|4 4|5, end, tip of a hook
LEG={'front':(A((1950,2170),(1780,2100),(1560,1960),(1360,1740),(1260,1560),(1147,1280),(1008,1285),(850,1250),(698,1205),(615,1215),(265,1210),(290,1317)),
              A((4260,2040),(4460,1890),(4570,1740),(4650,1560),(4680,1360),(4712,985),(4865,1028),(5055,1045),(5212,1068),(5290,1088),(5660,1165),(5580,1305))),
 'middle':(A((1800,2960),(1670,2920),(1520,3030),(1280,3360),(1080,3740),(1033,3990),(885,4120),(825,4300),(760,4445),(745,4490),(600,4805),(665,4897)),
           A((4420,3170),(4600,3190),(4720,3310),(4880,3620),(5020,4000),(5105,4402),(5278,4488),(5378,4645),(5490,4755),(5545,4810),(5905,5015),(5787,5103))),
 'hind':(A((1750,4640),(1580,4680),(1490,4820),(1400,5240),(1280,5680),(1205,6160),(1065,6330),(1000,6545),(965,6715),(940,6785),(830,7200),(970,7220)),
         A((4420,4650),(4580,4680),(4680,4800),(4740,5240),(4830,5680),(4895,6255),(5075,6405),(5155,6585),(5240,6715),(5275,6740),(5540,6845),(5395,6935)))}
CUT={'front':([(1950,1900),(1950,2430),(1700,2320),(1200,1900),(700,1600),(110,1500),(110,800),(1400,1000),(1720,1820)],[(4260,1800),(4260,2300),(4600,2170),(4900,1500),(6000,1500),(6000,850),(4560,850),(4400,1700)]),
 'middle':([(1800,2750),(1800,3200),(1560,3230),(1250,4150),(1100,5000),(400,5000),(400,3700),(1500,2750)],[(4420,2980),(4420,3420),(4640,3420),(4900,4300),(5050,5400),(6100,5400),(6100,4200),(4760,3000)]),
 'hind':([(1750,4480),(1750,4870),(1560,4950),(1350,6300),(1100,7350),(600,7350),(750,6300),(1350,4500)],[(4420,4500),(4420,4880),(4560,4880),(4700,5700),(4700,6500),(5200,7100),(5750,7100),(5750,6700),(5060,6100),(4850,4700),(4700,4520)])}
out=full.copy(); H,W=out.shape[:2]; parts=[]; rep={}
moved=np.zeros((H,W),bool)
for leg,(L,R) in LEG.items():
    Rm=mir(R); ang=lambda P:(lambda d:d/abs(d))((P[1:]-P[:-1])@np.array([1,1j]))
    a=(ang(L)+ang(Rm)); a/=abs(a); a[0]=np.nan                       # the mean direction, each bone. The thigh stays
    new=[]
    for P,own in ((L,ang(L)),(Rm,ang(Rm))):
        z=P@np.array([1,1j]); n=abs(np.diff(z)); q=[z[0],z[1]]
        for i in range(1,len(n)): q.append(q[-1]+n[i]*a[i])
        q=np.array(q); new.append(np.stack([q.real,q.imag],1))
    rep[leg]=dict(turned=np.degrees(np.angle(ang(L)/ang(Rm)))[1:].round(1).tolist(), before=np.linalg.norm(L-Rm,axis=1).round().tolist(), after=np.linalg.norm(new[0]-new[1],axis=1).round().tolist())
    for P,Q,cut_,sd in ((L,new[0],CUT[leg][0],-1),(R,mir(new[1]),CUT[leg][1],1)):
        lo=np.floor(np.minimum(P.min(0),Q.min(0))-260).astype(int).clip(0); hi=np.minimum(np.maximum(P.max(0),Q.max(0))+260,(W,H)).astype(int)
        box=(lo[0],lo[1],hi[0],hi[1]); bx=P[0,0]
        hold=np.array([[bx,P[0,1]+d] for d in range(-240,260,30)]+[[bx-sd*25,P[0,1]+d] for d in range(-240,260,30)],float)
        f=bones(None,20); q,p=np.vstack([f(Q[1:],P[1:]),hold]),np.vstack([f(P[1:],P[1:]),hold])
        mx,my,sc=bend_map(box,q,p,False)
        m=poly(box,cut_,1.)[...,None]; src=full[box[1]:box[3],box[0]:box[2]]
        parts.append((box,m,fetch(src*m,box,mx,my),np.clip(fetch(drawn[box[1]:box[3],box[0]:box[2]]*m[...,0],box,mx,my,cv2.INTER_LINEAR),0,1)))
for box,m,_,_ in parts:
    s=np.s_[box[1]:box[3],box[0]:box[2]]; out[s]*=1-m; drawn[s]*=1-m[...,0]
for box,m,l,d in parts:
    s=np.s_[box[1]:box[3],box[0]:box[2]]; out[s]+=l; drawn[s]=np.maximum(drawn[s],d); moved[s]|=lum(l)>.0006
for k,v in rep.items():
    for n,x in v.items(): print(k,n,x)
b0,b1=body(full),body(out)
def sym(b):
    P=np.stack(np.meshgrid(np.arange(0,W,4),np.arange(0,H,4)),-1).reshape(-1,2).astype(float); Q=mir(P).round().astype(int)
    k=(Q[:,0]>=0)&(Q[:,0]<W)&(Q[:,1]>=0)&(Q[:,1]<H); a=b[P[k,1].astype(int),P[k,0].astype(int)]; c=b[Q[k,1],Q[k,0]]; return (a&c).sum()/(a|c).sum()
print('outline laid on its own mirror image: before %.3f completed %.3f posed %.3f'%(sym(body((np.asarray(pic()).astype(np.float32)/65535.)**G)),sym(b0),sym(b1)))
print('animal px',b1.sum(),'moved share %.3f'%(moved&b1).__array__().sum().__truediv__(b1.sum()),'drawn share %.4f'%((drawn>.5)&b1).sum().__truediv__(b1.sum()))
save('posed.png',out); save('completed.png',full); np.save('posed-linear.npy',out); np.save('posed-drawn.npy',drawn>.5); np.save('posed-moved.npy',moved)
r=lambda l:shown(cv2.resize(l,None,fx=.13,fy=.13,interpolation=cv2.INTER_AREA))
orig=(np.asarray(pic()).astype(np.float32)/65535.)**G
cv2.imwrite('three.png',(np.hstack([r(orig),r(full),r(out)])[...,::-1]*255).astype('u1'))
