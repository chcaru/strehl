"""A film of the sheet turned at a window: SIMULATED. Matt ink: Lambert. Metal: a flat mirror, slightly rough, that sees one lamp of 8 degrees and a dim room."""
import numpy as np, cv2, subprocess
from PIL import Image, ImageDraw, ImageFont
O='G:/strehl-work/tb4-wild-matter/'; cv2.setNumThreads(4); FN=lambda s,i=False: ImageFont.truetype('C:/Windows/Fonts/'+('constani' if i else 'constan')+'.ttf',s)
W,H=1080,1560; h=1380; w=round(h*4960/7016)
ink=cv2.resize(np.load(O+'tmp/foil_ink.npy'),(w,h),interpolation=3); f=cv2.resize(np.load(O+'tmp/foil_bit.npy').astype(np.float32),(w,h),interpolation=3)[...,None]
y,x=np.mgrid[:h,:w].astype(np.float32); X=np.stack([(x-w/2)/h*297,(h/2-y)/h*297,0*x],-1)                        # millimetres on the sheet
def rot(a,b): ca,sa,cb,sb=np.cos(a),np.sin(a),np.cos(b),np.sin(b); return np.array([[ca,0,sa],[0,1,0],[-sa,0,ca]])@np.array([[1,0,0],[0,cb,-sb],[0,sb,cb]])
EYE=np.array([0,0,620.]); LAMP=np.array([-330.,520.,900.]); nz=lambda v: v/np.linalg.norm(v,axis=-1,keepdims=True)
def frame(a,b,metal=True):
    R=rot(a,b).astype(np.float32); P=X@R.T; N=R[:,2]; V=nz(EYE-P); Lg=nz(LAMP-P); Hh=nz(V+Lg); an=np.degrees(np.arccos(np.clip(Hh@N,-1,1)))
    sp=np.exp(-(an/4.2)**2)[...,None]+.12*np.exp(-(an/11)**2)[...,None]; lam=np.clip(Lg@N,0,1)[...,None]*1.12
    m=f if metal else 0; c=ink*((1-m)*lam*.62+m*(.10+4.2*sp))+.0006*lam; g=cv2.GaussianBlur(np.maximum(c-1,0),(0,0),5)*.35; c=c+g
    k=c.max(-1,keepdims=True); K=.7; c=c*np.where(k>K,(K+(1-K)*(1-np.exp(-(k-K)/(1-K)/1.6)))/np.maximum(k,1e-6),1); wh=np.clip((k-1.8)/6,0,.35); c=c*(1-wh)+c.max(-1,keepdims=True)*wh
    q=np.array([[-105,148.5,0],[105,148.5,0],[105,-148.5,0],[-105,-148.5,0]])@R.T; s=2820.; pr=np.float32([[W/2+p[0]*s/(620-p[2]),742-p[1]*s/(620-p[2])*1.0] for p in q])
    T=cv2.getPerspectiveTransform(np.float32([[0,0],[w,0],[w,h],[0,h]]),pr); bg=np.full((H,W,3),.0012,np.float32); o=cv2.warpPerspective(c.astype(np.float32),T,(W,H),dst=bg,flags=cv2.INTER_AREA if False else cv2.INTER_LINEAR,borderMode=cv2.BORDER_TRANSPARENT)
    o=np.clip(o,0,1)**(1/2.2); im=Image.fromarray((o*255+.5).astype(np.uint8)); d=ImageDraw.Draw(im); d.line([tuple(p) for p in pr]+[tuple(pr[0])],fill=(70,69,66),width=1); return im
if __name__=='__main__':
    fps=30; N=240; keep=[]; p=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(fps),'-i','-','-c:v','libx264','-preset','slow','-crf','21','-pix_fmt','yuv420p','-movflags','+faststart',O+'out/tilt.mp4'],stdin=subprocess.PIPE)
    for i in range(N):
        t=2*np.pi*i/N; a,b=np.radians(-7+19*np.sin(t)),np.radians(-12+5*np.sin(2*t+.6)); im=frame(a,b); d=ImageDraw.Draw(im)
        d.text((30,H-26),'simulated: matt ink, silver under it at the glints. No print was made.',font=FN(27,1),fill=(150,147,140),anchor='ls'); p.stdin.write(im.tobytes())
        if i in (10,60,100,112,122,138): keep.append(im.resize((800,1156),Image.LANCZOS))
    p.stdin.close(); p.wait(); s=Image.new('RGB',(2400,2312)); [s.paste(k,((j%3)*800,(j//3)*1156)) for j,k in enumerate(keep)]; s.save(O+'out/tilt-frames.jpg',quality=91)
