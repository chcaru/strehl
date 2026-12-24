"""The second Relief field at full size: outside the outlines, inside against the good arm and the picture with the key off, no area
and no Relief against the first build, and the border and Black-over-Keep crops.   python arms6.py > log/arms6.txt"""
import numpy as np, tifffile, cv2, json
src=open('arms.py').read(); exec(src[:src.index('for k,base in')])
from PIL import Image, ImageDraw, ImageFont
L=np.array([.2126,.7152,.0722],np.float32)
def lin(v): v=v.astype(np.float32)/65535; return np.where(v<=.04045,v/12.92,((v+.055)/1.055)**2.4)
s=lambda a:cv2.GaussianBlur(a,(0,0),3); ev=lambda a,b:np.log2(np.maximum(a,1e-9)/np.maximum(b,1e-9))
def shown(v,st): v=np.clip(lin(v)*2**st,0,1); return Image.fromarray((np.where(v<=.0031308,12.92*v,1.055*np.maximum(v,1e-9)**(1/2.4)-.055)*255+.5).astype(np.uint8))
def sheet(name,rows):
    im=Image.new('RGB',(406*len(rows[0]),425*len(rows)),(40,40,40)); dr=ImageDraw.Draw(im); f=ImageFont.load_default(13)
    for j,row in enumerate(rows):
        for i,(l,p) in enumerate(row): im.paste(p.convert('RGB'),(i*406,22+j*425)); dr.text((i*406+4,3+j*425),l,(230,230,230),font=f)
    im.save('pic/'+name)
for k,base in (('jav','jav'),('dfly','dfly'),('dflyg','dfly-seed')):
    print('==',k,flush=True); P=regs(base+'-keep')
    for c in ('none','keep','none-r'):
        if k!='dflyg' or c=='none-r': print('  %s equals the first build: %s'%(c,np.array_equal(rd(f'm-{k}-{c}'),rd(f'n-{k}-{c}'))),flush=True)
    N,K,T=rd(f'm-{k}-none-r'),rd(f'm-{k}-keep-r'),rd(f't2-{k}-keep-r'); D=(N!=K).any(-1)
    print('  Relief 1 with Adaptive on: pixels changed outside the outline %d, inside %d'%(outside(D,P),(D&mask(P)).sum()),flush=True)
    dp=depth(P); a=dp>66; k_,t_=lin(K)@L,lin(T)@L; ok=a&(k_>0)&(t_>0)&(k_<.98)&(t_<.98)
    d=np.abs(ev(k_,t_)[ok]); print('  inside, against the field with the areas: mean |d| %.4f p99 %.3f worst %.3f stops'%(d.mean(),np.percentile(d,99),d.max()))
    U=rd('n-%s-unkeyed-r'%('dfly' if k=='dflyg' else k)); u=np.abs(K.astype(np.int32)-U)[a]; print('  inside, against the picture with the key off: largest difference %d of 65535, mean %.3f'%(u.max(),u.mean()),flush=True)
    if k=='dflyg': continue
    S,B=rd(f'm-{k}-sloppy-r'),rd(f'm-{k}-black-r'); Pb=regs(base+'-black','black'); print('  Black with Relief: changed outside the Black outline %d; brighter pixels inside it %d'%(outside((S!=B).any(-1),Pb),(B>S).any(-1).sum()))
    if k=='dfly':
        # the Keep edge: the 400 px window centred on the outline over the most returned skin where both sides are lit; as fixed: most
        # mean light just inside times just outside, no choice by eye
        lit=(k_>2e-4).astype(np.float32); e=((dp>0)&(dp<=64)).astype(np.float32); o=((dp==0)&(cv2.dilate((dp>0).astype(np.uint8),np.ones((129,129),np.uint8))>0)).astype(np.float32)
        q=cv2.boxFilter(e*lit,-1,(400,400))*cv2.boxFilter(o*lit,-1,(400,400)); q[:200]=0;q[-200:]=0;q[:,:200]=0;q[:,-200:]=0
        y,x=np.unravel_index(q.argmax(),q.shape); x-=200;y-=200; w=np.s_[y:y+400,x:x+400]; print('  border crop x %d y %d'%(x,y))
        O1=rd('n-dfly-keep-r'); g=lambda A:Image.fromarray(np.clip(128+ev(s(lin(A)@L),s(lin(rd('m-dfly-keep'))@L))[w]*85,0,255).astype(np.uint8)); sh=Image.fromarray((np.clip(dp[w]/64,0,1)*255).astype(np.uint8))
        sheet('border.png',[[('No area, Relief 1, +3 stops',shown(N[w],3)),('Area, second field, +3 stops',shown(K[w],3)),('Area, keyed field only, +3 stops',shown(O1[w],3))],
            [('Depth in the area (white: 64 px or more)',sh),('Relief gain, second field: grey 0, +-1.5 stops',g(K)),('Relief gain, keyed field',g(O1))]])
        # gain's step across the outline, by depth, median over the lit pixels
        gk=ev(k_,lin(rd('m-dfly-keep'))@L); dout=cv2.distanceTransform((dp==0).astype(np.uint8),cv2.DIST_L2,5); sd=np.where(dp>0,dp,-dout); yy=np.abs(ev(s(k_),s(lin(rd('m-dfly-keep'))@L)))
        for lo in range(-32,96,8): z=(sd>lo)&(sd<=lo+8)&(k_>2e-4)&(k_<.2); print('   depth %4d: %7d px, median gain %+.3f stop'%(lo,z.sum(),np.median(gk[z])))
        mb=depth(Pb); j=((mb>0)&(mb<64)&(depth(regs(base+'-black','keep'))>64)).astype(np.float32); q=cv2.boxFilter(j*(S.max(-1)>300),-1,(400,400)); q[:200]=0;q[-200:]=0;q[:,:200]=0;q[:,-200:]=0
        y,x=np.unravel_index(q.argmax(),q.shape); x-=200;y-=200; w=np.s_[y:y+400,x:x+400]; print('  Black meets Keep: x %d y %d'%(x,y))
        sheet('black-keep.png',[[('Keep alone, Relief 1, +3 stops',shown(S[w],3)),('Black over it, Relief 1, +3 stops',shown(B[w],3)),('Black over it, as exported',shown(B[w],0))]])
