"""Does the spacing follow the picture, or is it the finder's own liking? Same eye, picture made larger and smaller."""
from eye import *
cy=np.load('G:/strehl-work/tb4-invent-agent/cy.npy',mmap_mode='r'); r=np.random.default_rng(0)
E={'left':(2480,590,2830,960,[(2540,760),(2620,660),(2700,622),(2760,620),(2800,700),(2800,770),(2740,835),(2640,870),(2520,900)]),
   'right':(3530,650,3780,1030,[(3560,680),(3640,710),(3700,780),(3740,880),(3745,980),(3650,930),(3570,860),(3545,790)])}
def one(n,c,poly,s,T):
    # finder, window and flattening stay as they are; only the picture changes size
    d=cv2.resize(c,None,fx=s,fy=s,interpolation=cv2.INTER_CUBIC if s>1 else cv2.INTER_AREA); m=np.zeros(d.shape,'u1'); cv2.fillPoly(m,[np.round(np.array(poly)*s).astype(int)],1); o=scan(d,m,10); 
    if not len(o): return print(n,s,'none')
    k=o[:,6]>T; D=o[k,3]; top=o[np.argsort(-o[:,6])[:15],3]
    print('%-6s x%.2f patches %3d clear %3d | D as found %s | D back at x1 %s | 15 clearest %.2f -> %.2f'%(n,s,len(o),k.sum(),'%.2f'%np.median(D) if k.any() else '-','%.2f (%.2f to %.2f)'%(np.median(D)/s,*np.percentile(D/s,[25,75])) if k.any() else '-',np.median(top),np.median(top)/s))
for n,(x0,y0,x1,y1,P) in E.items():
    c=np.asarray(cy[y0:y1,x0:x1]).astype('f4').mean(-1); 
    for s in (.8,.9,1,1.15,1.3,1.5): one(n,c,np.array(P)-[x0,y0],s,12)
nz=cv2.GaussianBlur(r.normal(size=(330,340)).astype('f4'),(0,0),.8)
for s in (.8,1,1.3): one('grain',nz,np.array([(0,0),(339,0),(339,329),(0,329)]),s,6)
