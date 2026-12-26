"""C. What the layer does to a glint's core as it is SHOWN: the brightest 3 x 3 px of the arm within 6 px of the glint, developed (as developed, and 2.5 stops darker), against the single shot's own brightest 3 x 3: the largest channel's distance, and how many of the glints are off by over 25 and over 50 of 255.
    python -B corecolour.py"""
from lib3 import *
from bench import develop
for n in ('scarab','dragonfly'):
    S=photograph(n); P,C,d=glints(n); x0,y0,w,h=frame(n); AR=('today','rule','rule, no layer'); K=np.random.default_rng(3).permutation(len(P))[:70]
    for t in ('as-developed',):
        V={a:seen(n,a,t) for a in AR}; L={a:arm(n,a) for a in AR}; E={a:[] for a in AR}
        for k in K:
            x,y=int(P[k,0]),int(P[k,1])
            if not(12<x-x0<w-12 and 12<y-y0<h-12): continue
            im=drawn(S,x-48,y-47,np.ascontiguousarray(C[k]),(x-12,y-12,25,25),tones(n)[t]).astype('f4'); g=cv2.blur(np.ascontiguousarray(C[k][35:60,36:61,1]),(3,3)); 
            m=np.full_like(g,-1); m[6:19,6:19]=g[6:19,6:19]; j,i=np.unravel_index(m.argmax(),g.shape); s=im[j-1:j+2,i-1:i+2].mean((0,1))
            for a in AR:
                v=np.ascontiguousarray(L[a][y-y0-12:y-y0+13,x-x0-12:x-x0+13,1]); g=cv2.blur(v,(3,3)); m=np.full_like(g,-1); m[6:19,6:19]=g[6:19,6:19]; j,i=np.unravel_index(m.argmax(),g.shape); q=np.asarray(V[a][y-y0-12:y-y0+13,x-x0-12:x-x0+13]).astype('f4')[j-1:j+2,i-1:i+2].mean((0,1)); e=q-s; E[a].append([*e,np.abs(e).max()])
        for a in AR: e=np.array(E[a]); print('%-10s %-13s %-15s %d cores: off the shot by %.0f of 255 at the middle, over 25 at %d, over 50 at %d; middle of red, green, blue %+.0f %+.0f %+.0f'%(n,t,a,len(e),np.median(e[:,3]),(e[:,3]>25).sum(),(e[:,3]>50).sum(),*np.median(e[:,:3],0)),flush=True)
