"""The rule with 20 px of opening and three sizes for "large open ground", all careful and careless areas. Careful areas that stray on true ground
(the rusty scarab's, 11,504 px, looked at) are right to stay black there."""
from an import *
import gc
G='G:/strehl-work/qf-keyarea/out/'
k20=cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(41,41))
def lab(N):
    Z=(N==0).all(-1); e=cv2.erode(Z.astype(np.uint8),k20,borderValue=1); return Z,cv2.connectedComponentsWithStats(e,connectivity=4)
def show(tag,N,cases,Zl=None):
    Z,(n,l,s,c)=lab(N)
    for w,K,M in cases:
        back=(K>0).any(-1)&Z&M; r=[]
        for t in (2e6,5e5,1e5):
            big=np.zeros(n,bool); big[1:]=s[1:,4]>t; g=(cv2.dilate(big[l].astype(np.uint8),k20)>0)&Z; r.append('%.1f'%(100*(back&g).sum()/max(back.sum(),1)))
        print(tag,w,'given back',back.sum(),'stays black at 2M / 500k / 100k px:',r,flush=True)
for k in ('p4','dfly','p6'):
    a,b=(rd(k+'-none'),rd(k+'-keep')) if k!='p6' else (rd('p6-none-r-k'),rd('p6-keep-r-k'))
    show(k,a,[(w,b,inside(poly(k+'-keep',w))) for w in ('inside','cross','careless')]); del a,b; gc.collect()
show('stern',rd('stern-none'),[(w,rd(n),inside(poly(n,w))) for w,n in (('inside','stern-keep'),('careless','stern-careless'))])
