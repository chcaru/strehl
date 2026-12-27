import sys; A=sys.argv[1:]; sys.argv[0]='x'
from arms import *
from bench import finish
import held, cv2
for n in A:
    w=Window(S/K[n],program=os.environ['MINE'],store=R/'store',turn=1); x0,y0,wd,hi=w._rect
    w=Window(S/K[n],program=os.environ['MINE'],store=R/'store',turn=1,place=[x0+256,y0+256,wd-512,hi-512]); F={}
    for k in ('off','whole'):
        with render.held('review glintnet finish',need=14): f=finish(w,light=np.load(R/'folds'/f'{n}-{k}-card-mine.npy'),filled_by=w.build)
        a=np.ascontiguousarray(f.light); np.save(R/'folds'/f'fin-{n}-{k}.npy',a); F[k]=a; print(n,k,a.shape,'min',a.min(),'max',a.max(),'warnings',f.warnings)
        h=a.shape[0]//2; g=a.shape[1]//2; z=np.zeros((9,h,g),'f4'); held.say('finished '+k+': any mesh',held.mesh(a*14848,dict(hi=[z],lo=[z],var=np.zeros((h,g),'f4'))))
    a,b=F['off'],F['whole']; c=lambda v:np.where(v<.0031308,12.92*np.maximum(v,0),1.055*np.maximum(v,1e-9)**(1/2.4)-.055)*255
    d=np.abs(c(a)-c(b)).max(-1); dark=cv2.blur(c(a).max(-1),(41,41))<8
    print('codes moved: over 2 at %.2f %%, over 8 at %.2f %%, over 32 at %.4f %%; dark ground (%d px, blurred light under 8 codes): mean light %.6f -> %.6f, moved over 1 code at %d px'%(*[100*(d>t).mean() for t in (2,8,32)],dark.sum(),a[dark].mean(),b[dark].mean(),(d[dark]>1).sum()),flush=True)
