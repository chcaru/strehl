"""The lens's blur at each distance from focus, read from where one wing stands alone."""
import numpy as np, torch, sys; torch.set_num_threads(4)
G='store/'; A=np.load(G+'dfly-L0.npy',mmap_mode='r'); E=np.load(G+'dfly-E.npy')[0]; K,h,w,_=A.shape
T=96; win=torch.hann_window(T); W=win[:,None]*win[None]; DZ=60; nr=49
fy=torch.fft.fftfreq(T)[:,None].expand(T,T//2+1); fx=torch.fft.rfftfreq(T)[None].expand(T,T//2+1); rho=(fy**2+fx**2).sqrt(); ring=(rho*T).round().long().clamp(max=nr)
def run(boxes,step=3):
    num=torch.zeros(2*DZ+1,nr+1);den=torch.zeros(2*DZ+1,nr+1);sh=[];zz=[];n=0
    ys=[(y,x) for (y0,y1,x0,x1) in boxes for y in range(y0,y1,T) for x in range(x0,x1,T) if x+T<=w and y+T<=h]
    keep=[]
    for y,x in ys:
        e=E[:,y//32:(y+T)//32,x//32:(x+T)//32].mean((1,2)); e=e-np.quantile(e,.1); p=int(e.argmax())
        if p<15 or p>135: continue
        wide=(e>.5*e.max()).sum(); s=e[max(0,p-1):p+2]
        if wide>16: continue
        keep.append((y,x,p+.5*(s[0]-s[2])/(s[0]-2*s[1]+s[2])))
    print(len(ys),'tiles',len(keep),'with one clear surface')
    rows={}
    for t in keep: rows.setdefault(t[0],[]).append(t)
    for y,ts in rows.items():
        S=np.asarray(A[:,y:y+T,:,1],np.float32)
        for (_,x,z) in ts:
            b=torch.as_tensor(S[:,:,x:x+T].copy()); 
            if b.max()>12000: continue
            F=torch.fft.rfft2((b-b.mean((1,2),keepdim=True))*W); z0=int(round(z)); R=F[z0]; noise=(F[[0,1,2,-3,-2,-1]].abs()**2)[:,rho>.4].mean()
            P=(R.abs()**2-noise).clamp(min=0); n+=1
            r=[]
            for d in range(-DZ,DZ+1):
                k=z0+d
                if 0<=k<K:
                    X=F[k]*R.conj(); wt=1/(P.mean()+0)                                    
                    num[d+DZ].index_add_(0,ring.flatten(),(X.real*wt).flatten()); den[d+DZ].index_add_(0,ring.flatten(),(P*wt).flatten())
                    if abs(d) in (8,12):                                                 # drift of the blurred picture, px a plane
                        m=(rho>.02)&(rho<.05); ph=X[m].angle(); a=torch.stack([fy[m],fx[m]],1)*-2*np.pi*d; q=X[m].abs()
                        r.append(torch.linalg.lstsq(a*q[:,None],(ph*q)[:,None]).solution[:,0].numpy())
            if r: sh.append((y,x,z,*np.mean(r,0)))
    return (num/den.clamp(min=1e-9)).numpy(),np.array(sh),n
if __name__=='__main__':
    out={}
    for nm,bx in dict(lower=[(1000,4200,60,1100)],upper=[(600,3000,1900,2400),(3500,4200,2000,2400)]).items():
        H,sh,n=run(bx); out[nm]=H; out[nm+'_shift']=sh; print(nm,n,'shift y,x a plane: median',np.median(sh[:,3:],0).round(3),'spread',np.percentile(sh[:,3:],[16,84],axis=0).round(3).tolist())
        for d in (0,2,4,8,12,20,30,40): print(d,'+',H[DZ+d,[1,2,3,4,5,6,8,10,14,20,30]].round(2),'-',H[DZ-d,[1,2,3,4,5,6,8,10,14,20,30]].round(2))
    np.savez('out/blur.npz',**out)
