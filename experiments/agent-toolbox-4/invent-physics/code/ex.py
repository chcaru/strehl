"""python ex.py KEY NAME : a kept window (read only) as one array of half size planes, uint16 counts x 2 above black - 64, colour = mean of its 4 sites. Lying, as kept."""
import sys, json, numpy as np
P='G:/strehl-work/tb3-window/store/'+sys.argv[1]; d=json.load(open(P+'/window.json')); _,_,w,h=d['rect']; n=w*h; s=d['sites']
c=[[i for i,q in enumerate(s) if q[2]==k] for k in range(3)]; print(c,d['rect'],len(d['frames']))
A=np.lib.format.open_memmap('../m/'+sys.argv[2]+'.npy','w+',np.float32,(len(d['frames']),h,w,3))
with open(P+'/planes.bin','rb') as f:
    for k,fr in enumerate(d['frames']):
        o=[]
        for at,l in fr['blocks'][:12]:
            f.seek(at)
            if l>n: p=np.fromfile(f,'<f4',n)
            else:
                p=np.fromfile(f,'<u2',n).astype(np.float32); i=np.fromfile(f,'<u4',l); p[i]=np.fromfile(f,'<f4',l)
            o.append(p.reshape(h,w))
        o=np.array(o); A[k]=np.stack([o[q].mean(0) for q in c],-1)
        if k in (0,60): print(k,A[k].min(),np.median(A[k],(0,1)),A[k].max())
A.flush()
