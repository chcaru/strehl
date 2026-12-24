from look2 import *
N,K,F=rd('p4-none'),rd('p4-keep'),rd('p4-off-r'); M=inside(poly('p4-keep','inside')); B=((N==0).all(-1)&(K>0).any(-1)&M).astype(np.uint8)
n,l,s,c=cv2.connectedComponentsWithStats(B); o=np.argsort(-s[1:,4])[:3]+1; print(n-1,[(int(c[i][0]),int(c[i][1]),int(s[i,4])) for i in o])
y,x=int(c[o[0]][1]),int(c[o[0]][0]); a=np.s_[y-200:y+200,x-200:x+200]; m=np.dstack([B*255]*3)[a]
mk=shown(F[a],4).copy(); 
import numpy as _n; q=_n.array(mk); q[B[a]>0]=[0,255,0]
sheet('p4-inside-black.png',[[('key alone +4',shown(N[a],4)),('Keep +4',shown(K[a],4)),('key off +4',shown(F[a],4)),('given back, green',Image.fromarray(q))]])
