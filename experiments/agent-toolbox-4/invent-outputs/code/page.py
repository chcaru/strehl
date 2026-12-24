import base64,sys
from PIL import Image
import io
O='G:/strehl-work/agent-develop-cyphogastra/out/'; b=lambda x:base64.b64encode(x).decode()
def jpg(f):
    im=Image.open(O+f).convert('RGB'); s=io.BytesIO(); im.save(s,'JPEG',quality=88,subsampling=0); return b(s.getvalue())
m=Image.open('mix-map-frame.png').convert('L')
s=io.BytesIO(); m.resize((460,600)).save(s,'PNG'); mk=b(s.getvalue())
t=open('page.html',encoding='utf8').read().replace('@@H',jpg('c-finished-2400.jpg')).replace('@@C',jpg('crossed-2400.jpg')).replace('@@M',mk)
open('../two-lights.html','w',encoding='utf8').write(t); print(len(t)/1e6,'MB')
