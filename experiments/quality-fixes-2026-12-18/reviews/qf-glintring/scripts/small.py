"""The finished pictures reduced to a web size (area average in linear light): where do default and ring still differ to the eye?   python small.py <long edge> <subject>..."""
import json,sys,cv2,numpy as np,tifffile
S=json.load(open('subjects.json')); L=int(sys.argv[1])
def lab(p):
    v=tifffile.imread(p)[...,:3].astype(np.float32)/65535; v=np.where(v<=.04045,v/12.92,((v+.055)/1.055)**2.4).astype(np.float32); h,w=v.shape[:2]; k=L/max(h,w)
    v=cv2.resize(v,(round(w*k),round(h*k)),interpolation=cv2.INTER_AREA); Y=np.clip(v@np.array([.2126,.7152,.0722],np.float32),0,1); return np.where(Y>.008856,116*np.cbrt(Y)-16,903.3*Y)
for n in sys.argv[2:]:
    a,b=(lab(S[n]['dev']%k) for k in ('default','ring')); d=b-a
    print(n,'at',L,'| px differing by over 2, 5, 10 L*:',*[int((abs(d)>t).sum()) for t in (2,5,10)],'of',d.size,'| of those over 2, brighter with the ring %.0f %%'%(100*(d>2).sum()/max((abs(d)>2).sum(),1)),'| mean %+.3f'%d.mean(),flush=True)
