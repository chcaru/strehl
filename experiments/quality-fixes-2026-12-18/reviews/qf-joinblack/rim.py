"""Question 6. The two exposures at the rim: a shift, a blur or a level? The shorter exposure is held against the long one moved by (dx, dy), blurred by s px and scaled by k; only sites whose own sixteen hold the light.
    python -B rim.py"""
from mine import *
from scipy import ndimage, optimize
guard()
def far(P):
    clip=P.lay((P.each(lambda p,c: P.exp[0].top[np.floor(P.at[0][1][p]+.5).astype(int),np.floor(P.at[0][0][p]+.5).astype(int)])>=PIN)*1.)
    return ndimage.distance_transform_edt(clip[...,1]==0)
for f,k,_ in PLACES:
    P=Place(f,k); L,S=P.exp; (lx,ly),(sx,sy)=P.at
    d=far(P); t,m,l,s=[P.lay(v) for v in (P.today(),P.mend(),P.long,P.ratio*P.short_bare)]
    good=P.lay((P.sixteen_own<PIN)*1.)>0
    print(f,'ratio %.2f, shift of the short one against the long %.3f %.3f px, windows with a clip %d'%(P.ratio,np.median(sx-lx),np.median(sy-ly),(P.window>=PIN).sum()))
    print('   green by distance from a clipped photosite, only where the long green holds: sites, long, short (not floored, no steps), today, mend; short/long; middle of short/long')
    for lo,hi in ((.5,1.5),(1.5,2.5),(2.5,3.5),(3.5,4.5),(4.5,6),(6,9),(9,20)):
        q=(d>=lo)&(d<hi)&good[...,1]
        if q.sum()>30:
            a=[v[...,1][q] for v in (l,s,t,m)]
            print('   %4.1f to %4.1f px %5d: %7.0f %7.0f %7.0f %7.0f  %.3f  %.3f'%(lo,hi,q.sum(),*[v.mean() for v in a],a[1].mean()/a[0].mean(),np.median(a[1]/np.maximum(a[0],1))))
    # a fit per colour, sites within 6 px of a clip but whose window of 7 px round holds
    for c in range(3):
        h,w=L.top.shape
        yy,xx=np.mgrid[12:h-12,12:w-12].astype(float)
        dx0,dy0=np.median(sx-lx),np.median(sy-ly)
        ok=ndimage.maximum_filter(L.own[c],9)[12:h-12,12:w-12]<PIN
        dist=ndimage.distance_transform_edt(L.top<PIN)[12:h-12,12:w-12]
        at=ok&(dist<9)
        if at.sum()<200: print('   colour',c,'too few sites',at.sum()); continue
        X,Y=xx[at],yy[at]
        shortp=P.ratio*pull(S.put[c],X+dx0,Y+dy0); sd=np.sqrt(P.ratio**2*(READ2+GAIN*np.maximum(shortp,0)/P.ratio)+4)
        def model(p):
            blurred=ndimage.gaussian_filter(L.put[c],abs(p[2])) if abs(p[2])>1e-3 else L.put[c]
            return p[3]*pull(blurred,X+p[0],Y+p[1])
        r=lambda p:(shortp-model(p))/sd
        base=np.mean(r([0,0,0,1])**2)
        best=optimize.least_squares(r,[0,0,.3,1],diff_step=.02)
        k1=optimize.least_squares(lambda p:r([0,0,0,p[0]]),[1.]).x[0]
        sh=optimize.least_squares(lambda p:r([p[0],p[1],0,1]),[0,0.]).x
        print('   colour %d, %d photosites within 9 px of a clip: chi2 as it is %.2f; level alone %.3f gives %.2f; shift alone %+.3f %+.3f gives %.2f; all: shift %+.3f %+.3f blur %.2f level %.3f gives %.2f'%(c,at.sum(),base,k1,np.mean(r([0,0,0,k1])**2),*sh,np.mean(r([*sh,0,1])**2),*best.x,np.mean(best.fun**2)))
