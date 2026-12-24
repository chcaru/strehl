"""python gain.py TILE TIMES GROW [r|g|b|all] : W1's restored window (its own kept arrays) scored where there is NO glint (T7). Flat skin first, then detail.
Tiles of TILE px, green, contrast spectra. Glints out: any tile whose brightest smoothed pixel in the plain merge stands over TIMES times its median, or that lies within GROW px of such a point. Colour: green unless named.
Grain: band power on the flattest lit tiles. Detail: band power on the most textured of the rest, less the flat tiles' power at the same light. Fooled by: any amplifier raises both, so only gain at equal grain counts."""
import sys, numpy as np, cv2
z=np.load('G:/strehl-work/tb4-wild-stars/m/scarab-rest.npz'); K=('none','engine','round','measured','flipped'); C=sys.argv[4] if len(sys.argv)>4 else 'g'; U={k:(z[k].mean(-1) if C=='all' else z[k][...,'rgb'.index(C)]).astype(np.float32) for k in K}; T=int(sys.argv[1]); w=np.outer(np.hanning(T),np.hanning(T)); fy=np.fft.fftfreq(T)[:,None]; fx=np.fft.fftfreq(T)[None]; fr=np.hypot(fy,fx); B=[(.05,.1),(.1,.15),(.15,.2),(.2,.3),(.3,.4),(.4,.5)]
n=U['none']; h,wd=n.shape; s=cv2.GaussianBlur(n,(0,0),1); med=cv2.blur(np.minimum(n,3*np.median(n)),(97,97)); g=(s>float(sys.argv[2])*med).astype(np.uint8); near=cv2.dilate(g,np.ones((int(sys.argv[3])*2+1,)*2,np.uint8)); lit=np.percentile(cv2.blur(n,(65,65)),30); tiles=[(y,x) for y in range(16,h-T-16,T//2) for x in range(16,wd-T-16,T//2) if near[y:y+T,x:x+T].mean()<.02 and np.median(n[y:y+T,x:x+T])>lit*.6]
def spec(q,y,x): p=q[y:y+T,x:x+T].astype(float); m=(p*w).sum()/w.sum(); return abs(np.fft.fft2((p/m-1)*w))**2
P={k:np.array([[spec(U[k],y,x)[(fr>=a)&(fr<b)].mean() for a,b in B] for y,x in tiles]) for k in K}; act=P['none'][:,2]; o=np.argsort(act); fl=o[:len(o)//10]; tx=o[-len(o)//4:]; print('tiles without a glint',len(tiles),'flat',len(fl),'textured',len(tx),'share of window',round(len(tiles)*(T/2)**2/h/wd,2)); print('bands',B)
print('FLAT FIRST: grain, amplitude over the plain merge'); G={}
for k in K: G[k]=np.sqrt(np.median(P[k][fl],0)/np.median(P['none'][fl],0)); print(f'  {k:9s}',G[k].round(2))
print('detail that is no glint, amplitude over the plain merge'); D={}
for k in K: D[k]=np.sqrt(np.median((P[k][tx]-np.median(P[k][fl],0)).clip(0)/(P['none'][tx]-np.median(P['none'][fl],0)).clip(1e-9),0)); print(f'  {k:9s}',D[k].round(2),' gain over grain',(D[k]/G[k]).round(2))
# black pits away from glints, and near them
from scipy.ndimage import minimum_filter
mn=minimum_filter(n,3); L=n>np.percentile(n,40)
for nm,m in (('near a glint',near>0),('away from glints',near==0)): print('pits, % of lit pixels',nm,{k:round(100*float(((U[k]<.5*mn)&L&m).sum()/(L&m).sum()),2) for k in K[1:]})
np.savez('G:/strehl-work/tb4-review-stars/m/gain.npz',tiles=np.array(tiles)[tx],flat=np.array(tiles)[fl])
