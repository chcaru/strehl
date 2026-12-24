import numpy as np
from PIL import Image, ImageDraw, ImageFont
def strip(w,items,size=26):
    """a ruled black strip with words: items = [(x share, anchor, text)]"""
    im=Image.new('RGB',(w,int(size*2.1)//2*2),(0,0,0)); d=ImageDraw.Draw(im); f=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',size); d.line([(0,0),(w,0)],fill=(90,90,90))
    for x,a,t in items: d.text((int(x*w),im.height//2),t,font=f,fill=(190,190,190),anchor=a)
    return np.asarray(im)[...,::-1].copy()
