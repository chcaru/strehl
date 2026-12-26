"""The strips again in the picture's colours.   python -B strip2.py <in.npz> <out.png> <subject>"""
from colour import *
src,out,n=sys.argv[1:]; M,_,_=matrix() ; S=photograph(n); d=np.load(src); rows=[]
for j,(x,y) in enumerate(d['L']):
    r=[cutout(seen(n,a,'as-developed'),n,x,y,40,2) for a in ('today','rule','rule, no layer')]
    for p in range(24,132,6):
        i=list(d['plane']).index(p); q=drawn(S,x-40,y-40,(d['cube'][i,j]@M).astype('f4').repeat(2,0).repeat(2,1),(x-40,y-40,80,80),OWN[n])[::2,::2].repeat(4,0).repeat(4,1).copy(); cv2.putText(q,str(p),(3,12),0,.4,(255,255,0),1); r.append(q)
    r[0]=r[0].copy(); cv2.putText(r[0],'%d,%d'%(x,y),(3,12),0,.4,(255,255,0),1); r+=[np.zeros_like(r[0])]*(-len(r)%11)
    for k in range(0,len(r),11): rows.append(np.concatenate([np.pad(q,((0,4),(0,4),(0,0)),constant_values=128) for q in r[k:k+11]],1))
cv2.imwrite(out,np.concatenate(rows,0)[...,::-1])
