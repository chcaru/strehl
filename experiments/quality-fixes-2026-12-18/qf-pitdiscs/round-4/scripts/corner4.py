"""The corner at 2910,3446 and the brown patch at 3960,3608 on the dragonfly: today and the arms, native and six times.   WIN=dragonfly NP=151 python corner4.py <file> <v-name> ..."""
import sys, numpy as np, crops as k, blocks as b, replay as r
w=r.window(); X,Y=w.where(0,0); P=[(2910,3446),(3960,3608)]; q=[]
for x,y in P: f=[b.fine(np.ascontiguousarray(w.planes[i][y-Y-40:y-Y+40,x-X-40:x-X+40,1]))[8:-8,8:-8].std() for i in range(0,len(w.planes),3)]; q.append((x,y,[3*int(np.argmax(f))]))
k.sheet(q,sys.argv[1],('my-rule',*sys.argv[2:]),h=32,big=5)
