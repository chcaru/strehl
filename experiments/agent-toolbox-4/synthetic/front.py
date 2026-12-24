"""Known answer: the right front foot is covered whole, claw too. Donors: the left front foot (a torn stump), the right middle foot, the left middle one mirrored."""
from lay import *
A=lambda *p:np.array(p,float)
TB=(4550,800,5850,1500); T=cut(TB)
F=A((4712,985),(4865,1028),(5055,1045),(5212,1068),(5290,1088),(5660,1165),(5580,1305))          # right front
LF=A((1147,1280),(1008,1285),(850,1250),(690,1215))                                              # left front, three segments and no more
RM=A((5105,4402),(5278,4488),(5378,4645),(5490,4755),(5545,4810),(5905,5015),(5787,5103))
LM=A((1033,3990),(885,4120),(825,4300),(760,4445),(745,4490),(600,4805),(665,4897))
for n,x in dict(F=F,LF=LF,RM=RM,LM=LM).items(): print(n,np.linalg.norm(np.diff(x,axis=0),axis=1).round())
hole=[(4712,900),(4708,960),(4700,985),(4712,1000),(4745,1020),(4790,1052),(4830,1078),(4850,1120),(4850,1490),(5840,1490),(5840,810),(4712,810)]
H=poly(TB,hole)[...,None]; within=poly(TB,hole,0)>.5; covered=T*(1-H)
def donor(box,pts): return cut(box)*poly(box,pts)[...,None],box
D={'LF':donor((450,900,1300,1500),[(1160,1235),(1150,1262),(1145,1290),(1120,1298),(1085,1310),(1050,1345),(1000,1450),(460,1450),(460,950),(1160,950)]),
 'RM':donor((4850,4200,6050,5400),[(5085,4388),(5110,4393),(5140,4386),(5168,4380),(5185,4380),(5215,4390),(6040,4390),(6040,5390),(5085,5390)]),
 'LM':donor((420,3700,1300,5000),[(955,3984),(985,3982),(1015,3985),(1042,3976),(1051,3970),(1050,3988),(1036,4003),(1030,4030),(1034,4062),(1200,4080),(1200,4960),(440,4960),(440,4000),(900,3985)])}
def put(key,q,p,mirror):
    src,box=D[key]; f=bones(None); mx,my,_=bend_map(TB,f(q,q),f(p,q),mirror); return covered+fetch(src,box,mx,my)*H
out={'its twin, a torn stump':put('LF',F[:4],LF,True),'right middle, joints':put('RM',F,RM,False),'left middle mirrored':put('LM',F,LM,True)}
A2,s,_=similarity(F[[0,5]],RM[[0,5]],False); src,b=D['RM']; out['right middle, two points']=covered+fetch(src,b,*plain_map(TB,A2))*H
for n in (3,10,30): show('truth moved %d px both ways'%n,score(T,covered+np.roll(T,(n,n),(0,1))*H,within))
for k,v in out.items(): show(k,score(T,v,within))
c=lambda v:v[60:560,120:1250]
save('front.png',np.vstack([np.hstack([c(T),c(out['its twin, a torn stump'])]),np.hstack([c(out['right middle, joints']),c(out['left middle mirrored'])])]))
np.savez('front.npz',T=T,rm=out['right middle, joints'],lm=out['left middle mirrored'],stump=out['its twin, a torn stump'],covered=covered)
# the real use: the torn left front foot completed from the right one
TB=(400,800,1350,1600); T2=cut(TB)
hole=[(800,1000),(795,1165),(812,1172),(837,1200),(851,1225),(857,1240),(858,1252),(850,1268),(835,1290),(812,1318),(800,1340),(770,1356),(765,1385),(760,1590),(410,1590),(410,810),(800,810)]
H=poly(TB,hole)[...,None]; covered=T2*(1-H)
D['RF']=donor((4550,800,5850,1500),[(5240,900),(5140,925),(5100,932),(5083,950),(5075,985),(5060,1018),(5046,1040),(5052,1062),(5062,1090),(5078,1122),(5092,1150),(5098,1165),(5100,1490),(5840,1490),(5840,810),(5240,810)])
f=bones(None); src,box=D['RF']
q,p=LF[1:],F[1:4]
mx,my,_=bend_map(TB,f(q,q),f(p,q),True); d=fetch(src,box,mx,my)
v=covered+d*H
save('left-front.png',np.hstack([T2,v])[100:760])
np.savez('left-front.npz',T=T2,v=v,H=H,d=d)
