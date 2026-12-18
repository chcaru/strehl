import numpy as np, tifffile, sys
from scipy.ndimage import median_filter, map_coordinates
out=[]
for tag,k in [('ggs',0.9907),('gs',0.9905),('hq',0.9908)]:
    with tifffile.TiffFile(r'C:/strehl-scratch/impl/qh-atlas/r/%s/result.depth.tif'%tag) as t:
        d=t.pages[0].asarray().astype(np.float32)
    res=tifffile.imread(r'C:/strehl-scratch/impl/qh-atlas/r/%s/result.tiff'%tag)
    H,W=d.shape
    mean=res.mean(2)[:16*H,:16*W].reshape(H,16,W,16).mean((1,3)); mn=res.mean(2)[:16*H,:16*W].reshape(H,16,W,16).min((1,3)); del res
    subj=mn>0.005*65535   # every pixel of the cell is subject: no outline cells
    f=np.load(r'C:/strehl-scratch/impl/qh-depth/work/%s-sd15.npz'%tag); dep,con=f['depth'],f['con']
    Hp,Wp=dep.shape
    ref=median_filter(d,size=7); hp=d-ref
    ys,xs=np.where((hp<-5)&subj)
    rows=[]
    for y,x in zip(ys,xs):
        py,px=np.mgrid[8*y:8*y+8,8*x:8*x+8].astype(np.float32)
        ry=Hp/2+k*(py-Hp/2); rx=Wp/2+k*(px-Wp/2)
        dd=map_coordinates(dep,[ry,rx],order=0); cc=map_coordinates(con,[ry,rx],order=0)
        if (cc>=20).sum()>=8:
            rows.append((np.median(dd[cc>=20])-d[y,x], np.median(dd[cc>=20])-ref[y,x]))
    r=np.array(rows)
    out.append('%s: interior subject cells %d; wells (page more than 5 frames below its 7 x 7 cell median) %d = %.2f %%, well depth median %.1f frames; '
               'of these, %d with per-pixel evidence: per-pixel minus the page cell %+.1f, per-pixel minus the surrounding page %+.1f (|.| < 2 frames on %.0f %%)'
               %(tag,subj.sum(),len(ys),100*len(ys)/subj.sum(),np.median(hp[ys,xs]),len(r),np.median(r[:,0]),np.median(r[:,1]),100*np.mean(np.abs(r[:,1])<2)))
open(sys.argv[1],'w').write('\n'.join(out)+'\n'); print('\n'.join(out))
