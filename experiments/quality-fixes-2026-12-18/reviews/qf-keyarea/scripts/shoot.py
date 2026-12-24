"""Offscreen pictures: the row at 1280 and 1680, hint and marks on a careless area; whether smooth.py's drag moves the corner and its lasso
draws (no timing is read; the trace is deleted unread); whether toggle.py's calls change the picture."""
from common import *
import base64
Z=G/'shoot'; shutil.rmtree(Z,ignore_errors=True); Z.mkdir(parents=True); (S/'shots').mkdir(exist_ok=True)
AR=pathlib.Path('C:/strehl-scratch/impl/qf-keyarea/rec/new')
def rec(d,n): return json.load(open(f'{d}/{n}.strehl-edits.json')),json.load(open(f'{d}/{n}.strehl-key-areas.json'))
SCRIPT=Z/'script.json'; SCRIPT.write_text(json.dumps({'schema':1,'settle_ms':1500,'phases':[
    {'name':'zoom','kind':'zoom','target':'photo','steps':24,'out_steps':12,'interval_ms':40},
    {'name':'pan','kind':'pan','target':'photo','radius':.2,'steps':240,'interval_ms':8}]}))
PAN=Z/'pan.json'; PAN.write_text(json.dumps({'schema':1,'settle_ms':1500,'phases':[{'name':'pan','kind':'pan','target':'photo','radius':.2,'steps':240,'interval_ms':8}]}))
def shot(name,photo,e,a,over,size='1680x1050',script=None):
    B=Z/name; run=copy_run(B,photo,e,a); cat=catalog(G/'state'/('shot-%s-%d'%(name,int(time.time()))),B,Z/'exports'); png=S/'shots'/(name+'.png'); png.unlink(missing_ok=True); tr=Z/(name+'-trace.json')
    x=['--input-script',script,'--frame-trace',tr] if script else []
    rc,o,err=ctl(NEW,cat.parent/'ready.json','screenshot','--png',png,'--open-run',run,'--catalog',cat,'--capture-settings',cat.parent/'capture.json','--size',size,'--theme','graphite','--route','develop',*(['--overlay',over] if over else []),*x,timeout=280)
    miss=[(p.get('name'),p.get('injected'),p.get('missing_target')) for p in json.loads(tr.read_text())['phases']] if tr.exists() else None; tr.unlink(missing_ok=True)
    say('shot',name,'exit',rc,'events (name, injected, missing target)',miss,(o+err)[-300:] if rc else ''); shutil.rmtree(B,ignore_errors=True)
e,a=rec(AR,'dfly-black'); ec=json.loads(json.dumps(e)); ec['regions']=[dict(ec['regions'][0],shape=dict(kind='polygon',points=[[.5,.5],[.75,.4],[.8,.7],[.55,.75]]))]; ac=dict(format=1,areas=[dict(region=ec['regions'][0]['id'],choice='keep')])
pe,pa=rec(S/'rec','p4-keep')
def only(e,a,n):
    e=json.loads(json.dumps(e)); e['regions']=[r for r in e['regions'] if r['name']==n]; return e,dict(format=1,areas=[k for k in a['areas'] if k['region']==e['regions'][0]['id']])
if __name__=='__main__':
    with held('shoot',12.0):
        for over,t in (('develop-key-area','plain'),('develop-key-marks','marks')):
            shot('careless-'+t,'beetle',*only(pe,pa,'careless'),over)
        shot('careless-1280','beetle',*only(pe,pa,'careless'),'develop-key-area','1280x860')
        shot('cross-marks','beetle',*only(pe,pa,'cross'),'develop-key-marks')
        shot('corner-before','dragonfly',ec,None,'develop-key-area')
        shot('corner-after','dragonfly',ec,None,'develop-key-area',script=SCRIPT)
        shot('corner-pan','dragonfly',ec,None,'develop-key-area',script=PAN)
        shot('corner-keep-after','dragonfly',ec,ac,'develop-key-area',script=SCRIPT)
        shot('lasso-after','dragonfly',e,a,'develop-lasso',script=SCRIPT)
        copy_run(Z/'runs','dragonfly',e,a)
        with Desk('toggle',NEW,Z/'runs',Z/'exports') as d:
            d.open('dragonfly'); seen={}
            for i in range(6):
                c=('key','keep','black')[i%3]; d.call({'operation':'set_key_area','region_id':'region-1','choice':c}); rc,o=d.call({'operation':'preview','target':{'kind':'final'},'max_side':1024})
                j=json.loads(o); 
                def find(x):
                    if isinstance(x,dict):
                        if 'mime_type' in x and 'data' in x: return x
                        for v in x.values():
                            r=find(v)
                            if r: return r
                im=find(j); seen.setdefault(c,[]).append(hashlib.sha256(base64.b64decode(im['data'])).hexdigest()[:12] if im else None)
            say('toggle: preview by choice',seen)
