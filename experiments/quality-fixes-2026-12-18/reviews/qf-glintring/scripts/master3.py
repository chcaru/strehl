"""python master3.py <subject> OUT.png gain x,y;...   linear masters, one gain and a gamma of 2.2 for every panel: default | ring | the glint's plane | two planes on (sites of truth.py)"""
import json,sys,numpy as np,tifffile
from PIL import Image
from paste import G,R,A,crops,matrix
n,out,gain,at=sys.argv[1:5]; s=json.load(open('subjects.json'))[n]; z=np.load(G/('truth-%s.npz'%n)); x,y,pl=z['x'],z['y'],z['plane']; CR,AF=z['crop'],z['after']
ok=(pl>0)&(pl<int(z['last'])-2); D=crops(tifffile.memmap(s['default']),x,y); sp,sb=CR[:,A>20].mean(1),D[:,A>20].mean(1); fit=ok&(sb.min(1)>.002)&(sp.min(1)>5); M,_=matrix(sp[fit],sb[fit]); M=M.astype(np.float32)
V=crops(tifffile.memmap(s['ring']),x,y); rows=[]
for q in at.split(';'):
    a,b=map(int,q.split(',')); i=np.hypot(x-a,y-b).argmin(); print((int(x[i]),int(y[i])),'plane',int(pl[i]),'its green by plane, best and beside',(z['value'][i]/z['value'][i].max()).round(2)[max(pl[i]-4,0):pl[i]+5])
    rows.append(np.concatenate([np.pad((255*np.clip(c*float(gain),0,1)**(1/2.2)).astype(np.uint8).repeat(4,0).repeat(4,1),((0,4),(0,4),(0,0)),constant_values=110) for c in (D[i],V[i],CR[i]@M,AF[i]@M)],1))
Image.fromarray(np.concatenate(rows,0)).save(out)
