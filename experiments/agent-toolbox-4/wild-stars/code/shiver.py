"""python shiver.py : the still that shivers: equally likely merges of the same window, one after the other"""
from tone import *; import glob, subprocess; from PIL import Image, ImageDraw, ImageFont
Ft=lambda s:ImageFont.truetype('C:/Windows/Fonts/bahnschrift.ttf',s); D='../m/beetle-reps/'; I=[1,2,4,11,0,3]
b=np.load(D+'all-0.npy')[I].astype(np.float32); f=[p for p in sorted(glob.glob(D+'all-*.npy')) if not p.endswith('-0.npy')]; a=np.stack([np.load(p)[I] for p in f]).astype(np.float32); a=a-a.mean(0)+b[None]; a=a*1.0
R=np.sqrt(len(f)/(len(f)-1)); a=b[None]+(a-b[None])*R; rgb=np.stack([a[:,4],a[:,:4].mean(1),a[:,5]],-1); up=np.stack([np.rot90(v) for v in rgb]); print(up.shape); H,W=up.shape[1:3]
C=((360,330,'lit skin above the rim'),(20,640,'dark skin, lifted: more of it trembles')); n=260; z=4; T_=n*z; im=[]
hi=[np.percentile(up[:,y:y+n,x:x+n],98.5) for x,y,_ in C]
for v in up:
    F=Image.new('RGB',(T_*2+60,T_+170),(0,0,0)); d=ImageDraw.Draw(F); d.text((20,14),'The still that shivers',font=Ft(44),fill=(232,232,226)); d.text((20,T_+126),f'{len(f)} merges, each as likely as the photograph. Noise computed; four times full size; each side lit for itself.',font=Ft(26),fill=(236,172,60))
    for i,(x,y,t) in enumerate(C): d.text((20+i*(T_+20),76),t,font=Ft(26),fill=(150,150,146)); F.paste(Image.fromarray(cv2.resize(u8(np.clip(v[y:y+n,x:x+n]/hi[i],0,1)**.45),(T_,T_),interpolation=cv2.INTER_NEAREST)),(20+i*(T_+20),112))
    im.append(F)
w,h=im[0].size; p=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{w}x{h}','-r','8','-i','-','-r','24','-c:v','libx264','-preset','slow','-crf','24','-pix_fmt','yuv420p','-movflags','+faststart','../out/still-that-shivers.mp4'],stdin=subprocess.PIPE)
for k in range(64): p.stdin.write(im[k%len(im)].tobytes())
p.stdin.close(); p.wait(); s=Image.new('RGB',(2400,1240*0+int(h*1200/w))); [s.paste(im[k].resize((1200,int(h*1200/w)),Image.LANCZOS),(k*1200,0)) for k in (0,1)]; s.save('../out/still-that-shivers-frames.jpg',quality=92)
