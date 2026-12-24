"""One window filled under the PC's lock: python fill.py name stack X,Y,W,H [map]"""
import os,sys,time,json,pathlib,subprocess,shutil,psutil
G=pathlib.Path('G:/strehl-work/tb4-wild-peel'); L=pathlib.Path('C:/strehl-scratch/impl/locks'); LANE='tb4-wild-peel'
name,stack,rect=sys.argv[1:4]; mp=sys.argv[4] if len(sys.argv)>4 else None; NEED=40; pid=os.getpid()
lock=L/'gpu.lock'; t=None; mine=False
def gb(): return psutil.virtual_memory().available/2**30
def ticket():
    p=L/'queue'/('%s-%s-%d.txt'%(time.strftime('%Y%m%dT%H%M%SZ',time.gmtime()),LANE,pid)); p.write_text(LANE+' fill '+name+'\n'); return p
work=G/'tmp'/('fill-'+name); work.mkdir(parents=True,exist_ok=True)
env={k:v for k,v in os.environ.items() if not k.upper().startswith(('STREHL_','RAYON_'))}
env|=dict(STREHL_GPU_FOLD='auto',STREHL_TEMPORAL_ENERGY='off',STREHL_DEPTH_MAP='on',STREHL_ALIGN_TILES='infocus',STREHL_HIGHLIGHT_SHIFT='fallback',
 STREHL_TONE_GROUND='key',STREHL_GROUND_REGION='robust',STREHL_PIXEL_SHIFT='remosaic',STREHL_PIXEL_SHIFT_ASSEMBLY='refused',STREHL_RESTORE_GLINTS='carry',
 STREHL_DECODE_THREADS='4',STREHL_READ_AHEAD_MB='2048',STREHL_PYRAMID_WORKERS='2',STREHL_HIGHLIGHT_REPORT=str(work/'hl.jsonl'),
 LOCALAPPDATA=str(work/'local'),STREHL_CACHE_DIR=str(work/'cache'),TEMP=str(G/'tmp'),TMP=str(G/'tmp'),STREHL_WARPMAP=str(work/'map.txt'))
if mp: shutil.copyfile(mp,work/'map.txt')
cmd=['G:/strehl-work/tb3-window/bin/strehl-m3.exe','stack',stack,'--merge','pyramid','--srgb','--out',work/'photo.tiff','--linear-master',work/'master.tiff',
 '--keep-window',rect+',1','--window-store',G/'store']
listing=lambda:[(p.name,p.stat().st_size,p.stat().st_mtime_ns) for p in sorted(pathlib.Path(stack).iterdir())]
before=listing()
try:
    give=time.time()+1500
    while gb()<NEED+1:                                # wait for memory before asking for a place, so nobody waits behind
        time.sleep(3)
        if time.time()>give: print('no memory in 25 minutes: given up',round(gb(),1)); sys.exit(2)
    t=ticket(); short=None
    while True:
        q=sorted(p.name for p in (L/'queue').glob('*.txt'))
        if q[:1]==[t.name] and not lock.exists() and not (L/'quiet.flag').exists():
            if gb()>=NEED:
                r=L/('.%s-%d'%(LANE,pid)); r.mkdir(exist_ok=True); (r/'owner.txt').write_text('%s fill %s pid %d %s\n'%(LANE,name,pid,time.strftime('%Y-%m-%d %H:%M:%S')))
                try: r.rename(lock); mine=True; break
                except OSError: shutil.rmtree(r)
            short=short or time.time()
            if time.time()-short>90: t.unlink(); print('memory',round(gb(),1),'to the back',flush=True); sys.exit(3)
        else: short=None
        time.sleep(2)
    print('started',time.strftime('%H:%M:%S'),'free GB',round(gb(),1),flush=True); t0=time.time(); low=99
    with open(G/('tmp/fill-%s.log'%name),'w',encoding='utf8') as f:
        p=subprocess.Popen(list(map(str,cmd)),env=env,stdout=f,stderr=subprocess.STDOUT,creationflags=0x4000)
        while p.poll() is None:
            low=min(low,gb())
            if low<10 or time.time()-t0>900: p.kill(); p.wait(); print('STOPPED',low,time.time()-t0,flush=True)
            time.sleep(.5)
finally:
    if mine: (lock/'owner.txt').unlink(); lock.rmdir()
    if t: t.unlink(missing_ok=True)
print('exit',p.returncode,'%.0f s'%(time.time()-t0),'lowest free %.1f'%low,'capture unchanged',before==listing())
os.system('grep "kept window" G:/strehl-work/tb4-wild-peel/tmp/fill-%s.log'%name)
