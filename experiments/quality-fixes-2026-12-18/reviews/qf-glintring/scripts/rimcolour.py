"""Ring against ring with rim (`both`) in the finished pictures: where their colour differs, which is nearer to the glint's own plane?  python rimcolour.py <subject>
Blur 0.7 px as in seen.py, then none (a rim is 1 px wide). Place 12 px aside in the plane as the control: a neutral judge would say 50 %."""
import json,sys,numpy as np,tifffile,seen
from paste import G,R,A
n=sys.argv[1]; s=json.load(open('subjects.json'))[n]; p=np.load(G/'paste'/('%s.npz'%n)); M={'plane':tifffile.memmap(str(G/'paste'/('%s-plane.tif'%n))),'next':tifffile.memmap(str(G/'paste'/('%s-next.tif'%n))),'ring':tifffile.memmap(s['dev']%'ring'),'both':tifffile.memmap(s['dev']%'both')}
w=A<13
for blur in (True,False):
    seen.BLUR=blur; v={k:np.concatenate([seen.lab(m[Y-R:Y+R+1,X-R:X+R+1][...,:3])[w] for X,Y in zip(p['x'],p['y'])]) for k,m in M.items()}
    e=np.hypot(*(v['ring'][:,1:]-v['both'][:,1:]).T); c=lambda a,r:np.hypot(*(v[a][:,1:]-v[r][:,1:]).T); L=v['both'][:,0]-v['ring'][:,0]
    for lo,hi in ((3,8),(8,20),(20,999)):
        k=(e>=lo)&(e<hi)
        if k.sum()<50: continue
        print(n,'blurred' if blur else 'px by px','colour differs by %d-%d: px %d | both nearer the plane %.0f %%, the plane two on %.0f %% | mean distance ring %.1f both %.1f | light there both-ring %+.2f, plane-ring %+.2f'%(lo,hi,k.sum(),100*(c('both','plane')<c('ring','plane'))[k].mean(),100*(c('both','next')<c('ring','next'))[k].mean(),c('ring','plane')[k].mean(),c('both','plane')[k].mean(),L[k].mean(),(v['plane'][:,0]-v['ring'][:,0])[k].mean()))
