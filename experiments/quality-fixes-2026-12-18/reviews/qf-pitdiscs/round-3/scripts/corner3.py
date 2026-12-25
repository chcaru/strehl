"""The straight corner on the dragonfly at 2910,3446, made again from a cut of 768 x 768 site samples round it. Whose is it?  WIN=corner NP=151 python corner.py"""
import os; os.environ['WIN']='corner'; os.environ['NP']='151'
import pathlib, sys, numpy as np, torch, replay as r, bench
w=bench.Window(pathlib.Path('G:/strehl-work/tb3-window/store3/dragonfly'),r.HOME/'bin/strehl-merged.exe',r.HOME/'store').wide; X,Y=w.where(0,0); x,y=(2910-X)//2,(3446-Y)//2; H,W=1239,2172; row,col=x,W-1-y; r0=int(np.clip((row-384)//128*128,0,H-768)//128*128); c0=int(np.clip((col-384)//128*128,0,W-768)//128*128)
print('cut from row, column',r0,c0,'| the corner in the cut',row-r0,col-c0); old=w._read; w._read=lambda k: old(k)[:,r0:r0+768,c0:c0+768]; r.window=lambda: w; r.upright=lambda w_,p: np.stack([np.rot90(np.asarray(p)[i],1) for i in (4,0,5)],-1)
import light
import forms as F, cure as c, json, cv2
from bench.detail import picture
lo,hi=(np.load(r.G/f'out/{n}.npy') for n in ('lo','hi')); up=lambda p: np.stack([np.rot90(np.asarray(p)[i],1) for i in (4,0,5)],-1)
import sys as _s; F.ARMS['Y0']=F.ARMS['Y0']|dict(letin=float(os.environ['FL'])); s=F.Run(['Y0']); s.go(); import fin
pre=torch.load(r.G/'out/pre-Y0.pt'); m,L_,rw,img=fin.make(pre,{'ev':[[2,2,8]],'worse':[.5,1,0],'gate':[6,12]}); dead=torch.load(r.G/'out/dead-Y0.pt'); cr,cc=row-r0,col-c0

v=up(img); uy,ux=767-cc,cr; print('floor',os.environ['FL'],'left alone at 2 px size %.4f of the cut'%dead[0].float().mean()); g=np.log(np.maximum(v[...,1],0)+20); 
f=g[uy-6:uy+1,ux-28:ux-2]; q=g[uy-2:uy+8,ux-14:ux-2]; print('green, rows round the edge, mean over 12 columns:',np.exp(q.mean(1)).round()-20); T=np.array([2,1,1.6]); h=32
if os.environ['FL']=='1e-3': np.save(r.G/'out/v-keep.npy',v)
else:
    t=np.load(r.G/'out/v-keep.npy'); cv2.imwrite('../crops3/corner3.png',np.concatenate([picture(i[uy-h:uy+h,ux-h:ux+h][...,[1,0,2]]*T if 0 else i[uy-h:uy+h,ux-h:ux+h]*T,0,700.).repeat(10,0).repeat(10,1) for i in (t,v)],1)[...,::-1])
