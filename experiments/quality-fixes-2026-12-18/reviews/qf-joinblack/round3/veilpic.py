"""Veils the rule lays into dark gaps of the dragonfly, and one patch of a colour no plane has: the plane that is sharp there, today, the rule, the rule without the layer. 80 px, 3 times.   python -B veilpic.py"""
from colour import *
M=matrix()[0]; n='dragonfly'; S=photograph(n); d=np.load('strip1.npz'); rows=[]
for (x,y),p in (((2720,3514),78),((2827,3565),81),((2722,2873),82),((1669,1955),72),((2392,4741),61)):
    j=[tuple(q) for q in d['L']].index((x,y)); i=list(d['plane']).index(p); a=drawn(S,x-40,y-40,(d['cube'][i,j]@M).astype('f4').repeat(2,0).repeat(2,1),(x-40,y-40,80,80),0.).repeat(3,0).repeat(3,1)
    r=[a]+[cutout(seen(n,a_,'as-developed'),n,x,y,40,3) for a_ in ('today','rule','rule, no layer')]; r=[q.copy() for q in r]
    for q,w in zip(r,('%d,%d plane %d alone'%(x,y,p),'today','rule','rule, no layer')): cv2.putText(q,w,(4,13),0,.42,(255,255,0),1)
    rows.append(np.concatenate([np.pad(q,((0,5),(0,5),(0,0)),constant_values=128) for q in r],1))
cv2.imwrite('veils.png',np.concatenate(rows,0)[...,::-1])
