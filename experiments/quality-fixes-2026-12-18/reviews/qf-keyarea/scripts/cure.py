"""Would "inside Keep, stay black where the ground reaches in from outside" do? On the exports: black under the key alone that joins, through
black of at least `gap` px, the large open ground outside the area."""
from an import *
G='G:/strehl-work/qf-keyarea/out/'
def run(tag,none,keep,M,truth=None):
    Z=(none==0).all(-1); back=(keep>0).any(-1)&Z&M
    for r in (0,2,5,10,20,40):
        k=cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(2*r+1,2*r+1)); e=cv2.erode(Z.astype(np.uint8),k,borderValue=1) if r else Z.astype(np.uint8)
        n,l,s,c=cv2.connectedComponentsWithStats(e,connectivity=4); big=np.zeros(n,bool); big[1:]=s[1:,4]>2e6
        g=big[l]; 
        if r: g=(cv2.dilate(g.astype(np.uint8),k)>0)&Z
        print(tag,'opening %2d px: of %d px given back, %.1f %% would stay black'%(r,back.sum(),100*(back&g).sum()/max(back.sum(),1)),flush=True)
    return Z
if __name__=='__main__':
    for k in ('p4','dfly','p6'):
        suf='-k' if k=='p6' else ''; a,b=(rd(k+'-none'),rd(k+'-keep')) if k!='p6' else (rd('p6-none-r-k'),rd('p6-keep-r-k'))
        for w in ('inside','cross','careless'): run(k+' '+w,a,b,inside(poly(k+'-keep',w)))
