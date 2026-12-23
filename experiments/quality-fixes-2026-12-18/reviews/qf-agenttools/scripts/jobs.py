"""python -B jobs.py <set>: replays under the shared lock, one ticket for the set, quiet flag looked at before each."""
import os, pathlib, shutil, subprocess, sys, time
import psutil
LANE='qf-review-agenttools'; S=pathlib.Path('C:/strehl-scratch/impl')/LANE; LOCKS=pathlib.Path('C:/strehl-scratch/impl/locks')
LOCK,QUEUE,QUIET=LOCKS/'gpu.lock',LOCKS/'queue',LOCKS/'quiet.flag'
EXE='G:/strehl-work/qf-review-agenttools/target/release/examples/rv.exe'
R='C:/strehl-scratch/impl/'
D=dict(dfly=(R+'qf-review-haze/b/dump/dfly',151,[(1408,1408),(1040,1024),(896,896)]),jav=(R+'qf-haze/dump',107,[(1280,1376),(1280,1152)]),
 ggs=(R+'qf-review-haze/b/dump/ggs',135,[(896,896)]*2),gs=(R+'qf-review-haze/b/dump/gs',182,[(896,1280),(768,768)]),
 weevil=(R+'qf-review-finewinners/dump/weevil',199,[(896,896)]*2),close=(R+'qf-review-finewinners/dump/close',64,[(896,896)]*3))
gb=lambda:psutil.virtual_memory().available/2**30
def note(s):
    line=time.strftime('%Y-%m-%d %H:%M:%S ')+s; print(line,flush=True); open(S/'ledger.txt','a',encoding='utf-8').write(line+'\n')
def acquire(tag,need):
    t=QUEUE/('%s-%s-%d.txt'%(time.strftime('%Y%m%dT%H%M%SZ',time.gmtime()),LANE,os.getpid())); t.write_text(LANE+' '+tag+'\n')
    try:
        while True:
            if QUIET.exists(): raise SystemExit('quiet.flag is up: not started')
            n=sorted(p.name for p in QUEUE.iterdir())
            if n and n[0]==t.name and not LOCK.exists() and gb()>=need:
                tmp=LOCKS/('.%s-%d'%(LANE,os.getpid())); tmp.mkdir(exist_ok=True)
                (tmp/'owner.txt').write_text('%s %s pid %d %s\n'%(LANE,tag,os.getpid(),time.strftime('%Y-%m-%d %H:%M:%S')))
                try: tmp.rename(LOCK); return t
                except OSError: shutil.rmtree(tmp,ignore_errors=True)
            time.sleep(3)
    except BaseException: t.unlink(missing_ok=True); raise
def release(t):
    try:
        own=(LOCK/'owner.txt').read_text()
        if own.startswith(LANE+' ') and 'pid %d '%os.getpid() in own: (LOCK/'owner.txt').unlink(); LOCK.rmdir()
    except OSError as e: note('lock: %s'%e)
    t.unlink(missing_ok=True)
def rv(tag,st,r,crop,arms,ext=None,env={}):
    d,n,rs=D[st]; w,h=rs[r]; crop=crop or (0,0,w,h)
    if QUIET.exists(): note(tag+' not started: quiet.flag'); return
    e={k:v for k,v in os.environ.items() if not k.startswith(('STREHL_','PROBE_','RV_'))}|dict(LOCALAPPDATA=str(S/'local'))|env
    if ext: e['RV_MIN_EXTENT']=str(ext)
    t=time.time(); p=subprocess.run([EXE,d,str(r),str(w),str(h),str(n),*map(str,crop),str(S/'out'/tag),*arms],env=e,capture_output=True,text=True)
    note('%s exit %d %.1f s | %s %s'%(tag,p.returncode,time.time()-t,' / '.join(p.stdout.splitlines()),p.stderr[-600:] if p.returncode else ''))
def arm(name,rule=0,lev='0-7',mode=0,f=0,rect='0,0,0,0',planes='0-0',v=0): return f'{name};{rule};{lev};{mode};{f};{rect};{planes};{v}'
def fan(tag,rule,lev,rect,all_,planes='0-0',v=0,fades=(0,16,32,64,128),bands=(2,4)):
    a=[arm(tag+'-all',rule,lev,0,0,all_,planes,v)]
    return a+[arm(f'{tag}-in{f}',rule,lev,0,f,rect,planes,v) for f in fades]+[arm(f'{tag}-lv{f}',rule,lev,1,f,rect,planes,v) for f in bands]
def setA():
    N=[arm('none')]
    rv('A-d1408','dfly',0,None,N); rv('A-d1408own','dfly',0,None,N,env={'RV_OWN_GATE':'1'})
    rv('A-d1024','dfly',0,(128,128,1024,1024),N); rv('A-d1024own','dfly',0,(128,128,1024,1024),N,env={'RV_OWN_GATE':'1'})
    for o in (2,16,64): rv(f'A-d1024off{o}','dfly',0,(128+o,128+o,1024,1024),N,env={'RV_OWN_GATE':'1'})
    rv('A-d768x','dfly',0,(256,256,768,768),N,4); rv('A-d768','dfly',0,(256,256,768,768),N); rv('A-d512x','dfly',0,(384,384,512,512),N,2); rv('A-d512','dfly',0,(384,384,512,512),N)
    for s,r in (('jav',0),('jav',1),('weevil',0),('weevil',1),('ggs',0),('gs',0),('close',0)): rv(f'A-{s}{r}',s,r,None,N,4)
    for s,r in (('weevil',0),('ggs',0)): rv(f'A-{s}{r}short',s,r,None,N)
def setB():
    al='0,0,1408,1408'; q='512,512,384,384'
    rv('B-d','dfly',0,None,[arm('none')]+fan('cf2',1,'0-2',q,al,v=.03)+fan('cf7',1,'0-7',q,al,v=.03,fades=(0,64,128),bands=(2,)))
    rv('B-d2','dfly',0,None,fan('dk7',2,'0-7',q,al,fades=(0,64,128),bands=(2,))+fan('out7',3,'0-7',q,al,planes='0-20',fades=(0,64,128),bands=(2,)))
    al='0,0,1280,1376'; q='704,128,256,256'
    rv('B-j0','jav',0,None,[arm('none')]+fan('dk7',2,'0-7',q,al,fades=(0,64),bands=(2,))+fan('cf7',1,'0-7',q,al,v=.03,fades=(0,64),bands=(2,)))
    rv('B-j0b','jav',0,None,fan('out7',3,'0-7',q,al,planes='0-20',fades=(0,64),bands=(2,))+fan('far7',3,'0-7',q,al,planes='60-106',fades=(0,64),bands=(2,)))
    al='0,0,1280,1152'; q='427,395,256,256'
    rv('B-j1','jav',1,None,[arm('none')]+[arm(f'l{a}{b}-p{p}',3,f'{a}-{b}',0,0,al,p) for a,b in ((1,2),(0,2),(1,3),(0,7)) for p in ('0-8','0-40')]+[arm(f'only62-{a}{b}',3,f'{a}-{b}',0,0,al,'0-61') for a,b in ((1,3),)])
if __name__=='__main__':
    t=acquire('replays-'+sys.argv[1],27)
    try: note('start load %.0f %%'%psutil.cpu_percent(1)); globals()['set'+sys.argv[1]]()
    finally: release(t)
