import numpy as np,cv2,subprocess,sys
from PIL import Image,ImageDraw,ImageFont
cv2.setNumThreads(1)
W,H=1080,1350; L=np.load('L.npy',mmap_mode='r'); R=np.load('R.npy',mmap_mode='r'); n,dh,dw=R.shape; lo=34
F='C:/strehl-scratch/impl/tb3-plate-and-motion/fonts/barlowcondensed-BarlowCondensed-Regular.ttf'
f1=ImageFont.truetype(F,30)
enc=lambda v:np.where(v<=.0031308,12.92*v,1.055*np.maximum(v,1e-9)**(1/2.4)-.055)
# crop box for each plane, to save time
box=[]
for k in range(n):
    ys=np.flatnonzero(R[k].max(1)>0); xs=np.flatnonzero(R[k].max(0)>0)
    box.append((ys[0],ys[-1]+1,xs[0],xs[-1]+1) if len(ys) else None)
sm=lambda t:np.clip(t,0,1)**2*(3-2*np.clip(t,0,1))
def frame(upto,tilt,az,lift,glow=1.,zoom=.93):
    cv=np.zeros((H,W,3),'f4'); ca,sa=np.cos(az),np.sin(az); ct,st=np.cos(tilt),np.sin(tilt)
    for k in range(n):
        if k>upto: break
        if box[k] is None: continue
        a,b,c,d=box[k]
        z=(k-n*.55)*lift
        # plane point (u,v) about the middle -> turned by az, tilted by tilt, seen from above
        M=np.array([[ca,-sa,0],[sa*ct,ca*ct,0]],'f4')*zoom
        off=M[:,:2]@np.array([c-dw/2,a-dh/2]); M[:,2]=[W/2+off[0],H/2-10+off[1]-z*st*zoom]
        cor=np.array([[0,0],[d-c,0],[0,b-a],[d-c,b-a]])@M[:,:2].T+M[:,2]
        X0,Y0=np.floor(cor.min(0)).astype(int)-1; X1,Y1=np.ceil(cor.max(0)).astype(int)+2
        X0,Y0,X1,Y1=max(X0,0),max(Y0,0),min(X1,W),min(Y1,H)
        if X1<=X0 or Y1<=Y0: continue
        M[:,2]-=[X0,Y0]
        r=cv2.warpAffine(R[k,a:b,c:d],M,(X1-X0,Y1-Y0),flags=cv2.INTER_LINEAR).astype('f4')/255
        l=cv2.warpAffine(L[k,a:b,c:d].astype('f4'),M,(X1-X0,Y1-Y0),flags=cv2.INTER_LINEAR)
        s=1.
        if glow>0: s=1+glow*1.6*np.exp(-(upto-k)/2.5)
        v=cv[Y0:Y1,X0:X1]; v*=(1-r[...,None]); v+=l*s
    return cv
rng=np.random.default_rng(1)
def text(im,plane):
    p=Image.fromarray(im); d=ImageDraw.Draw(p)
    d.line((60,H-62,W-60,H-62),fill=(70,70,70),width=1); x=60+(W-120)*plane/181
    d.line((x,H-72,x,H-52),fill=(225,225,225),width=1)
    d.text((60,H-46),'plane %d of 181'%plane,font=f1,fill=(190,190,190)); d.text((W-60,H-46),'every line is one position of the focus',font=f1,fill=(130,130,130),anchor='ra')
    return np.asarray(p)
def done(v,plane,hold=0):
    e=enc(np.clip(v,0,1)); q=e*255; q=np.where(q>.5,q+rng.uniform(-.5,.5,q.shape[:2])[...,None],q)
    return text((np.clip(q,0,255)+.5).astype('u1'),plane)
def state(t):
    # 0..6.5 s the planes arrive; 6.5..14 the turn; 14..15 rest
    up=min(t/6.3,1)*(n+6)
    q=np.clip((t-6.6)/7.6,0,1); s=np.sin(np.pi*sm(q))
    tilt=np.radians(50)*s**.7; az=np.radians(52)*np.sin(2*np.pi*sm(q))*1.0
    return up,tilt,az,3.1+1.3*s**2,.93-.2*s
if __name__=='__main__':
    if sys.argv[1]=='test':
        ims=[done(frame(*state(t)[:4],glow=1 if t<6.6 else 0,zoom=state(t)[4]),min(181,int(lo+min(state(t)[0],n-1)))) for t in (2.5,8.6,10.0,11.2)]
        cv2.imwrite('film-test.jpg',np.hstack(ims)[...,::-1])
    else:
        # one of four workers: every fourth frame, kept as raw pixels; "join" then writes the film
        fps=30;T=int(15*fps)
        if sys.argv[1]=='part':
            for i in range(int(sys.argv[2]),T,4):
                u,a,b,c,z=state(i/fps); np.save('fr/%04d.npy'%i,done(frame(u,a,b,c,glow=float(np.clip(1-(i/fps-6.3)/.4,0,1)),zoom=z),min(181,int(lo+min(u,n-1)))))
        else:
            p=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s','%dx%d'%(W,H),'-r',str(fps),'-i','-','-threads','4','-c:v','libx264','-preset','slow','-crf','20','-maxrate','4M','-bufsize','8M','-pix_fmt','yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-vf','scale=out_color_matrix=bt709','-movflags','+faststart',sys.argv[2]],stdin=subprocess.PIPE)
            for i in range(T): p.stdin.write(np.load('fr/%04d.npy'%i).tobytes())
            p.stdin.close(); p.wait()
