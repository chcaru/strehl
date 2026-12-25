"""Odd answers, refused arguments, a file's name on a page, and a finished page scanned as text. Run from the worktree's root.

    python odd-probe.py <an empty folder of your own> <a page to scan>
"""
import sys,os,io,contextlib,shutil,pathlib,re,json
R=pathlib.Path(sys.argv[1]); shutil.rmtree(R,ignore_errors=True); (R/'store').mkdir(parents=True); os.environ['BENCH_STORE']=str(R/'store'); os.environ.pop('BENCH_HOME',None)
sys.path.insert(0,'scripts')
import cv2,numpy as np
from bench import *
def q(f,*a,**k):
    o=io.StringIO()
    with contextlib.redirect_stdout(o): r=f(*a,**k)
    return r,o.getvalue()
def t(what,f):
    try: r,o=q(f); print(what,'->',repr(r)[:300].replace('\n',' | '),'||',o[-260:].replace('\n',' | '))
    except Exception as e: print(what,'-> REFUSED',type(e).__name__,str(e)[:260])
S,_=q(stack,'made'); W,H=S.size
t("ask to='rig'",lambda: ask(S,'x?',to='rig'))
t("peek beside",lambda: peek('made',beside='made'))
t("offer shoot",lambda: offer(S,['plain'],ask='x',shoot=True))
pic=np.full((H,W,3),90,np.uint8); f=R/'Zebediah 2026-12-24.jpg'; cv2.imwrite(str(f),pic)
row,_=q(offer,S,['plain',f],ask='Which?',out=R/'a.html',size=300)
s=(R/'a.html').read_text('utf-8'); print('file name on the page:', 'Zebediah' in s, '2026-12-24' in s, [m for m in re.findall(r'<h2>[^<]*',s)], [p.name for p in row.files])
t('develop name with a day', lambda: offer(S,['plain',develop(S,{'exposure':.1},name='dec-24')],ask='Which?',out=R/'b.html',size=300))
row,_=q(offer,S,['plain',develop(S,{'exposure':.2},name='bright')],ask='Which?',size=200)
for a in ('None of them','none of them.','None.','keine','Offer %d: none of them'%row.number,'A or none'):
    q(row.read,a); print(repr(a),'open',row.open,'chosen',row.chosen)
row,_=q(offer,S,['plain','bright'],ask='Which?',size=200,blind=True)
_,o=q(row.read,'the darker'); print('blind, words:',row.open, [l for l in repr(row).splitlines()[1:4]]); _,o=q(row.read,'none'); print('blind, none: names told', repr(row).splitlines()[1:3])
r,_=q(ask,S,'Dirt?'); q(r.read,f'Request {r.number}: ...'); print('request with nothing written:',r.open, 'asks.open',len(asks(S).open),'asks.shots',len(asks(S).shots))
s=open(sys.argv[2],encoding='utf-8').read(); bare=re.sub(r'base64,[A-Za-z0-9+/=]+','',s)
print('owner page MB',len(s.encode())/1e6,'pictures',len(re.findall('base64,',s)),{w:len(re.findall(w,bare,re.I)) for w in ('fetch','XMLHttp','WebSocket','sendBeacon','EventSource','import\\(','https?:','localStorage','sessionStorage','indexedDB','cookie','serviceWorker','url\\(','<link','<form','location','[A-Z]:\\\\','/Users','\\d{7,}','2026','opener','postMessage','Content-Security')})
print(re.findall(r'<meta[^>]*>',bare), [bare[m.start()-40:m.end()+40] for m in re.finditer('https?:|location|url\\(',bare)])
import base64
jp=[base64.b64decode(b) for b in re.findall(r'base64,([A-Za-z0-9+/=]+)',s)]; print('JPEG markers',{hex(j[i+1]) for j in jp for i in [2]}, 'Exif in',sum(b'Exif' in j[:4000] for j in jp))
