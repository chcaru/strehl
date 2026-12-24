"""Places where a small bright point of one arm is weakest in the other, in the finished picture.  python lostsheet.py <subject> <lost|new> <how many> OUT.png
Detail = L* of a 3x3 mean less the median of the ring at 4-6 px. Columns: default | ring, 48 px at x4."""
import json,sys,numpy as np,tifffile
from PIL import Image,ImageDraw
from scipy import ndimage as nd
from seen import lab
import seen; seen.BLUR=False
n,kind,k,out=sys.argv[1],sys.argv[2],int(sys.argv[3]),sys.argv[4]
s=json.load(open('subjects.json'))[n]
from sites import peaks
d=json.load(open(s['dump']+'.json')); mask=np.kron(np.fromfile(s['dump']+'-mask.f32',np.float32).reshape(d['h'],d['w'])>0,np.ones((2,2),bool))
kd,_=peaks(s['default']); kr,_=peaks(s['ring']); 
src=kd if kind=='lost' else kr
src=src&mask[:src.shape[0],:src.shape[1]]; src[:40]=src[-40:]=False; src[:,:40]=src[:,-40:]=False
y,x=np.nonzero(src); D,Rr=(tifffile.memmap(s['dev']%a) for a in ('default','ring'))
yy,xx=np.mgrid[-7:8,-7:8]; a=np.hypot(yy,xx); c=a<1.6; o=(a>4)&(a<6.5)
def det(m):
    r=np.zeros(len(x))
    for i,(X,Y) in enumerate(zip(x,y)):
        L=lab(m[Y-7:Y+8,X-7:X+8,:3])[...,0]; r[i]=L[c].mean()-np.median(L[o])
    return r
A,B=det(D),det(Rr)
f,g=(A,B) if kind=='lost' else (B,A)
vis=f>10
print(n,kind,'points seen (detail over 10 L*)',int(vis.sum()),'under half in the other',int((vis&(g<.5*f)).sum()),'under 2 L*',int((vis&(g<2)).sum()),'median ratio %.3f'%np.median(g[vis]/f[vis]), 'p1 p5 p95 p99',np.percentile(g[vis]/f[vis],[1,5,95,99]).round(2))
np.savez('G:/strehl-work/qf-review-glintring/%s-%s.npz'%(kind,n),x=x,y=y,a=f,b=g)
o=np.argsort(g-f); pick=[]
for i in o:
    if all(max(abs(x[i]-x[j]),abs(y[i]-y[j]))>24 for j in pick): pick.append(i)
    if len(pick)>=k: break
im=Image.new('RGB',(4*2*200,((k+3)//4)*200),(90,90,90))
for q,i in enumerate(pick):
    X,Y=x[i],y[i]
    for w,m in enumerate((D,Rr)):
        t=Image.fromarray((np.array(m[max(Y-24,0):Y+24,max(X-24,0):X+24,:3])>>8).astype(np.uint8)).resize((192,192),0); ImageDraw.Draw(t).text((2,0),'%d,%d %.0f/%.0f'%(X,Y,A[i],B[i]),fill=(255,255,0)); im.paste(t,((q%4)*400+w*196,(q//4)*200))
im.save(out)
