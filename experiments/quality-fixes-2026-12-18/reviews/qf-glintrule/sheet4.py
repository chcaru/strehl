"""Tall sheets for a phone: each place in one framing, five columns: one single sharp shot, today, today with the guard, the new rule with the glint patch and the guard, the new rule with the patch off. Developed by this script from the finished arrays, not from the author's pictures.
    python -B sheet4.py <subject> <out.png> <half> <z> "x,y[,half,z]=title=displays" ...     displays: letters of n (as developed), d (2.5 stops darker), b (2 stops brighter); a last "100:x,y=title" is a row at full size, 1 to 1"""
from lib4 import *
from mine import guard
import textwrap
guard(6); n,out,half,z,*L=sys.argv[1:]; half,z=int(half),int(z); S=photograph(n); X,Y,w,h=frame(n); G=6; WIDE=5*2*half*z+4*G
COL=(('one single shot,','in focus here'),('the picture','as it is today'),('today,','with the guard'),('new rule, glint','patch with guard'),('new rule,','glint patch off')); A=('today','today, guard','rule, guard','rule, no layer')
EV={'n':(0.,'as Strehl develops it'),'d':(-2.5,'2.5 stops darker: is the glint whole?'),'b':(2.,'2 stops brighter: is the ground clean?')}
def say(im,t,x,y,s=.62,c=(255,255,255),k=1): cv2.putText(im,t,(x,y),0,s,c,k,cv2.LINE_AA)
def grab(a,x,y,r,ev):
    m=r+4; x0,y0=max(x-m,X),max(y-m,Y); v=np.ascontiguousarray(arm(n,a)[y0-Y:min(y+m,Y+h)-Y,x0-X:min(x+m,X+w)-X]); return drawn(S,x0,y0,v,(x-r,y-r,2*r,2*r),lib3.OWN[n]+ev)
rows=[]; k=0
for q in L:
    p,title,*show=q.split('='); full=p.startswith('100:'); p=[int(v) for v in p.replace('100:','').split(',')]; x,y=p[:2]; hf,zz=(p[2:] if len(p)>2 else (half,z)); k+=1
    lines=textwrap.wrap(('%d. '%k if not full else '')+title,int(WIDE/15.5)); im=np.zeros((34*len(lines)+(16 if full else 66),WIDE,3),'u1')
    for i,t in enumerate(lines): say(im,t,5,28+34*i,.85,(110,210,245),2)
    if not full:
        for j,c in enumerate(COL): [say(im,t,5+j*(2*half*z+G),34*len(lines)+22+24*i,.56) for i,t in enumerate(c)]
    rows.append(im)
    if full:
        r=(WIDE-2*G)//6; pic=[grab(a,x,y,r,0.) for a in ('today','rule, guard','rule, no layer')]; im=np.zeros((26,WIDE,3),'u1')
        for j,t in enumerate(('today','new rule, patch with guard','new rule, patch off')): say(im,t,5+j*(2*r+G),19,.56)
        b=np.zeros((2*r,WIDE,3),'u1'); [b.__setitem__((slice(None),slice(j*(2*r+G),j*(2*r+G)+2*r)),q_) for j,q_ in enumerate(pic)]; rows+=[im,b]; continue
    sx,sy,sc,sp=cut(n,x,y)
    for d in show[0]:
        ev,word=EV[d]; im=np.zeros((26,WIDE,3),'u1'); say(im,word,5,19,.52,(175,175,175)); rows.append(im)
        cells=[drawn(S,sx,sy,sc,(x-hf,y-hf,2*hf,2*hf),lib3.OWN[n]+ev)]+[grab(a,x,y,hf,ev) for a in A]
        b=np.zeros((2*half*z,WIDE,3),'u1')
        for j,c in enumerate(cells): c=c.repeat(zz,0).repeat(zz,1); b[:c.shape[0],j*(2*half*z+G):j*(2*half*z+G)+c.shape[1]]=c[:,:2*half*z]
        rows.append(b)
    rows.append(np.zeros((24,WIDE,3),'u1'))
im=np.zeros((34,WIDE,3),'u1'); say(im,'Previews of these places. One framing and one display across each row.',5,22,.56,(175,175,175)); rows.append(im)
im=np.vstack(rows); cv2.imwrite(out,im[...,::-1],[16,9]); print(out,im.shape,os.path.getsize(out)//1000,'kB, peak GB %.1f'%guard.peak)
