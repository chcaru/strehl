import sys,os
sys.path.insert(0,'G:/strehl-work/tb4-wild-frontier/code')
from sim import *
from PIL import Image,ImageDraw,ImageFont
G=np.load('G.npy'); F='C:/Windows/Fonts/bahnschrift.ttf'; W,H,PP=1080,1440,4.9
def text(im,s,xy,size,c=(150,154,158),anchor='ls'):
    p=Image.fromarray(im[...,::-1]); ImageDraw.Draw(p).text(xy,s,font=ImageFont.truetype(F,size),fill=c,anchor=anchor); return np.array(p)[...,::-1].copy()
N=390
def one(k):
    # 0..60 the bare grooves in flat light, the lamp comes up; 60..210 silver; 210..240 the clear colour film; 240..390 colour
    u=max(k-60,0)/150.; p=np.radians(13.5)*np.sin(2*np.pi*u)
    lamp=np.clip((k-15)/40,0,1); col=np.clip((k-205)/30,0,1); arcs=.20*(1-lamp)+.018
    im=frame(G,eye(p),W,H,PP,col,arcs=arcs,gain=1.35*lamp+1e-6)
    s='the cut sheet, no lamp' if k<30 else 'one small lamp, 45° above' if k<212 else 'the same, under a clear film with its colours'
    im=text(im,s,(48,1412),24); im=text(im,'COMPUTED FROM THE CAPTURE  ·  NO SHEET IS CUT YET',(W-48,1412),17,(110,114,118),'rs')
    cv2.imwrite(f'fr/{k:04d}.png',im)
if __name__=='__main__':
    a,b=int(sys.argv[1]),int(sys.argv[2])
    for k in range(a,N,b): one(k)
