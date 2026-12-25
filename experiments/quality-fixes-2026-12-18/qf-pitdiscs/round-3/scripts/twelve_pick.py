"""The twelve places of lane qf-scarabfaults: which plane is sharp there? The five planes of most fine detail for their light in 32 px, at least 4 apart, shown big. No form is shown."""
import numpy as np, cv2, json, replay as r, blocks as b
from bench.detail import picture
P=[(4276,4444),(3950,3940),(4137,4517),(4484,5320),(4371,4937),(3990,4785),(4190,5240),(4290,4640),(3960,4561),(3889,5698),(4866,4974),(4500,4720)]
def cut(a,x,y,h,X,Y):
    """h px each way, black where the kept window ends"""
    i0,j0=y-Y-h,x-X-h; o=np.zeros((2*h,2*h,*a.shape[2:]),np.float32); ii=[max(i0,0),min(i0+2*h,a.shape[0])]; jj=[max(j0,0),min(j0+2*h,a.shape[1])]; o[ii[0]-i0:ii[1]-i0,jj[0]-j0:jj[1]-j0]=a[ii[0]:ii[1],jj[0]:jj[1]]; return o
if __name__=='__main__':
    w=r.window(); X,Y=w.where(0,0); print(X,Y,w.shape); T=np.array([2,1,1.6]); S={}; 
    for p in P: S[p]=[]
    for k in range(len(w.planes)):
        for x,y in P:
            v=cut(w.planes[k],x,y,32,X,Y)[...,1]; f=b.fine(v)[16:-16,16:-16]; S[x,y].append(f.std()/np.sqrt(np.median(v[16:-16,16:-16])+20))
    out=[]
    for p in P:
        s=np.array(S[p]); got=[]
        for k in np.argsort(-s):
            if all(abs(k-g)>=4 for g in got): got.append(int(k))
            if len(got)==5: break
        print(p,[(g,round(float(s[g]),2)) for g in got]); x,y=p; t=cut(w.planes[got[0]],x,y,32,X,Y)*T; top=float(np.clip(5*np.median(t[...,1]),150,6000)); row=[]
        for g in got: row+=[picture(cut(w.planes[g],x,y,32,X,Y)*T,0,top).repeat(3,0).repeat(3,1),np.full((192,6,3),90,np.uint8)]
        row=np.concatenate(row,1).copy(); cv2.putText(row,'%d,%d'%p,(4,14),0,.45,(255,255,255),1); out+=[row,np.full((6,row.shape[1],3),90,np.uint8)]
    for i in (0,1): cv2.imwrite(f'../crops3/pick-{i+1}.png',np.concatenate(out[12*i:12*i+12],0)[...,::-1])
