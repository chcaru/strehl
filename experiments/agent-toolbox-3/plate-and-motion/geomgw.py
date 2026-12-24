"""Master pixel <-> plate pixel of the published weevil plate, checked by correlation; the depth map on the plate."""
import numpy as np, cv2, tifffile, json, sys
g=json.load(open('C:/strehl-scratch/impl/qf-plates/work/geom.json'))['glitter-weevil']
FW,FH=g['frame']
def master_to_plate(sign=1):
    # master (x,y) 9504x6336 -> rot90 ccw: (x',y')=(y, 9503-x) in 6336x9504 -> about the centre, turned
    a=np.radians(g['angle'])*sign; c,s=np.cos(a),np.sin(a); cx,cy=g['centre']
    R=np.array([[c,s],[-s,c]])           # plate offset = R * photo offset
    A=np.array([[0,1],[-1,0]]); t=np.array([0,9503.])
    L=R@A; T=R@(t-np.array([cx-.5,cy-.5]))+np.array([FW/2-.5,FH/2-.5])
    return np.c_[L,T]
if __name__=='__main__':
    p=tifffile.memmap('C:/strehl-scratch/impl/qf-plates/plates/glitter-weevil-plain-16bit.tif',mode='r')
    m=tifffile.memmap('C:/strehl-scratch/impl/restack/glitter-weevil/master.tiff',mode='r')
    lp=np.array(p[::8,::8,1]).astype('f4'); lm=np.sqrt(np.clip(np.array(m[::8,::8,1]),0,1))
    for s in (1,-1):
        M=master_to_plate(s); q=M.copy(); q[:,2]=(M[:,:2]@[0,0]+M[:,2])/8
        w=cv2.warpAffine(lm,q,(lp.shape[1],lp.shape[0])); print(s,np.corrcoef(w.ravel(),lp.ravel())[0,1])
