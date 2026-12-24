"""What the eye missed, asked of arithmetic: finished picture (with the second hunt's 12 faults) against its own master.
The slow part of the ratio is taken out; what is left, over 24 px, is ranked. The places the agent itself covered are listed apart."""
import numpy as np,cv2,tifffile,json,re
key=json.load(open('hunt/KEY2-do-not-open.json')); src=open('code/plant2.py').read().split("json.dump")[0].replace('seed=secrets.randbits(32)',f"seed={key['seed']}")
ns={}; exec(src,ns); a=ns['a']; K=ns['K']; assert [k['x'] for k in K]==[k['x'] for k in key['faults']]; H,W=a.shape[:2]
import sys
m=tifffile.memmap('G:/strehl-work/qf-c27/masters/cyphogastra-night/ring-floor-hits/master.tiff',mode='r'); W0=m.shape[1]
up=np.asarray(m[100:100+W,W0-604-H:W0-604])[:,::-1].transpose(1,0,2).astype(np.float32)/65535
up=np.pad(up,((0,0),(0,W-up.shape[1]),(0,0)))
g=lambda z,s:cv2.GaussianBlur(z,(0,0),s)
A=g(a,3)[::4,::4]; B=g(up,3)[::4,::4]; r=np.log2(A+.004)-np.log2(B+.0004)
on=cv2.erode((g(A.max(2),6)>.03).astype('uint8'),np.ones((9,9),'uint8'))
med=np.stack([cv2.medianBlur(np.clip((r[...,c]+4)*20,0,255).astype('uint8'),61).astype(np.float32)/20-4 for c in range(3)],-1)
d=g((r-med),2.5); s=np.abs(d).max(2)*on
drawn=cv2.resize(cv2.imread('C:/strehl-scratch/impl/wt/tb4-final/experiments/agent-develop-2026-12-24/cyphogastra/masks/c-finished-drawn.png',0),(s.shape[1],s.shape[0]))>0
drawn=cv2.dilate(drawn.astype('uint8'),np.ones((25,25),'uint8'))>0
box=np.zeros_like(s); box[350:1800,500:1050]=1; s*=box; s[drawn]=0
L=[]
for _ in range(60):
    y,x=np.unravel_index(s.argmax(),s.shape); L.append((x*4,y*4,float(s[y,x]))); cv2.circle(s,(int(x),int(y)),18,0,-1)
for k in K:
    d_=[np.hypot(k['x']-x,k['y']-y) for x,y,_ in L]; i=int(np.argmin(d_)); print(k['kind'],k['level'],(k['x'],k['y']),'rank',i+1 if d_[i]<60 else None, 'under own cover' if drawn[k['y']//4,k['x']//4] else '')
print([(int(x),int(y),round(v,2)) for x,y,v in L[:20]])
