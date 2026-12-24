"""python held.py NAME : stars the lens fit never saw, in the merged picture, before and after each restoration: how tight, how round, how lopsided"""
import sys, numpy as np, cv2
from scipy.ndimage import maximum_filter
n=sys.argv[1]; r=np.load(f'../m/{n}-rest.npz'); used=np.load(f'../m/{n}-stars.npz')['o'][:60,:2]; keys=['none','engine','round','measured','flipped']; U={k:r[k].sum(-1)/3 for k in keys}; b=cv2.GaussianBlur(U['none'],(0,0),.8); h,w=b.shape
pk=(b==maximum_filter(b,15))&(b>np.percentile(b,60)); ys,xs=np.nonzero(pk); R=10; yy,xx=np.mgrid[-R:R+1,-R:R+1]; rad=np.hypot(yy,xx); ring=(rad>7)&(rad<10); S=[]
for y,x in zip(ys,xs):
    if not(R+3<y<h-R-3 and R+3<x<w-R-3) or np.min(np.hypot(used[:,0]-x,used[:,1]-y))<6: continue
    q=U['none'][y-R:y+R+1,x-R:x+R+1]; bg=np.median(q[ring]); c=q[rad<1.5].mean()-bg
    if q[ring].std()/c<.06 and (q[rad<2.5]-bg).sum()/(q[rad<6]-bg).sum()>.5: S.append((y,x))
print(n,'held-out stars',len(S)); out={}
for k in keys:
    M=[];V=[]
    for y,x in S:
        # the same middle for all: the peak of the blurred spot in this version, to a fraction of a pixel
        q=U[k][y-R-1:y+R+2,x-R-1:x+R+2]; bg=np.median(U[k][y-R:y+R+1,x-R:x+R+1][ring]); g=cv2.GaussianBlur(q,(0,0),.8); c=g[R-1:R+4,R-1:R+4]; iy,ix=np.unravel_index(c.argmax(),c.shape); iy+=R-1; ix+=R-1; d=lambda a,b,c:np.clip((a-c)/2/(a-2*b+c),-.5,.5); oy=iy+d(g[iy-1,ix],g[iy,ix],g[iy+1,ix]); ox=ix+d(g[iy,ix-1],g[iy,ix],g[iy,ix+1])
        p=cv2.warpAffine(q.astype(np.float32),np.float32([[1,0,ox-R],[0,1,oy-R]]),(2*R+1,2*R+1),flags=cv2.INTER_LINEAR|cv2.WARP_INVERSE_MAP)-bg; t=p[rad<6].sum(); p=p/t; M.append(p)
        V.append((p[rad<1.5].sum(),(p*(rad<6)*(rad>1.5)*np.sign(yy)).sum(),(p*(rad<6)*(rad>1.5)*np.sign(xx)).sum(),np.sqrt(max((p*(rad<5)*rad**2).sum()/2,0))))
    V=np.array(V); m=np.median(M,0); out[k]=m; se=1.25*V.std(0)/len(V)**.5; print(f'{k:9s} light within 1.5 px %.3f+-%.3f | lopsided along rows %.3f+-%.3f, along columns %.3f+-%.3f | width %.2f'%(np.median(V[:,0]),se[0],np.median(V[:,1]),se[1],np.median(V[:,2]),se[2],np.median(V[:,3])))
lo=cv2.GaussianBlur(U['none'],(0,0),6); act=cv2.GaussianBlur((U['none']-cv2.GaussianBlur(U['none'],(0,0),3))**2,(0,0),6)/np.maximum(lo,1e-6); fl=act<np.percentile(act,8); print('grain on the flattest twelfth, over the plain merge',{k:round(float((U[k]-cv2.GaussianBlur(U[k],(0,0),3))[fl].std()/(U['none']-cv2.GaussianBlur(U['none'],(0,0),3))[fl].std()),2) for k in keys})
np.savez(f'../m/{n}-held.npz',**out,S=np.array(S))
cv2.imwrite(f'../see/{n}-held.png',np.concatenate([cv2.resize((255*np.clip(out[k]/out[k].max(),0,1)**.5).astype(np.uint8),None,fx=14,fy=14,interpolation=cv2.INTER_NEAREST) for k in keys],1))
