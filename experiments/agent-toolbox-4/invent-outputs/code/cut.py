import numpy as np,cv2,tifffile,sys,subprocess
from PIL import Image,ImageDraw,ImageFont
cv2.setNumThreads(4)
F='C:/strehl-scratch/impl/tb3-plate-and-motion/fonts/barlowcondensed-BarlowCondensed-Regular.ttf'
M=np.load('scarab-M.npy').astype('f4'); LO,HI=66,182
enc=lambda v:np.where(v<=.0031308,12.92*v,1.055*np.maximum(v,1e-9)**(1/2.4)-.055)
def tone(v,gain,p):
    v=np.maximum(v,0)*gain; n=v.max(-1,keepdims=True); t=n**p; t=t/(1+t); o=v*t/np.maximum(n,1e-9)
    k=np.clip((n-3)/25,0,.7); return np.clip(o*(1-k)+k*t,0,1)
P=np.asarray(np.load('scarab-planes.npy',mmap_mode='r')[LO:HI])          # half floats, 0.6 GB
_g=np.minimum(P[:,20:120,800:880].astype('f4'),65000)@M.T; GR=np.median(_g,(1,2))[:,None,:]*1.15; print('ground of the planes',GR[::30,0])
def cutat(y):                                                             # planes x columns, up = towards the lens
    i=int(y); f=y-i; a=0
    for o,w in ((-1,.25*(1-f)),(0,.5*(1-f)+.25*f),(1,.25*(1-f)+.5*f),(2,.25*f)): a=a+w*np.minimum(P[:,min(max(i+o,0),1001)].astype('f4'),65000)
    return (a@M.T-GR)[::-1]
G,PW=1.35,1.45
def page(y,W,mx,photo,s,ph,ch,top,gap,fs,photogain=2.5):
    """photo: linear picture whose scale to the planes' pixels is s; ph, ch heights of photo and cut on the page"""
    w=W-2*mx; H=top+ph+gap+ch+int(fs*3.2); im=np.zeros((H,W,3),'f4'); q=w/900.
    rows=ph/q; y0=y-rows/2                                               # the line stays in the middle of the photo
    A=np.array([[s/q,0,0.5*s/q-.5],[0,s/q,(y0+.5/q)*s-.5]],'f4')
    pic=cv2.warpAffine(photo,A,(w,ph),flags=(cv2.INTER_AREA if 0 else cv2.INTER_LINEAR)|cv2.WARP_INVERSE_MAP,borderMode=cv2.BORDER_CONSTANT)
    im[top:top+ph,mx:mx+w]=enc(tone(pic,photogain,1.1))
    c=cv2.resize(cutat(y),(w,ch),interpolation=cv2.INTER_CUBIC); im[top+ph+gap:top+ph+gap+ch,mx:mx+w]=enc(tone(c,G,PW))
    e=im*255; e=np.where(e>.5,e+np.random.default_rng(0).uniform(-.5,.5,e.shape[:2])[...,None],e)
    p=Image.fromarray((np.clip(e,0,255)+.5).astype('u1')); d=ImageDraw.Draw(p); f=ImageFont.truetype(F,fs)
    t=max(1,W//1000); l=top+ph//2; g1,g2=(210,)*3,(120,)*3
    d.line((mx-mx*.55,l,mx-4,l),fill=g1,width=t); d.line((mx+w+4,l,mx+w+mx*.55,l),fill=g1,width=t)
    ov=np.asarray(p).copy(); ov[l:l+t,mx:mx+w]=(ov[l:l+t,mx:mx+w]*.45+255*.42).astype('u1'); p=Image.fromarray(ov); d=ImageDraw.Draw(p)
    yb=top+ph+gap
    for k in range(70,181,10):                                          # one tick for ten planes
        yy=yb+ch-(k-LO+.5)/(HI-LO)*ch; a=mx*(.42 if k%50==0 else .22)
        d.line((mx-a-4,yy,mx-4,yy),fill=g2,width=t); d.line((mx+w+4,yy,mx+w+a+4,yy),fill=g2,width=t)
    yt=yb+ch+int(fs*.7)
    d.text((mx,yt),'above: the wing case in focus.  below: %d of its 182 planes, cut open along the line'%(HI-LO),font=f,fill=(185,)*3)
    d.text((mx,yt+fs*1.15),'captured light, placed and toned. drawn: the line, the ticks, these words. a tick is ten planes, up is the lens',font=f,fill=g2)
    return np.asarray(p)
if __name__=='__main__':
    a=np.load('scarab-master.npy').astype('f4'); ga=np.median(a[20:120,800:880],(0,1))*1.3; print('ground',ga); a-=ga
    if sys.argv[1]=='test':
        r=[page(y,1080,45,a,1.,560,650,30,14,27) for y in (120,250,350,480,560,640,760,880)]
        cv2.imwrite('cut-test.jpg',np.vstack([np.hstack(r[:4]),np.hstack(r[4:])])[...,::-1]); print(r[0].shape)
    if sys.argv[1]=='still':
        m=tifffile.memmap('G:/strehl-work/qf-c27/masters/green-scarab/ring-floor-hits/master.tiff',mode='r'); full=np.rot90(np.asarray(m[3584:5384,3584:5588])).copy()-ga
        r=page(float(sys.argv[2]),1920,60,full,2.,940,1200,50,24,44); print(r.shape); Image.fromarray(r).save(sys.argv[3],quality=93,subsampling=0)
    if sys.argv[1]=='film':
        n=30*17; h=1350
        p=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s','1080x1350','-r','30','-i','-','-threads','4','-c:v','libx264','-preset','slow','-crf','20','-maxrate','3600k','-bufsize','7M','-pix_fmt','yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-vf','scale=out_color_matrix=bt709','-movflags','+faststart',sys.argv[2]],stdin=subprocess.PIPE)
        for i in range(n):
            u=i/(n-1); u=u-.055*np.sin(2*np.pi*u)*1.0
            r=page(255+492*u,1080,45,a,1.,560,650,30,14,27); o=np.zeros((h,1080,3),'u1'); o[:min(h,r.shape[0])]=r[:h]; p.stdin.write(o.tobytes())
        p.stdin.close(); p.wait()
