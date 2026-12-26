"""A place in one kept plane (put into the picture's colours by the subject's matrix) beside three arms. `plane` 0 takes the plane that thin.py found strongest there.
    python -B planes4.py <subject> <out.png> <half> <zoom> <stops brighter> x,y[,plane] ..."""
from lib4 import *
from matrix4 import matrix
from mine import guard
guard(6); n,out,half,z_,ev,*at=sys.argv[1:]; half,z_,ev=int(half),int(z_),float(ev); h=head(n); w_,h_=h['rect'][2:]; N=w_*h_; x0,y0,W_,H_=frame(n); M=matrix(n)[0]; by={f['plane']:f for f in h['frames']}; g_=open(B/'store3'/n/'planes.bin','rb'); S=photograph(n); T=np.load(R4/('thin-%s.npz'%n)); rows=[]
def block(q):
    g_.seek(q[0]); l=q[1]
    if l>N: return np.frombuffer(g_.read(4*N),'<f4').reshape(h_,w_)
    p=np.frombuffer(g_.read(2*N),'<u2').astype('f4'); i=np.frombuffer(g_.read(4*l),'<u4'); p[i]=np.frombuffer(g_.read(4*l),'<f4'); return p.reshape(h_,w_)
def plane(p):
    g=np.zeros((2*h_,2*w_,3),'f4')
    for (dx,dy,c),q in zip(h['sites'],by[p]['blocks']): g[dy::2,dx::2,c]=block(q)
    return np.rot90(g)
def draw(a,x,y):
    k=half+10; v=np.ascontiguousarray(a[max(y-y0-k,0):y-y0+k,max(x-x0-k,0):x-x0+k]).astype('f4'); im=drawn(S,max(x-k,x0),max(y-k,y0),v,(x-half,y-half,2*half,2*half),lib3.OWN[n]+ev); return im[...,::-1].repeat(z_,0).repeat(z_,1)
for s in at:
    x,y,*p=map(int,s.split(',')); X,Y=x-x0,y-y0
    if not p or not p[0]: i=int(T['S'][1][Y-6:Y+7,X-6:X+7].max()>T['S'][0][Y-6:Y+7,X-6:X+7].max()); q=T['Q'][i][Y-6:Y+7,X-6:X+7]; p=[int(q.flat[T['S'][i][Y-6:Y+7,X-6:X+7].argmax()])]
    c=[]
    for t,a in (('%d,%d plane %d'%(x,y,p[0]),plane(p[0])@M.astype('f4')),('today',arm(n,'today')),('rule, guard',arm(n,'rule, guard')),('rule, no layer',arm(n,'rule, no layer'))):
        im=draw(a,x,y); im=np.pad(im,((22,4),(0,6),(0,0))); cv2.putText(im,t,(2,15),0,.45,(255,255,255),1,16); c.append(im)
    rows.append(np.hstack(c))
cv2.imwrite(out,np.vstack(rows)); print(out,np.vstack(rows).shape,'peak GB %.1f'%guard.peak)
