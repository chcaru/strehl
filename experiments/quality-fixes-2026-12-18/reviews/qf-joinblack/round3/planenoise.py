"""B. The true noise of the filled light against the injected model, plane by plane, from the kept window: the difference of planes k and k + 2 (both with their own shorter exposure, k even, or both with a borrowed one, k odd), high-passed so that focus and drift fall away (the 3 x 3 checked kernel 1 -2 1 / -2 4 -2 / 1 -2 1), its power over what the kept variances of the two planes say (white noise). At smooth places only: the same kernel on the light smoothed by 2 px stays under a tenth of the noise. Blown: over 20,000 DN; the control is light under 9,000 DN, where nothing is filled. Kernel gain on white noise 36. A made check: planes of the same light with noise of 1.6 times the kept variance added must read 1.6 more.
    python -B planenoise.py <subject>"""
from lib3 import *
n=sys.argv[1]; h=head(n); w,hh=h['rect'][2:]; N=w*hh; f=open(B/'store3'/n/'planes.bin','rb'); Kn=np.array([[1,-2,1],[-2,4,-2],[1,-2,1]],'f4')
def block(b):
    f.seek(b[0]); l=b[1]
    if l>N: return np.frombuffer(f.read(4*N),'<f4').reshape(hh,w)
    p=np.frombuffer(f.read(2*N),'<u2').astype('f4'); at=np.frombuffer(f.read(4*l),'<u4'); p[at]=np.frombuffer(f.read(4*l),'<f4'); return p.reshape(hh,w)
def plane(i): b=h['frames'][i]['blocks']; return .5*(block(b[1])+block(b[2])),block(b[-1])
rng=np.random.default_rng(1); res={}
for k0 in range(4,len(h['frames'])-3,10):
    for k in (k0,k0+1):
        (a,va),(b,vb)=plane(k),plane(k+2); m=.5*(a+b); s=cv2.GaussianBlur(m,(0,0),2); smooth=cv2.dilate(cv2.filter2D(s,-1,Kn)**2/36/(va+vb),np.ones((3,3)))<.01; lo=cv2.erode(m,np.ones((5,5)))
        d=cv2.filter2D(a-b,-1,Kn)**2/36/(va+vb); made=cv2.filter2D(a-b+np.sqrt(1.6*(va+vb))*rng.standard_normal(a.shape).astype('f4'),-1,Kn)**2/36/(va+vb)
        for word,q in (('blown',smooth&(lo>20000)),('under the ramp',smooth&(lo>1500)&(cv2.dilate(m,np.ones((5,5)))<9000))):
            q[:4]=q[-4:]=False; q[:,:4]=q[:,-4:]=False
            if q.sum()<150: continue
            res.setdefault((word,'borrowed' if k%2 else 'own'),[]).append((k,int(q.sum()),np.median(d[q])/.4549,d[q].mean(),np.median(made[q])/.4549))
for key,v in res.items():
    v=np.array(v); print(n,*key,'%d pairs, %d px: power over the model\'s, by the middle: %.2f (pairs %.2f to %.2f), by the mean %.2f; with 1.6 added %.2f'%(len(v),v[:,1].sum(),np.median(v[:,2]),v[:,2].min(),v[:,2].max(),np.median(v[:,3]),np.median(v[:,4])),flush=True)
