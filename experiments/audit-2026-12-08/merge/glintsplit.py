"""Per-glint lateral colour: for each bright core (G > 0.5 x window max), a 48 px patch, Hann window,
phase correlation (1/20 px) of R and B against G. Plant: R shifted by (dx, dy) over the whole window
first (read-back control)."""
import sys, numpy as np, tifffile
from scipy import ndimage
from scipy.ndimage import fourier_shift
from skimage.registration import phase_cross_correlation
# run from C:/strehl-scratch/sw/audit-merge (reads out/<subject>-<arm>/master.tiff)
S=256; P=48; han=np.outer(np.hanning(P),np.hanning(P))
def split(w, plant=None):
    if plant is not None:
        w=w.copy(); w[...,0]=np.real(np.fft.ifft2(fourier_shift(np.fft.fft2(w[...,0]),(plant[1],plant[0]))))
    G=w[...,1]; core=G>0.5*G.max(); lab,n=ndimage.label(core); off=[]
    for k in range(1,n+1):
        cy,cx=[int(round(v)) for v in ndimage.center_of_mass(core,lab,k)]
        if cy<P//2 or cx<P//2 or cy>S-P//2 or cx>S-P//2: continue
        p=w[cy-P//2:cy+P//2,cx-P//2:cx+P//2]
        c=[(p[...,i]-p[...,i].mean())*han for i in range(3)]
        r=[]
        for i in (0,2):
            s,_,_=phase_cross_correlation(c[i],c[1],upsample_factor=20,normalization=None); r+= [s[1],s[0]]
        off.append(r)
    return np.array(off)
subj=sys.argv[1]; tiles=[tuple(map(int,t.split(','))) for t in sys.argv[2].split(';')]
for arm in sys.argv[3:]:
    plant=None
    if ':' in arm: arm,p=arm.split(':'); plant=tuple(map(float,p.split(',')))
    mm=tifffile.memmap(f'out/{subj}-{arm}/master.tiff'); allo=[]
    for x,y in tiles:
        o=split(np.asarray(mm[y:y+S,x:x+S],float),plant)
        if len(o): allo.append(o)
    o=np.concatenate(allo); h=lambda a,b: np.median(np.hypot(a,b))
    print('%-6s plant %-10s glints %3d | R-G median (%+.2f,%+.2f) |R-G| %.2f | B-G median (%+.2f,%+.2f) |B-G| %.2f | |R-B| %.2f px'%(arm,plant,len(o),*np.median(o[:,:2],0),h(o[:,0],o[:,1]),*np.median(o[:,2:],0),h(o[:,2],o[:,3]),h(o[:,0]-o[:,2],o[:,1]-o[:,3])))
