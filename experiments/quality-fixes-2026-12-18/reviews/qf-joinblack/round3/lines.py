"""E. The two lit lines by my own measure: how much of the single sharp shot's fine detail an arm really holds. The slope of the arm's detail on the shot's, the shot's own noise taken out of the divisor, so grain that is not the shot's counts nothing. Two sizes of detail (finer than 1.5 px and 1.5 to 4 px), inside discs round the place. Control: a place 40 px beside it, and the shot moved by 3 px.
    python -B lines.py"""
from lib3 import *
K2=1.78; K=80.
def parts(g): a=nd.gaussian_filter(g,1.5); return g-a,a-nd.gaussian_filter(g,4)
for word,x,y in (('hair',1820,5552),('ridge',3155,4707)):
    X,Y,S,k=line_shot('dragonfly',word,x,y); h,w=S.shape[:2]; x0,y0,_,_=frame('dragonfly'); S=np.asarray(S,'f8')[...,1]; yy,xx=np.mgrid[:h,:w]
    AR={a:np.asarray(arm('dragonfly',a)[Y-y0:Y-y0+h,X-x0:X-x0+w,1],'f8') for a in ('today','today, no layer','rule','rule, no layer','round 2','round 2, no layer')}
    # the shot's shift against the arm without a layer, whole px
    ref=parts(AR['rule, no layer'])[1]; sh=max(((float((np.roll(parts(S)[1],(dy,dx),(0,1))*ref)[20:-20,20:-20].sum()),dy,dx) for dy in range(-3,4) for dx in range(-3,4)))[1:]
    print('%s %d,%d plane %d; shot against the arms moved by %s px'%(word,x,y,k,sh)); S=np.roll(S,sh,(0,1))
    for rad in (12,20,30):
        d=(np.hypot(xx-(x-X),yy-(y-Y))<=rad)
        for a,v in AR.items():
            out=[]
            for p,q in zip(parts(S),parts(v)):
                out.append('%.2f'%((p[d]*q[d]).sum()/(p[d]**2).sum()))
            wrong=np.roll(S,(3,3),(0,1)); out.append('moved %.2f'%((parts(wrong)[0][d]*parts(v)[0][d]).sum()/(parts(wrong)[0][d]**2).sum()))
            out.append('top %.2f'%(nd.uniform_filter(v,3)[d].max()/nd.uniform_filter(S,3)[d].max()))
            print('  within %d px  %-20s finest %s, next %s, %s, %s'%(rad,a,*out))
