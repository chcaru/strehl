"""python phase.py REF ARM [ARM=REF for the null] : a lens's lean read WITHOUT any glint (T6).
Two pictures of one scene through two irises are F1 = S H1 and F2 = S H2. In the cross spectrum F1 conj(F2) = |S|^2 H1 conj(H2) the scene's own phase drops out. A shift is a straight line in frequency and is taken out
of each tile between 0.02 and 0.09 cycles a pixel. What is left is odd error of the lens only: focus, spherical and noise have no phase. Glints are masked out of both pictures by one soft mask.
Null: a picture of the same iris one plane on. Reads the greens of green.py. Tiles 128 px, each at its own best plane in each stack."""
import sys, os, numpy as np, cv2, scipy.fft as sf
cv2.setNumThreads(4); G='G:/strehl-work/tb4-review-stars/'; T=128; H,W=6336,9504; NY,NX=H//T-1,W//T-1; PAD=16
hann=np.outer(np.hanning(T),np.hanning(T)).astype(np.float32); fy=np.fft.fftfreq(T)[:,None]; fx=np.fft.fftfreq(T)[None]; fr=np.hypot(fy,fx); LOW=(fr>.018)&(fr<.09)
class Stack:
    def __init__(s,n): s.n=n; s.p=sorted(int(f[:3]) for f in os.listdir(G+'g/'+n)); s.K=len(s.p); s.focus()
    def plane(s,i): return np.load(G+f'g/{s.n}/{s.p[i]:03d}.npy',mmap_mode='r')
    def focus(s):
        f=G+f'm/focus-{s.n}.npz'
        if not os.path.exists(f):
            E=[];M=[];X=[]
            for i in range(s.K):
                a=np.asarray(s.plane(i)).astype(np.float32)/2; c=np.minimum(a,cv2.blur(a,(41,41))*4); d=cv2.GaussianBlur(c,(0,0),1.1)-cv2.GaussianBlur(c,(0,0),2.2); g=lambda q:q[:H//T*T,:W//T*T].reshape(H//T,T,W//T,T); E.append((g(d)**2).mean((1,3))); M.append(g(a).mean((1,3))); X.append(g(a).max((1,3)))
            np.savez(f,E=E,M=M,X=X)
        z=np.load(f); s.E,s.M,s.X=z['E'],z['M'],z['X']
def cut(st,i,y,x): return np.asarray(st.plane(i)[y-PAD:y+T+PAD,x-PAD:x+T+PAD]).astype(np.float32)/2
def mask(*q):
    m=np.zeros(q[0].shape,np.uint8)
    for a in q: b=cv2.medianBlur(np.minimum(a,60000).astype(np.uint16),5); med=cv2.blur(np.minimum(a,2*np.median(a)),(63,63)); m|=((cv2.GaussianBlur(a,(0,0),1)>3.5*med)|(a>13000)).astype(np.uint8)
    return cv2.GaussianBlur(1-cv2.dilate(m,np.ones((13,13),np.uint8)).astype(np.float32),(0,0),2.5)
def shift(a,b):                                                      # whole pixels: b must be read this far on to lie on a
    A=sf.rfft2((a-a.mean())*np.outer(*[np.hanning(a.shape[0])]*2)); B=sf.rfft2((b-b.mean())*np.outer(*[np.hanning(a.shape[0])]*2)); C=A*np.conj(B); C/=abs(C)+1e-3*abs(C).max(); k=np.hypot(np.fft.fftfreq(a.shape[0])[:,None],np.fft.rfftfreq(a.shape[0])[None]); r=sf.irfft2(C*(k<.15)*(k>.01)); y,x=np.unravel_index(r.argmax(),r.shape); n=a.shape[0]; return -((y+n//2)%n-n//2),-((x+n//2)%n-n//2)
def tilepairs(A,B,step=0,same=False,snr=6.):
    """yields y,x, cross spectrum with its shift taken out, power of A, of B"""
    ea=A.E/np.median(A.E,0); eb=B.E/np.median(B.E,0); out=[]; noise=lambda S:np.percentile(S.E/np.maximum(S.M,20),5)
    for j in range(1,H//T-1):
        for i in range(1,W//T-1):
            ka,kb=A.E[:,j,i].argmax(),B.E[:,j,i].argmax(); n0=A.E[:,j,i].min()
            if not(3<=ka<A.K-3 and 3<=kb<B.K-3) or A.E[ka,j,i]<snr*n0 or B.E[kb,j,i]<snr*B.E[:,j,i].min() or A.M[ka,j,i]<60: continue
            if same: kb=ka+step
            else: ka=ka+step
            y,x=j*T,i*T; a=cut(A,ka,y,x); b=cut(B,kb,y,x); dy,dx=shift(a,b) if not same else (0,0)
            if max(abs(dy),abs(dx))>40 or y+dy-PAD<0 or x+dx-PAD<0 or y+dy+T+PAD>H or x+dx+T+PAD>W: continue
            if dy or dx: b=cut(B,kb,y+dy,x+dx)
            m=mask(a,b); 
            if m[PAD:-PAD,PAD:-PAD].mean()<.75: continue
            q=[]
            for p in (a,b): p=p[PAD:-PAD,PAD:-PAD]; w=m[PAD:-PAD,PAD:-PAD]*hann; p=p/((p*w).sum()/w.sum())-1; p=p-(p*w).sum()/w.sum(); q.append(sf.fft2(p*w))
            C=q[0]*np.conj(q[1]); d=np.zeros(2)
            for _ in range(4):                                       # the line in the phase, by its own weight
                D=C*np.exp(2j*np.pi*(fy*d[0]+fx*d[1])); ph=np.angle(D[LOW]); w=abs(D[LOW]); X=-2*np.pi*np.stack([(fy+0*fx)[LOW],(fx+0*fy)[LOW]],1); d+=np.linalg.lstsq(X*w[:,None],ph*w,rcond=None)[0]
            if np.abs(d).max()>1.5: continue
            D=C*np.exp(2j*np.pi*(fy*d[0]+fx*d[1])); co=abs(D[LOW].sum())/np.sqrt((abs(q[0][LOW])**2).sum()*(abs(q[1][LOW])**2).sum())
            if co<.8: continue
            out.append((y+T//2,x+T//2,D.astype(np.complex64),(abs(q[0])**2).astype(np.float32),(abs(q[1])**2).astype(np.float32),ka,kb))
    return out
def lens(comay,comax,f8,sph=(.035,.016),tref=(-.003,.012),fc=float(os.environ.get("FC",.78))):
    """transfer of W1's kind of lens on this tile's grid, at its best focus for detail; f8: the same glass stopped from f/5.6 to f/8 (iris x .7, so n-th order terms x .7^n)"""
    import torch; from chain import np as _; from lens import psf
    k=.7 if f8 else 1.; W=torch.zeros(12); W[2],W[3],W[4],W[5],W[6],W[11]=comay*k**3,comax*k**3,tref[0]*k**3,tref[1]*k**3,sph[0]*k**4,sph[1]*k**6; s=dict(xy=torch.zeros(1,2),f=torch.zeros(1),am=torch.zeros(1,5),size=torch.tensor([.01])); s['as']=torch.zeros(1,2)
    js=torch.linspace(-.5,.5,21); p=psf(fc*k,1.,W,s,js)[0].numpy(); g=np.fft.fftfreq(64); r=np.hypot(g[:,None],g[None]); e=[(abs(np.fft.fft2(q))**2)[(r>.1)&(r<.25)].sum() for q in p]; q=p[int(np.argmax(e))]; a=np.zeros((T,T)); a[:64,:64]=q; return np.fft.fft2(a)*np.exp(2j*np.pi*(fy*32+fx*32))
def unline(D):
    d=np.zeros(2)
    for _ in range(4): E=D*np.exp(2j*np.pi*(fy*d[0]+fx*d[1])); ph=np.angle(E[LOW]); w=abs(E[LOW]); X=-2*np.pi*np.stack([(fy+0*fx)[LOW],(fx+0*fy)[LOW]],1); d+=np.linalg.lstsq(X*w[:,None],ph*w,rcond=None)[0]
    return D*np.exp(2j*np.pi*(fy*d[0]+fx*d[1]))
BANDS=[(.09,.13),(.13,.17),(.17,.21),(.21,.25),(.25,.30),(.30,.35)]
def curve(D):                                                         # phase along rows (up-down detail) and along columns, a band each, degrees
    out=[]
    for s in ((fy>0)&(abs(fy)>1.7*abs(fx)),(fx>0)&(abs(fx)>1.7*abs(fy))): out.append([np.degrees(np.angle(D[s&(fr>=a)&(fr<b)].sum())) for a,b in BANDS])
    return np.array(out)
def judge(tag,L,sel=None,boot=200):
    L=[q for q in L if sel is None or sel(q)]; C=np.stack([q[2]/q[3][LOW].sum() for q in L]); rng=np.random.default_rng(1); c=curve(unline(C.sum(0))); e=np.std([curve(unline(C[rng.integers(0,len(C),len(C))].sum(0))) for _ in range(boot)],0); fm=lambda a,b:' '.join('%+6.1f+-%-4.1f'%v for v in zip(a,b)); print(f'{tag} | tiles {len(L)}\n   rows    {fm(c[0],e[0])}\n   columns {fm(c[1],e[1])}',flush=True); return C.sum(0),c,e
def fitcoma(S,f8=(False,True)):
    """the coma (at f/5.6) whose lens pair gives this phase, over 0.09 to 0.33 cycles a pixel, by weight of the cross spectrum"""
    from scipy.optimize import minimize
    m=(fr>.09)&(fr<.33)&(fy+1e-9*fx>0); U=unline(S); w=abs(U[m])
    def miss(v): M=lens(v[0],v[1],f8[0])*np.conj(lens(v[0],v[1],f8[1])); M=unline(M/abs(M+1e-12)*abs(S)); return (w*(1-np.cos(np.angle(U[m]*np.conj(M[m]))))).sum()/w.sum()
    r=min((minimize(miss,x0,method='Nelder-Mead',options=dict(xatol=1e-3,fatol=1e-7,maxiter=80)) for x0 in ([-.05,0.],[.05,0.])),key=lambda r:r.fun); return r.x,r.fun,miss([0,0])
if __name__=='__main__':
    import pickle; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); print('bands',BANDS)
    a,b=sys.argv[1:3]; A,B=Stack(a),Stack(b); f=G+f'm/pairs-{a}-{b}.pkl'
    if not os.path.exists(f): pickle.dump(dict(main=tilepairs(A,B),nullB=tilepairs(B,B,1,True),nullA=tilepairs(A,A,1,True)),open(f,'wb'))
    Z=pickle.load(open(f,'rb')); S,c,e=judge(f'{a} against {b}',Z['main'])
    for nm,v in (('W1 lens at 5.6 and stopped to 8',(-.105,-.006)),('the same glass, no coma',(0,0))): print('   foretold,',nm,'\n   rows   ',' '.join('%+6.1f      '%q for q in curve(unline(lens(*v,False)*np.conj(lens(*v,True))*abs(S)))[0]),'\n   columns',' '.join('%+6.1f      '%q for q in curve(unline(lens(*v,False)*np.conj(lens(*v,True))*abs(S)))[1]))
    x,m,m0=fitcoma(S); print('coma at f/5.6 without a glint: y %+.3f x %+.3f waves; miss %.5f, with no coma %.5f'%(*x,m,m0))
    rng=np.random.default_rng(3); L=Z['main']; bs=[]
    for _ in range(12): i=rng.integers(0,len(L),len(L)); bs.append(fitcoma(sum(L[k][2]/L[k][3][LOW].sum() for k in i))[0])
    print('   spread over tiles drawn again: y %.3f x %.3f'%tuple(np.std(bs,0)))
    for nm in ('nullB','nullA'): judge('NULL one iris, one plane on: '+{'nullB':b,'nullA':a}[nm],Z[nm])
    for nm,sel in (('top third',lambda q:q[0]<H/3),('middle third',lambda q:H/3<=q[0]<2*H/3),('bottom third',lambda q:q[0]>=2*H/3),('left third',lambda q:q[1]<W/3),('middle columns',lambda q:W/3<=q[1]<2*W/3),('right third',lambda q:q[1]>=2*W/3)):
        if sum(map(sel,L))>12: s,_,_=judge('  '+nm,L,sel,60); x,_,_=fitcoma(s); print('     coma y %+.3f x %+.3f'%tuple(x))
    for d in (-2,2): s,_,_=judge(f'f/5.6 moved {d} planes off its best',tilepairs(A,B,d),None,60); print('     coma y %+.3f x %+.3f'%tuple(fitcoma(s)[0]))
