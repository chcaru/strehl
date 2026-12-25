"""The twelve places: the sharp plane, then today, Q1 and Q3 in an order by lot (key kept in crops3/twelve-key.json). 72 px, 4 x."""
import numpy as np, cv2, json, secrets, replay as r, twelve_pick as t
from bench.detail import picture
K={(4276,4444):134,(3950,3940):142,(4137,4517):140,(4484,5320):124,(4371,4937):131,(3990,4785):144,(4190,5240):138,(4290,4640):134,(3960,4561):142,(3889,5698):142,(4866,4974):91,(4500,4720):126}
w=r.window(); X,Y=w.where(0,0); TT=np.array([2,1,1.6]); A={'today':r.G/'out/my-rule.npy','Q1':r.G/'lane/v-Q1.npy','Q3':r.G/'lane/v-Q3.npy'}; A={k:np.load(v,mmap_mode='r') for k,v in A.items()}; P=list(K); R=secrets.SystemRandom(); R.shuffle(P); out=[]; key=[]
for i,p in enumerate(P):
    n=list(A); R.shuffle(n); key.append((i+1,p,n)); a=[t.cut(w.planes[K[p]],*p,36,X,Y)]+[t.cut(A[x],*p,36,X,Y) for x in n]; top=float(np.clip(5*np.median((a[0]*TT)[...,1]),150,6000)); row=[]
    for v in a: row+=[picture(np.asarray(v)*TT,0,top).repeat(6,0).repeat(6,1),np.full((432,6,3),90,np.uint8)]
    row=np.concatenate(row,1).copy(); cv2.putText(row,'%d'%(i+1),(6,24),0,.8,(255,255,255),2); out+=[row,np.full((6,row.shape[1],3),90,np.uint8)]
for s in range(3): cv2.imwrite(f'../crops3/twelve-blind-{s+1}.png',np.concatenate(out[8*s:8*s+8],0)[...,::-1])
json.dump(key,open('../crops3/twelve-key.json','w'))
