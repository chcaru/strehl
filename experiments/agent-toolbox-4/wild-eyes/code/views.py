"""python views.py NAME r : the depth-free linear views (green) at 13 places from side to side, and from odd and even planes at +-.6"""
from gain import *; import sys
n=sys.argv[1]; r=float(sys.argv[2]); A=np.load(f'../m/{n}.npy',mmap_mode='r'); z,c=np.load(f'../m/{n}-z.npy'); k0=float(np.median(z[c>.5])); hz,e=np.histogram(z[c>.5],24); zs=((e[1:]+e[:-1])/2).round(); ws=hz/hz.sum()
U=np.array([-.8,-.7,-.6,-.45,-.3,-.15,0,.15,.3,.45,.6,.7,.8]); G=np.stack([np.asarray(A[k][...,1]) for k in range(len(A))])
np.save(f'../m/{n}-views.npy',np.stack(linear(G,r,k0,[(u,0.) for u in U],zs,ws)))
us=[(-.6,0.),(0.,0.),(.6,0.)]; from scipy.ndimage import maximum_filter; m=[]
w=np.load(f'../m/{n}-whole.npy')[...,1]; g=cv2.GaussianBlur(w,(0,0),1); pk=(g==maximum_filter(g,13))&(g>np.percentile(g,90))&(c>.5); pk[:40]=pk[-40:]=0; pk[:,:40]=pk[:,-40:]=0; y,x=np.nonzero(pk); zd=np.load(f'../m/{n}-zd.npy')
for o in (0,1):
    E=Eyes(G,r,ks=np.arange(o,len(G),2)); V=linear(G,r,k0,us,zs//2*2+o,ws,E=E); e=[energy(v,zd,r,u,k0)[y,x] for v,u in zip(V,us)]; m.append(.5*np.log2((e[2]+1)/(e[0]+1)))
p=np.random.default_rng(0).permutation(len(x)); print(n,len(x),'glints, odd planes against even: r %.3f; another glint %.3f; spread %.2f stops, mean %.3f; difference of the halves %.3f; tenths 50 90 99'%(np.corrcoef(*m)[0,1],np.corrcoef(m[0],m[1][p])[0,1],np.mean(m,0).std(),np.mean(m),(m[0]-m[1]).std()),np.percentile(np.abs(np.mean(m,0)),[50,90,99]).round(2))
np.save(f'../m/{n}-glints.npy',np.c_[x,y,np.mean(m,0)])
