"""python bars.py NAME REPS : the engine's own merge of a kept window again and again, each time with fresh noise of the one noise model laid on every plane; whole, and in two halves of the planes.
Runs under the lock (one ticket). Folds on the card. Keeps the merges, deletes the windows."""
import json, os, pathlib, shutil, subprocess, time, tempfile, psutil
from noise import *
G=pathlib.Path('G:/strehl-work/tb4-wild-stars'); LOCKS=pathlib.Path('C:/strehl-scratch/impl/locks'); LOCK,QUEUE,QUIET=LOCKS/'gpu.lock',LOCKS/'queue',LOCKS/'quiet.flag'; LANE='tb4-wild-stars'
def lock(need=12):
    t=None
    while True:
        if t is None: t=QUEUE/('%s-%s-%d.txt'%(time.strftime('%Y%m%dT%H%M%SZ',time.gmtime()),LANE,os.getpid())); t.write_text(LANE+' bars\n'); bad=None
        nm=sorted(x.name for x in QUEUE.iterdir())
        if nm and nm[0]==t.name and not LOCK.exists() and not QUIET.exists():
            if psutil.virtual_memory().available/2**30>=need:
                tmp=LOCKS/('.%s-%d'%(LANE,os.getpid())); tmp.mkdir(exist_ok=True); (tmp/'owner.txt').write_text('%s bars pid %d %s\n'%(LANE,os.getpid(),time.strftime('%Y-%m-%d %H:%M:%S')))
                try: tmp.rename(LOCK); return t
                except OSError: shutil.rmtree(tmp,ignore_errors=True)
            bad=bad or time.time()
            if time.time()-bad>90: t.unlink(missing_ok=True); t=None
        else: bad=None
        time.sleep(2)
def unlock(t):
    if 'pid %d '%os.getpid() in (LOCK/'owner.txt').read_text(): (LOCK/'owner.txt').unlink(); LOCK.rmdir()
    t.unlink(missing_ok=True)
n,R=sys.argv[1],int(sys.argv[2]); src=pathlib.Path('G:/strehl-work/tb3-window/store/'+KEPT[n]); W=bench.Window(src,turn=0).wide; about=W.about; S=about['sites']; prog='G:/strehl-work/tb3-window/bin/strehl-m3.exe'
N=len(W.frames); hh,ww=about['rect'][3],about['rect'][2]; out=G/'m'/f'{n}-reps'; out.mkdir(exist_ok=True)
def write(folder,seed):
    folder.mkdir(parents=True,exist_ok=True); rng=np.random.default_rng(seed); fr=[]; at=0
    with open(folder/'planes.bin','wb') as f:
        for k in range(N):
            r=W._read(k); p=r[:12]+(draw(r[:12],r[12],S,rng) if seed else 0); bl=[]
            for q in p:
                u=np.clip(np.rint(q),0,65535).astype('<u2') if seed else None
                if seed: f.write(u.tobytes()); bl.append([at,0]); at+=u.nbytes
                else: b=q.astype('<f4').tobytes(); f.write(b); bl.append([at,q.size+1]); at+=len(b)
            b=r[12].astype('<f4').tobytes(); f.write(b); bl.append([at,r[12].size+1]); at+=len(b); fr.append({**about['frames'][k],'blocks':bl})
    shutil.copyfile(src/'map.txt',folder/'map.txt'); shutil.copyfile(src/'whole.f32',folder/'whole.f32'); return fr
def fold(folder,fr,tag):
    (folder/'window.json').write_text(json.dumps({**about,'frames':fr})); o=folder/'o'; shutil.rmtree(o,ignore_errors=True)
    env={k:v for k,v in os.environ.items() if not k.upper().startswith('STREHL_')}|dict(LOCALAPPDATA=str(G/'tmp'/'settings'),STREHL_CACHE_DIR=str(G/'tmp'/'cache'),TEMP=str(G/'tmp'),TMP=str(G/'tmp'))
    q=subprocess.run([prog,'window',str(folder),'--on','card','--out',str(o),'--as-filled'],env=env,capture_output=True,text=True,errors='replace')
    if q.returncode: raise RuntimeError(q.stdout[-1500:]+q.stderr[-1500:])
    a=json.loads((o/'fold.json').read_text()); w,h=a['size']; L=np.fromfile(o/'light-card.f32','<f4').reshape(-1,h,w); np.save(out/f'{tag}.npy',L.astype(np.float32)); print(tag,a['at'],a['size'],L.shape,round(float(L.mean()),2),time.strftime('%H:%M:%S'),flush=True)
if __name__=='__main__':
    work=G/'tmp'/f'w-{n}'; t=None
    try:
        for s in range(0,R+1):
            fr=write(work,s); t=lock()
            try:
                for tag,sel in (('all',slice(None)),('even',slice(0,None,2)),('odd',slice(1,None,2))): fold(work,fr[sel],f'{tag}-{s}')
            finally: unlock(t); t=None
    finally:
        shutil.rmtree(work,ignore_errors=True)
