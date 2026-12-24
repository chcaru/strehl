"""The final commit's desktop on a scratch copy of a beetle the author did not use: choices, order, versions, a deleted region, the round
trip with candidate 26 both ways, damaged files, export against the command line, and previews without areas against candidate 26."""
from common import *
import pickle,base64
sys.path.insert(0,str(S))
from recs import W,H
A=pickle.load(open(S/'rec/areas.pkl','rb'))['p4']
B=G/'session'; shutil.rmtree(B,ignore_errors=True)
base=json.load(open(S/'rec/p4-bare.strehl-edits.json')); none=json.load(open(S/'rec/p4-none.strehl-edits.json'))
run=copy_run(B/'runs','beetle',base); F=run/'result.strehl-key-areas.json'; E=run/'result.strehl-edits.json'
(run/'result.strehl-relief.json').write_text(json.dumps(dict(format=1,relief=1.0)))
state=lambda: [(a['region'],a['choice']) for a in json.loads(F.read_text())['areas']] if F.exists() else None
def settled(d,want,label):
    t=time.time()
    while time.time()-t<40:
        if state()==want: say('  OK',label,want); return True
        time.sleep(.5)
    say('  NOT',label,'file',state(),'wanted',want); return False
def regions(d,f):
    s=d.snap()[1]; dev=s['development']; dev=f(dev) or dev; return d.call({'operation':'set_develop','recipe':dev})
def cut(d,i): regions(d,lambda r:r.update(regions=[x for x in r['regions'] if x['id']!=i],layers_order=[x for x in r.get('layers_order',[]) if x!=i]))
def find(x):
    if isinstance(x,dict):
        if 'mime_type' in x and 'data' in x: return x
        for v in x.values():
            r=find(v)
            if r: return r
def pv(d):
    rc,o=d.call({'operation':'preview','target':{'kind':'final'},'max_side':1024}); im=find(json.loads(o)); return hashlib.sha256(base64.b64decode(im['data'])).hexdigest()[:16] if im else None
def cli(out,*a):
    r=subprocess.run([str(S/'new-cli.exe'),'develop',str(run/'master.tiff'),'--recipe',str(E),'--out',str(out),*map(str,a)],env=ENV,capture_output=True,text=True,creationflags=0x4000)
    if r.returncode: say('cli failed',r.stderr[-600:])
def exported(d):
    d.call({'operation':'export_ticked_presets'}); time.sleep(4)
    s=d.wait(lambda s: not s['export_capabilities']['station'].get('running'),700,'export')
    say('  export',s['export_capabilities']['station'].get('result'),s['export_capabilities']['station'].get('error'))
    return sorted(pathlib.Path(d.exports).iterdir(),key=lambda p:p.stat().st_mtime)
def date(p):
    m=re.search(rb'(\d{4}):(\d\d):(\d\d) (\d\d):(\d\d):(\d\d)',p.read_bytes()[:1<<20]); return '%s-%s-%sT%s:%s:%s'%tuple(x.decode() for x in m.groups())
off=(-time.altzone if time.localtime().tm_isdst else -time.timezone)//60
def cliargs(name,f,presets):
    a=['--export-presets',presets,'--preset',name]
    if name=='Web': a+=['--artist',WORDS['artist'],'--copyright',WORDS['copyright']]
    try: a+=['--date-time',date(f),'--utc-offset-minutes',off]
    except AttributeError: pass
    return a
if __name__=='__main__':
  with held('session',20.0):
    # 1 views without areas, both builds, Relief 1 and off
    P={}
    first='skip1' not in sys.argv
    for tag,exe in (('c26',OLD),('new',NEW))[:2*first]:
        with Desk('pv-'+tag,exe,B/'runs',B/'exp0') as d:
            d.open('beetle'); P[tag]=[pv(d)]; d.call({'operation':'set_relief','strength':0.0}); P[tag].append(pv(d)); d.call({'operation':'set_relief','strength':1.0}); time.sleep(3); P[tag].append(pv(d))
    if first: say('previews without areas, Relief 1 / 0 / 1: c26',P['c26'],'new',P['new'],'equal',P['c26']==P['new'])
    say('areas file after both:',F.exists())
    # 2 choices
    with Desk('new',NEW,B/'runs',B/'exports',('Web','Print')) as d:
        d.open('beetle')
        regions(d,lambda r:r.update(regions=none['regions'])); settled(d,None,'regions alone write nothing')
        for i,c in ((1,'keep'),(2,'keep'),(3,'black')): d.call({'operation':'set_key_area','region_id':'region-%d'%i,'choice':c})
        full=[('region-1','keep'),('region-2','keep'),('region-3','black')]; settled(d,full,'three choices')
        d.call({'operation':'undo'}); settled(d,full[:2],'undo'); d.call({'operation':'redo'}); settled(d,full,'redo')
        d.call({'operation':'set_key_area','region_id':'region-3','choice':'keep'}); full[2]=('region-3','keep'); settled(d,full,'careless keep')
        a=pv(d); s=d.snap()[1]; say('  development keys',list(s['development']))
        regions(d,lambda r:r.update(layers_order=['region-3','region-1','region-2'])); time.sleep(3); say('  reordered by layers: file',state()==full,'picture same',pv(d)==a)
        regions(d,lambda r:r.update(regions=r['regions'][::-1])); time.sleep(3); say('  reversed list: file',state()==full,'picture same',pv(d)==a)
        d.call({'operation':'save_edit_version','name':'with areas'}); time.sleep(6)
        s=d.snap()[1]; vs=(s.get('photo_history') or {}).get('versions'); say('  versions',json.dumps(vs)[:300])
        cut(d,'region-1'); settled(d,full[1:],'deleted region-1')
        d.call({'operation':'undo'}); settled(d,full,'undo of the delete brings the choice back')
        cut(d,'region-1'); settled(d,full[1:],'deleted region-1 again')
        ids=re.findall(r'"id": ?"([^"]+)"',json.dumps(vs)) if vs else []
        for v in ids[:1]:
            d.call({'operation':'restore_edit_version','id':v},ok=False); time.sleep(6); settled(d,full,'version restored with its areas')
        files=exported(d)
    say('version files',[str(p.relative_to(d.dir)) for p in d.dir.rglob('*key-areas*')])
    presets=d.dir/'cat'/'export-presets.json'
    for f in files:
        name='Web' if f.suffix=='.avif' else 'Print'; out=B/('cli-'+name+f.suffix); cli(out,'--side-files',*cliargs(name,f,presets)); say('desktop equals command line',name,f.stat().st_size,sha(f)==sha(out),sha(f)[:16])
    # 3 candidate 26 on the same folder
    b4=F.read_bytes()
    with Desk('c26',OLD,B/'runs',B/'exports26',('Print',)) as d:
        s=d.open('beetle'); say('candidate 26 opened; warnings',s.get('warnings')); d.call({'operation':'set_adjustments','adjustments':dict(s['development']['global'],exposure=.25)}); time.sleep(3); old=exported(d)[-1]
    say('candidate 26 left the areas file',F.read_bytes()==b4,'and saved exposure',json.loads(E.read_text())['global']['exposure'])
    keepfile=F.read_bytes(); F.unlink(); out=B/'none.tif'; cli(out,'--side-files',*cliargs('Print',old,presets)); F.write_bytes(keepfile)
    say("candidate 26's Print is this build's without the areas file:",sha(old)==sha(out))
    with Desk('new',NEW,B/'runs',B/'exports3') as d:
        s=d.open('beetle'); say('back in the new build',[(a['region'],a['choice']) for a in s['key_areas']['areas']],s['development']['global']['exposure'],s.get('warnings'))
    # 4 the older build deletes a region and makes another under the same id (its Duplicate does: region-copy-1)
    e0,f0=E.read_bytes(),F.read_bytes()
    j=json.loads(e0); j['regions'][0]['id']='region-copy-1'; k=json.loads(f0); rid=json.loads(e0)['regions'][0]['id']
    for a in k['areas']: a['region']='region-copy-1' if a['region']==rid else a['region']
    j['layers_order']=[]; E.write_text(json.dumps(j)); F.write_text(json.dumps(k)); say('before the older build',state())
    with Desk('c26b',OLD,B/'runs',B/'exports4') as d:
        d.open('beetle'); cut(d,'region-copy-1'); time.sleep(3)
        new=dict(j['regions'][0],name='Eye copy',shape=dict(kind='ellipse',center=[.1,.1],radius=[.05,.05]))
        regions(d,lambda r:r.update(regions=r['regions']+[new])); time.sleep(3)
    with Desk('newb',NEW,B/'runs',B/'exports5') as d:
        s=d.open('beetle'); say('REUSED ID: the new build gives the choices',[(a['region'],a['choice']) for a in s['key_areas']['areas']],'names',[(r['id'],r['name']) for r in s['development']['regions']],'warnings',s.get('warnings'))
    # 5 damaged and odd files
    E.write_bytes(e0)
    odd={'zero bytes':b'','unknown choice':b'{"format":1,"areas":[{"region":"region-2","choice":"glow"}]}','no such region':b'{"format":1,"areas":[{"region":"nowhere","choice":"keep"}]}',
         'later field':b'{"format":1,"areas":[{"region":"region-2","choice":"keep","edge_px":12}],"tool":"later"}','500 areas':json.dumps(dict(format=1,areas=[dict(region='r%d'%i,choice='keep') for i in range(500)])).encode(),
         'twice':b'{"format":1,"areas":[{"region":"region-2","choice":"keep"},{"region":"region-2","choice":"black"}]}','a list':b'[]','2 MB':b' '*(2<<20)}
    with_one=dict(json.loads(e0))
    for name,b in odd.items():
        F.write_bytes(b); E.write_bytes(e0)
        with Desk('odd',NEW,B/'runs',B/'exports6') as d:
            s=d.open('beetle'); d.call({'operation':'set_adjustments','adjustments':dict(s['development']['global'],exposure=.4)}); rc,o=d.call({'operation':'set_key_area','region_id':'region-1','choice':'keep'},ok=False); time.sleep(3)
            say('ODD',name,'| opened, areas',[(a['region'],a['choice']) for a in s['key_areas']['areas']],'held',bool(s['key_areas']['held']),'| choice exit',rc,'| file kept',F.exists() and F.read_bytes()==b,'| edit saved',json.loads(E.read_text())['global']['exposure'],'| now',F.read_text()[:150].replace('\n','') if F.exists() and F.stat().st_size<4000 else F.exists())
