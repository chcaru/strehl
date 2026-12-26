"""Beside the brief: how much real fine structure no arm holds. Squares of 32 px, 150 px or more inside. The sharp plane of a square is the kept plane whose fine structure (green, 1 to 4 px, robust scale) is greatest; it counts as real when it is over four times that plane's own noise in the same band. Noise: the kept model at that light, through the same band, measured on made noise. Wiped: today, the rule and no layer hold under half of it (slope of the arm's band on the plane's).   python -B wiped.py <subject>"""
from lib4 import *
from mine import guard
guard(6); n=sys.argv[1]; h=head(n); w_,h_=h['rect'][2:]; N=w_*h_; x0,y0,W_,H_=frame(n); Z=32; band=lambda g:cv2.GaussianBlur(g,(0,0),1)-cv2.GaussianBlur(g,(0,0),4)
r=np.random.default_rng(1).standard_normal((512,512),'f4').repeat(2,0).repeat(2,1); r=np.random.default_rng(1).standard_normal((1024,1024),'f4'); k_=band(r)[50:-50,50:-50].std(); ny,nx=H_//Z,W_//Z
sq=lambda a:a[:ny*Z,:nx*Z].reshape(ny,Z,nx,Z).swapaxes(1,2).reshape(ny,nx,-1); best=np.zeros((ny,nx),'f4'); P=np.zeros((ny,nx),int); keep=np.zeros((ny,nx,Z*Z),'f4'); L=np.zeros((ny,nx),'f4'); f_=open(B/'store3'/n/'planes.bin','rb')
for f in h['frames']:
    g=np.zeros((2*h_,2*w_),'f4')
    for (dx,dy,c),q in zip(h['sites'],f['blocks']):
        if c!=1: continue
        f_.seek(q[0]); l=q[1]
        if l>N: b=np.frombuffer(f_.read(4*N),'<f4')
        else: b=np.frombuffer(f_.read(2*N),'<u2').astype('f4'); i=np.frombuffer(f_.read(4*l),'<u4'); b[i]=np.frombuffer(f_.read(4*l),'<f4')
        g[dy::2,dx::2]=b.reshape(h_,w_)
    g=np.ascontiguousarray(np.rot90(g)); b=sq(band(g)); s=1.48*np.median(np.abs(b),-1); m=np.median(sq(g),-1); t=s/(k_*np.sqrt(1.78+.404*np.maximum(m,0))); k=t>best; best[k]=t[k]; P[k]=f['plane']; keep[k]=b[k]; L[k]=m[k]
e=np.zeros((ny,nx),bool); q=-(-150//Z); e[q:-q,q:-q]=True; real=e&(best>4); print('%s: %d squares, real fine structure in %d (%.0f %%)'%(n,e.sum(),real.sum(),100*real.sum()/e.sum())); out={}
for a in ('today','rule, guard','rule, no layer'):
    v=sq(band(np.ascontiguousarray(arm(n,a)[...,1]).astype('f4')*14848)); s=(v*keep).sum(-1)/(keep**2).sum(-1); out[a]=s; print('   %-15s slope on the sharp plane: middle %.2f; under half in %.0f %% of the real squares, under a quarter in %.0f %%; by light of the square: %s'%(a,np.median(s[real]),100*(s[real]<.5).mean(),100*(s[real]<.25).mean(),', '.join('%d-%d DN %.0f %% of %d'%(lo,hi,100*(s[real&(L>=lo)&(L<hi)]<.5).mean(),(real&(L>=lo)&(L<hi)).sum()) for lo,hi in ((0,150),(150,400),(400,1500),(1500,9000),(9000,70000)) if (real&(L>=lo)&(L<hi)).sum())))
w=np.argwhere(real&(out['rule, guard']<.25)); o=np.argsort(-best[tuple(w.T)])[:12]; print('   strongest wiped:',' '.join('%d,%d(plane %d, %.0f)'%(x0+w[i][1]*Z+16,y0+w[i][0]*Z+16,P[tuple(w[i])],best[tuple(w[i])]) for i in o)); np.savez('wiped-%s.npz'%n,best=best,P=P,L=L,**{lib3.SLUG[a]:s for a,s in out.items()})
