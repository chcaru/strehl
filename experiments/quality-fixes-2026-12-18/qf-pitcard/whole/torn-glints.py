"""Glints that break up. A px is TORN if its light is under 0.35 of the median of its 5 x 5 px, and that median is over 100 DN (0.0067 of white).
NEW: torn in the cure and over 0.6 of the median in the first picture; MENDED: the other way round. Pieces: torn px joined within 12 px, of 3 px or more.
Must fail: every fourth px of a glint set to 0."""
import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(3)
import numpy as np, tifffile, cv2, json
P='G:/strehl-work/qf-pitcard/'
import os; ARMS=(os.environ.get('FIRST_ARM','unset'),os.environ.get('CURE_ARM','cure'))
def lum(v):
    o=np.empty(v.shape[:2],np.float32)
    for y in range(0,len(v),512): o[y:y+512]=np.asarray(v[y:y+512],np.float32)@np.array([.2126,.7152,.0722],np.float32)
    return o
for s in sys.argv[1:]:
    A=[lum(np.rot90(tifffile.memmap(P+f'whole/{s}-{a}/master.tiff',mode='r'))) for a in ARMS]
    r=[]
    for a in A: m=cv2.medianBlur(a,5); r.append(np.where(m>100/14848,a/np.maximum(m,1e-9),1.)); del m
    T=[q<.35 for q in r]; new,mended=T[1]&(r[0]>.6),T[0]&(r[1]>.6)
    p=A[0].copy(); g=p>.05; k=np.zeros_like(g); k[::2,::2]=1; p[g&k]=0; m=cv2.medianBlur(p,5); mf=((m>100/14848)&(p<.35*m)).sum(); del p,g,k,m,A,r
    print(s,'torn px: first %d, cure %d; new %d, mended %d; must fail %d'%(T[0].sum(),T[1].sum(),new.sum(),mended.sum(),mf))
    O={}
    for n,f in (('new',new),('mended',mended)):
        j=cv2.dilate(f.astype('u1'),np.ones((13,13),'u1')); c,l,st,ce=cv2.connectedComponentsWithStats(j); q=np.bincount(l[f],minlength=c); o=np.argsort(-q); o=[i for i in o if i and q[i]>=3]
        print('  %s: %d pieces of 3 px or more, %d of 8 or more; largest'%(n,len(o),(q[1:]>=8).sum()),[(int(ce[i][0]),int(ce[i][1]),int(q[i])) for i in o[:16]]); O[n]=[(int(ce[i][0]),int(ce[i][1]),int(q[i])) for i in o]
    json.dump(O,open(P+f'sheets/torn-{s}-{ARMS[1]}.json','w'))
