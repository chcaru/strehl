import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
import numpy as np, json, cv2, tifffile, os, shutil
from base import mm, G, O
sys.path.insert(0,'C:/strehl-scratch/impl/wt/tb-review-outline/scripts'); from bench import cover; import bench; C=sys.modules['bench.cover']
from bench.outline import disc
T=G+'tb-outline/measured-2/'; J=json.load(open(T+'line-4-5.json')); n1=json.load(open(T+'line-3-butterfly-1.json'))['crumbs after']
r=np.random.default_rng(5); F={'butterfly':G+'tb4-trial-butterfly/v-velvet.tiff','scarab':G+'finals-2026-12-26/green-scarab-a2.tif','beetle':G+'finals-2026-12-26/sternocera-b-deep.tiff'}; todo=[]
for name,file,b,ground,skin in (('butterfly','',T+'butterfly.npy',6,2),('scarab','',T+'scarab-finished.npy',0,2),('beetle','',T+'beetle-finished.npy',0,2)):
    body=(np.load(b)>0).astype(np.uint8); H,W=body.shape
    if ground: r.permutation(n1)
    I=np.flatnonzero(cv2.erode(body,disc(45))); places=[]
    while len(places)<skin*2+(4 if not ground else 2):
        i=int(r.integers(len(I))); y,x=divmod(int(I[i]),W)
        if 200<x<W-200 and 200<y<H-200 and all(abs(x-q[0])+abs(y-q[1])>700 for q in places): places.append((x,y))
    todo+=[(name,x,y,int(r.integers(7,19))) for x,y in places[:skin]]; del I
    if ground:
        covered=[(q['x'],q['y']) for q in J['log'] if q['animal']==name]; free=places[skin:]; I=np.flatnonzero(cv2.dilate(body,disc(60))&(1-cv2.dilate(body,disc(40))))
        while len(free)<8:
            i=int(r.integers(len(I))); y,x=divmod(int(I[i]),W)
            if 200<x<W-200 and 200<y<H-200 and all(abs(x-q[0])>380 or abs(y-q[1])>380 for q in (*covered,*free)): free.append((x,y))
todo=[('scarab',3076,5345,12),('scarab',3047,4083,12),('beetle',2220,8588,11),('beetle',4054,2819,9)]; rr=np.random.default_rng(271227)
for nm in ('scarab','beetle'):
    I=np.flatnonzero(cv2.erode((np.load(T+nm+'-finished.npy')>0).astype(np.uint8),disc(45))); W=np.load(T+nm+'-finished.npy',mmap_mode='r').shape[1]
    for i in rr.integers(len(I),size=6): y,x=divmod(int(I[i]),W); todo.append((nm,x,y,int(rr.integers(7,19))))
    del I
extra=[]
F['beetle2']=G+'tb-finish2/out/remade/beetle.tif'; R=[]; out=O+'out/c/'; shutil.rmtree(out,ignore_errors=True); os.makedirs(out); S=350
def view(a,x,y): return (a[S-50:S+50,S-50:S+50]>>8).astype(np.uint8).repeat(3,0).repeat(3,1)
for k,(name,x,y,rad) in enumerate(todo+[e[1:] for e in extra]):
    a=np.asarray(mm(F[name])[y-S:y+S,x-S:x+S]); p=out+f'{k}.tif'; tifffile.imwrite(p,a,photometric='rgb'); row=[a]; f=[(S,S,rad)]; words=[f'{name} {x},{y} r{rad}']
    for how in ('call','forced','colour'):
        q=out+f'{k}-{how}.tif'; keep=(C.STRANGE,C.UNLIKE,C.TRIES)
        if how=='forced': C.STRANGE=C.UNLIKE=9; C.TRIES=1
        try:
            c=cover(p,f,out=q,why='by lot',kind='colour' if how=='colour' else 'skin'); b=tifffile.imread(q); d=np.any(a!=b,2); row.append(b); e=c.covers[0]
            words.append(f"{how} strange {e['strange']} unlike {e.get('unlike')} tried {e.get('tried')} changed {int(d.sum())} outside {int((d&(c.mask==0)).sum())}")
        except ValueError as w: row.append(np.zeros_like(a)); words.append(how+' REFUSED '+str(w)[:330]+f' [written: {os.path.exists(q)}]')
        C.STRANGE,C.UNLIKE,C.TRIES=keep
    print('\n   '.join(words)); v=np.hstack([np.pad(view(z,0,0),((2,2),(2,2),(0,0)),constant_values=120) for z in row])[...,::-1].copy(); cv2.putText(v,f'{name} {x},{y}',(5,16),0,.5,(255,255,255),1); cv2.circle(v,(152,152),int(rad*3+9),(255,255,255),1); R.append(v)
while len(R)%2: R.append(np.zeros_like(R[0]))
cv2.imwrite('s-c2.png',np.vstack([np.hstack(R[i:i+2]) for i in range(0,len(R),2)]))
