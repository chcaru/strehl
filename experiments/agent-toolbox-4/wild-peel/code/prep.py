"""Kept window -> upright planes at levels 0..5, float16: python prep.py name keptfolder"""
import sys,json,numpy as np,time
sys.path.insert(0,'C:/strehl-scratch/impl/wt/tb3-window/scripts'); sys.dont_write_bytecode=True
from bench import Window
import cv2; cv2.setNumThreads(4)
name,kept=sys.argv[1:3]; G='G:/strehl-work/tb4-wild-peel/'
w=Window(kept).wide; P=w.planes; K=len(P); h,wd=w.shape
def down(a): return cv2.pyrDown(a,borderType=cv2.BORDER_REFLECT_101)
A=[];t=time.time()
for k in range(K):
    a=np.ascontiguousarray(P[k]).astype(np.float32)
    for l in range(6):
        if k==0: A.append(np.lib.format.open_memmap(G+'store/%s-L%d.npy'%(name,l),'w+',np.float16,(K,)+a.shape))
        A[l][k]=np.clip(a,-60000,60000); a=down(a)
    if k%30==0: print(k,time.time()-t,flush=True)
np.save(G+'store/%s-whole.npy'%name,w.whole.astype(np.float32))
v=np.stack([w.variance[k][::16,::16] for k in range(K)]).astype(np.float32); np.save(G+'store/%s-var.npy'%name,v)
json.dump(dict(numbers=w.numbers,origin=w.where(0,0),shape=[h,wd],turn=1),open(G+'store/%s.json'%name,'w'))
print(K,h,wd,w.where(0,0),w.numbers[:5],w.numbers[-3:])
