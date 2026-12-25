"""Torn rims: within 10 px of the brightest glints (over 6000 DN in the picture itself, 12 px or more), pixels that jump away from their neighbours: under half or over twice the median of 5 x 5 px in a colour, for a share that
no plane explains. told beside the planes' own rate, each in its own glints.   python rims.py <name> ... [where]"""
import sys, numpy as np, cv2, replay as r
from scipy import ndimage as nd
A=np.load(r.G/'out/my-rule.npy'); w=r.window(); X0,Y0=w.where(0,0)
def band():
    hot=A[...,1]>6000; lab,n=nd.label(hot); sz=nd.sum(hot,lab,range(1,n+1)); hot=np.isin(lab,1+np.flatnonzero(sz>=12)); k=nd.distance_transform_edt(~hot)<=10; k&=nd.distance_transform_edt(hot)<=4; e=684 if r.W=='dragonfly' else 32; k[:e],k[-e:],k[:,:e],k[:,-e:]=[False]*4; return k
def torn(v):
    out=np.zeros(v.shape[:2],bool)
    for c in range(3): x=np.ascontiguousarray(v[...,c]).astype(np.float32); m=nd.median_filter(x,5); m1=np.maximum(m,20); out|=(x<.5*m1-10)|(x>2*m1+10)
    return out
if __name__=='__main__':
    k=band(); names=[n for n in sys.argv[1:] if n!='where']; print(r.W,'rims of glints: %d px'%k.sum()); T={}
    for n in ['my-rule']+names: T[n]=torn(np.load(r.G/f'out/{n}.npy')); print('  %-9s torn px %.3f %% of the rims, %d'%(n,100*T[n][k].mean(),(T[n]&k).sum()))
    if 'where' in sys.argv:
        for n in names:
            d=cv2.boxFilter((T[n]&k).astype(np.float32)-(T['my-rule']&k),-1,(25,25),normalize=False); P=[]
            for _ in range(6): i,j=np.unravel_index(d.argmax(),d.shape); P.append((X0+int(j),Y0+int(i),int(d[i,j]))); d[max(i-40,0):i+40,max(j-40,0):j+40]=-9
            print('  worst for',n,'(x, y, torn px more than today in 25 px):',P)
    for num in range(20,len(w.numbers),24): p=np.asarray(w.planes[num]); g=p[...,1]>6000; kk=(nd.distance_transform_edt(~g)<=10)&(nd.distance_transform_edt(g)<=4) if g.any() else g; print('  plane %d alone, own glints: %.3f %%'%(w.numbers[num],100*torn(p)[kk].mean() if kk.any() else 0))
