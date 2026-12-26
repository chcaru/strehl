"""One kept plane, upright, in the picture's colours."""
from lib4 import *
from matrix4 import matrix
def plane(n,p):
    h=head(n); w,hh=h['rect'][2:]; N=w*hh; g=np.zeros((2*hh,2*w,3),'f4'); f=next(f for f in h['frames'] if f['plane']==p)
    with open(B/'store3'/n/'planes.bin','rb') as s:
        for (dx,dy,c),q in zip(h['sites'],f['blocks']):
            s.seek(q[0]); l=q[1]
            if l>N: b=np.frombuffer(s.read(4*N),'<f4')
            else: b=np.frombuffer(s.read(2*N),'<u2').astype('f4'); i=np.frombuffer(s.read(4*l),'<u4'); b[i]=np.frombuffer(s.read(4*l),'<f4')
            g[dy::2,dx::2,c]=b.reshape(hh,w)
    return np.rot90(g)@matrix(n)[0].astype('f4')
