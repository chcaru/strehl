"""Made eyes with a known count of facets: a ball under a net of cells, with bumps, blur and grain. The count is guessed from the picture."""
import sys; sys.path.insert(0,'G:/strehl-work/tb4-wild-form/code')
from eye import *; from scipy.spatial import cKDTree
def ball(k):
    """points of a ball by splitting an icosahedron: 10 k^2 + 2 of them"""
    p=(1+5**.5)/2; V=np.array([(-1,p,0),(1,p,0),(-1,-p,0),(1,-p,0),(0,-1,p),(0,1,p),(0,-1,-p),(0,1,-p),(p,0,-1),(p,0,1),(-p,0,-1),(-p,0,1)],float); V/=np.linalg.norm(V[0])
    F=[(0,11,5),(0,5,1),(0,1,7),(0,7,10),(0,10,11),(1,5,9),(5,11,4),(11,10,2),(10,7,6),(7,1,8),(3,9,4),(3,4,2),(3,2,6),(3,6,8),(3,8,9),(4,9,5),(2,4,11),(6,2,10),(8,6,7),(9,8,1)]; o=[]
    for a,b,c in F:
        for i in range(k+1):
            for j in range(k+1-i): o.append((V[a]*i+V[b]*j+V[c]*(k-i-j))/k)
    o=np.array(o); o/=np.linalg.norm(o,axis=1)[:,None]; _,i=np.unique(o.round(7),axis=0,return_index=True); return o[i]
def make(k,R,noise,r):
    N=ball(k); q=np.linalg.qr(r.normal(size=(3,3)))[0]; N=N@q; S=int(2*R+40); y,x=np.mgrid[0:S*2,0:S*2]/2.-S/2+.25; d2=(x*x+y*y)/R**2; ok=d2<1; z=np.sqrt(np.clip(1-d2,0,1)); P=np.stack([x/R,y/R,z],-1)[ok]
    d,_=cKDTree(N).query(P); im=np.zeros((2*S,2*S)); im[ok]=.55+.25*z[ok]-.12*(d/d.max())**2; im=cv2.GaussianBlur(im.astype('f4'),(0,0),1.6); im=cv2.resize(im,(S,S),interpolation=cv2.INTER_AREA)
    slow=cv2.GaussianBlur(r.normal(size=(S,S)).astype('f4'),(0,0),6); im=im+.02*slow/slow.std()+cv2.GaussianBlur(r.normal(size=(S,S)).astype('f4'),(0,0),.6)*noise
    return im,len(N),S
if __name__=='__main__':
    r=np.random.default_rng(int(sys.argv[1]) if len(sys.argv)>1 else 7); rows=[]
    for i in range(16):
        R=r.uniform(170,300); D=r.uniform(3.7,7.5); k=int(round(np.sqrt((4*np.pi*R*R/(D*D*3**.5/2)-2)/10))); im,N,S=make(k,R,r.uniform(.005,.03),r)
        y,x=np.mgrid[0:S,0:S]-S/2+.5; o=scan(im,np.hypot(x,y)<.8*R,28); good=o[o[:,6]>6] if len(o) else o
        # radius from the edge alone, on 100 degrees of it
        t=np.radians(np.arange(200,300,2)); e=[]
        for a in t:
            l=np.arange(0,S/2-1,.25); v=cv2.remap(im.astype('f4'),(S/2-.5+l*np.cos(a)).astype('f4')[None],(S/2-.5+l*np.sin(a)).astype('f4')[None],cv2.INTER_LINEAR)[0]; j=np.where(v>.25)[0][-1]; e.append((S/2-.5+l[j]*np.cos(a),S/2-.5+l[j]*np.sin(a)))
        Rm=circle(np.array(e))[1]
        if len(good)<4: print(i,'N',N,'no net found'); rows.append((N,np.nan)); continue
        Dm=np.median(good[:,3]); ph=Dm/Rm; Nm=4*np.pi/(ph*ph*3**.5/2); rows.append((N,Nm)); print(i,'facets %d, guessed %.0f, ratio %.3f; row %.1f px; clear patches %d of %d'%(N,Nm,Nm/N,Dm*.866,len(good),len(o)),flush=True)
    a=np.array(rows); q=a[:,1]/a[:,0]; print('ratio median %.3f, 10 to 90: %.3f to %.3f, found %d of %d'%(np.nanmedian(q),*np.nanpercentile(q,[10,90]),np.isfinite(q).sum(),len(q))); print('the angle between facets goes as the root: median %.3f'%np.nanmedian(q**-.5))
