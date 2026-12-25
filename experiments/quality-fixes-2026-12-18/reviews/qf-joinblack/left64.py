"""Question 4: where the 64 sites of the scarab's plane lie that the last build leaves over. From the strips; the bounds are not kept, so the most of the long pulls in 5 x 5 px stands for them."""
from mine import *
from scipy import ndimage
from strips import strips
guard()
full=strips('scarab',126)
own=np.max([ndimage.maximum_filter((full('off','near',c,'u1')>=4).astype('u1'),3) for c in range(3)],0)
rows=[]
for c in range(3):
    m,l,n,t=full('long','joined',c),full('off','base',c),full('off','near',c,'u1'),full('off','joined',c)
    hi=ndimage.maximum_filter(l,5)
    at=(n==1)&(own==0)&(m>hi+3*noise(hi))
    y,x=np.nonzero(at)
    rows+=[(int(X),int(Y),'RGB'[c],int(t[Y,X]),int(m[Y,X]),int(l[Y,X]),int(hi[Y,X])) for Y,X in zip(y,x)]
print(len(rows),'candidates (x, y, colour, today, mend, long, most of the long pulls round it)')
print('excess over that most, DN, 5 50 95 100 %:',np.percentile([r[4]-r[6] for r in rows],(5,50,95,100)).astype(int).tolist(),'as a share',np.percentile([r[4]/r[6]-1 for r in rows],(5,50,95,100)).round(3).tolist())
print('by colour',{c:sum(r[2]==c for r in rows) for c in 'RGB'})
b={}
for r in rows: b.setdefault((r[0]//64,r[1]//64),[]).append(r)
for k,v in sorted(b.items(),key=lambda q:-len(q[1]))[:10]: print(k,len(v),v[:4])
