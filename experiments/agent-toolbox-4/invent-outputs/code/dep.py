import tifffile,numpy as np,cv2
from scipy import ndimage as nd
cv2.setNumThreads(4)

f='G:/strehl-work/qf-c27/masters/cyphogastra-night/ring-floor-hits/result.depth.tif'
with tifffile.TiffFile(f) as t: d,c=[np.rot90(p.asarray()).astype('f4') for p in t.pages]
H,W=2376,1584   # quarter size of the master; a depth cell is 4 px here
M=cv2.resize(np.array(np.load('G:/strehl-work/agent-develop-cyphogastra/m/floor/alpha.npy',mmap_mode='r')),(W,H),interpolation=cv2.INTER_AREA).astype('f4')/255
np.save('mask4.npy',M)
mc=cv2.resize(M,(396,594),interpolation=cv2.INTER_AREA)
inside=mc>.9
core=nd.binary_erosion(inside,iterations=1)
# trust: the cell's contrast, only cells well inside the animal
w=np.where(core,np.minimum(c,6)/6+.02,np.where(inside,.02,0)).astype('f4')
# take out lone wild cells: compare with a weighted median around
def wmed(d,w,r):
    out=d.copy(); ys,xs=np.nonzero(inside)
    for y,x in zip(ys,xs):
        a=d[max(y-r,0):y+r+1,max(x-r,0):x+r+1].ravel(); b=w[max(y-r,0):y+r+1,max(x-r,0):x+r+1].ravel()
        i=np.argsort(a); cs=np.cumsum(b[i])
        if cs[-1]>0: out[y,x]=a[i][np.searchsorted(cs,cs[-1]/2)]
    return out
m=wmed(d,w,3)
bad=np.abs(d-m)>4; w2=np.where(bad,0,w)
print('cells inside',inside.sum(),'wild',(bad&inside).sum())
g=lambda a,s:cv2.GaussianBlur(a,(0,0),s)
res=[]
sm=None
for s in (6,3,1.6):
    n=g(w2,s); v=g(w2*d,s)
    e=v/np.maximum(n,1e-6); k=n/(n+.02)
    sm=np.where(n>1e-5,e,m if sm is None else sm) if sm is None else sm*(1-k)+e*k
np.save('depth-cells.npy',sm)
D=cv2.resize(sm,(W,H),interpolation=cv2.INTER_CUBIC); D=g(D,3); np.save('depth4.npy',D.astype('f4'))
v=np.where(inside,(sm-sm[inside].min())/np.ptp(sm[inside]),0)
im=cv2.applyColorMap((v*255).astype('u1'),cv2.COLORMAP_TURBO)
fr=np.abs(((D/3)%1)-.5)>.38
cv2.imwrite('dep.jpg',np.hstack([cv2.resize(im,(792,1188)),cv2.resize((np.where(fr&(M>.5),255,0)).astype('u1'),(792,1188),interpolation=cv2.INTER_AREA)[...,None].repeat(3,2)]))
print(sm[inside].min(),sm[inside].max())
