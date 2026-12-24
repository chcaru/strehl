"""Second look: the regions' row with three and six regions and long names at 1280 and 1680, the words for a lost choice, and whether the drag of
the view script moves the photograph in candidate 26 as in the new build (the trace is deleted unread)."""
import shoot; from shoot import *
import numpy as np
from PIL import Image
NEW2=S/'new2-ui.exe'
def shot2(exe,*a,**k):
    old=shoot.NEW; shoot.NEW=exe
    try: shot(*a,**k)
    finally: shoot.NEW=old
r=e['regions'][0]
def many(names): return dict(e,regions=[dict(r,id='region-%d'%(i+1),name=n,shape=dict(kind='polygon',points=[[x+.14*i,y] for x,y in ((.05,.3),(.15,.3),(.15,.6),(.05,.6))])) for i,n in enumerate(names)],layers_order=[])
THREE=['Left hind wing membrane','Thorax and first legs','Ground behind the head']
SIX=THREE+['Eye','Antenna, left, with its club','The very long name of a region that nobody would want to read whole in a row']
three,six=many(THREE),many(SIX); keep=lambda n:dict(format=1,areas=[dict(region='region-%d'%(i+1),choice='keep' if i%3<2 else 'black') for i in range(n)])
BOX=[[[.25,.12],[.95,.12],[.95,.4],[.25,.4]],[[.25,.6],[.95,.6],[.95,.9],[.25,.9]]]
ve=dict(e,regions=[dict(r,id='region-%d'%(i+1),name=n,shape=dict(kind='polygon',points=p)) for i,(n,p) in enumerate(zip(('Left wing','Right wing'),BOX))],layers_order=[])
zoom={'name':'zoom','kind':'zoom','target':'photo','steps':18,'out_steps':6,'interval_ms':40}
Z1=Z/'z1.json'; Z2=Z/'z2.json'
if __name__=='__main__':
    Z1.write_text(json.dumps({'schema':1,'settle_ms':3000,'phases':[zoom]}))
    Z2.write_text(json.dumps({'schema':1,'settle_ms':3000,'phases':[zoom,{'name':'drag','kind':'scrub','target':'photo','press':True,'passes':1,'steps':60,'interval_ms':8}]}))
    lost=dict(keep(3)); lost['areas']=[dict(a,outline='00'*12) if i<2 else a for i,a in enumerate(lost['areas'])]
    with held('shoot3',12.0):
        for size in ('1280x860','1680x1050'):
            w=size.split('x')[0]
            shot2(NEW2,'s3-'+w,'dragonfly',three,keep(3),None,size); shot2(NEW2,'s6-'+w,'dragonfly',six,keep(6),None,size)
            shot2(NEW2,'s6-tool-'+w,'dragonfly',six,keep(6),'develop-key-area',size)
            shot2(NEW2,'lost-'+w,'dragonfly',three,lost,None,size)
        for tag,exe in (('c26',shoot.OLD),('new',NEW2)):
            shot2(exe,'zoomed-'+tag,'dragonfly',ve,None,None,script=Z1); shot2(exe,'dragged-'+tag,'dragonfly',ve,None,None,script=Z2)
    im={k:np.asarray(Image.open(S/'shots'/(k+'.png')).convert('RGB'),float)[130:976,54:1200] for k in ('zoomed-c26','dragged-c26','zoomed-new','dragged-new')}
    for x,y in (('zoomed-c26','dragged-c26'),('zoomed-new','dragged-new'),('zoomed-c26','zoomed-new'),('dragged-c26','dragged-new')):
        d=np.abs(im[x]-im[y]).max(2); say('DRAG',x,'against',y,'pixels of the photograph that differ: %.1f %%, largest %d'%(100*(d>0).mean(),d.max()))
