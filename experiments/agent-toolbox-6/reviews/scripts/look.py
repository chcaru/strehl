import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
import subprocess, numpy as np
from PIL import Image
B='G:/strehl-work/tb-wild2/bundle/'
def fr(n,i,w=1080,h=1350):
    r=subprocess.run(['ffmpeg','-v','error','-i',B+n+'.mp4','-vf',f"select='eq(n,{i})'",'-frames:v','1','-f','rawvideo','-pix_fmt','rgb24','-'],capture_output=True).stdout
    return np.frombuffer(r,np.uint8).reshape(h,w,3)
def lum(v): v=v/255; return v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4
tiles=[]
for n,i,h in (('03-the-hall-inside',60,1350),('03-the-hall-inside',240,1350),('10-a-road-of-its-own',256,1350),('10-a-road-of-its-own',770,1350),('07-its-light-on-the-table',180,1350),('01-the-coast',250,1350),('09-it-never-lived',240,1350),('04-the-night-country',261,1920)):
    a=fr(n,i,1080,h); f=a[-130:]; m=f.max(2); g=np.percentile(m[m>120],90); bg=np.median(m)
    # height of the capitals of the lowest line: rows where bright neutral pixels stand
    q=(m>110)&(np.ptp(f.astype(int),axis=2)<25); rows=np.where(q[:, 36:900].sum(1)>8)[0]; runs=np.split(rows,np.where(np.diff(rows)>3)[0]+1)
    print(n,i,'letters rows',[(int(r[0]),int(r[-1])) for r in runs],'cap height px at 390: ',[round(len(r)*390/1080,1) for r in runs],'ink %d ground %d contrast %.1f'%(g,bg,(lum(g)+.05)/(lum(bg)+.05)))
    tiles.append(Image.fromarray(a).resize((540,h//2),Image.LANCZOS).crop((0,h//2-675,540,h//2)))
s=Image.new('RGB',(540*4,675*2))
for k,t in enumerate(tiles): s.paste(t,(k%4*540,k//4*675))
s.save('frames/words2.jpg',quality=90)
t=[Image.fromarray(fr('03-the-hall-inside',i)).resize((432,540),Image.LANCZOS) for i in (106,108,109,110,111,112,116,118,402,407,408,410)]
s=Image.new('RGB',(432*6,1080))
for k,x in enumerate(t): s.paste(x,(k%6*432,k//6*540))
s.save('frames/hall2.jpg',quality=92)
c=[Image.fromarray(fr('03-the-hall-inside',i)[400:900,300:800]) for i in (108,110,407,409)]
s=Image.new('RGB',(2000,500)); [s.paste(x,(k*500,0)) for k,x in enumerate(c)]; s.save('frames/hall2-crop.png')
