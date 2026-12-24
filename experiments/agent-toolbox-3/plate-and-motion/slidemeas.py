"""The slide's bars measured: edges of every bar at half height, period by a line fit."""
import numpy as np, tifffile
from scipy.ndimage import gaussian_filter1d
m=tifffile.memmap('C:/Users/chris/Pictures/Strehl/strehl-1795650207416-25060-0/master.tiff',mode='r')
import sys
X,Y=int(sys.argv[1]),int(sys.argv[2]); S=2
# boxes in slide2.png coordinates: x0,x1,y0,y1, axis along which bars repeat, chart lp/mm
G=lambda g,e: 2.0**(g+(e-1)/6)
B=[('-4/1 v',555,745,690,815,1,G(-4,1)),('-4/1 h',815,940,655,845,0,G(-4,1)),('-4/2 v',380,555,70,185,1,G(-4,2)),('-4/2 h',205,325,42,215,0,G(-4,2)),
('-4/3 v',360,517,270,375,1,G(-4,3)),('-4/3 h',205,312,245,403,0,G(-4,3)),('-4/4 v',343,482,450,540,1,G(-4,4)),('-4/4 h',205,300,427,567,0,G(-4,4)),
('-3/1 v',838,944,60,125,1,G(-3,1)),('-3/1 h',975,1037,38,145,0,G(-3,1)),('-3/2 v',860,957,170,230,1,G(-3,2)),('-3/2 h',985,1037,152,247,0,G(-3,2))]
out=[]
for n,x0,x1,y0,y1,ax,lp in B:
    b=np.array(m[Y+y0*S:Y+y1*S,X+x0*S:X+x1*S,1]).astype('f8')
    p=b.mean(0 if ax else 1); p=gaussian_filter1d(p,1.5)
    # skew of the slide: fit edges in 8 strips, then rotate
    t=(np.percentile(p,8)+np.percentile(p,92))/2
    s=p>t; e=np.flatnonzero(s[1:]!=s[:-1]); pos=[i+(t-p[i])/(p[i+1]-p[i]) for i in e]
    if len(pos)!=6: print(n,'edges',len(pos)); continue
    c=[(pos[i]+pos[i+1])/2 for i in (0,2,4)]; per=(c[2]-c[0])/2
    strips=np.array_split(b,8,axis=0 if ax else 1); q=[]
    for st in strips:
        r=gaussian_filter1d(st.mean(0 if ax else 1),1.5); s=r>t; e=np.flatnonzero(s[1:]!=s[:-1]); 
        if len(e)==6: q.append(np.mean([i+(t-r[i])/(r[i+1]-r[i]) for i in e]))
        else: q.append(np.nan)
    L=(b.shape[0] if ax else b.shape[1])/8; k=np.isfinite(q); a=np.arctan(np.polyfit(np.arange(8)[k]*L,np.array(q)[k],1)[0])
    per*=np.cos(a); f=per*lp; out.append((n,f)); print(n,'period px %.3f tilt deg %.2f  px per mm of chart as drawn (1 lp/mm) %.4f'%(per,np.degrees(a),f))
f=np.array([o[1] for o in out]); v=np.array(['v' in o[0] for o in out])
print('mean %.4f sd %.4f; bars across x %.4f, across y %.4f'%(f.mean(),f.std(ddof=1),f[v].mean(),f[~v].mean()))
print('um per master px at reduction 55.0: %.4f'%(1000/55.0/f.mean()))
