"""Form and skin: two skins on three forms. Two of the six were captured."""
from morph import *
W,H=2400,2320; p=Page(W,H,2); kc,ks=skins('cy'),skins('sc'); S=440.; st=Stage(1500,1880,S*2,(750,400),6)
X=[430,1200,1970]; Y=[180,1160]
for r,(k,o,ts) in enumerate(((kc,(SC,fb),(0,.5,1)),(ks,(CY,fa),(1,.5,0)))):
    for c,t in enumerate(ts):
        m,_=wear(k,o,t,st); y0=Y[r]*2; x0=X[c]*2-750; h=min(m.shape[0],p.a.shape[0]-y0); p.a[y0:y0+h,x0:x0+1500]=np.maximum(p.a[y0:y0+h,x0:x0+1500],m[:h])
p.word(120,118,'Form and skin',62,'nameI',INK); p.word(122,160,'Two beetles, taken apart into what they are made of: a form and a skin. Two of the six were captured.',24,'name',DIM); p.lines([[(120,192),(W-120,192)]],INK,.75,.5)
for c,n in enumerate(('form of the jewel beetle','half way','form of the scarab')): p.word(X[c],232,n,24,'nameI',INK,'ms')
for r,n in enumerate(('SKIN OF THE JEWEL BEETLE','SKIN OF THE SCARAB')):
    for c in range(3):
        cap=(r,c) in ((0,0),(1,2)); p.word(X[c]-60,Y[r]+(830 if r==0 else 830)+20,'CAPTURED' if cap else 'MOVED',19,'factM',INK if cap else (255,122,92),'ms',track=1) if False else None
        q=Y[r]+960; p.word(X[c],q,'CAPTURED' if cap else 'MOVED',19,'factM',INK if cap else (255,122,92),'ms',track=1)
    p.word(120,Y[r]+960,n,17,'factM',DIM,track=1)
y=H-92; p.lines([[(120,y-26),(W-120,y-26)]],INK,.75,.5)
p.word(120,y+6,'Moved: the trunk by the grid of the plate “On the form of two beetles”; each leg turned and lengthened bone by bone at its joints. No skin was drawn. The jewel beetle’s left front foot is torn off in every one.',19,'fact',DIM)
p.word(120,y+32,'Streaks beside the scarab’s eyes: the jewel beetle shows its cheeks there and the scarab’s lie under its shield, so there is no skin to give. The scarab keeps its last plate, which the jewel beetle hides under its wing cases.',19,'fact',DIM)
p.save('out/form-and-skin-2400.jpg',92); p.save('out/form-and-skin.png')
# is the captured one the captured one?
S1=Stage(1000,1500,560,(500,270)); m,_=wear(ks,(CY,fa),0,S1); d=cv2.resize(load('sc'),None,fx=.5,fy=.5,interpolation=cv2.INTER_AREA); Z=gb(S1.Y); e=S1.fetch(d,Z); print('film and sheet: captured against plain resampling: worst difference of 255: %.1f, share of pixels over 2: %.4f'%(255*abs(m-e).max(),(abs(m-e).max(-1)>2/255).mean()))
