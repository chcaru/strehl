import sys; sys.path.insert(0,'G:/strehl-work/tb4-wild-form/code')
from eye import *
cy=np.load('G:/strehl-work/tb4-invent-agent/cy.npy',mmap_mode='r'); gw=np.load('gw.npy',mmap_mode='r'); sc=np.load('G:/strehl-work/tb4-invent-agent/sc.npy',mmap_mode='r')
def go(n,a,x0,y0,x1,y1,poly,step=10,win=56):
    c=np.asarray(a[y0:y1,x0:x1]).astype('f4').mean(-1); m=np.zeros(c.shape,'u1'); cv2.fillPoly(m,[np.array(poly)-[x0,y0]],1); o=scan(c,m,step,win)
    if not len(o): print(n,'none'); return o
    np.save('see/net-'+n.replace(' ','-')+'.npy',o+np.r_[x0,y0,np.zeros(5)]); print(n,'min quantiles 50 90 95 99 100',np.percentile(o[:,6],[50,90,95,99,100]).round(1))
    g=o[o[:,6]>6]; print(n,'patches',len(o),'clear',len(g),'D med %.2f'%np.median(g[:,3]) if len(g) else '','quart',np.percentile(g[:,3],[25,75]).round(2) if len(g) else '', 'cos',np.percentile(g[:,4],[25,50,75]).round(2) if len(g) else ''); 
    for q in g[np.argsort(-g[:,6])][:14]: print('   ',(q[:2]+[x0,y0]).astype(int),'D %.2f cos %.2f dir %.0f  k %.1f min %.1f'%(q[3],q[4],q[5],q[2],q[6]))
    return o
r=np.random.default_rng(0); nz=cv2.GaussianBlur(r.normal(size=(330,340)).astype('f4'),(0,0),.8)
oL=go('jewel left',cy,2480,590,2830,960,[(2540,760),(2620,660),(2700,622),(2760,620),(2800,700),(2800,770),(2740,835),(2640,870),(2520,900)])
oR=go('jewel right',cy,3530,650,3780,1030,[(3560,680),(3640,710),(3700,780),(3740,880),(3745,980),(3650,930),(3570,860),(3545,790)])
go('noise',np.dstack([nz]*3),0,0,340,330,[(0,0),(340,0),(340,330),(0,330)])
go('jewel wing case',cy,2700,4000,3040,4340,[(2700,4000),(3040,4000),(3040,4340),(2700,4340)])
go('scarab left',sc,2540,1270,2760,1610,[(2570,1500),(2610,1420),(2660,1340),(2730,1300),(2700,1430),(2630,1540),(2580,1580)],8,48)
