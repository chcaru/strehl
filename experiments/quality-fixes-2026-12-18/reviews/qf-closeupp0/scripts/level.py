"""Review of qf-closeupp0: how bright the three masters are on the same parts of the animal (scene-linear luma, medians
of 64 px cells reduced to the published picture's scale). python -I level.py <out txt>"""
import json, sys
import cv2, numpy as np, tifffile
L='C:/strehl-scratch/impl/wt/qf-closeupp0/experiments/quality-fixes-2026-12-18/qf-closeupp0/tables/'
SV='C:/strehl-scratch/impl/qf-review-closeupp0/runs/svpf/master.tiff'
N='C:/strehl-scratch/impl/qf-review-step34/runs/s17-s4/master.tiff'
P='C:/Users/chris/Pictures/Strehl/strehl-1797683000194-2892-1/master.tiff'
W=np.array([.2126,.7152,.0722],np.float32)
def small(p,M,f=16):
    a=np.ascontiguousarray(tifffile.imread(p)); y=a@W; del a
    # sampled on the survey's frame, cells of 16 survey px
    s=1/np.sqrt(abs(np.linalg.det(M[:,:2])))
    k=f/s
    y=cv2.GaussianBlur(y,(0,0),max(k/2,.3))
    T=M@np.array([[f,0,f/2-.5],[0,f,f/2-.5],[0,0,1.]])
    return cv2.warpAffine(y,T,(9504//f,6336//f),flags=cv2.INTER_LINEAR|cv2.WARP_INVERSE_MAP,borderValue=-1)
I=np.array([[1,0,0],[0,1,0.]])
s=small(SV,I); n=small(N,np.array(json.load(open(L+'reg-survey-night11.json'))['M_close_to_wide'])); p=small(P,np.array(json.load(open(L+'reg-survey-published.json'))['M_close_to_wide']))
o=[]
def say(x): o.append(x); print(x)
lit=(s>.004)&(p>.004)
say('survey over published, lit in both: median %+.2f stops, of the sums %+.2f; %d cells'%(np.median(np.log2(s[lit]/p[lit])),np.log2(s[lit].sum()/p[lit].sum()),lit.sum()))
back=np.zeros_like(lit); back[260:396,75:260]=1
b=back&(s>.004)&(n>.004)
say('night 11 over survey, the back: median %+.2f stops, of the sums %+.2f; %d cells'%(np.median(np.log2(n[b]/s[b])),np.log2(n[b].sum()/s[b].sum()),b.sum()))
b=back&(p>.004)&(n>.004)
say('night 11 over published, the back: median %+.2f stops, of the sums %+.2f'%(np.median(np.log2(n[b]/p[b])),np.log2(n[b].sum()/p[b].sum())))
b=back&(p>.004)&(s>.004)
say('survey over published, the back: median %+.2f stops, of the sums %+.2f'%(np.median(np.log2(s[b]/p[b])),np.log2(s[b].sum()/p[b].sum())))
open(sys.argv[1],'w',newline='\n').write('\n'.join(o)+'\n')
