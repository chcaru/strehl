"""python field2.py : the same 4,220 points before and after, by how far they lie from the window that measured the lens"""
import numpy as np, cv2, tifffile
a=np.load('../m/scarab-field.npy'); A=tifffile.memmap('G:/strehl-work/qf-c27/masters/green-scarab/unset/master.tiff',mode='r'); B=np.load('../m/scarab-whole-own.npy',mmap_mode='r'); R=10; yy,xx=np.mgrid[-R:R+1,-R:R+1]; rad=np.hypot(yy,xx); ring=(rad>7)&(rad<10); an=(rad<6)&(rad>1.5); V=[]
for y,x in a[:,:2].astype(int):
    r=[]
    for M in (A,B):
        U=np.asarray(M[y-R-1:y+R+2,x-R-1:x+R+2]).astype(np.float32).mean(-1); g=cv2.GaussianBlur(U,(0,0),.8); c=g[R:R+3,R:R+3]; iy,ix=np.unravel_index(c.argmax(),(3,3)); iy+=R; ix+=R; d=lambda a,b,c:np.clip((a-c)/2/(a-2*b+c+1e-12),-.5,.5); oy=iy+d(g[iy-1,ix],g[iy,ix],g[iy+1,ix]); ox=ix+d(g[iy,ix-1],g[iy,ix],g[iy,ix+1]); p=cv2.warpAffine(U,np.float32([[1,0,ox-R],[0,1,oy-R]]),(2*R+1,2*R+1),flags=cv2.INTER_LINEAR|cv2.WARP_INVERSE_MAP); p=p-np.median(p[ring]); t=p[rad<6].sum(); r+=[p[rad<1.5].sum()/t,(p*an*np.sign(yy)).sum()/t,(p*an*np.sign(xx)).sum()/t]
    V.append(r)
V=np.array(V); y,x=a[:,0],a[:,1]; dist=np.maximum(np.maximum(3584-y,y-5384),np.maximum(3584-x,x-5588)).clip(0); np.savez('../m/scarab-field2.npz',V=V,dist=dist,yx=a[:,:2])
f=lambda v:'%.3f+-%.3f'%(np.median(v),1.25*v.std()/len(v)**.5)
for nm,m in (('inside the window',dist==0),('1 to 1500 px away',(dist>0)&(dist<1500)),('over 1500 px away',dist>=1500),('over 2500',dist>=2500)):
    v=V[m]; print(nm,m.sum(),'| light within 1.5 px',f(v[:,0]),'->',f(v[:,3]),'| leans down the rows',f(v[:,1]),'->',f(v[:,4]),'| along columns',f(v[:,2]),'->',f(v[:,5]))
