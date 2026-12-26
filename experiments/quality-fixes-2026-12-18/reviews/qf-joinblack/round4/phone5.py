"""One tall sheet for a phone (1,224 px wide) from finished, developed arrays; no program is started. Columns: the kept shot that is sharpest there, today, round 3, the rule with room and without the bound (part G of the review).
    python -B phone5.py <out.png>"""
from lib5 import *
import textwrap
n='dragonfly'; x0,y0,*_=frame(n); C=(('one single shot,','sharp here'),('the picture','as it is today'),('new rule,','round 3'),('new rule, with','the better half of 4')); A=('sharp','today','rule','roomy'); W_=1224; H=36; Z=4; G=24; old=pathlib.Path('G:/strehl-work/qf-glintrule/fin')
def pic(a,t):
    F=[R5/('dev-%s-%s-%s.npy'%(n,a,t)),FIN/n/'seen'/('%s-%s.npy'%(a,t)),old/n/'seen'/('%s-%s.npy'%(a,t))]; return np.load(next(f for f in F if f.exists()),mmap_mode='r')
V={(a,t):pic(a,t) for a in A for t in ('as-developed','bright')}
P=((2826,3564,'A turquoise cloud over a dark gap, laid by round 3, is gone',1),(2834,3014,'A lit spot that today\'s picture tears into scraps is whole',0),(2828,3106,'The same beside it',0),(1811,5571,'A bright patch keeps its light and its shape',0),(2213,3799,'Glitter instead of a flat, smeared area',0),(2123,4670,'White haze over dark drawing goes, and does not come back',1),(2396,4744,'WHERE IT LOSES MOST: under the glint a purple patch that the shot does not have; today\'s picture is better here',1))
def say(im,t,x,y,s,c,k=1): cv2.putText(im,t,(x,y),0,s,c,k,cv2.LINE_AA)
rows=[]; im=np.zeros((44,W_,3),'u1'); say(im,'Dragonfly: previews of seven places, 4 times enlarged',5,30,.95,(255,255,255),2); rows.append(im)
for i,(x,y,t,b) in enumerate(P):
    L=textwrap.wrap('%d. %s'%(i+1,t),66); im=np.zeros((14+34*len(L)+56,W_,3),'u1'); [say(im,q,5,40+34*j,.9,(110,210,245),2) for j,q in enumerate(L)]
    for j,c in enumerate(C): [say(im,q,5+j*(2*H*Z+G),34*len(L)+34+24*k,.62,(255,255,255)) for k,q in enumerate(c)]
    rows.append(im)
    for t_ in ('as-developed','bright')[:1+b]:
        if t_=='bright': im=np.zeros((28,W_,3),'u1'); say(im,'the same, 2 stops brighter',5,20,.58,(175,175,175)); rows.append(im)
        o=np.zeros((2*H*Z,W_,3),'u1'); X,Y=x-x0,y-y0
        for j,a in enumerate(A): o[:,j*(2*H*Z+G):j*(2*H*Z+G)+2*H*Z]=np.asarray(V[a,t_][Y-H:Y+H,X-H:X+H]).repeat(Z,0).repeat(Z,1)
        rows.append(o)
im=np.vstack(rows); cv2.imwrite(sys.argv[1],im[...,::-1],[16,9]); print(im.shape,os.path.getsize(sys.argv[1])//1000,'kB')
