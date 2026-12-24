"""Seams made by the areas: steps between neighbours (light, 3 px mean) that neither the picture without the areas nor the one with
the key off has. The worst 400 px windows, native, plain and lifted 3 stops."""
from an import *
from PIL import Image,ImageDraw,ImageFont
L=np.array([.2126,.7152,.0722],np.float32)
def lin(v): v=v.astype(np.float32)/65535; return np.where(v<=.04045,v/12.92,((v+.055)/1.055)**2.4)
def enc(v): v=np.clip(v,0,1); return np.where(v<=.0031308,12.92*v,1.055*np.maximum(v,1e-9)**(1/2.4)-.055)
def shown(v,st): return Image.fromarray((enc(lin(v)*2**st)*255+.5).astype(np.uint8))
def sheet(name,rows,z=1):
    n=max(len(r) for r in rows); w,h=rows[0][0][1].size; im=Image.new('RGB',((w+6)*n,(h+24)*len(rows)),(40,40,40)); dr=ImageDraw.Draw(im); f=ImageFont.load_default(13)
    for j,row in enumerate(rows):
        for i,(l,p) in enumerate(row): im.paste(p.convert('RGB'),(i*(w+6),22+j*(h+24))); dr.text((i*(w+6)+4,3+j*(h+24)),l,(230,230,230),font=f)
    im.save('pic/'+name)
def light(v):
    o=np.empty(v.shape[:2],np.float32)
    for y in range(0,v.shape[0],256): o[y:y+256]=lin(v[y:y+256])@L
    return o
def code(v,st=3):
    o=cv2.blur(light(v),(3,3))
    for y in range(0,o.shape[0],256): o[y:y+256]=enc(o[y:y+256]*2**st)*255
    return o
def _unused(v,st=3): return 0      # what the eye gets at +3 stops, 8 bit codes
def grad(c): return np.maximum(np.abs(np.diff(c,axis=1,append=c[:,-1:])),np.abs(np.diff(c,axis=0,append=c[-1:])))
if __name__=='__main__':
    for k,cases in [(a,tuple(b.split(','))) for a,b in (x.split(':') for x in sys.argv[1:])]:
        s='-k' if k=='p6' else ''; N,F=rd(k+'-none-r'+s),rd(k+'-off-r'); gN,gF=grad(code(N)),grad(code(F))
        for c in cases:
            K=rd(k+'-'+c+s); M=inside(poly(k+'-'+c)); own=np.zeros_like(M)
            for p in poly(k+'-'+c): d=depth(inside([p])); own|=(d>0)&(d<=70)
            own|=(cv2.dilate(M.astype(np.uint8),np.ones((7,7),np.uint8))>0)&~M
            x=np.where(own,grad(code(K))-np.maximum(gN,gF),0); print(k,c,'edge pixels %d; extra step at +3 stops, codes of 255: p99 %.2f p99.99 %.2f max %.2f'%(own.sum(),np.percentile(x[own],99),np.percentile(x[own],99.99),x.max()),flush=True)
            q=cv2.boxFilter(np.maximum(x-1.5,0),-1,(41,41)); rows=[]
            for i in range(3):
                y0,x0=np.unravel_index(q.argmax(),q.shape); q[max(0,y0-400):y0+400,max(0,x0-400):x0+400]=0; a=int(np.clip(y0-200,0,H-400)); b=int(np.clip(x0-200,0,W-400)); w=np.s_[a:a+400,b:b+400]
                print('   window x %d y %d, largest extra step %.1f'%(b,a,x[w].max()))
                rows.append([('no area +3, x %d y %d'%(b,a),shown(N[w],3)),('areas +3',shown(K[w],3)),('key off +3',shown(F[w],3)),('areas, as exported',shown(K[w],0))])
            sheet('seam-%s-%s.png'%(k,c),rows)
