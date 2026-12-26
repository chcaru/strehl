"""Heavy jobs of lane tb3-window, one at a time under the shared lock.

  python -B job.py render <name> <exe> [--keep X,Y,W,H] [--set A=B ...] [--stack beetle]
  python -B job.py run <name> <GB to start> -- <command ...>
  JOB_COMMIT_ROOM=GB: it also waits for so much commit room. JOB_WAIT_MIN=minutes: it waits so long for the lock, the memory
  and the room together, then starts nothing, takes its ticket away and ends with 3. Without it, it waits without an end.
"""
import hashlib, json, os, pathlib, shutil, subprocess, sys, threading, time
import psutil
sys.path.insert(0,'G:/strehl-work/qf-glintlines')
import pace                     # a copy of scripts/bench/pace.py of main: tickets and the lock are written its way, with a `born` line
LANE='qf-glintlines'; G=pathlib.Path('G:/strehl-work/qf-glintlines'); LOCKS=pathlib.Path('C:/strehl-scratch/impl/locks')
QUEUE,QUIET=LOCKS/'queue',LOCKS/'quiet.flag'
SLOTS=('gpu.lock','gpu2.lock','gpu3.lock')  # three jobs of up to 8 GB at once, the root's rule: the three oldest tickets take whichever slot is free
def roomy():
    """14 GB or more of both, by the root's own script, just before the start."""
    import re
    t=subprocess.run(['powershell','-NoProfile','-ExecutionPolicy','Bypass','-File','C:/strehl-scratch/impl/root/mem.ps1'],capture_output=True,text=True).stdout
    m=re.search(r'room_gb=([\d.,]+) available_gb=([\d.,]+)',t); return bool(m) and all(float(v.replace(',','.'))>=14 for v in m.groups())
ENV=dict(STREHL_UI_PROGRESS='1',STREHL_GPU_FOLD='auto',STREHL_TEMPORAL_ENERGY='off',STREHL_DEPTH_MAP='on',STREHL_ALIGN_TILES='infocus',
 STREHL_HIGHLIGHT_SHIFT='fallback',STREHL_TONE_GROUND='key',STREHL_GROUND_REGION='robust',STREHL_PIXEL_SHIFT='remosaic',
 STREHL_PIXEL_SHIFT_ASSEMBLY='refused',STREHL_RESTORE_GLINTS='carry',STREHL_DECODE_THREADS='4',STREHL_READ_AHEAD_MB='2048',STREHL_PYRAMID_WORKERS='2',OPENBLAS_NUM_THREADS='4',OMP_NUM_THREADS='4')
CAP={}
def note(s):
    line=time.strftime('%Y-%m-%d %H:%M:%S ')+s; print(line,flush=True)
    with open(G/'log/ledger.txt','a',encoding='utf8') as f: f.write(line+'\n')
def gb(): return psutil.virtual_memory().available/2**30
def commit():
    """GB this PC can still commit: FreeVirtualMemory."""
    import ctypes
    class M(ctypes.Structure): _fields_=[('n',ctypes.c_ulong),('load',ctypes.c_ulong)]+[(k,ctypes.c_ulonglong) for k in ('phys','aphys','page','apage','virt','avirt','ext')]
    m=M(); m.n=ctypes.sizeof(M); ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m)); return m.apage/2**30
ROOM=float(os.environ.get('JOB_COMMIT_ROOM','0')); WAIT=float(os.environ.get('JOB_WAIT_MIN','inf'))
def sha(p):
    h=hashlib.sha256()
    with open(p,'rb') as f:
        while b:=f.read(1<<24): h.update(b)
    return h.hexdigest()
def acquire(tag,need):
    ticket=None; short=None; since=time.monotonic()
    try:
        while True:
            if time.monotonic()-since>60*WAIT:
                note('%s: GAVE UP after %g minutes, nothing was started: %.1f GB available of %d, commit room %.1f of %.0f'%(tag,WAIT,gb(),need,commit(),ROOM)); sys.exit(3)
            if ticket is None:
                ticket=pace.take(QUEUE,LANE,tag); short=None; was=os.environ.pop('JOB_TICKET_TIME','')
                if was: ticket=ticket.replace(ticket.with_name(was+ticket.name[ticket.name.index('-'):]))   # a runner started again keeps the place its job had
            if not ticket.exists(): ticket=None; continue
            names=pace.turns(QUEUE,note)
            free=[s for s in SLOTS if not (LOCKS/s).exists()]
            if ticket.name in names[:len(SLOTS)] and free and not QUIET.exists():
                if gb()>=need and commit()>=ROOM and roomy():
                    for s in free:
                        text=pace.enter(LOCKS,LANE,tag,s)
                        if text: return ticket,text,LOCKS/s
                short=short or time.time()
                if time.time()-short>90:
                    ticket.unlink(missing_ok=True); ticket=None; note('%s: %.1f GB available, %d needed, commit room %.1f of %.0f; ticket to the back'%(tag,gb(),need,commit(),ROOM))
            else: short=None
            time.sleep(3)
    except BaseException:
        if ticket: ticket.unlink(missing_ok=True)
        raise
def release(held): pace.drop(held[0],held[2],held[1])
def go(tag,need,cmd,env,log,cwd=None):
    t=acquire(tag,need); low=gb(); peak=priv=0; load=[]; mine=[]; why=''; t0=time.time()
    try:
        with open(log,'w',encoding='utf8') as f:
            f.write('cmd: %s\nenv: %s\n'%(' '.join(map(str,cmd)),' '.join('%s=%s'%k for k in sorted(env.items()) if k[0].startswith('STREHL')))); f.flush()
            p=subprocess.Popen(list(map(str,cmd)),env=env,stdout=f,stderr=subprocess.STDOUT,creationflags=0x4000,cwd=cwd); q=psutil.Process(p.pid); psutil.cpu_percent(None)
            n=psutil.cpu_count(); last=0
            while p.poll() is None:
                low=min(low,gb())
                try:
                    fam=[q]+q.children(recursive=True); mi=[x.memory_info() for x in fam]
                    peak=max(peak,sum(m.peak_wset for m in mi)); priv=max(priv,sum(m.peak_pagefile for m in mi)); c=q.cpu_times(); cpu=c.user+c.system
                except psutil.Error: cpu=last
                load.append(psutil.cpu_percent(None)); last=cpu
                why='STOPPED under 10 GB' if low<10 else 'STOPPED after 15 minutes' if time.time()-t0>900 else ''
                if why:
                    for x in q.children(recursive=True): x.kill()
                    p.kill(); p.wait(); break
                time.sleep(.25)
    finally: release(t)
    s=time.time()-t0
    r=dict(tag=tag,exit=p.returncode,stopped=why,seconds=round(s,1),peak_working_set_gb=round(peak/2**30,2),peak_private_gb=round(priv/2**30,2),lowest_available_gb=round(low,1),
      host_load_percent_mean=round(sum(load)/max(1,len(load))),own_cpu_percent=round(100*last/n/s) if s else 0)
    note(json.dumps(r)); return r
def base_env(work):
    env={k:v for k,v in os.environ.items() if not k.upper().startswith(('STREHL_','RAYON_'))}
    return env|dict(LOCALAPPDATA=str(G/'local'),STREHL_CACHE_DIR=str(work/'cache'),TEMP=str(G/'temp'),TMP=str(G/'temp'))
def opt(a,k,d=None): return a[a.index(k)+1] if k in a else d
if __name__=='__main__':
    a=sys.argv[1:]
    if a[0]=='run':
        i=a.index('--'); work=G/'work'/a[1]; work.mkdir(parents=True,exist_ok=True)
        env=base_env(work); env['STREHL_CACHE_DIR']=str(G/'cache-fold')
        r=go(a[1],float(a[2]),a[i+1:],env,G/('log/%s.log'%a[1]),cwd=opt(a[:i],'--cwd')); sys.exit(0 if r['exit']==0 else 1)
    name,exe=a[1],G/'bin'/a[2]; cap,mapped=CAP[opt(a,'--stack','beetle')]
    work=G/'work'/name; shutil.rmtree(work,ignore_errors=True); work.mkdir(parents=True); out=G/'out'/name; out.mkdir(parents=True,exist_ok=True)
    env=base_env(work)|ENV|dict(STREHL_HIGHLIGHT_REPORT=str(work/'hl.jsonl'),STREHL_WARPMAP=str(work/'warpmap.txt'))
    for i,x in enumerate(a):
        if x=='--set': n,v=a[i+1].split('=',1); env[n]=v
    shutil.copyfile(mapped,work/'warpmap.txt')
    cmd=[exe,'stack',cap,'--merge','pyramid','--srgb','--out',out/'result.tiff','--linear-master',out/'master.tiff']
    if opt(a,'--keep'): cmd+=['--keep-window',opt(a,'--keep'),'--window-store',G/'store']
    before=[(p.name,p.stat().st_size,p.stat().st_mtime_ns) for p in sorted(pathlib.Path(cap).iterdir())]
    r=go(name,27,cmd,env,G/('log/%s.log'%name))
    r['input_unchanged']=before==[(p.name,p.stat().st_size,p.stat().st_mtime_ns) for p in sorted(pathlib.Path(cap).iterdir())]
    r['exe']=sha(exe); m=out/'master.tiff'; r['master']=sha(m) if m.exists() else None; res=out/'result.tiff'; r['result']=sha(res) if res.exists() else None
    (out/'run.json').write_text(json.dumps(r,indent=1)); note('%s master %s result %s input unchanged %s'%(name,r['master'],r['result'],r['input_unchanged'])); shutil.rmtree(work,ignore_errors=True)
    sys.exit(0 if r['exit']==0 else 1)
