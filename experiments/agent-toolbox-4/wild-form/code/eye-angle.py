import sys; sys.path.insert(0,'G:/strehl-work/tb4-wild-form/code')
from eye import *
cy=np.load('G:/strehl-work/tb4-invent-agent/cy.npy',mmap_mode='r')
def limb(line,n=60,out=25):
    """edge against the black ground, square to a typed line"""
    from marks import even
    q=even(np.array(line,float),n); d=np.gradient(q,axis=0); d/=np.linalg.norm(d,axis=1)[:,None]; o=[]
    x0,y0=(q.min(0)-60).astype(int); x1,y1=(q.max(0)+60).astype(int); c=np.asarray(cy[y0:y1,x0:x1]).astype('f4').mean(-1)/65535
    for p,t in zip(q,d):
        nrm=np.array([t[1],-t[0]]); s=np.arange(-out,out,.25); P=p-[x0,y0]+s[:,None]*nrm; v=cv2.remap(c,P[:,0].astype('f4')[None],P[:,1].astype('f4')[None],cv2.INTER_LINEAR)[0]
        if v[:20].mean()>v[-20:].mean(): v=v[::-1]; s=s[::-1]
        j=np.argmax(v>.12); o.append(p+s[j]*nrm)
    return np.array(o)
for n,line,cen in (('left',[(2700,618),(2620,655),(2560,715),(2520,790),(2504,860),(2499,920)],0),('right',[(3580,672),(3640,700),(3695,765),(3730,830),(3752,900),(3760,960)],0)):
    e=limb(line); keep=np.ones(len(e),bool)
    for _ in range(5): c,R=circle(e[keep]); r=np.hypot(*(e-c).T)-R; keep=abs(r)<max(2.5*np.median(abs(r[keep])),1.)
    h=len(e)//2; R1,R2=circle(e[:h+5])[1],circle(e[h-5:])[1]; g=np.load(f'see/net-jewel-{n}.npy'); k=g[g[:,6]>12]
    print(n,'circle',c.round(),'R %.0f px (its halves %.0f, %.0f), off the circle rms %.1f, kept %d'%(R,R1,R2,np.std(r[keep]),keep.sum()),'arc deg',np.degrees(np.ptp(np.unwrap(np.arctan2(*(e-c).T[::-1])))).round())
    D=k[:,3]; print('  clear patches',len(k),'D %.2f, quarters %.2f to %.2f'%(np.median(D),*np.percentile(D,[25,75])),' angle %.2f deg (R halves: %.2f, %.2f)'%tuple(np.degrees(np.median(D)/np.array([R,R1,R2]))))
    rr=np.hypot(k[:,0]-c[0],k[:,1]-c[1])/R; tilt=np.sqrt(1-k[:,4]**2); rad=np.degrees(np.arctan2(k[:,1]-c[1],k[:,0]-c[0]))%180; dd=abs((k[:,5]-rad+90)%180-90)
    print('  tilt told by the net (sine) against place on the ball: r %.2f, medians %.2f and %.2f; its direction off by a median of %.0f deg (45 by chance)'%(np.corrcoef(rr,tilt)[0,1],np.median(tilt),np.median(rr),np.median(dd)))
    np.save(f'see/limb-{n}.npy',np.r_[[c],[[R,np.median(D)]],e])
