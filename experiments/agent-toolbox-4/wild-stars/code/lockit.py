import pathlib, os, time, shutil, psutil
LOCKS=pathlib.Path('C:/strehl-scratch/impl/locks'); LOCK,QUEUE,QUIET=LOCKS/'gpu.lock',LOCKS/'queue',LOCKS/'quiet.flag'; LANE='tb4-wild-stars'
def lock(need=10,what='lens'):
    t=None
    while True:
        if t is None: t=QUEUE/('%s-%s-%d.txt'%(time.strftime('%Y%m%dT%H%M%SZ',time.gmtime()),LANE,os.getpid())); t.write_text(LANE+' '+what+'\n'); bad=None
        nm=sorted(x.name for x in QUEUE.iterdir())
        if nm and nm[0]==t.name and not LOCK.exists() and not QUIET.exists():
            if psutil.virtual_memory().available/2**30>=need:
                tmp=LOCKS/('.%s-%d'%(LANE,os.getpid())); tmp.mkdir(exist_ok=True); (tmp/'owner.txt').write_text('%s %s pid %d %s\n'%(LANE,what,os.getpid(),time.strftime('%Y-%m-%d %H:%M:%S')))
                try: tmp.rename(LOCK); return t
                except OSError: shutil.rmtree(tmp,ignore_errors=True)
            bad=bad or time.time()
            if time.time()-bad>90: t.unlink(missing_ok=True); t=None
        else: bad=None
        time.sleep(2)
def unlock(t):
    if 'pid %d '%os.getpid() in (LOCK/'owner.txt').read_text(): (LOCK/'owner.txt').unlink(); LOCK.rmdir()
    t.unlink(missing_ok=True)
