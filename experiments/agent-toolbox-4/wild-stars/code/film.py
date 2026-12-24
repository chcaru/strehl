"""python film.py : glints of the scarab breathing through focus: captured, computed from the measured lens, and what a perfect lens would have drawn"""
from tone import *; from lens import *; import subprocess
from PIL import Image, ImageDraw, ImageFont
Ft=lambda s:ImageFont.truetype('C:/Windows/Fonts/bahnschrift.ttf',s); white,grey,amber=(232,232,226),(150,150,146),(236,172,60)
def load(n,want):
    L=torch.load(f'../m/gpu-{n}-g.pt',weights_only=False); q,per,_=L['R']['all']; d=np.load(f'../m/{n}-stars.npz'); N=int(d['N']); P=d['P'][:60,0]; js=np.arange(-N,N+1); order=np.argsort(per+15*q['size'].numpy()); out=[]
    for i in order[:want]:
        one={k:q[k][i:i+1] for k in ('xy','f','as','am','size')}; cf=torch.nn.functional.pad(torch.tensor(L['field'][i],dtype=torch.float32)@q['cf'].T,(2,8)); h=P.shape[-1]//2; r=20
        t=np.linspace(-N+1,N-1,4*(2*N-2)+1); A=np.stack([psf(float(q['fc'])*L['fc0'],float(q['c'])*L['c0'],W,o,torch.tensor(t,dtype=torch.float32))[0].numpy()[:,32-r:33+r,32-r:33+r] for W,o in ((q['W']+cf,one),(q['W']*0,{**one,'as':one['as']*0,'am':one['am']*0,'size':one['size']*0+.4}))])
        out.append((P[i][:,h-r:h+r+1,h-r:h+r+1],A,t,js))
    return out
G=load('scarab',3); s=340; W_,H_=1080,1260
def sh(p,lo,hi,g=.6): return Image.fromarray(np.rot90(u8(cv2.resize((np.clip((p-lo)/max(hi-lo,1e-9),0,1)**g).astype(np.float32),(s,s),interpolation=cv2.INTER_CUBIC))).copy()).convert('RGB')
th=np.linspace(0,2*np.pi,240,endpoint=False); T=-13*np.cos(th)
p_=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W_}x{H_}','-r','30','-i','-','-c:v','libx264','-preset','slow','-crf','19','-pix_fmt','yuv420p','-movflags','+faststart','../out/glints-through-the-lens.mp4'],stdin=subprocess.PIPE); keep=[]
for n,t in enumerate(T):
    F=Image.new('RGB',(W_,H_),(0,0,0)); d=ImageDraw.Draw(F); d.text((16,10),'Three glints of a green scarab, through focus',font=Ft(30),fill=white)
    for i,(P,A,tt,js) in enumerate(G):
        k=t-js[0]; k0=int(min(np.floor(k),len(js)-2)); f=k-k0; c=(1-f)*P[k0]+f*P[k0+1]; j=int(np.argmin(abs(tt-t))); lo=np.percentile(c,10)
        for r,(q,a,b) in enumerate(((c,lo,c.max()),(A[0,j],0,A[0,j].max()),(A[1,j],0,A[1,j].max()))): F.paste(sh(q,a,b),(16+i*(s+14),84+r*(s+36)))
    for r,(l,c) in enumerate((('captured',white),('computed, with the lens the glints gave',amber),('computed, had the lens been perfect',amber))): d.text((16,56+r*(s+36)),l,font=Ft(22),fill=c)
    x=lambda v:540+v*36; Y=1222; d.line((x(-14),Y,x(14),Y),fill=grey); [d.line((x(v),Y,x(v),Y-(14 if v%7==0 else 7)),fill=grey) for v in range(-14,15)]; d.line((x(t),Y-26,x(t),Y+6),fill=white,width=3); d.text((540,Y+10),'planes from best focus; frames between planes are blended',font=Ft(18),fill=grey,anchor='ma')
    p_.stdin.write(F.tobytes()); 
    if n in (0,24,40,60,80,96,119): keep.append(F)
p_.stdin.close(); p_.wait(); S=Image.new('RGB',(7*343,400)); [S.paste(f.resize((340,397),Image.LANCZOS),(i*343,0)) for i,f in enumerate(keep)]; S.save('../out/glints-through-the-lens-frames.jpg',quality=92)
