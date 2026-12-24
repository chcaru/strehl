"""Print the mirror with a mirror: three plates for one sheet. FOIL (silver, one bit, laid down first), INK (transparent colour over foil and paper),
and nothing else. A4 upright at 600 ppi. foil.py writes the plates, the PDF with a real spot colour, and checks them."""
import numpy as np, cv2, zlib
cv2.setNumThreads(4); M='G:/strehl-work/tb4-invent-physics/m/'; O='G:/strehl-work/tb4-wild-matter/'
PW,PH=4960,7016; PPI=600; CELL=4                      # smallest metal dot: 4 px = 0.17 mm
ss=lambda x,a,b:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
def load(n):
    a=np.load(M+n+'.npy',mmap_mode='r')[500:9000,60:6276]; s=min((PW-300)/a.shape[1],(PH-700)/a.shape[0]); w,h=int(a.shape[1]*s),int(a.shape[0]*s)
    r=np.zeros((h,w,3),np.float32)
    for i in range(3): r[...,i]=cv2.resize(np.ascontiguousarray(a[...,i]),(w,h),interpolation=cv2.INTER_AREA)
    p=np.zeros((PH,PW,3),np.float32); y,x=(PH-h)//2-60,(PW-w)//2; p[y:y+h,x:x+w]=r; return p
def tone(a,g): a=np.maximum(a*g,0); return a/(1+a.max(-1,keepdims=True))      # linear, hue kept
def screen(f):
    """coverage 0..1 -> one bit, dots never under CELL: error diffusion on cells, then the cell's own shape from the picture"""
    h,w=f.shape[0]//CELL,f.shape[1]//CELL; q=cv2.resize(f,(w,h),interpolation=cv2.INTER_AREA).astype(np.float64); o=np.zeros((h,w),np.uint8); e=np.zeros((h+1,w+2)); L=None
    for y in range(h):
        if not q[y].any() and not e[y].any(): continue
        r=q[y]; ey=e[y]; en=e[y+1]; d=1 if y%2==0 else -1; rng=range(w) if d>0 else range(w-1,-1,-1); c=0.
        for x in rng:
            v=r[x]
            if v<=.004: c=0.; continue                                          # no metal strays into the black
            v+=c+ey[x+1]; b=v>=.5; o[y,x]=b; k=v-b; c=k*7/16; en[x+1-d]+=k*3/16; en[x+1]+=k*5/16; en[x+1+d]+=k/16
    return cv2.resize(o,(f.shape[1],f.shape[0]),interpolation=0)
def plates():
    S,B=load('fS'),load('fB'); s=S.max(-1); St=tone(S,10.); Bt=tone(B,24.)
    l=St.max(-1); f=np.clip(ss(l,.24,.72),0,1)*.92; f[f<.05]=0; f=f.astype(np.float32)
    hue=St/np.maximum(St.max(-1,keepdims=True),1e-3); near=cv2.GaussianBlur(cv2.dilate(f,np.ones((9,9),np.uint8)),(0,0),3)[...,None]     # the colour runs 0.2 mm past the metal: a trap for a plate that lies a little off
    hue=cv2.GaussianBlur(hue,(0,0),1.); ink=np.maximum(Bt,St*.55)*(1-near)+np.maximum(hue*(.35+.65*ss(l,.2,.9))[...,None],.0)*near
    return f,np.clip(ink,0,1)
def pdf(path,ink,bit):
    from io import BytesIO; from PIL import Image
    im=(np.where(ink<=.0031308,ink*12.92,1.055*np.maximum(ink,1e-9)**(1/2.4)-.055)*255+.5).astype(np.uint8); b=BytesIO(); Image.fromarray(im).save(b,'JPEG',quality=94,subsampling=0); jp=b.getvalue()
    fb=zlib.compress(np.packbits(1-bit,axis=1).tobytes(),9); W_,H_=PW*72/PPI,PH*72/PPI
    fn=b'<< /FunctionType 2 /Domain [0 1] /C0 [0 0 0 0] /C1 [0.05 0.03 0.03 0.38] /N 1 >>'; sep=b'[/Separation /SILVER_FOIL /DeviceCMYK '+fn+b']'
    c=f'q /GS1 gs {W_:.3f} 0 0 {H_:.3f} 0 0 cm /Foil Do Q\nq /GS2 gs {W_:.3f} 0 0 {H_:.3f} 0 0 cm /Ink Do Q\n'.encode()
    ob=[b'<< /Type /Catalog /Pages 2 0 R >>',b'<< /Type /Pages /Kids [3 0 R] /Count 1 >>',
     f'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {W_:.3f} {H_:.3f}] /Contents 4 0 R /Group << /S /Transparency /CS /DeviceCMYK >> /Resources << /XObject << /Foil 5 0 R /Ink 6 0 R >> /ExtGState << /GS1 << /OP true /op true /OPM 1 >> /GS2 << /BM /Multiply /OP true /op true /OPM 1 >> >> >> >>'.encode(),
     b'<< /Length %d >>\nstream\n'%len(c)+c+b'endstream',
     b'<< /Type /XObject /Subtype /Image /Width %d /Height %d /BitsPerComponent 1 /ColorSpace '%(PW,PH)+sep+b' /Decode [1 0] /Filter /FlateDecode /Length %d >>\nstream\n'%len(fb)+fb+b'\nendstream',
     b'<< /Type /XObject /Subtype /Image /Width %d /Height %d /BitsPerComponent 8 /ColorSpace /DeviceRGB /Filter /DCTDecode /Length %d >>\nstream\n'%(PW,PH,len(jp))+jp+b'\nendstream']
    o=b'%PDF-1.6\n%\xe2\xe3\xcf\xd3\n'; off=[]
    for i,x in enumerate(ob): off.append(len(o)); o+=b'%d 0 obj\n'%(i+1)+x+b'\nendobj\n'
    x=len(o); o+=b'xref\n0 %d\n0000000000 65535 f \n'%(len(ob)+1)+b''.join(b'%010d 00000 n \n'%a for a in off)+b'trailer << /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n'%(len(ob)+1,x); open(path,'wb').write(o); return fb
if __name__=='__main__':
    # known answer first: a ladder of coverages through the screen
    lad=np.repeat(np.linspace(.1,.9,9,dtype=np.float32),400)[None].repeat(800,0); z=screen(lad); print('ladder asked .1...9, got',[round(float(z[:,i*400+20:(i+1)*400-20].mean()),3) for i in range(9)])
    f,ink=plates(); bit=screen(f); np.save(O+'tmp/foil_f.npy',f); np.save(O+'tmp/foil_ink.npy',ink.astype(np.float32)); np.save(O+'tmp/foil_bit.npy',bit)
    an=ink.max(-1)>.02; print('metal on %.1f %% of the animal, %.2f %% of the sheet'%(100*bit[an].mean(),100*bit.mean()),'asked %.1f'%(100*f[an].mean()))
    q=bit[:PH//CELL*CELL].reshape(PH//CELL,CELL,PW//CELL,CELL); print('every dot at least %.2f mm:'%(CELL*25.4/PPI),bool((q.min((1,3))==q.max((1,3))).all()))
    fb=pdf(O+'out/mirror-print-A4.pdf',ink,bit)
    d=open(O+'out/mirror-print-A4.pdf','rb').read(); i=d.index(b'/SILVER_FOIL'); i=d.index(b'stream\n',i)+7; r=1-np.unpackbits(np.frombuffer(zlib.decompressobj().decompress(d[i:]),np.uint8).reshape(PH,-1),axis=1)[:,:PW]; print('foil plate read back out of the PDF is the same bit for bit:',bool((r==bit).all()),'PDF MB %.1f'%(len(d)/1e6))
    cv2.imwrite(O+'out/plate-foil-600ppi.png',(1-bit)*255); cv2.imwrite(O+'tmp/inkview.jpg',cv2.resize((np.clip(ink,0,1)**(1/2.2)*255).astype(np.uint8)[...,::-1],None,fx=.2,fy=.2,interpolation=3)); cv2.imwrite(O+'tmp/bitview.png',cv2.resize(bit*255,None,fx=.2,fy=.2,interpolation=3))
