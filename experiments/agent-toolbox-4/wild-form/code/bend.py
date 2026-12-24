"""A bend known only to the key: the jewel beetle warped by chance (waves and a taper, not splines), to be read again by eye"""
import sys; sys.path.insert(0,'G:/strehl-work/tb4-wild-form/code')
from form import *; import json,secrets
PA,ix=trunk(CY); fa,ga,La=frame(PA,ix,CY)
def back(k):                                   # place in the bent picture -> place in the captured one, in body units
    w=np.array(k['waves'])
    def g(Y):
        x,y=Y[:,0],Y[:,1]-.45; X=np.stack([x*k['wide']*(1+k['taper']*y+k['belly']*y*y),y*k['long']],1)
        for kx,ky,ph,ax,ay in w: s=np.sin(kx*x+ky*y+ph); X=X+np.outer(s,[ax,ay])
        return X+[0,.45]
    return g
def forth(k):
    g=back(k)
    def T(X):
        Y=X.copy()
        for _ in range(60):
            J=jac(g,Y); Y=Y-np.linalg.solve(J,(g(Y)-X)[...,None])[...,0]
        return Y
    return T
if __name__=='__main__':
    X=np.stack(np.meshgrid(np.linspace(-.42,.42,43),np.linspace(-.25,1.2,73)),-1).reshape(-1,2)
    while 1:
        r=np.random.default_rng(secrets.randbits(64)); a=r.uniform(0,2*np.pi,5); q=2*np.pi/r.uniform(.8,2.2,5)
        k=dict(wide=r.uniform(.72,1.35),long=r.uniform(.9,1.1),taper=r.uniform(-.5,.5),belly=r.uniform(-.8,.8),waves=np.stack([q*np.cos(a),q*np.sin(a),r.uniform(0,6.28,5),*r.normal(0,.018,(2,5))],1).tolist())
        d=np.linalg.det(jac(back(k),X))
        if d.min()<.35 or d.max()>2.5: continue
        b=forth(k)(fa(PA)); s=procrustes(b,fa(PA))[1]
        if .04<s<.09: break
    json.dump(k,open('key-warp.json','w'))
    W,H=7000,8800; s=4; o=np.stack(np.meshgrid(np.arange(0,W+s,s,float),np.arange(0,H+s,s,float)),-1); sh=o.shape[:2]
    Y=(o.reshape(-1,2)-[3500,1500])/6200; m=ga(back(k)(Y)).reshape(*sh,2).astype('f4')
    import cv2; m=np.dstack([cv2.warpAffine(m[...,i],np.array([[1/s,0,0],[0,1/s,0]]),(W,H),flags=cv2.INTER_LINEAR|cv2.WARP_INVERSE_MAP) for i in (0,1)])
    a=np.load('G:/strehl-work/tb4-invent-agent/cy.npy'); np.save('bent.npy',cv2.remap(a,m[...,0],m[...,1],cv2.INTER_CUBIC,borderMode=cv2.BORDER_CONSTANT))
