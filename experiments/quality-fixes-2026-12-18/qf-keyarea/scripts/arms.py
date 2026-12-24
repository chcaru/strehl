"""The build's full-size TIFFs, 16-bit sRGB: outside the outlines, inside them, the Black area, Relief's two arms, and how far a lasso may
stray over black ground.   python arms.py > log/arms.txt"""
import json, numpy as np, tifffile, cv2
O='G:/strehl-work/qf-keyarea/out/'
W,H=9504,6336
def rd(n): return tifffile.imread(O+n+'.tif')
def regs(case,choice=None):
    r=json.load(open('rec/new/%s.strehl-edits.json'%case)); k={a['region']:a['choice'] for a in json.load(open('rec/new/%s.strehl-key-areas.json'%case))['areas']}
    return [np.array(x['shape']['points'],np.float64)*[W,H] for x in r['regions'] if choice in (None,k[x['id']])]
def mask(P):
    m=np.zeros((H,W),np.uint8)
    for p in P: q=np.zeros_like(m); cv2.fillPoly(q,[np.round(p*256-128).astype(np.int32)],1,8,8); m|=q
    return m>0
def outside(D,P):      # changed pixels whose centre is outside the outline by exact distance
    ys,xs=np.nonzero(D&~mask(P))
    return sum(max(cv2.pointPolygonTest(np.float32(p).reshape(-1,1,2),(float(x)+.5,float(y)+.5),True) for p in P)<=0 for x,y in zip(xs,ys))
def depth(P):          # distance inside to the nearest outline that is not the photograph's border
    out=np.zeros((H,W),np.float32)
    for p in P:
        m=np.pad(mask([p]).astype(np.uint8),2,mode='edge'); out=np.maximum(out,cv2.distanceTransform(m,cv2.DIST_L2,5)[2:-2,2:-2])
    return out
for k,base in (('jav','jav'),('dfly','dfly'),('dflyg','dfly-seed')):
    none=rd(f'n-{k}-none'); zero=(none==0).all(-1)
    print('==',k,flush=True)
    today=rd(f'{k}-today'); print(' none equals the step 1 file:',np.array_equal(none,today)); del today
    keep=rd(f'n-{k}-keep'); P=regs(base+'-keep'); m=mask(P)
    print(' keep equals the second trial:',np.array_equal(keep,rd(f'{k}-e')))
    print(' keep: changed inside %d, outside %d; exact black in the area %.3f %% -> %.3f %%'%(((keep!=none).any(-1)&m).sum(),outside((keep!=none).any(-1),P),100*zero[m].mean(),100*(keep==0).all(-1)[m].mean()),flush=True)
    # Relief
    nr,kr,tr=rd(f'n-{k}-none-r'),rd(f'n-{k}-keep-r'),rd(f't2-{k}-keep-r')
    print(' Relief 1: field without the areas: outside changed',outside((kr!=nr).any(-1),P),'; field with them: outside changed',int(((tr!=nr).any(-1)&~m).sum()))
    back=m&(nr==0).all(-1)
    for name,s in (('returned skin',back),('the rest of the area',m&~back)):
        a,b=kr[s].astype(np.float32)/257,tr[s].astype(np.float32)/257; d=(b-a).mean(-1)
        print('  %s: %d px; mean code of 255 without %.2f, with %.2f; difference p1 %.2f p50 %.2f p99 %.2f, mean abs %.2f'%(name,s.sum(),a.mean(),b.mean(),*np.percentile(d,[1,50,99]),np.abs(d).mean()))
    d=np.abs(tr.astype(np.float32)-kr).mean(-1)*m/257; q=cv2.boxFilter(d,-1,(400,400)); y,x=np.unravel_index(q.argmax(),q.shape); print('  largest 400 px mean difference %.2f at x %d y %d'%(q.max(),x-200,y-200),flush=True)
    del nr,kr,tr,keep
    sl,bl=rd(f'n-{k}-sloppy'),rd(f'n-{k}-black'); Pk=regs(base+'-sloppy'); Pb=regs(base+'-black','black'); mk,mb=mask(Pk),mask(Pb)
    print(' sloppy: outside changed',outside((sl!=none).any(-1),Pk),'; black against sloppy: outside the Black outline changed',outside((bl!=sl).any(-1),Pb))
    db=depth(Pb); over=mb&mk; ord_=mb&~mk; spill=over&zero
    lit=lambda a,s:int((a!=0).any(-1)[s].sum())
    print('  Black area %d px, over the Keep area %d (of which ground, black under the key: %d)'%(mb.sum(),over.sum(),spill.sum()))
    print('  that ground not black: sloppy %d px, with Black %d px, all within %.1f px of the Black outline; deeper than 64 px: %d'%(lit(sl,spill),lit(bl,spill),db[spill&(bl!=0).any(-1)].max() if lit(bl,spill) else 0,lit(bl,spill&(db>64))))
    print('  Black over ordinary keyed ground: lit px without %d, with %d; brighter anywhere: %d'%(lit(none,ord_),lit(bl,ord_),int((bl>sl).any(-1)[mb].sum())))
    # stray: ground the key made black, inside a careless Keep
    dk=depth(Pk); g=mk&zero&(dk<80)
    if base!='jav': careful=mask(regs(base+'-keep'))
    else: careful=np.zeros((H,W),bool)
    g&=~cv2.dilate(careful.astype(np.uint8),np.ones((65,65),np.uint8)).astype(bool)
    v=sl.max(-1)
    print('  ground inside the careless Keep: by depth from the outline (px): share still exact black | median 16-bit | p99 as 8-bit | share at 8-bit 1 or more')
    first={}
    for lo,hi in ((0,1),(1,2),(2,3),(3,4),(4,6),(6,8),(8,12),(12,16),(16,24),(24,32),(32,48),(48,64),(64,80)):
        s=g&(dk>lo)&(dk<=hi); w=v[s].astype(np.float32)
        if len(w): print('   %2d-%2d: %7d px %6.2f %% | %5.0f | %5.2f | %6.2f %%'%(lo,hi,len(w),100*(w==0).mean(),np.median(w),np.percentile(w,99)/257,100*(np.round(w/257)>=1).mean()))
