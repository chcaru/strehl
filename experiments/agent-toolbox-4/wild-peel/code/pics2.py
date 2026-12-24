"""merge = upper + lower + the light no plane can tell apart. python pics2.py name"""
import sys;sys.path.insert(0,'code')
from show import *; import show
n=sys.argv[1]; z=np.load('out/real-%s.npz'%n); U,L,M=z['U'],z['L'],z['M']; y0,x0=z['at']; H,W=M.shape[:2]; gr=ground(y0,x0,H,W)
def poly(p,soft):
    m=np.zeros((H,W),np.float32); cv2.fillPoly(m,[(np.array(p)*4-[x0,y0]).astype(np.int32)],1.,cv2.LINE_AA); return g(m,soft)[...,None]
eu=poly([(287,0),(289,228),(299,304),(318,465),(327,528),(329.5,543),(342,583),(350.7,620.5),(362,670.5),(377,713),(387,748),(403.5,785.5),(416.5,818),(428,853),(431,857.5),(458,843.5),(480.5,841),(503,828),(562,815),(700,700),(700,0)],2)   # the upper wing's edge
el=poly([(0,0),(445,0),(459,860),(459,1100),(0,1100)],8)
both=eu*el
B4=(cv2.resize(both[...,0],(W//4,H//4),interpolation=cv2.INTER_AREA)>.5)
def low(a,s):                                                                 # read where the wings cross, and only there
    q=cv2.erode(np.where(B4,cv2.pyrDown(cv2.pyrDown(a)),1e6).astype(np.float32),np.ones((s,s))); ok=(q<1e5).astype(np.float32); return g(q*ok,s/1.5)/np.maximum(g(ok,s/1.5),1e-3)
def veil(a,s=8):                                                             # the smooth floor of light under the detail
    v=np.stack([low(a[...,c],s) for c in range(3)],-1); return np.minimum(cv2.resize(v,(W,H),interpolation=cv2.INTER_LINEAR),1e9)
Us=U*eu; Ls=L+U*(1-eu)                                                        # where one wing stands alone, all light is its own
vu,vl=veil(U),veil(L); un=(vu+vl)*both+0*M
Ud=Us-vu*both; Ld=Ls-vl*both
Ud=Ud*1; m=rgb(M)-gr; u=rgb(np.maximum(Ud,0))-gr*(1-both); l=rgb(np.maximum(Ld,0))*(el if 0 else 1)-gr*(1-both); r=rgb(un)-gr*both
pane=6.                                                                       # DN: a pane keeps a trace, so that the wing is seen as a sheet
P=[look(m),look(u*eu),look(l*el),look(r*both)]; [save('tmp/%s-%d.png'%(n,i),p) for i,p in enumerate(P)]; save('tmp/pics-%s.png'%n,np.hstack(P))
