"""What would settle the turn: the same place seen as a mirror at a second angle of incidence, so with a wider angle between lamp and lens.
Tipping the wing alone does not do it: a glint of a fixed lamp always has the same incidence. Hue moves with the ORDER."""
from invert import *
S=ssf('7RM4'); f=Film(); a=lambda c: f.sgn*np.arctan2(*chroma(c)[::-1])
for d1 in (165,180,200,230):
    d2=float(np.interp(np.interp(d1,f.d,f.t)+2*np.pi,f.t+np.arange(len(f.t))*1e-9,f.d)); r=[]
    for d in (d1,d2):
        h=[float(f.orders(table(np.array([d]),S,2940,np.radians(t)),2)[0][0,0]) for t in (10,40)]; r.append(h)
    print('film',d1,'or',round(d2),'nm. Read on turn 1 at 10 and 40 degrees: if turn 1',[round(x) for x in r[0]],'if turn 2',[round(x) for x in r[1]])
