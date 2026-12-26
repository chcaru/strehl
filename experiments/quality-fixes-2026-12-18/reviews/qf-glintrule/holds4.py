"""F and A. The kept planes at a few places against the arms, in one light: a plane is put into the picture's colours by the subject's matrix. Disc of 5 px; the middle of red, green, blue in DN of 14,848. For each arm: is there any plane with as little green (or as much)?   python -B holds4.py"""
from lib4 import *
from matrix4 import matrix
from mine import guard
guard(6)
for n,at in (('dragonfly',((2392,4741),(2720,3514),(1844,5569))),('beetle',((4345,4118),(5062,3605),(4185,3832))),('scarab',((4316,5044),))):
    h=head(n); w_,h_=h['rect'][2:]; N=w_*h_; x0,y0,_,_=frame(n); M=matrix(n)[0]; g_=open(B/'store3'/n/'planes.bin','rb'); A={p:[] for p in at}; raw={p:[] for p in at}
    for f in h['frames']:
        L=[]
        for at_,l,_ in f['blocks'][:4]:
            g_.seek(at_)
            if l>N: b=np.frombuffer(g_.read(4*N),'<f4')
            else: b=np.frombuffer(g_.read(2*N),'<u2').astype('f4'); i=np.frombuffer(g_.read(4*l),'<u4'); b[i]=np.frombuffer(g_.read(4*l),'<f4')
            L.append(b.reshape(h_,w_))
        for x,y in at:
            i,j=(x-x0)//2,(2*w_-1-(y-y0))//2; s=np.s_[i-3:i+4,j-3:j+4]; d=np.hypot(*np.ogrid[-3:4,-3:4])<=2.5; v=np.array([np.median(b[s][d]) for b in L]); c=np.array([v[0],.5*(v[1]+v[2]),v[3]]); raw[x,y].append(c); A[x,y].append(c@M*14848)
    F=[f['plane'] for f in h['frames']]
    for x,y in at:
        v=np.array(A[x,y]); t=np.load(R4/('thin-%s.npz'%n)); s=np.s_[:,y-y0-8:y-y0+9,x-x0-8:x-x0+9]; q=np.unique(t['Q'][s][t['S'][s]>np.percentile(t['S'][s],80)],return_counts=True); sharp=int(q[0][q[1].argmax()]); k=F.index(sharp)
        print('%s %d,%d: sharp plane %d holds R %.0f G %.0f B %.0f; green over all planes %.0f to %.0f, within 15 planes of it %.0f to %.0f; raw green there %.0f'%(n,x,y,sharp,*v[k],v[:,1].min(),v[:,1].max(),v[max(k-15,0):k+16,1].min(),v[max(k-15,0):k+16,1].max(),raw[x,y][k][1]))
        for a in (*ARMS,REF):
            c=np.asarray(arm(n,a)[y-y0-5:y-y0+6,x-x0-5:x-x0+6]).astype('f8'); c=np.median(c[np.hypot(*np.ogrid[-5:6,-5:6])<=5],0)*14848; print('    %-16s R %.0f G %.0f B %.0f; planes with no more green: %d of %d'%(a,*c,(v[:,1]<=c[1]).sum(),len(v)))
