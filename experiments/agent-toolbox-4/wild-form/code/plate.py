from pair import *; from pen import *
import contourpy
CORAL=(255,122,92)
W,H=2400,2600; p=Page(W,H); S=900.
def place(cx,y0,g0,key):
    A=g0((np.array([[0,0],[1,0],[0,1.]])-[cx,y0])/S); p.photo(load(key),np.stack([A[1]-A[0],A[2]-A[0],A[0]],1)); return lambda Y:np.asarray(Y)*S+[cx,y0]
ta=place(500,420,ga,'cy'); tb=place(1650,420,gb,'sc')
C=.05; xs=np.arange(-6,7)*C; ys=np.arange(-3,21)*C; u=np.linspace(0,1,600); poly=outline(a,ix)
def split(l):
    """the piece held by the points (on the trunk) and the piece only carried on"""
    m=inside(poly,l); L1=l.copy(); L1[~m]=np.nan; L0=l.copy(); L0[m]=np.nan; return L1,L0
def runs(l):
    k=np.isfinite(l[:,0]); out=[]; s=None
    for i,v in enumerate(np.r_[k,False]):
        if v and s is None: s=i
        if not v and s is not None: out.append(l[s:i]); s=None
    return out
G=[np.c_[np.full(600,x),ys[0]+u*(ys[-1]-ys[0])] for x in xs]+[np.c_[xs[0]+u*(xs[-1]-xs[0]),np.full(600,y)] for y in ys]
on,off=[],[]
for l in G: q,r=split(l); on+=runs(q); off+=runs(r)
p.lines([ta(l) for l in off],INK,.75,.26); p.lines([ta(l) for l in on],INK,.75,.62)
p.lines([tb(f(l)) for l in off],INK,.75,.26); p.lines([tb(f(l)) for l in on],INK,.75,.62)
def tag(X,n):
    K=p.k; w=7*len(n)+3; p.a[int((X[1]-10)*K):int((X[1]+8)*K),int((X[0]-w)*K):int((X[0]+2)*K)]*=.12; p.word(X[0],X[1]+5,n,15,'fact',(176,172,160),'rs')
# names of rows and columns, the same on both
for i,x in enumerate(xs[:-1]):
    c='abcdefghijklm'[i]; q=np.array([[x+C/2,ys[0]-.012]]); X=ta(q)[0]; p.word(X[0],X[1],c,17,'nameI',DIM,'ms')
    q=f(np.array([[x+C/2,ys[0]-.012]])); X=tb(q)[0]; p.word(X[0],X[1],c,17,'nameI',DIM,'ms')
for i,y in enumerate(ys[:-1]):
    X=ta(np.array([[xs[0]-.012,y+C/2]]))[0]; tag(X,str(i+1)); X=tb(f(np.array([[xs[0]-.012,y+C/2]])))[0]; tag(X,str(i+1))
# the corners, as small rings
cn=sorted(({v[0] for v in ix.values()}|{v[-1] for v in ix.values()})-{ix['seam'][-1]}); print('corners',len(cn))
p.dots(ta(a[cn]),3.2,INK,.95,True,.9); p.dots(tb(b[cn]),3.2,INK,.95,True,.9)
# the small shield: where the grid puts its corners, and where they are
h=f(fa(CY['held'])); g=fb(SC['held'])
# title
p.word(120,118,'On the form of two beetles',62,'nameI',INK); p.word(122,160,'The square grid on the left, bent until the left beetle becomes the right one. After the method of D’Arcy Thompson, On Growth and Form, 1917.',24,'name',DIM)
p.lines([[(120,192),(W-120,192)]],INK,.75,.5)
def head(x,y,n,t,s=None):
    w=p.word(x,y,n,32,'name',INK); z=p.word(x+w+12,y,t.upper(),19,'factM',INK,track=1)
    if s: p.word(x,y+27,s,19,'fact',DIM)
p.word(120,1385,'Cyphogastra javanica',40,'nameI',INK); p.word(120,1416,'A jewel beetle. Name as given to the stack, not checked',20,'fact',DIM)
p.word(120,1478,'Green scarab',40,'nameI',INK); p.word(120,1509,'Species not determined',20,'fact',DIM)
T=[('DRAWN','every line, ring, letter and word. Nothing in the animals was moved'),
   ('GRID','one square is a twentieth of the length from the front of the breast shield to the tips'),('','of the wing cases. The same letter and number name the same square on both'),
   ('BRIGHT','held by 114 points on the trunk, %d of them corners that both animals have (rings)'),
   ('DIM','only carried on past the outline. It says nothing of the legs, nor of the scarab’s last plate'),
   ('GOOD TO','a third of a square on bends that were known. Between corners the edge has no marks:'),('','another fair way of pairing it moves the lines here by up to 1.7 squares'),
   ('SCALE','both drawn to one length. Neither stack holds its size in mm')]
y=1570
for k,t in T:
    if k: p.word(120,y,k,17,'factM',INK,track=1)
    p.word(208,y,t%len(cn) if '%d' in t else t,20,'fact',DIM); y+=30
# --- the row of small figures
Y0=1968; p.lines([[(120,Y0-52),(W-120,Y0-52)]],INK,.75,.5)
s=400.; top=Y0+110
# 1 the rule
g4,r4,cw,ch=rule(2,2); t=lambda q:np.asarray(q)*s+[330,top]
head(120,Y0,'1','One line of algebra','broken: the jewel beetle put through it. Whole: the scarab'); inner=[ix['collarL'],ix['collarR'],ix['hemL'],ix['hemR']]
p.lines([t(outline(eb,ix))],INK,1.1,.95,True); p.lines([t(eb[v]) for v in inner],INK,.75,.8); p.dash(t(np.vstack([outline(g4(ea),ix)]*1+[outline(g4(ea),ix)[:1]])),CORAL,1.2,1.,8,6); [p.dash(t(g4(ea[v])),CORAL,.9,.9,8,6) for v in inner]
p.word(330,top+s+62,'x′ = x ( %.2f + %.2f y )'%tuple(cw),27,'nameI',INK,'ms'); p.word(330,top+s+92,'takes away %.0f of 100 parts of what size and turn leave'%(100*(1-r4/procrustes(eb,ea)[1])),18,'fact',DIM,'ms')
# 2 growth
t=lambda q:np.asarray(q)*s+[850,top]; head(660,Y0,'2','Where it must swell','times the area, drawn on the jewel beetle. Heavy: ½, 1, 2')
ef,_=stiff(ea,eb,NOISE); gx=np.linspace(-.3,.3,241); gy=np.linspace(-.2,1.05,501); X=np.stack(np.meshgrid(gx,gy),-1); D=np.linalg.det(jac(ef,X.reshape(-1,2))); I=inside(outline(ea,ix),X.reshape(-1,2)); Z=np.where(I,np.log2(D.clip(1e-3)),np.nan).reshape(X.shape[:2])
p.lines([t(outline(ea,ix))],INK,1.1,.95,True); cg=contourpy.contour_generator(gx,gy,np.ma.masked_invalid(Z))
for v,n in ((-1,'½'),(-.5,None),(0,'1'),(.5,None),(1,'2'),(1.5,None),(1.8,None)):
    L=[l for l in cg.lines(v) if len(l)>12]; p.lines([t(l) for l in L],CORAL,1.5 if n else .8,1. if n else .75)
print('growth range',2**np.nanmin(Z),2**np.nanmax(Z),'at',X.reshape(-1,2)[np.nanargmax(Z)],X.reshape(-1,2)[np.nanargmin(Z)]); np.save('growth.npy',Z)
p.G=t
def note(x,y,tx,ty,s1,s2=None):
    p.lines([[(x,y),(tx-8,y)]],INK,.75,.8); p.dots([(x,y)],2.4); p.word(tx,ty,s1,20,'nameI',INK)
    if s2: p.word(tx,ty+22,s2,17,'fact',DIM)
ex=lambda x,y:t(np.array([[x,y]]))[0]; at=lambda x,y:2**Z[abs(gy-y).argmin(),abs(gx-x).argmin()]
for (x,y,n) in ((.015,.955,'tips'),(.05,.65,'wing cases'),(.05,.17,'shield'),(.085,.055,'shoulders'),(.03,-.06,'head')):
    q=ex(x,y); note(q[0],q[1],1035,q[1]+6,n,'× %.1f'%at(x,y))
# 3 legs, straightened
head(1210,Y0,'3','The legs, laid straight','joint to joint, the pose taken out. Above: jewel beetle. Below: scarab')
k=520.; yy=top+0
for n,leg in enumerate(('front','middle','hind')):
    m=[np.mean([np.linalg.norm(np.diff(B['legs'][leg+z],axis=0),axis=1)/L for z in 'LR'],0)[1:] for B,L in ((CY,La),(SC,Lb))]
    if leg=='front': m[0]=np.linalg.norm(np.diff(CY['legs']['frontR'],axis=0),axis=1)[1:]/La
    y=yy+n*150; p.word(1210,y-14,leg,21,'nameI',INK); xsj=[]
    for j,(v,col) in enumerate(zip(m,(INK,INK))):
        e=1210+np.r_[0,np.cumsum(v)]*k; Yj=y+18+j*46; p.lines([[(e[0],Yj),(e[-1],Yj)]],col,1.6,1.); p.lines([[(q,Yj-7),(q,Yj+7)] for q in e],col,.9,1.); xsj.append((e,Yj))
    p.lines([[(xsj[0][0][i],xsj[0][1]+9),(xsj[1][0][i],xsj[1][1]-9)] for i in (0,1,6,7)],DIM,.75,.7)
    if n==0:
        e,Yj=xsj[0]
        for a0,a1,w in ((0,1,'shin'),(1,6,'foot'),(6,7,'claw')): pass
    r=[m[1][0]/m[0][0],m[1][1:6].sum()/m[0][1:6].sum(),m[1][6]/m[0][6]]; p.word(1720,y+48,'shin × %.1f    foot × %.1f    claw × %.0f'%tuple(r),19,'fact',DIM,'rs') if False else p.word(1210+k*(1.02),y+22+0,'',10)
    p.word(1210,y+88,'shin × %.1f,  foot × %.1f,  claw × %.1f'%tuple(r),18,'fact',DIM); print(leg,r)
p.word(1210,top+s+62,'A leg that leans measures short: left and right differ by up to a third',18,'fact',DIM)
# 4 the small shield
head(1830,Y0,'4','A part with its own law','the small shield between the wing cases'); s4=1500.; cx,cy_=2035,Y0+330
box=np.array([[-.13,.10],[.13,.34]]); z=(box[1]-box[0])*s4; A=gb((np.array([[0,0],[1,0],[0,1.]])-[cx,cy_])/s4+[-.005,.23]); 
q=Page(W,H); q.photo(load('sc'),np.stack([A[1]-A[0],A[2]-A[0],A[0]],1)); x0,x1,y0,y1=cx-205,cx+205,cy_-190,cy_+190; K=p.k; p.a[y0*K:y1*K,x0*K:x1*K]=q.a[y0*K:y1*K,x0*K:x1*K]
p.lines([[(x0,y0),(x1,y0),(x1,y1),(x0,y1)]],INK,.9,.8,True); t4=lambda v:(np.asarray(v)-[-.005,.23])*s4+[cx,cy_]
tip=b[ix['seam'][0]]; p.lines([[t4(g[0]),t4(g[1])]],INK,1.4,1.); p.dots(t4(h),7,(0,0,0)); p.lines([[t4(h[0]),t4(h[1])]],(0,0,0),5,.9); p.lines([[t4(h[0]),t4(h[1])]],CORAL,2.2,1.); p.dots(t4(g),4,INK,1.,True,1.2); p.dots(t4(h),4.5,CORAL)
rt=np.hypot(*(g[1]-g[0]))/np.hypot(*(h[1]-h[0])); p.word(x0,y1+34,'coral: where the grid puts its two corners. White: where they are',18,'fact',DIM); p.word(x0,y1+58,'It is %.1f times as wide as the rest of the animal foretells'%rt,18,'fact',DIM); print('shield',rt)
p.save('out/plate.png'); p.save('out/plate-2400.jpg',92)
