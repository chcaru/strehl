"""python green.py NAME PART OF [lo hi] : the full green of every base plane of a four-shot stack, straight from the RAWs, no merge, no placement, no interpolation: each site is the mean of the two
members that saw it through green. Twice the DN above black, u16. Captures are only read; the restored RAW lives a moment in this lane's own folder. NAME's folder and index are private (m/ix-NAME.json, m/dir-NAME.txt)."""
import sys, os, json, subprocess, numpy as np, rawpy
G='G:/strehl-work/tb4-review-stars/'; EXE='G:/strehl-work/tb3-stack-space/strehl-raw-archive.exe'; H,W=6336,9504
n,part,of=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]); lo,hi=(int(sys.argv[4]),int(sys.argv[5])) if len(sys.argv)>5 else (0,10**9)
src=open(G+f'm/dir-{n}.txt').read().strip(); ix=[r for r in json.load(open(G+f'm/ix-{n}.json')) if r['tier']=='base']; tmp=G+f'tmp/raw-{n}-{part}/'; os.makedirs(tmp,exist_ok=True); os.makedirs(G+'g/'+n,exist_ok=True)
def raw(name):
    r=subprocess.run([EXE,'restore',f'{src}/{name}.straw','--output-dir',tmp],capture_output=True,text=True); assert r.returncode==0,r.stderr
    try:
        with rawpy.imread(tmp+name) as f: a=f.raw_image_visible.copy()
    finally: os.unlink(tmp+name)
    return a[20:20+H,32:32+W].astype(np.float32)-512
OFF=[(0,0),(-1,0),(-1,1),(0,1)]                                       # members against member 1, whole photosites (record A28)
def lay(m,o,s=1):                                                     # member's sample at y,x shows the scene point y+s*oy, x+s*ox
    g=np.full((H,W),np.nan,np.float32); g[0::2,1::2]=m[0::2,1::2]; g[1::2,0::2]=m[1::2,0::2]; return np.roll(g,(s*o[0],s*o[1]),(0,1))
if __name__=='__main__':
    P=sorted({r['plane'] for r in ix})
    for p in P[part::of]:
        f=G+f'g/{n}/{p:03d}.npy'
        if not lo<=p<=hi or os.path.exists(f): continue
        rs=[r for r in ix if r['plane']==p]; last=[r for r in rs if r['group']==rs[-1]['group']]; rs=sorted({r['member']:r for r in (last if len(last)==4 else rs)}.values(),key=lambda r:r['member']); assert len(rs)==4,(p,len(rs))
        L=[lay(raw(r['name']),o,-1) for r,o in zip(rs,OFF)]
        if p==P[len(P)//2]:                                            # the sign of the offsets, checked: the two greens of a site must agree
            M=[raw(r['name']) for r in rs]
            for s in (1,-1): q=np.stack([lay(m,o,s) for m,o in zip(M,OFF)])[:,8:-8:3,8:-8:3]; a=np.sort(q,0); print('sign',s,'greens a site',np.isfinite(q).sum(0).min(),np.isfinite(q).sum(0).max(),'median difference of the two',float(np.median(a[1]-a[0])),flush=True)
        q=np.zeros((H,W),np.float32); c=np.zeros((H,W),np.uint8)
        for g in L: ok=np.isfinite(g); q[ok]+=g[ok]; c+=ok
        assert (c[8:-8,8:-8]==2).all(); np.save(f,np.clip(np.rint(q),0,65535).astype(np.uint16)); print(n,p,rs[0]['focus'],flush=True)
