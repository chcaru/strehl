"""Straight edges that a merge draws: places where the green light jumps by over 20 % at once (the rows two and three away step by under a third of it) between two neighbouring rows (or columns), the same way, along 16 px or more of a dead straight line, and the sharp plane there (blocks.py) steps by under 8 %. Counted for today and the forms; where on the 16 px and 32 px grid of the pyramid they lie."""
import sys, numpy as np, replay as r
from scipy import ndimage as nd
z=np.load(r.G/'out/blocks.npz')['refl'].astype('f4'); w=r.window(); X,Y=w.where(0,0); e=684 if r.W=='dragonfly' else 32
def steps(v,ax):
    v=np.log(np.maximum(v,0)+20); a=np.diff(v,axis=ax); return a
def runs(v,ref,ax):
    k=np.ones(16)/16; along=1-ax; a=steps(v,ax); s=nd.uniform_filter1d(a,16,axis=along); low=nd.uniform_filter1d((np.sign(a)*np.sign(s)*np.abs(a)>.1).astype('f4'),16,axis=along); q=nd.uniform_filter1d(steps(ref,ax),16,axis=along); near=nd.maximum_filter1d(np.abs(q),5,axis=ax)
    A=np.abs(s); side=np.maximum.reduce([np.roll(A,d,ax) for d in (-3,-2,2,3)]); m=(A>.2)&(low>.8)&(near<.08)&(side<.35*A); m[:e]=m[-e:]=False; m[:,:e]=m[:,-e:]=False; return m
H,W=z.shape; P={'today':'out/my-rule.npy'}|{n:f'lane/v-{n}.npy' for n in ('Q1','Q3')}|({'cure 2':'out/v-c2.npy'} if (r.G/'out/v-c2.npy').exists() else {})
for n,f in P.items():
    v=np.load(r.G/f)[:H,:W,1].astype('f4'); t=[]
    for ax in (0,1):
        m=runs(v,z,ax); lab,N=nd.label(m,np.ones((3,3))); 
        for sl in nd.find_objects(lab): y,x=sl[0].start,sl[1].start; t.append(((X+x,Y+y),'row' if ax==0 else 'column',16+max(sl[0].stop-y,sl[1].stop-x)-1))
    t.sort(key=lambda q:-q[2]); print(r.W,'%-7s straight edges that the sharp plane has not: %d, longest'%(n,len(t)),t[:6])
