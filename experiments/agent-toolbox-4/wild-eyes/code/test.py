import sys; from eyes import *; from two import *; import json, cv2
from made import light
A=np.load('../m/made.npy',mmap_mode='r'); T=np.load('../m/made-true.npy'); g=json.load(open('../m/made.json')); N=512; r=.42; k0=70.; a=.6
yy,xx=np.mgrid[:N,:N]
E=Eyes(A,r); E.k0=k0; us=[(-a,0),(0,0),(a,0)]; S=E.sum(us,0); zs=np.arange(45,101,5); ws=np.ones(len(zs))/len(zs)
V=np.stack([E.back(s*np.conj(H)/(np.abs(H)**2+.3)) for s,H in ((s,E.filt(u,zs,ws)) for s,u in zip(S,us))]); np.save('../m/made-linear.npy',V)
for i,nme in enumerate('LMR'):
    b=cv2.GaussianBlur; f=lambda q:b(q,(0,0),.8)-b(q,(0,0),6); q=np.s_[30:-30,30:-30]; print(nme,'detail against truth r=%.3f; against the CENTRE view r=%.3f'%(np.corrcoef(np.minimum(f(V[i]),400)[q].ravel(),np.minimum(f(T[i]),400)[q].ravel())[0,1],np.corrcoef(np.minimum(f(V[i]),400)[q].ravel(),np.minimum(f(T[1]),400)[q].ravel())[0,1]))
def flow(L,R,lim=16):
    """sideways move of R against L in patches of 48, by the best match of fine detail"""
    out=[]; f=lambda q:np.clip(cv2.GaussianBlur(q,(0,0),.8)-cv2.GaussianBlur(q,(0,0),5),-150,150).astype(np.float32); L,R=f(L),f(R)
    for y in range(40,N-88,48):
        for x in range(40,N-88,24):
            m=cv2.matchTemplate(R[y:y+48,x-lim:x+48+lim],L[y:y+48,x:x+48],cv2.TM_CCOEFF_NORMED)[0]; i=int(m.argmax())
            if 0<i<len(m)-1: i+=.5*(m[i-1]-m[i+1])/(m[i-1]-2*m[i]+m[i+1])
            out.append((x+24,y+24,i-lim,m.max()))
    return np.array(out)
t=flow(T[0],T[2]); v=flow(V[0],V[2]); ok=(v[:,3]>.5)&(t[:,3]>.5); e=v[ok,2]-t[ok,2]; print('parallax L to R: true from %.1f to %.1f px; %d of %d patches; error median %.3f, rms %.3f, worst tenth %.2f'%(t[ok,2].min(),t[ok,2].max(),ok.sum(),len(ok),np.median(e),np.sqrt((e**2).mean()),np.percentile(abs(e),90)))
def flux(V,x,y,R=2.6):
    d=np.hypot(xx-x,yy-y); return float((V[d<R]).sum()-(d<R).sum()*np.median(V[(d>4)&(d<8)]))
G=[]
for q in g:
    s=r*a*(q['z']-k0); tr=np.log2(light(q,(a,0))/max(light(q,(-a,0)),.02)); T_=[flux(T[0],q['x']+s,q['y']),flux(T[2],q['x']-s,q['y'])]; V_=[flux(V[0],q['x']+s,q['y']),flux(V[2],q['x']-s,q['y'])]
    if min(T_)<=0 or q['x']<40 or q['x']>N-40 or q['y']<40 or q['y']>N-40: continue
    G.append((tr,np.log2(T_[1]/T_[0]),np.log2(max(V_[1],1)/max(V_[0],1)),q['kind']=='half',q['flux'],q['x'],q['y'],q['z'],np.hypot(*q['a'])))
G=np.array(G); m=np.abs(G[:,0])<3; ev=G[:,8]==0
print('LINEAR glints',len(G),'light R over L in stops: r with truth %.3f, slope %.2f (law says about a half)'%(np.corrcoef(G[m,0],G[m,2])[0,1],np.polyfit(G[m,0],G[m,2],1)[0]),'| even glints: rms %.3f stops'%np.sqrt((G[ev,2]**2).mean()),'| reading the true views the same way: slope %.2f'%np.polyfit(G[m,0],G[m,1],1)[0])
z,c=np.load('../m/made-z.npy'); zd=dense(z,c); 
for near,far in ((5,16),(8,20),(12,26)):
    B,_=rays(A,zd,r,us,near,far); q=np.array([[np.log2(B[2][int(round(y)),int(round(x))]/B[0][int(round(y)),int(round(x))])] for x,y in G[:,5:7]])[:,0]; print('SECOND WAY planes %d to %d: r %.3f slope %.2f'%(near,far,np.corrcoef(G[m,0],q[m])[0,1],np.polyfit(G[m,0],q[m],1)[0]),'even rms %.3f'%np.sqrt((q[ev]**2).mean()))
w=lambda a:(255*np.clip(a/450,0,1)**(1/2.2)).astype(np.uint8); cv2.imwrite('../see/made.png',np.concatenate([np.concatenate([w(T[0]),w(T[2])],1),np.concatenate([w(V[0]),w(V[2])],1)],0))
