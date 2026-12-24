"""the pour at rest (every place at its own plane) against the engine's merge: fine detail by cells of 16, in places with detail"""
import numpy as np, cv2
A=np.load('../m/scar.npy',mmap_mode='r'); z=np.load('../m/scar-zd2.npy'); w=np.load('../m/scar-whole.npy')[...,1]; z=cv2.GaussianBlur(cv2.medianBlur(z,5),(0,0),1.5); G=np.stack([np.asarray(A[k][...,1]) for k in range(len(A))]); I,J=np.mgrid[:1002,:900]
def pick(z): z=np.clip(z,0,180.99); i=z.astype(int); t=z-i; return (G[i,I,J]*(1-t)+G[i+1,I,J]*t).astype(np.float32)
def det(a): a=np.log1p(np.maximum(a,0)/20).astype(np.float32); b=cv2.GaussianBlur(a,(0,0),.7)-cv2.GaussianBlur(a,(0,0),2); return np.sqrt((b[:992,:896]**2).reshape(62,16,56,16).mean((1,3)))
m=det(w); ok=m>np.percentile(m,50)
for n,o in (('at rest',0),('5 planes off',-5),('10 planes off',-10),('60 planes off',-60)): q=(det(pick(z+o))/m)[ok]; print('pour',n,': detail kept against the merge, median %.2f, worst tenth %.2f'%(np.median(q),np.percentile(q,10)))
