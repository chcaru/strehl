"""The real use: the torn left front foot, completed from the right one. No known answer."""
from lay import *
A=lambda *p:np.array(p,float)
F=A((4712,985),(4865,1028),(5055,1045),(5212,1068),(5290,1088),(5660,1165),(5580,1305)); LF=A((1147,1280),(1008,1285),(850,1250),(690,1215))
TB=(100,700,1350,1600); T=cut(TB); SB=(4550,800,5850,1500); S=cut(SB)
def cover(S,x,y,rx,ry,dx,dy):                    # a mark of the giver goes first: skin from (dx,dy) further on, at the light of the place's rim
    x-=SB[0];y-=SB[1];n=max(rx,ry)+14;Y,X=np.mgrid[-n:n+1,-n:n+1];r=np.hypot(X/rx,Y/ry);w=np.clip((1.25-r)/.25,0,1)[...,None].astype('f4');rim=(r>1.25)&(r<1.8)
    a=S[y-n:y+n+1,x-n:x+n+1];b=S[y+dy-n:y+dy+n+1,x+dx-n:x+dx+n+1];g=np.median(a[rim],0)/np.maximum(np.median(b[rim],0),1e-5);a[:]=a*(1-w)+b*np.clip(g,.5,2)*w
S=S.copy(); cover(S,5441,1155,28,17,66,18); cover(S,5619,1154,19,19,-52,-6)
erase=poly(TB,[(786,1000),(786,1140),(800,1158),(815,1172),(838,1203),(851,1228),(858,1250),(850,1268),(825,1288),(790,1300),(750,1322),(735,1345),(735,1590),(110,1590),(110,710),(786,710)])[...,None]
part=poly(SB,[(5046,1040),(5058,1015),(5095,1003),(5135,993),(5150,975),(5156,960),(5148,940),(5170,900),(5170,810),(5840,810),(5840,1490),(5160,1490),(5160,1200),(5135,1175),(5104,1170),(5098,1140),(5092,1125),(5078,1098),(5060,1075)])
a=cv2.GaussianBlur((body(S,.0015)).astype('f4'),(0,0),1.)*part
f=bones(None); q,p=LF[1:],F[1:4]
mx,my,sc=bend_map(TB,f(q,q),f(p,q),True); d=fetch(S,SB,mx,my); m=np.clip(fetch(a,SB,mx,my,cv2.INTER_LINEAR),0,1)[...,None]
# light: the two segments that both feet have, left over right
bx=lambda l,ps,box:l[(poly(box,ps,0)>.5)&(lum(l)>.0006)]
l2=bx(T,[(1005,1240),(1000,1330),(850,1330),(860,1190)],TB); r2=bx(S,[(4870,985),(4880,1080),(5060,1110),(5050,960)],SB)
print('segment 2, mean of the logarithm, left over right:',np.exp(np.log(l2+1e-4).mean(0)-np.log(r2+1e-4).mean(0)).round(2),'median',(np.median(l2,0)/np.median(r2,0)).round(2))
v=T*(1-erase)*(1-m)+d*m
changed=(abs(shown(v)-shown(T)).max(-1)>1/255); print('pixels changed',changed.sum(),'scale of the map',1/np.median(sc[40:60,40:60]), 'grain x1000 left',1000*grain(T,body(T)),'drawn',1000*grain(v,(m[...,0]>.99)))
save('left-front.png',np.vstack([T,v])[:, :]); np.savez('left-front.npz',T=T,v=v,m=np.maximum(m[...,0],erase[...,0]*body(T)))
