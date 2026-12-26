import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
import glob,os,re
from PIL import Image
Image.MAX_IMAGE_PIXELS=None
B='G:/strehl-work/tb-wild2/bundle/'
for f in sorted(glob.glob(B+'*.jpg')+glob.glob(B+'*.png')+glob.glob('src/experiments/agent-toolbox-6/*/preview.jpg')):
    im=Image.open(f); print(f.split('/')[-2:],im.size,{k:(v if len(str(v))<60 else len(v)) for k,v in im.info.items() if k not in('jfif','jfif_version','jfif_unit','jfif_density','dpi')})
for f in glob.glob(B+'*'):
    r=open(f,'rb').read(); print(os.path.basename(f), [m for m in re.findall(rb'(?i)strehl-work|\\Users|cyphogastra|chrysina|sternocera|caruso|G:\\',r)][:3]) if re.search(rb'(?i)strehl-work|\\Users|cyphogastra|chrysina|sternocera|caruso|G:\\',r) else None
for i in (1,2): Image.open(B+f'00-contact-sheet-{i}-of-2.png').convert('RGB').save(f'frames/sheet{i}.jpg',quality=90)
