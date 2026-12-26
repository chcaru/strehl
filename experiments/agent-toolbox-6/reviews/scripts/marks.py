import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
import glob,numpy as np,re
from PIL import Image
def lum(v):
    v=v/255; return v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4
for f in ['01-the-coast-second-87','01-the-coast-262','01-the-coast-second-437','03-the-hall-inside-120','04-the-night-country-261','07-its-light-on-the-table-112','09-it-never-lived-120','10-a-road-of-its-own-256']:
    a=np.asarray(Image.open('frames/'+f+'.png')).max(2); H=a.shape[0]; b=a[H-60:]
    ys,xs=np.where(b>40); print(f,'brightest of the line',int(np.percentile(b[b>40],95)) if len(ys) else None,'rows',(ys.min(),ys.max()) if len(ys) else None,'letters high at 390 wide about %.1f'%((ys.max()-ys.min()+1)*390/1080) if len(ys) else '','contrast %.1f'%((lum(np.percentile(b[b>40],95))+.05)/.05) if len(ys) else '')
for g in (87,110,255*.34,255*.43): print(g,'contrast %.1f'%((lum(g)+.05)/.05))
