"""5. O by this review: whole renders of its own made stack (coloured glints, 12 planes, twice exposed; made2.py, seed 4) by main's program and by round 4's, unset and `on` against round 3's program; card and processor. Light, picture and depth by value; the picture's file taken apart tag by tag. Must fail: `bounded`, `room`, and one value changed by its last bit.
    python -B made5.py <main> <round 3> <round 4>"""
import sys; sys.path.insert(0,r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
sys.path[:0]=['G:/strehl-work/qf-review-joinblack/r2']
import numpy as np, tifffile, hashlib, json
import made2, madestack as M
main,r3,r4=sys.argv[1:4]; PIC={}
def tags(p):
    with tifffile.TiffFile(p) as t: g=t.pages[0]; return {x.name:(x.value if not isinstance(x.value,(bytes,np.ndarray)) else hashlib.sha256(bytes(x.value)).hexdigest()[:10]) for x in g.tags.values()},g.asarray(),p.stat().st_size,p.read_bytes()
def render(prog,d,fold,**sw):
    for again in range(4):
        [p.unlink() for p in [*d.glob('photo*'),*d.glob('master.tiff')]]
        code,said=M.call(prog,['stack',str(d/'made'),'--merge','pyramid','--srgb','--out',str(d/'photo.tiff'),'--linear-master',str(d/'master.tiff')],d,STREHL_GPU_FOLD=fold,STREHL_DEPTH_MAP='on',STREHL_DECODE_THREADS='4',STREHL_READ_AHEAD_MB='2048',STREHL_PYRAMID_WORKERS='2',**sw)
        if code and 'was not re-mapped' in said: print('  (upload buffer; once more)'); continue
        if code: raise SystemExit(said[-1800:])
        break
    assert ('gpu fold        : ON' in said)==(fold!='off'); dep=[tifffile.imread(p) for p in d.glob('photo.depth.tif')]; assert dep
    return tags(d/'photo.tiff'),tags(d/'master.tiff'),dep[0]
def compare(word,a,b):
    say=[]
    for name,p,q in (('picture',a[0],b[0]),('light',a[1],b[1])):
        t=[k for k in sorted(set(p[0])|set(q[0])) if p[0].get(k)!=q[0].get(k)]; say.append('%s: %d of %d values apart, files %s, sizes %d %d, tags apart %s'%(name,(p[1]!=q[1]).sum(),p[1].size,'EQUAL' if p[3]==q[3] else 'different',p[2],q[2],{k:(str(p[0].get(k))[:90],str(q[0].get(k))[:90]) for k in t}))
    say.append('depth: %d values apart'%(a[2]!=b[2]).sum()); print(word,'|',' | '.join(say),flush=True)
from lib5 import Card
s=made2.make('glints',4,12)
with Card('made stack, off against main'):
    made2.ready(r4,s)
    for f in ('off','on'):
        w='processor' if f=='off' else 'card'; g={(p,k):render({'main':main,'r3':r3,'r4':r4}[p],s,f,**({} if k=='unset' else {'STREHL_PYRAMID_ONE_EXPOSURE':k})) for p,k in (('main','unset'),('r4','unset'),('r3','on'),('r4','on'),('r4','bounded'),('r4','room'),('r4','off'))}; PIC[f]=g
        compare(w+' unset, main and round 4',g['main','unset'],g['r4','unset']); compare(w+' off said, against unset',g['r4','off'],g['r4','unset']); compare(w+' on, round 3 and round 4',g['r3','on'],g['r4','on'])
        for k in ('bounded','room','on'): compare(w+' MUST FAIL: %s against unset'%k,g['r4',k],g['r4','unset'])
        x=g['r4','unset'][1][1].copy(); x.ravel()[12345]=np.nextafter(x.ravel()[12345],np.inf,dtype=x.dtype) if x.dtype.kind=='f' else x.ravel()[12345]^1; print(w,'MUST FAIL: one value by one bit:',(x!=g['main','unset'][1][1]).sum())
for k in ('unset','on','bounded','room'): a,b=PIC['off']['r4',k][1][1].astype('f8'),PIC['on']['r4',k][1][1].astype('f8'); print('card against processor,',k,(a!=b).sum(),'values, most',abs(a-b).max(),'of',a.max())
