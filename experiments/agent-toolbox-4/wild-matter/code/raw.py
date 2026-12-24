from lib import *; from film import *
import rawpy, sys
def shot(k):
    with rawpy.imread(O+'shots/frame-%s.ARW'%k) as r: v=r.raw_image_visible.astype(np.float32).copy(); bl=r.black_level_per_channel; pat=r.raw_pattern.copy()
    v=v[20:20+6336,32:32+9504]; q=np.dstack([v[::2,::2],(v[::2,1::2]+v[1::2,::2])/2,v[1::2,1::2]])
    return np.rot90(q)
if __name__=='__main__':
    m=np.load(D+'master.npy',mmap_mode='r')
    for k in sys.argv[1:]:
        q=shot(k); print(k,'median',np.median(q[::16,::16],(0,1)),'max',q.max((0,1)),'p99.9',np.percentile(q[::4,::4],99.9,(0,1)))
        c=(q-512)*WB.astype(np.float32); s=max(np.percentile(c.max(-1)[::4,::4],99.5),30); n=c.max(-1,keepdims=True)
        t=np.maximum(c,0)/(n+1e-3)*(1-np.exp(-np.maximum(n,0)/s*1.5)); cv2.imwrite(O+'tmp/raw%s.png'%k,(enc(cv2.resize(t[:2400,:2000],None,fx=.5,fy=.5,interpolation=3))[...,::-1]*255).astype(np.uint8))
