"""Black over a spill: exact distance of the pixels that are not black; steps across the seams.   python black.py"""
import json, numpy as np, tifffile, cv2
O='G:/strehl-work/qf-keyarea/out/'; W,H=9504,6336
for k,base in (('jav','jav'),('dfly','dfly'),('dflyg','dfly-seed')):
    r=json.load(open(f'rec/new/{base}-black.strehl-edits.json'))['regions']; P=[np.array(x['shape']['points'],float)*[W,H] for x in r]
    N,S,B=(tifffile.imread(O+f'n-{k}-{c}.tif') for c in ('none','sloppy','black'))
    b=P[-1]; m=np.zeros((H,W),np.uint8); cv2.fillPoly(m,[np.round(b*256-128).astype(np.int32)],1,8,8); m=m>0
    ys,xs=np.nonzero(m&(N==0).all(-1)&(B!=0).any(-1))
    c=np.float32(b).reshape(-1,1,2); d=np.array([cv2.pointPolygonTest(c,(float(x)+.5,float(y)+.5),True) for x,y in zip(xs,ys)])
    print(k,'ground in the Black area still lit: %d px, deepest %.2f px inside its outline'%(len(d),d.max()))
    e=cv2.morphologyEx(m.astype(np.uint8),cv2.MORPH_GRADIENT,np.ones((3,3),np.uint8))>0
    for n,a in (('careless Keep alone',S),('with Black over it',B)):
        g=np.maximum(np.abs(np.diff(a.astype(np.int32),axis=1,append=a[:,-1:].astype(np.int32))).max(-1),np.abs(np.diff(a.astype(np.int32),axis=0,append=a[-1:].astype(np.int32))).max(-1))
        z=e&(N==0).all(-1); print('   step between neighbours along the Black outline, over ground: median %d p99 %d max %d of 65535 (%s)'%(*np.percentile(g[z],[50,99]),g[z].max(),n))
