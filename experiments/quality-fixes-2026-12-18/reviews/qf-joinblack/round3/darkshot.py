"""D. The same count inside the 96 px cuts round the glints of the list: the single sharp shot beside the arms.
    python -B darkshot.py"""
from lib3 import *
from darkcount import dark
n='scarab'; P,C,_=glints(n); x0,y0,w,h=frame(n); V={a:np.ascontiguousarray(arm(n,a)) for a in ('today','rule','rule, no layer')}; t={k:0 for k in ('single shot',*V)}
for (x,y,_q),c in zip(P,C):
    t['single shot']+=dark(c)[8:-8,8:-8].sum()
    for a,v in V.items(): t[a]+=dark(v[y-y0-47:y-y0+49,x-x0-48:x-x0+48])[8:-8,8:-8].sum()
print('dark red pixels in the 80 px round each of the 311 glints (places overlap, counted each time):',{k:int(v) for k,v in t.items()})
