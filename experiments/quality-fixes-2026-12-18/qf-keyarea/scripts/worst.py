"""The worst place of condition 1 on dfly, native 400 px, sRGB as exported and lifted 3 stops: T (field with the areas), U (key off), and
their difference in stops with the distance to the nearest outline."""
import numpy as np, tifffile, cv2, json
exec(open('cond1.py').read().split("for k in ('jav'")[0]); n=400; x,y=4687-200,1003-200; c=np.s_[y:y+n,x:x+n]
rd=lambda f:tifffile.memmap(O+f+'.tif',mode='r')[c]
m=np.zeros((H,W_),np.uint8)
for r in json.load(open('rec/new/dfly-keep.strehl-edits.json'))['regions']: cv2.fillPoly(m,[np.round(np.array(r['shape']['points'],float)*[W_,H]).astype(np.int32)],1)
d=cv2.distanceTransform(np.pad(m,1,mode='edge'),cv2.DIST_L2,5)[1:-1,1:-1]; print('depth inside the outline at the worst place %.0f px'%d[1003,4687])
srgb=lambda v:np.where(v<=.0031308,12.92*v,1.055*np.maximum(v,1e-9)**(1/2.4)-.055)
def crop(f,st):
    v=rd(f)/65535.; v=np.where(v<=.04045,v/12.92,((v+.055)/1.055)**2.4); return Image.fromarray((srgb(np.clip(v*2**st,0,1))*255+.5).astype(np.uint8))
T,U,K=(lin(f)[c] for f in ('t2-dfly-keep-r','n-dfly-unkeyed-r','n-dfly-keep')); e=ev(U,T); w=d[c]>66
yy,xx=np.unravel_index(np.where(w,-np.abs(ev(s(U),s(T))),0).argmin(),e.shape); print('worst here x %d y %d'%(x+xx,y+yy),'light without Relief %.4f, T %.4f, U %.4f'%(K[yy,xx],T[yy,xx],U[yy,xx]))
g8=lambda f:rd(f)[max(0,yy-2):yy+3,max(0,xx-2):xx+3].reshape(-1,3).mean(0)/257; print('mean code of 255 there T',g8('t2-dfly-keep-r').round(1),'U',g8('n-dfly-unkeyed-r').round(1),'no Relief',g8('n-dfly-keep').round(1),'keyed, no area',g8('n-dfly-none').round(1))
im=Image.new('RGB',(3*406,850),(40,40,40)); dr=ImageDraw.Draw(im); f=ImageFont.load_default(13)
dv=Image.fromarray(np.clip(128+e*255,0,255).astype(np.uint8)).convert('RGB')
P=[('Field with the areas, as exported',crop('t2-dfly-keep-r',0)),('Key off, as exported',crop('n-dfly-unkeyed-r',0)),('Key off minus areas: black -0.5, white +0.5 stop',dv),('Field with the areas, +3 stops',crop('t2-dfly-keep-r',3)),('Key off, +3 stops',crop('n-dfly-unkeyed-r',3)),('No Relief, +3 stops',crop('n-dfly-keep',3))]
for i,(l,p) in enumerate(P): im.paste(p,(i%3*406,22+i//3*425)); dr.text((i%3*406+4,3+i//3*425),l,(230,230,230),font=f)
im.save('pic/worst.png'); print('origin',x,y)
