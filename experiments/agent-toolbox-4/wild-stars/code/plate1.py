"""python plate1.py : the plate 'a beetle measures the lens'"""
from lensmean import *; from tone import *; from PIL import Image, ImageDraw, ImageFont
Ft=lambda s:ImageFont.truetype('C:/Windows/Fonts/bahnschrift.ttf',s); white,grey,amber,blue=(232,232,226),(150,150,146),(236,172,60),(120,186,255)
im=Image.new('RGB',(2400,3300),(0,0,0)); d=ImageDraw.Draw(im); T=lambda x,y,s,z=28,c=grey,a='la':d.text((x,y),s,font=Ft(z),fill=c,anchor=a)
T(48,36,'Two beetles measure the lens',60,white); T(48,112,'A glint far from focus draws a picture of the lens. Dozens of them, each followed through its planes, give the lens itself.',30)
y=190
PICK=dict(scarab=None,beetle=None)
HELD=(('none','the plain merge','42 % of the light within 1.5 px|lopsided by 11 %'),('engine','the restoration of today','43 %|lopsided by 12 %'),('round','sharpened, lens taken as perfect','49 %|lopsided by 13 %'),('measured','sharpened with the measured lens','58 %|lopsided by 0 %, give or take 1'))
NOTE=('Captured: the frames marked so, and the plain merge. Computed: everything in amber and the wave maps. The lens was measured without a test chart, in one place of each picture',
 '(2,000 px square). A glint cannot tell whether a small stretch common to all glints is the lens or the animal: it is left out, and would lower each ratio by 0.01.')
res={}
for n,ap in (('scarab','f/5.6, green scarab'),('beetle','f/8, black jewel beetle')):
    f=np.load(f'../m/gpu-{n}-g-fit.npz'); F,D,js=f['F'],f['D'],f['js']; W,fc,c,cf,R,L=mean(f'{n}-g'); per=R['all'][1]; sz=R['all'][0]['size'].numpy(); i=int(PICK[n]) if PICK[n] is not None else int(np.argsort(per+20*sz)[0]); print(n,'star',i,per[i],sz[i])
    K=len(js); idx=np.linspace(0,K-1,11).round().astype(int); s=(2400-96-130)//11
    T(48,y,ap,34,white); T(2352,y+6,'planes from best focus; each frame lit to its own brightest point',24,grey,'ra'); y+=50
    from lens import psf; q0=R['all'][0]; one={k:q0[k][i:i+1] for k in ('xy','f','as','am','size')}; cf_=torch.nn.functional.pad(torch.tensor(L['field'][i],dtype=torch.float32)@q0['cf'].T,(2,8)); I=psf(float(q0['fc'])*L['fc0'],float(q0['c'])*L['c0'],q0['W']+cf_,one,torch.tensor(js,dtype=torch.float32))[0].numpy(); hh=D.shape[-1]//2; I=I[:,32-hh:33+hh,32-hh:33+hh]
    for row,X in (('captured',D),('computed',None)):
        T(48,y+s//2-14,row,26,amber if row=='computed' else white)
        for q,k in enumerate(idx):
            p=X[i,k] if X is not None else I[k]; r=p.shape[0]//2-3; p=p[p.shape[0]//2-r:p.shape[0]//2+r+1,p.shape[0]//2-r:p.shape[0]//2+r+1]; ref=D[i,k] if X is not None else I[k]; lo=np.percentile(ref,8)*.9 if X is not None else 0; p=np.rot90(np.clip((p-lo)/(ref.max()-lo),0,1)**.55); p=cv2.resize(p.astype(np.float32),(s-6,s-6),interpolation=cv2.INTER_CUBIC); im.paste(Image.fromarray(u8(p)).convert('RGB'),(178+q*s,y))
            if row=='captured': T(178+q*s+8,y+4,('%+d'%js[k] if js[k] else '0'),22,grey)
        y+=s
    y+=26; res[n]=(W,fc,c)
# wavefronts
T(48,y,'The lens, as measured: how far the wave is from perfect, across the iris',34,white); y+=54; s=520
def col(v,lim):                                        # amber late, blue early, grey between
    t=np.clip(v/lim,-1,1)[...,None]; g=np.array([58,58,60.]); a=np.array([246,176,64.]); b=np.array([96,168,250.]); return np.where(t>0,g+(a-g)*t,g+(b-g)*-t)
x=48
for n,ap in (('scarab','f/5.6'),('beetle','f/8')):
    W,fc,c=res[n]; Wm=W.mean(0); w,m=zmap(Wm,s); nm=w*535; rgb=np.where(m[...,None],col(np.nan_to_num(nm),160),0); lines=np.zeros_like(m)
    for l in np.arange(-300,301,40):
        z=np.nan_to_num(nm,nan=0)>l; e=(z^np.roll(z,1,0))|(z^np.roll(z,1,1)); lines|=e&m&np.roll(m,3,0)&np.roll(m,-3,0)&np.roll(m,3,1)&np.roll(m,-3,1)
    rgb=np.where(lines[...,None],rgb*.45,rgb); im.paste(Image.fromarray(np.rot90(rgb).astype(np.uint8)),(x,y))
    Ss=[S(v) for v in W]; tx=x+s+28; T(tx,y+8,ap,34,white); T(tx,y+60,'%.2f'%np.median(Ss),104,white); T(tx,y+176,'Strehl ratio',28); T(tx,y+212,'± %.2f (six groups'%max(np.std(Ss),.01),26); T(tx,y+244,'of ten glints)',26)
    rms=lambda i:np.sqrt((Wm[list(i)]**2).sum())*535
    for q,(nme,i) in enumerate((('coma',(2,3)),('trefoil',(4,5)),('spherical',(6,11)))): T(tx,y+310+q*36,nme,26); T(tx+300,y+310+q*36,'%.0f nm'%rms(i),26,white,'ra')
    T(tx,y+438,'contour 40 nm',24); T(tx,y+470,'drawn from the fit',24); x+=1160
y+=s+40
# held out
h=np.load('../m/scarab-held.npz'); T(48,y,'What it is good for: %d other glints of the scarab, never used above, their middle picture'%len(h['S']),34,white); y+=54; s=430; cap=HELD
for q,(k,a,b) in enumerate(cap):
    p=h[k]; p=np.rot90(np.clip(p/p.max(),0,1)**.5)[2:-2,2:-2]; im.paste(Image.fromarray(u8(cv2.resize(p.astype(np.float32),(s,s),interpolation=cv2.INTER_NEAREST))).convert('RGB'),(48+q*(s+36),y)); T(48+q*(s+36),y+s+12,a,28,white); 
    for j,l in enumerate(b.split('|')): T(48+q*(s+36),y+s+48+j*32,l,25)
y+=s+190
for t in NOTE: T(48,y,t,26); y+=36
im=im.crop((0,0,2400,y+24)); im.save('../out/lens-from-beetles-2400.jpg',quality=93); print(im.size)
