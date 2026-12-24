"""Second look at c3eb05257: what a choice does when candidate 26 changed its region, a later build's file, and how many maps Relief builds.
No time is taken. Scratch copies only.   python session2.py"""
import common; from common import *
import base64
common.NEW=NEW=S/'new2-ui.exe'
B=G/'session2'; shutil.rmtree(B,ignore_errors=True)
none=json.load(open(S/'rec/p4-none.strehl-edits.json')); C3=[('region-1','keep'),('region-2','keep'),('region-3','black')]
run=copy_run(B/'runs','beetle',none); F=run/'result.strehl-key-areas.json'; E=run/'result.strehl-edits.json'
moth=copy_run(B/'runs','moth',json.load(open(S/'rec/p6-none.strehl-edits.json')))
for r in (run,moth): (r/'result.strehl-relief.json').write_text(json.dumps(dict(format=1,relief=1.0)))
def dev(d): return d.snap()[1]['development']
def regions(d,f):
    r=dev(d); f(r); d.call({'operation':'set_develop','recipe':r})
def find(x):
    if isinstance(x,dict):
        if 'mime_type' in x and 'data' in x: return x
        for v in x.values():
            r=find(v)
            if r: return r
def pv(d):
    rc,o=d.call({'operation':'preview','target':{'kind':'final'},'max_side':1024}); im=find(json.loads(o)); return hashlib.sha256(base64.b64decode(im['data'])).hexdigest()[:12]
def maps(d):
    n=-1
    for _ in range(40):
        k=d.snap()[1]['relief_maps_built']
        if k==n: return k
        n=k; time.sleep(2)
def have(s): return [(a['region'],a['choice']) for a in s['key_areas']['areas']]
def reopen(tag,label):
    with Desk(tag,NEW,B/'runs',B/'exp') as d:
        s=d.open('beetle'); say('NEW BUILD after',label,'| choices',have(s),'| names',[(r['id'],r['name']) for r in s['development']['regions']]); say('   warnings',s.get('warnings'),s.get('key_areas',{}).get('warnings'))
        words=[w for w in re.findall(r'[^"]*was taken off the region[^"]*',json.dumps(s,ensure_ascii=False))]; say('   said:',words)
        return s
def fresh(): E.write_bytes(e0); F.write_bytes(f0)
def older(tag,label,f):
    fresh()
    with Desk(tag,OLD,B/'runs',B/'exp') as d:
        s=d.open('beetle'); say('CANDIDATE 26 opens',label,'warnings',s.get('warnings')); regions(d,f); time.sleep(3)
        s=d.snap()[1]; d.call({'operation':'set_adjustments','adjustments':dict(s['development']['global'],exposure=.25)}); time.sleep(3)
    say('  it left the areas file:',F.read_bytes()==f0,'and saved its own edit:',json.loads(E.read_text())['global']['exposure']==.25)
if __name__=='__main__':
  with held('session2',20.0):
    # maps built: choices, a moved corner, a change of photograph
    with Desk('maps',NEW,B/'runs',B/'exp') as d:
        d.open('beetle'); pv(d); n=maps(d); say('MAPS opened, no choice:',n)
        for p in ('moth','beetle','moth','beetle'):
            d.open(p); pv(d); k=maps(d); say('MAPS to',p,'without Keep: +%d'%(k-n)); n=k
        d.call({'operation':'set_key_area','region_id':'region-1','choice':'keep'}); pv(d); k=maps(d); say('MAPS first Keep: +%d'%(k-n)); n=k
        for i,c in C3[1:]: d.call({'operation':'set_key_area','region_id':i,'choice':c})
        a=pv(d); k=maps(d); say('MAPS a second Keep and a Black: +%d'%(k-n)); n=k
        def corner(r): r['regions'][0]['shape']['points'][0][0]+=.02
        regions(d,corner); b=pv(d); k=maps(d); say('MAPS a corner moved with Keep: +%d'%(k-n),'picture changed',a!=b); n=k
        regions(d,lambda r:r['regions'][0]['shape']['points'][0].__setitem__(0,r['regions'][0]['shape']['points'][0][0]-.02)); pv(d); k=maps(d); say('MAPS and back: +%d'%(k-n)); time.sleep(4)
    e0,f0=E.read_bytes(),F.read_bytes(); say('areas file',json.dumps(json.loads(f0)))
    s=reopen('same','nothing'); assert have(s)==C3
    def move(r):
        for p in r['regions'][0]['shape']['points']: p[0]+=.05
    older('c26move','region-1 moved as a whole',move); reopen('n1','region-1 moved as a whole')
    def point(r): r['regions'][1]['shape']['points'][60][1]+=.0005
    older('c26point','region-2: one point of 133 by 3 px',point); reopen('n2','region-2: one point')
    def swap(r): q=r['regions']; q[0]['shape'],q[1]['shape']=q[1]['shape'],q[0]['shape']
    older('c26swap','the outlines of region-1 and region-2 exchanged',swap); reopen('n3','two outlines exchanged')
    def order(r): r['regions']=r['regions'][::-1]
    older('c26order','the list turned round',order); reopen('n4','the list turned round')
    def soft(r): r['regions'][0]['feather']=.1; r['regions'][0]['name']='Renamed by the older build'; r['regions'][0]['adjustments']['exposure']=.2
    older('c26soft','region-1 with another name, feather and exposure',soft); reopen('n5','another name, feather, exposure')
    def again(r):
        q=dict(r['regions'][0],name='Eye copy',shape=dict(kind='ellipse',center=[.1,.1],radius=[.05,.05])); r['regions']=r['regions'][1:]+[q]
    older('c26again','region-1 deleted and another made with its id',again); reopen('n6','region-1 deleted and another made with its id')
    left=F.read_bytes()
    with Desk('edit',NEW,B/'runs',B/'exp') as d:
        s=d.open('beetle'); say('the file before an edit is still the old one:',F.read_bytes()==f0); d.call({'operation':'set_adjustments','adjustments':dict(s['development']['global'],exposure=.3)}); time.sleep(4)
    say('the file after one edit:',[(a['region'],a['choice']) for a in json.loads(F.read_text())['areas']]); reopen('n7','that edit (must be silent)')
    # a later build's files
    j=json.loads(f0)
    later={'more fields':dict(j,tool='later',areas=[dict(a,edge_px=12) for a in j['areas']]),'format 2':dict(j,format=2),'outline by another rule':dict(j,areas=[dict(a,outline='v2:'+a['outline']) for a in j['areas']]),'outline is a number':dict(j,areas=[dict(a,outline=7) for a in j['areas']])}
    for name,x in later.items():
        E.write_bytes(e0); b=json.dumps(x).encode(); F.write_bytes(b)
        with Desk('c26later',OLD,B/'runs',B/'exp') as d:
            s=d.open('beetle'); d.call({'operation':'set_adjustments','adjustments':dict(s['development']['global'],exposure=.25)}); time.sleep(3)
        say('LATER FILE',name,'| candidate 26 left it:',F.read_bytes()==b,'and saved its edit:',json.loads(E.read_text())['global']['exposure']==.25)
        with Desk('later',NEW,B/'runs',B/'exp') as d:
            s=d.open('beetle'); say('   new build: choices',have(s),'held',s['key_areas']['held'],'warnings',s.get('warnings'))
            d.call({'operation':'set_adjustments','adjustments':dict(s['development']['global'],exposure=.4)}); rc,o=d.call({'operation':'set_key_area','region_id':'region-1','choice':'black'},ok=False); time.sleep(4)
        say('   an edit and a choice there: exit',rc,'| file unchanged',F.read_bytes()==b,'|',F.read_text()[:420].replace('\n',''))
    E.write_bytes(e0); F.write_bytes(f0)
