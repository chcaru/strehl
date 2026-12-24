from an import *
sys.argv[1:] or sys.exit()
for k in sys.argv[1:]:
    M=inside(poly(k+'-keep')); dp=depth(M); suf='-k' if k=='p6' else ''
    for a,b in ((k+'-none'+suf,k+'-keep'+suf),(k+'-none-r'+suf,k+'-keep-r'+suf)):
        if not (O/(a+".tif")).exists() or not (O/(b+'.tif')).exists(): continue
        X,Y=rd(a),rd(b); D=(X!=Y).any(-1); print(k,b,'changed: outside the outline %d, inside %d of %d'%((D&~M).sum(),(D&M).sum(),M.sum()),flush=True)
    base=(rd(k+'-none-r'+suf),rd(k+'-keep-r'+suf)); D0=(base[0]!=base[1]).any(-1)
    if (O/(k+'-keep-p.tif')).exists():
        X,Y=rd(k+'-none-p'),rd(k+'-keep-p'); D=(X!=Y).any(-1); print('  plate, quarter turn: shape',X.shape,'changed',D.sum())
        # the same samples: the frame min -0.05,0.02 max 0.9,1.08 turned clockwise once
        x0,y0,x1,y1=[int(round(v)) for v in (-.05*W,.02*H,.9*W,1.08*H)]
        pad=np.zeros((y1-y0,x1-x0,3),np.uint16); sx,sy=slice(max(x0,0),min(x1,W)),slice(max(y0,0),min(y1,H)); pad[sy.start-y0:sy.stop-y0,sx.start-x0:sx.stop-x0]=base[1][sy,sx]
        for t in (-1,1):
            q=np.rot90(pad,t); print('   turned %d: finished picture equals the unframed one turned:'%t, q.shape==Y.shape and int((q!=Y).any(-1).sum()))
            if q.shape==Y.shape:
                pd=np.zeros(pad.shape[:2],bool); pd[sy.start-y0:sy.stop-y0,sx.start-x0:sx.stop-x0]=M[sy,sx]; print('   changed outside the turned outline',int((D&~np.rot90(pd,t)).sum()))
    if (O/(k+'-keep-t.tif')).exists():
        X,Y=rd(k+'-none-t') if (O/(k+'-none-t.tif')).exists() else rd(k+'-t-n'),rd(k+'-keep-t'); D=(X!=Y).any(-1); h,w=D.shape; print('  plate, 7 degrees: shape',D.shape,'changed',D.sum())
        c=np.array([(-.05+.9)/2*W,(.02+1.08)/2*H])
        for s in (-1,1):
            t=np.deg2rad(7*s); m=np.array([[np.cos(t),-np.sin(t)],[np.sin(t),np.cos(t)]]); A=np.c_[m,c-m@np.array([w/2,h/2])]   # output to source
            mm=cv2.warpAffine(M.astype(np.uint8),A,(w,h),flags=cv2.INTER_NEAREST|cv2.WARP_INVERSE_MAP); near=cv2.dilate(mm,np.ones((9,9),np.uint8))>0; print('   sign %+d: changed further than 4 px outside the outline %d'%(s,(D&~near).sum()))
