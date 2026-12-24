"""The passage: first the form, with the first beetle's skin; then the skin, on the second beetle's form. Then back."""
from morph import *; from concurrent.futures import ProcessPoolExecutor; import subprocess,os
W,H=1080,1350; S=600.; O=(540,268); FPS=25; ease=lambda x:(lambda t:t*t*t*(t*(6*t-15)+10))(np.clip(x,0,1))
C=.05; xs=np.arange(-6,7)*C; ys=np.arange(-3,21)*C; u=np.linspace(0,1,300); poly=outline(a,ix)
G=[np.c_[np.full(300,x),ys[0]+u*(ys[-1]-ys[0])] for x in xs]+[np.c_[xs[0]+u*(xs[-1]-xs[0]),np.full(300,y)] for y in ys]
_s={}
def lay(t,skin,grid,out,cache=None):
    os.makedirs('frames',exist_ok=True); st=Stage(W,H,S,O)
    if not _s: _s['cy']=skins('cy'); _s['sc']=skins('sc')
    if skin<1:
        n=f'frames/c{t:.4f}.npy'
        if os.path.exists(n): A_=np.load(n).astype('f4')/255
        else: A_,_=wear(_s['cy'],(SC,fb),t,st); np.save(n,(A_.clip(0,1)*255).astype('u1')) if t in (0,1) else None
    if skin>0: B1,_=wear(_s['sc'],(CY,fa),0,st)
    c=a*(1-t)+b*t; p=Page(W,H,2)
    if skin<=0: m=A_
    elif skin>=1: m=B1
    else:
        F,_=stiff(b,a,NOISE); v=st.up(F(st.Y)[:,1]); fr=-.75+skin*2.75; k=np.clip((fr-v)/.07+.5,0,1)[...,None]; k=k*k*(3-2*k); m=(B1**2.2*k+A_**2.2*(1-k)).clip(0)**(1/2.2)
    p.a=cv2.resize(m,(W*2,H*2),interpolation=cv2.INTER_LINEAR).clip(0,1)
    if grid>0:
        f_=(lambda X:X) if t<1e-6 else stiff(a,c,max(NOISE*t,2e-4))[0]
        on,off=[],[]
        for l in G:
            k=inside(poly,l); L=st.to(f_(l)); s=0
            for i in range(1,len(k)+1):
                if i==len(k) or k[i]!=k[s]: (on if k[s] else off).append(L[s:min(i+1,len(k))]); s=i
        p.lines(off,INK,.8,.24*grid); p.lines(on,INK,.8,.6*grid)
    p.word(54,74,'On the form of two beetles',34,'nameI',INK)
    for i,(n,v) in enumerate((('FORM',t),('SKIN',skin))):
        y=H-84+i*34; p.word(54,y+6,n,17,'factM',INK,track=1); x0,x1=250,700; p.word(x0-14,y+6,'jewel beetle',18,'nameI',DIM,'rs'); p.word(x1+14,y+6,'scarab',18,'nameI',DIM)
        p.lines([[(x0,y),(x1,y)]],DIM,.9,.9); X=x0+(x1-x0)*v; p.lines([[(X,y-9),(X,y+9)]],INK,2.2,1.)
    cap=(t<1e-6 and skin<=0) or (t>1-1e-6 and skin>=1); p.word(W-54,H-78,'CAPTURED' if cap else 'MOVED',22,'factM',INK if cap else (255,122,92),'rs',track=2)
    p.word(W-54,H-50,'one finished picture' if cap else 'no such animal was photographed' ,17,'fact',DIM,'rs')
    cv2.imwrite(out,p.out()[...,::-1])
def job(q): cv2.setNumThreads(1); lay(*q); return 1
if __name__=='__main__':
    T=[]; add=lambda n,f:T.extend(f(i/max(n-1,1)) for i in range(n))
    add(20,lambda x:(0.,0.,0.)); add(25,lambda x:(0.,0.,ease(x))); add(105,lambda x:(float(ease(x)),0.,1.)); add(18,lambda x:(1.,0.,1.)); add(80,lambda x:(1.,float(x),1.)); add(25,lambda x:(1.,1.,1-ease(x))); add(30,lambda x:(1.,1.,0.))
    U=list(dict.fromkeys(T)); os.makedirs('frames',exist_ok=True); names={q:f'frames/f{i:04d}.png' for i,q in enumerate(U)}; print(len(T),len(U))
    lay(0.,0.,0.,names[U[0]]); lay(1.,0.,1.,names[(1.,0.,1.)])
    with ProcessPoolExecutor(4) as ex: list(ex.map(job,[(*q,names[q]) for q in U],chunksize=6))
    L=T+T[::-1]; open('frames/list.txt','w').write(''.join(f"file '{os.path.basename(names[q])}'\nduration {1/FPS}\n" for q in L))
    subprocess.run(['ffmpeg','-y','-loglevel','error','-f','concat','-safe','0','-i','frames/list.txt','-r',str(FPS),'-c:v','libx264','-preset','slow','-crf','21','-pix_fmt','yuv420p','-movflags','+faststart','out/passage.mp4'],check=True); print(os.path.getsize('out/passage.mp4')/1e6)
