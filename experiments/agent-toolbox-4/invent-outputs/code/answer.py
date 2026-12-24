"""python answer.py answer.txt out.tiff : lays the strokes of a two-lights answer on the two full-size pictures (6444 x 8412, 16 bit)."""
import sys,numpy as np,cv2,tifffile
from PIL import Image
FX,FY,FW=100,604,6444
def dab(m,x,y,r,g):
    k=460/FW; x,y,r=(x-FX)*k,(y-FY)*k,r*k; yy,xx=np.mgrid[0:600,0:460]+.5; t=np.hypot(xx-x,yy-y)/r
    a=np.where(t<.5,.5-.3*t,np.where(t<1,.35*(2-2*t),0)); return m*(1-a)+g*a
def share(text):
    m=np.asarray(Image.open('mix-map-frame.png').convert('L').resize((460,600)),'f4')/255
    for l in text.strip().split('\n')[1:]:
        if l.startswith('whole'): m[:]=float(l.split()[1]); continue
        h,p=l.split(':'); g,r=map(float,h.split())
        for q in p.split(): m=dab(m,*map(float,q.split(',')),r,g)
    return m
if __name__=='__main__':
    m=share(open(sys.argv[1]).read()); O='G:/strehl-work/agent-develop-cyphogastra/out/'
    A,B=(tifffile.memmap(O+f+'.tiff',mode='r') for f in ('c-finished','crossed')); H,W=A.shape[:2]; out=np.empty((H,W,3),'u2')
    dec=lambda v:np.where(v<=.04045,v/12.92,((v+.055)/1.055)**2.4); enc=lambda v:np.where(v<=.0031308,12.92*v,1.055*np.maximum(v,1e-9)**(1/2.4)-.055)
    K=cv2.resize(m,(W,H),interpolation=cv2.INTER_LINEAR)
    for y in range(0,H,512):
        s=slice(y,y+512); a,b=(dec(np.asarray(q[s]).astype('f4')/65535) for q in (A,B)); k=K[s][...,None]; out[s]=enc(a*(1-k)+b*k)*65535+.5
    tifffile.imwrite(sys.argv[2],out,photometric='rgb'); print(out.shape)
