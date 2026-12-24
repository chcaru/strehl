"""One furrow of the right wing: veins typed from the picture (master pixels), thickness against distance from the nearest vein."""
from lib import *; from invert import *
X0,Y0,X1,Y1=4150,3640,4570,4520
P=lambda a:[(4000+x/1.4,3550+y/1.4) for x,y in a]
VEINS=[P(a) for a in ([(240,0),(248,70),(268,200),(283,370),(292,520),(300,690),(305,800),(312,990),(312,1150),(312,1330),(312,1500)],
 [(583,10),(605,180),(628,340),(642,470),(663,650),(683,830),(700,960),(720,1110),(735,1280),(752,1440),(760,1530)],
 [(252,70),(583,30)],[(268,212),(440,205),(605,180)],[(280,362),(440,345),(620,320)],[(290,520),(480,493),(640,460)],[(300,660),(470,650),(660,636)],
 [(312,820),(452,832),(600,745),(672,732)],[(500,960),(590,922),(690,895)],[(452,832),(480,910),(505,970),(520,1060),(535,1110),(500,1165),(312,1150)],
 [(312,995),(500,965)],[(535,1112),(720,1112)],[(312,1325),(540,1322),(740,1303)])]
def window(sig=4.):
    m=np.load(D+'master.npy',mmap_mode='r'); G=np.load(D+'G4.npy'); p=40; a=np.array(m[Y0-p:Y1+p,X0-p:X1+p],np.float32)*DN
    yy,xx=np.mgrid[Y0-p:Y1+p,X0-p:X1+p].astype(np.float32); c=cam(a-cv2.remap(G,xx/4-.375,yy/4-.375,1)); n=np.maximum(c.max(-1),0)
    op=cv2.morphologyEx(n,cv2.MORPH_OPEN,cv2.getStructuringElement(2,(13,13))); w=np.minimum(1,400/np.maximum(n,1))*np.where(n<2.*op+60,1,.03)
    g=lambda x,s: cv2.GaussianBlur(x,(0,0),s); C=np.stack([g(np.maximum(c[...,i],0)*w,sig) for i in range(3)],-1)
    v=np.zeros(n.shape,np.uint8)
    for q in VEINS: cv2.polylines(v,[np.int32(np.array(q)-[X0-p,Y0-p])],False,1,3)
    dist=cv2.distanceTransform(1-v,2,5); s=lambda z:z[p:-p,p:-p]
    return s(c),s(C),s(op),s(dist)
def good(C,op): 
    u,v=chroma(C); fu,fv=chroma(np.array([.78,.87,1.])); return (op>130)&(np.hypot(u,v)>.05)&(np.hypot(u-fu,v-fv)>.045)
if __name__=='__main__':
    c,C,op,dist=window(); f=Film(); d,b,r=f.orders(C,3); M=good(C,op)
    # the five cells in the light, whole width of the glint
    ys,xs=np.mgrid[Y0:Y1,X0:X1]; S=M&(ys>3880)&(ys<4340)&(xs>4215)
    print('pixels',S.sum(),'too pure by .15 for turn 1,2,3',[(b[S][:,i]<-.15).mean().round(3) for i in range(3)])
    for lo,hi in ((5,10),(10,15),(15,20),(20,30),(30,40),(40,60)):
        s=S&(dist>=lo)&(dist<hi); print('distance',lo,hi,'n',s.sum(),'turn 1 nm',np.percentile(d[...,0][s],[25,50,75]).round(0),'turn 2 nm',np.percentile(d[...,1][s],[25,50,75]).round(0))
    s=S&(dist>5); 
    from scipy.stats import spearmanr; print('rank correlation thickness, distance from vein',round(spearmanr(d[...,0][s][::37],dist[s][::37])[0],2))
    for dx,dy in ((0,50),(40,40),(0,-50)):
        t=np.roll(dist,(dy,dx),(0,1)); s=S&(t>5); print(' same with the veins moved by',dx,dy,round(spearmanr(d[...,0][s][::37],t[s][::37])[0],2))
