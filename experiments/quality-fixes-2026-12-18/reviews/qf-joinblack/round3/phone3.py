"""The sheets for the owner: one single shot, today, the rule with today's glint layer, the rule without the layer. Also whether the author's two sheets are true.
    python -B phone3.py <scarab|dragonfly> <out.png> <x,y[:line word]>=<title> ...
    python -B phone3.py check <scarab|dragonfly>"""
from lib3 import *
COL={'today':'the picture/as it is today','rule':'new rule,/glint patch on','rule, no layer':'new rule,/glint patch off'}
WORD=(('as-developed','as Strehl develops it'),('dark','2.5 stops darker'),('bright','2 stops brighter'))
half=45
def text(im,t,x,y,size=.55,c=(255,255,255)): cv2.putText(im,t,(x,y),0,size,c,1,cv2.LINE_AA)
if sys.argv[1]=='check':
    n=sys.argv[2]; S=photograph(n); im=cv2.imread(str(W/'experiments/quality-fixes-2026-12-18/qf-joinblack/pictures3'/(n+'-for-a-phone.png')))[...,::-1]
    half={'scarab':34,'dragonfly':45}[n]; cols={'scarab':['today','best','round 2','best with round 2'],'dragonfly':['today','today, no layer','round 2','round 2, no layer']}[n]
    pl={'scarab':[(4137,4517,None),(4595,4212,None)],'dragonfly':[(1820,5552,'hair'),(3155,4707,'ridge')]}[n]; s=6*half; y0=0
    for x,y,word in pl:
        y0+=112
        for t,_ in WORD:
            y0+=30
            for k,a in enumerate([None]+cols):
                if a is None: g=line_shot(n,word,x,y) if word else (max(x-75,frame(n)[0]),max(y-75,frame(n)[1]),np.load(B/('fin/first/scarab/shot-%d-%d.npy'%(x,y))),0); q=drawn(S,*g[:3],(x-half,y-half,2*half,2*half),tones(n)[t])
                else: fx,fy,fw,fh=frame(n); cx,cy=x-150,y-150; c0,r0=max(cx-fx,0),max(cy-fy,0); q=drawn(S,fx+c0,fy+r0,np.asarray(arm(n,a)[r0:cy-fy+300,c0:cx-fx+300]),(x-half,y-half,2*half,2*half),tones(n)[t])
                d=abs(im[y0:y0+s,k*(s+6):k*(s+6)+s].astype(int)-q.repeat(3,0).repeat(3,1)); print(n,(x,y),t,a or 'shot','px values apart %d of %d, most %d of 255'%((d>0).sum(),d.size,d.max()),flush=True)
            y0+=s
        y0+=24
    sys.exit()
n,out,*pl=sys.argv[1:]; S=photograph(n); FULL=WORD; s=6*half; gap=6; width=4*s+3*gap; rows=[]
for k,t in enumerate(pl,1):
    at,title=t.split('='); at,_,word=at.partition(':'); x,y=map(int,at.split(','))
    g=line_shot(n,word,x,y) if word and word!='6x' else shot(n,x,y); small=word=='6x'; H2,z=(22,6) if small else (45,3); WORD=[q for q in FULL if not small or q[0]!='dark']
    if small: title+=' (6 times)'
    im=np.zeros((106,width,3),'u1'); text(im,'Place %d: %s'%(k,title),5,28,.75,(90,200,240))
    for j,l in enumerate(['one single shot,/in focus here',*COL.values()]):
        for i,q in enumerate(l.split('/')): text(im,q,5+j*(s+gap),58+26*i,.6)
    rows.append(im)
    for t,said in WORD:
        im=np.zeros((28,width,3),'u1'); text(im,said,5,19,.55,(170,170,170)); cells=[drawn(S,*g[:3],(x-H2,y-H2,2*H2,2*H2),tones(n)[t]).repeat(z,0).repeat(z,1)]+[cutout(seen(n,a,t),n,x,y,H2,z) for a in COL]
        cells=[np.pad(c,((0,0),(0,s-c.shape[1]),(0,0))) for c in cells]
        rows+=[im,np.hstack([q for c in cells for q in (c,np.zeros((c.shape[0],gap,3),'u1'))][:-1])]
    rows.append(np.zeros((22,width,3),'u1')); print(k,(x,y),'plane',g[3],'edge',cut_edge(n,x,y),'single shot covers',g[:2],g[2].shape,flush=True)
im=np.zeros((34,width,3),'u1'); text(im,'Each is a preview of this place, same framing and display across a row.',5,22,.55,(170,170,170)); rows.append(im)
cv2.imwrite(out,np.vstack(rows)[...,::-1],[cv2.IMWRITE_PNG_COMPRESSION,9])
