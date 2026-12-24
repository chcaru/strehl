"""Condition 1, fixed before the export exists. Inside the Keep areas, where the share is whole (deeper than 64 px, or against the
photograph's border): Relief from the picture with the key off (U) against Relief from the picture with the areas (T); W is Relief from
the keyed picture, the fault, and must MISS the same line on dfly, or the measure cannot see the fault.
LINE: mean |difference| under 0.1 stop on both photographs, and no shape of the key's patches in U's gain.   python cond1.py"""
import json, numpy as np, tifffile, cv2
from PIL import Image, ImageDraw, ImageFont
O='G:/strehl-work/qf-keyarea/out/'; H,W_=6336,9504; L=np.array([.2126,.7152,.0722],np.float32)
def lin(f):
    v=tifffile.imread(O+f+'.tif').astype(np.float32)/65535; v=np.where(v<=.04045,v/12.92,((v+.055)/1.055)**2.4); return v@L
def whole(case):
    m=np.zeros((H,W_),np.uint8)
    for r in json.load(open(f'rec/new/{case}.strehl-edits.json'))['regions']:
        cv2.fillPoly(m,[np.round(np.array(r['shape']['points'],float)*[W_,H]).astype(np.int32)],1)
    p=np.pad(m,1,mode='edge'); return cv2.distanceTransform(p,cv2.DIST_L2,5)[1:-1,1:-1]>66
s=lambda a:cv2.GaussianBlur(a,(0,0),3); ev=lambda a,b:np.log2(np.maximum(a,1e-9)/np.maximum(b,1e-9))
for k in ('jav','dfly'):
    a=whole(k+'-keep'); base=lin(f'n-{k}-keep'); U,T,G=(lin(n) for n in (f'n-{k}-unkeyed-r',f't2-{k}-keep-r',f'n-{k}-keep-r'))
    for floor in (0.0,2e-4):                       # 2e-4 linear is code 169 of 65535: under it a code is a large part of a stop
        ok=a&(base>floor)&(U>0)&(T>0)&(G>0)&(U<.98)&(T<.98)&(G<.98)
        for n,x in (('U key off',U),('W keyed',G)):
            d=ev(x,T)[ok]; q=np.abs(d); sm=np.abs(ev(s(x),s(T))[ok])
            print(f'{k} light>{floor}: {ok.sum()} px ({100*ok.sum()/a.sum():.1f} % of the whole-share area) {n} against T: mean {d.mean():+.4f} mean|d| {q.mean():.4f} p99 {np.percentile(q,99):.3f} worst {q.max():.3f}; over 3 px blur mean {sm.mean():.4f} worst {sm.max():.3f} stops')
    z=(tifffile.imread(O+f'n-{k}-none.tif')==0).all(-1).astype(np.uint8)
    d=cv2.distanceTransform(z,cv2.DIST_L2,5)-cv2.distanceTransform(1-z,cv2.DIST_L2,5); b=s(base)
    print(k,'gain in stops by distance into a patch of today (U, T, W):')
    for lo in range(-48,56,8):
        q=a&(d>lo)&(d<=lo+8)&(b>2e-4)
        if q.sum()>500: print('  %4d %8d px'%(lo,q.sum()),*('%.3f'%np.median(ev(s(x),b)[q]) for x in (U,T,G)))
    if k=='dfly':
        x,y,n=7928,1152,400; c=np.s_[y:y+n,x:x+n]; g=[ev(s(v),b)[c] for v in (G,T,U)]; lo,hi=np.percentile(np.stack(g),[1,99])
        shown=lambda v:Image.fromarray((np.clip(v[c]*4,0,1)**(1/2.2)*255).astype(np.uint8)).convert('RGB')
        grey=lambda v:Image.fromarray(np.clip((v-lo)/(hi-lo)*255,0,255).astype(np.uint8)).convert('RGB')
        im=Image.new('RGB',(4*406,850),(40,40,40)); dr=ImageDraw.Draw(im); f=ImageFont.load_default(13)
        top=(('Areas, no Relief, +2 stops',shown(base)),('Relief: keyed field (fault)',shown(G)),('Relief: field with the areas',shown(T)),('Relief: key off',shown(U)))
        bot=(('Today exact black (black)',Image.fromarray(((1-z[c])*255).astype(np.uint8)).convert('RGB')),*zip(('Gain: keyed field','Gain: field with the areas','Gain: key off'),map(grey,g)))
        for r,row in enumerate((top,bot)):
            for i,(l,p) in enumerate(row): im.paste(p,(i*406,22+r*425)); dr.text((i*406+4,3+r*425),l,(230,230,230),font=f)
        im.save('pic/cond1.png'); print('gain panels %.2f to %.2f stops; dfly x %d y %d, %d px'%(lo,hi,x,y,n))
