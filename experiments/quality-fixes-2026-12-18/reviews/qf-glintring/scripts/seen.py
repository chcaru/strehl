"""What is seen round each glint in the finished picture, against the glint's own plane finished the same way (paste.py).
    python seen.py <subject> [out.json]
L* and colour (Lab, D65 white = display white) after a blur of 0.7 px. Zones: 1-3, 4-6, 7-12 px outside the glint's grown core, nearer to it than to
another core. A glow is seen when a zone's mean L* stands more than 3 over the plane's; a cut when it stands more than 3 under.
Block: the largest step between two neighbouring px lines along 5 px of an upright edge, L*, over the plane's own."""
import json, sys, pathlib
import numpy as np, tifffile
from scipy import ndimage as nd
from paste import G, R, A, grown_core
def lab(c):
    v=c.astype(np.float32)/65535.; v=np.where(v<=.04045,v/12.92,((v+.055)/1.055)**2.4)
    v=nd.gaussian_filter(v,(.7,.7,0)) if BLUR else v
    X=v@np.array([[.4124,.2126,.0193],[.3576,.7152,.1192],[.1805,.0722,.9505]],np.float32)/np.array([.9505,1,1.089],np.float32)
    f=np.where(X>.008856,np.cbrt(X),7.787*X+16/116); return np.stack([116*f[...,1]-16,500*(f[...,0]-f[...,1]),200*(f[...,1]-f[...,2])],-1)
BLUR=True
if __name__=='__main__':
    n=sys.argv[1]; s=json.load(open('subjects.json'))[n]; p=np.load(G/'paste'/('%s.npz'%n)); x,y=p['x'],p['y']; g=grown_core(s)
    P={k:tifffile.memmap(str(G/'paste'/('%s-%s.tif'%(n,k)))) for k in ('plane','next','glow')}
    arms={'default':tifffile.memmap(s['dev']%'default'),'ring':tifffile.memmap(s['dev']%'ring')}
    b=pathlib.Path(s['dev']%'both')
    if b.exists(): arms['both']=tifffile.memmap(str(b))
    arms.update({'next plane (null)':P['next'],'false glow (must fail)':P['glow']})
    Z=((1,3),(4,6),(7,12)); rec={a:np.full((len(x),3,2),np.nan) for a in arms}; peak=np.zeros(len(x))
    for i,(X,Y) in enumerate(zip(x,y)):
        sl=np.s_[Y-R:Y+R+1,X-R:X+R+1]; gc=g[sl]; l,_=nd.label(gc,np.ones((3,3))); c=l[R-2:R+3,R-2:R+3].max()
        if not c: continue
        d0=nd.distance_transform_edt(~gc); d=nd.distance_transform_edt(l!=c); near=(d<=d0+1e-6)&(A<13.5)
        T=lab(P['plane'][sl][...,:3]); peak[i]=T[R-2:R+3,R-2:R+3,0].max()
        for a,m in arms.items():
            D=lab(m[sl][...,:3])-T
            for k,(lo,hi) in enumerate(Z):
                w=near&(d>=lo-.5)&(d<=hi+.5)
                if w.sum()>=8: rec[a][i,k]=D[w][:,0].mean(),np.hypot(*D[w].mean(0)[1:])
    np.savez(G/'paste'/('%s-seen.npz'%n),x=x,y=y,peak=peak,**{a.split(' ')[0]:r for a,r in rec.items()})
    print(n,'glints',int(np.isfinite(rec['ring'][:,0,0]).sum()))
    for a,r in rec.items():
        L=r[:,:,0]; mx,mn=np.nanmax(np.where(np.isfinite(L),L,-99),1),np.nanmin(np.where(np.isfinite(L),L,99),1); ok=mx>-99; N=ok.sum()
        print('  %-24s glow >3: %5.1f %%  >6: %5.1f %%  >10: %4.1f %% | cut >3: %5.1f %%  >6: %5.1f %% >10: %4.1f %% | mean dL by zone %s | median |dL| %s | colour >6: %4.1f %%'%(a,*(100*(mx[ok]>t).mean() for t in (3,6,10)),*(100*(mn[ok]<-t).mean() for t in (3,6,10)),
              np.nanmean(L,0).round(2),np.nanmedian(np.abs(L),0).round(2),100*np.nanmean(np.nanmax(np.where(np.isfinite(r[ok][:,:,1]),r[ok][:,:,1],0),1)>6)))
