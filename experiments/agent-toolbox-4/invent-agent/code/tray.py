"""The same parts map in another order: the legs laid straight beside the body, and measured. The film's file is not touched."""
import sys; sys.argv=['x']; sys.path.insert(0,'code')
from apart import *
G=300. # gap
LEG={'fore':['fore femur','fore tibia','fore tarsus 1-3','fore tarsus 4','fore tarsus 5','fore claw'],
 'mid':['mid tibia']+[f'mid tarsus {i}' for i in range(1,6)]+['mid claws'],
 'hind':['hind femur','hind tibia']+[f'hind tarsus {i}' for i in range(1,6)]+['hind claws']}
def far(n,p):
    y,x=np.nonzero(S8==idx[n]); y=y*8+4.;x=x*8+4.; i=np.argmax(np.hypot(x-p[0],y-p[1])); return np.array([x[i],y[i]])
def near(n,p): # where the leg leaves the body: the lit place of the part farthest from its next joint
    return far(n,p)
place={}; meas={}
def turn(n,A,B):
    d=B-A; return np.degrees(np.arctan2(d[0],d[1]))  # turned so that A->B points down
top0=0
for leg,ps in LEG.items():
    for sd in 'LR':
        y=0.; col=[]
        for i,k in enumerate(ps):
            n=f'{k} {sd}'; nxt=f'{ps[i+1]} {sd}' if i+1<len(ps) else None
            A=J[n] if i else far(n,J[nxt]); B=J[nxt] if nxt else far(n,A)
            if k=='hind femur': ang=0.
            else: ang=turn(n,A,B)
            meas[n]=float(np.hypot(*(B-A)))
            col.append((n,A,B,ang))
        place[leg+sd]=col
def corners(n,ang):
    yy,xx=np.nonzero(S8==idx[n]); p=np.stack([xx*8+4.,yy*8+4.],1); t=np.radians(ang); R_=np.array([[np.cos(t),-np.sin(t)],[np.sin(t),np.cos(t)]]); q=p@R_.T
    return R_,q.min(0)-8,q.max(0)+8
pos={}; colw={'fore':620,'mid':620,'hind':1180}; x=0; cx={}
for leg in('hind','mid','fore'): cx[leg]=-(1750+{'fore':620,'mid':1480,'hind':2660}[leg])
bottom=0
for leg,ps in LEG.items():
    for sd in 'LR':
        y=0
        for n,A,B,ang in place[leg+sd]:
            R_,lo,hi=corners(n,ang); jx=(R_@A)[0]; X=cx[leg] if sd=='L' else -cx[leg]
            pos[n]=(R_,np.array([X-jx,y-lo[1]]),lo,hi); y+=hi[1]-lo[1]+110
        bottom=max(bottom,y)
y=0
I2=np.eye(2)
for n,dx in(('head',0),('pronotum',0),('mesonotum',0),('elytra',0),('pygidium',0)):
    if n=='elytra':
        ys=[]
        for m,sx in(('elytron L',-1),('elytron R',1)):
            _,lo,hi=corners(m,0); w=hi[0]-lo[0]; X=sx*(w/2+70)-(lo[0]+hi[0])/2; pos[m]=(I2,np.array([X,y-lo[1]]),lo,hi); ys.append(hi[1]-lo[1])
        y+=max(ys)-900
    else:
        _,lo,hi=corners(n,0); pos[n]=(I2,np.array([-(lo[0]+hi[0])/2,y-lo[1]]),lo,hi); y+=hi[1]-lo[1]+(150 if n!='mesonotum' else 60)
bottom=max(bottom,y)
half=-cx['hind']+1020; mt,mb=430,560
s=2400/(2*half); cw=2400; ch=int((bottom+mt+mb)*s); print(cw,ch,s)
out=np.zeros((ch,cw,3),np.float32); cov=np.zeros((ch,cw),np.float32)
for n in order:
    x0_,y0_,X_,Y_=box[n]; m=(L[y0_:Y_,x0_:X_]==idx[n]).astype(np.float32); c=a[y0_:Y_,x0_:X_].astype(np.float32)/65535*m[...,None]
    k=s*2; c=cv2.resize(c,None,fx=k,fy=k,interpolation=cv2.INTER_AREA); m=cv2.resize(m,None,fx=k,fy=k,interpolation=cv2.INTER_AREA)
    R_,o,lo,hi=pos[n]; # full px p -> (R p + o + [half,mt])*s ; at 2x canvas
    M=np.zeros((2,3)); M[:,:2]=R_; M[:,2]=(R_@np.array([x0_,y0_])+o+[half,mt])*k
    q=(lo+o+[half,mt])*k; q=np.floor(q).astype(int)-4; sz=np.ceil((hi-lo)*k).astype(int)+10; q-=q%2; sz+=sz%2
    M[:,2]-=q; c=cv2.warpAffine(c,M.astype(np.float32),tuple(int(v) for v in sz),flags=cv2.INTER_CUBIC); m=cv2.warpAffine(m,M.astype(np.float32),tuple(int(v) for v in sz))
    c=np.clip(cv2.resize(c,(sz[0]//2,sz[1]//2),interpolation=cv2.INTER_AREA),0,1); m=cv2.resize(m,(sz[0]//2,sz[1]//2),interpolation=cv2.INTER_AREA)
    X0,Y0=q//2; X1,Y1=X0+c.shape[1],Y0+c.shape[0]; w0=max(0,-Y0); 
    if X0<0 or Y0<0 or X1>cw or Y1>ch: print('outside',n,X0,Y0,X1,Y1); continue
    o_=out[Y0:Y1,X0:X1]; o_*=1-m[...,None]; o_+=c; cov[Y0:Y1,X0:X1]+=m>.5
print('overlap',int((cov>1).sum()))
I=Image.fromarray((np.clip(out,0,1)*255).round().astype('uint8')); d=ImageDraw.Draw(I); f=font(25); f2=font(23); g=(196,194,186); dim=(140,138,132)
def T(X,Y): return (X+half)*s,(Y+mt)*s
for leg,t in(('hind','hind leg'),('mid','middle leg'),('fore','front leg')):
    for sd in 'LR':
        u,v=T(cx[leg] if sd=='L' else -cx[leg],-150); d.text((u,v),t+(' , left' if 0 else ''),font=f,fill=g,anchor='mb')
        for n,A,B,ang in place[leg+sd]:
            R_,o,lo,hi=pos[n]; 
            if meas[n]<250 or 'femur' in n: continue
            outer=n.startswith('hind'); right=(sd=='R')==outer; xx=(hi[0]+o[0]+60) if right else (lo[0]+o[0]-60)
            u,v=T(xx,(lo[1]+hi[1])/2+o[1])
            other=meas[n[:-1]+('L' if sd=='R' else 'R')]; tx=f'{meas[n]:.0f}' 
            if sd=='R': tx+=f'  {100*(meas[n]/other-1):+.0f} %'
            d.text((u,v),tx,font=font(21),fill=dim,anchor='lm' if right else 'rm')
d.line((60,ch-108,cw-60,ch-108),fill=(90,90,86),width=1)
d.text((60,ch-90),'The same 48 parts in another order, each turned about its joints. Grey: joint to joint in pixels of the full picture (this animal has no scale yet); on the right, how much longer than its twin.',font=f2,fill=dim)
d.text((60,ch-58),'Seen from above: a tilted part measures short, so a difference may be pose and not animal. Moved and turned, nothing drawn but lines and words.',font=f2,fill=dim)
I.save('apart/scarab-laid-out-2400.jpg',quality=93,subsampling=0)
import json; json.dump({k:round(v,1) for k,v in meas.items()},open('apart/measures.json','w'),indent=1)
for k in sorted({n[:-2] for n in meas}): print(k,round(meas[k+' L']),round(meas[k+' R']),f"{100*(meas[k+' R']/meas[k+' L']-1):+.1f}%")
