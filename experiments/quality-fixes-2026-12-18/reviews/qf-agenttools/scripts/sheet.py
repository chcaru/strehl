import numpy as np
from PIL import Image
from seamr import *
O='C:/strehl-scratch/impl/wt/qf-review-agenttools/experiments/quality-fixes-2026-12-18/reviews/qf-agenttools/crops/'
rgb=lambda a:np.stack([a[[c for c in range(12) if c%4==0]].mean(0)]*3,-1)
def sheet(name,tag,base,rule,q,W,H,white,box,fades=(64,)):
    A=load(base,'none',W,H); B=load(tag,rule+'-all',W,H); arms=[('today',A),('rule everywhere',B),('hard edge',load(tag,rule+'-in0',W,H)),('rule faded 64',load(tag,rule+'-in64',W,H)),('results faded 64',A+sq(q,64,W,H)*(B-A)),('joined by band',bands(A,B,sq(q,0,W,H)))]
    x,y,w,h=box; im=np.zeros((2*h+8,3*w+16),np.uint8)
    for k,(n,a) in enumerate(arms):
        t=(np.clip(a[g].mean(0)[y:y+h,x:x+w]/white,0,1)**(1/2.2)*255).astype(np.uint8); im[(k//3)*(h+8):(k//3)*(h+8)+h,(k%3)*(w+8):(k%3)*(w+8)+w]=t
    Image.fromarray(im).save(O+name)
sheet('seam-dark-body.png','B-j0','B-j0','cf7',(704,128,256,256),1280,1376,80,(640,64,384,384))
sheet('seam-dark-body-bad-rule.png','B-j0','B-j0','dk7',(704,128,256,256),1280,1376,80,(640,64,384,384))
sheet('seam-wing.png','B-d','B-d','cf7',(512,512,384,384),1408,1408,1500,(500,500,400,400))
