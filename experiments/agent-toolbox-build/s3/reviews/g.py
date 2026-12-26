"""g.py <log name> <GB to start> -- <command ...>: one card job in one of the PC's three slots, with this lane's folders."""
import contextlib, os, pathlib, re, shutil, subprocess, sys, threading, time
os.environ.update(OPENBLAS_NUM_THREADS='4', OMP_NUM_THREADS='4')
G='G:/strehl-work/tb-review-s3'; ROOT=pathlib.Path('C:/strehl-scratch/impl/locks'); LANE='tb-review-s3'
sys.path.insert(0,'G:/strehl-work/tb-review-s3/at-head/scripts/bench')
import pace

def room():
    said=subprocess.run(['powershell','-NoProfile','-ExecutionPolicy','Bypass','-File','C:/strehl-scratch/impl/root/mem.ps1'],capture_output=True,text=True).stdout
    found=re.search(r'room_gb=([\d.]+) available_gb=([\d.]+)',said)
    return min(map(float,found.groups())) if found else 0.

def enter(slot,what):
    ready=ROOT/f'.{LANE}-{os.getpid()}'; ready.mkdir(exist_ok=True)
    text=f'{LANE} {what} pid {os.getpid()} {time.strftime("%Y-%m-%d %H:%M:%S")}\n{pace.born()}\nthread {threading.get_ident()}\n'
    (ready/'owner.txt').write_text(text,'utf-8')
    try: ready.rename(ROOT/slot); return text
    except OSError: shutil.rmtree(ready,ignore_errors=True)

@contextlib.contextmanager
def held(what,need):
    queue=ROOT/'queue'; ticket=pace.take(queue,LANE,what); slot=text=None
    try:
        while not text:
            if not ticket.exists(): ticket=pace.take(queue,LANE,what)
            if ticket.name in pace.turns(queue)[:3] and not (ROOT/'quiet.flag').exists():
                free=[s for s in ('gpu.lock','gpu2.lock','gpu3.lock') if not (ROOT/s).exists()]
                if free and room()>=need:
                    for slot in free:
                        text=enter(slot,what)
                        if text: break
                    if text: break
            time.sleep(2)
        print('slot',slot,flush=True); yield
    finally: pace.drop(ticket,ROOT/(slot or 'gpu.lock'),text)

import ctypes
from ctypes import wintypes as W
class Basic(ctypes.Structure): _fields_=[('a',ctypes.c_int64),('b',ctypes.c_int64),('flags',W.DWORD),('c',ctypes.c_size_t),('d',ctypes.c_size_t),('e',W.DWORD),('f',ctypes.c_size_t),('g',W.DWORD),('h',W.DWORD)]
class Ext(ctypes.Structure): _fields_=[('basic',Basic),('io',ctypes.c_uint64*6),('m',ctypes.c_size_t*4)]
def job():
    """A box: whatever a job of mine starts is in it, and ends with it. Git Bash's children lose their parents' numbers."""
    k=ctypes.WinDLL('kernel32',use_last_error=True); k.CreateJobObjectW.restype=W.HANDLE
    k.SetInformationJobObject.argtypes=[W.HANDLE,ctypes.c_int,ctypes.c_void_p,W.DWORD]; k.AssignProcessToJobObject.argtypes=[W.HANDLE,W.HANDLE]; k.TerminateJobObject.argtypes=[W.HANDLE,W.UINT]
    h=k.CreateJobObjectW(None,None); e=Ext(); e.basic.flags=0x2000
    if not h or not k.SetInformationJobObject(h,9,ctypes.byref(e),ctypes.sizeof(e)): raise OSError(ctypes.get_last_error())
    return k,h
def run(cmd,env,log):
    """As pace.run, but a job that ends or is stopped takes all that it started with it, before the slot is given back."""
    began=time.time(); stopped=''; k,h=job()
    with open(log,'w',encoding='utf-8') as out:
        p=subprocess.Popen(cmd,env=env,stdout=out,stderr=subprocess.STDOUT,stdin=subprocess.DEVNULL,creationflags=pace.BELOW_NORMAL)
        try:
            if not k.AssignProcessToJobObject(h,int(p._handle)): raise OSError(ctypes.get_last_error())
            while p.poll() is None and not stopped:
                time.sleep(.5)
                if pace.available()<pace.STOP_GB: stopped='stopped: memory ran short'
                elif time.time()-began>pace.LIMIT_S: stopped='stopped after a quarter of an hour'
        finally: k.TerminateJobObject(h,1); p.wait(); time.sleep(1)
    if stopped or p.returncode: raise RuntimeError(f"{stopped or p.returncode}\n"+pathlib.Path(log).read_text('utf8','replace')[-3000:])

name,need=sys.argv[1],max(14,float(sys.argv[2])); cmd=sys.argv[sys.argv.index('--')+1:]
env={k:v for k,v in os.environ.items() if not k.upper().startswith('STREHL_')}
env|=dict(LOCALAPPDATA=G+'/local',TEMP=G+'/temp',TMP=G+'/temp',STREHL_CACHE_DIR=G+'/cache',STREHL_DECODE_THREADS='4',STREHL_READ_AHEAD_MB='2048',STREHL_PYRAMID_WORKERS='2')
env.pop('BENCH_LOCKS',None)
env|={k[2:]:v for k,v in os.environ.items() if k.startswith('X_')}
log=G+'/log/%s.log'%name
try:
    with held(name,need): run(cmd,env,log)
except RuntimeError as e: print(str(e)[-3500:]); sys.exit(1)
print(pathlib.Path(log).read_text('utf8','replace')[-3500:])
