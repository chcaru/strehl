"""Exports n6, then Adaptive, the zooms and the field counts, in one hold.   python hold2.py"""
import subprocess, os, pathlib, sys, time
sys.dont_write_bytecode=True
import lock, contextlib
S=pathlib.Path('C:/strehl-scratch/impl/qf-keyarea'); X='G:/strehl-work/qf-keyarea/target/release/examples/qf-scratch.exe'
env={k:v for k,v in os.environ.items() if not k.upper().startswith(('STREHL_','RAYON_'))}; env.update(LOCALAPPDATA=str(S/'local'))
with lock.held('n6'):
    real=lock.held; lock.held=lambda what: contextlib.nullcontext()
    sys.argv=['run.py','n6.txt']; exec(open('run.py').read())
    lock.held=real
    for mode,b,at in (('adaptive','dfly',''),('adaptive','jav',''),('toggle','dfly',''),('zoom','dfly','7600,1024'),('zoom','jav','1700,3700')):
        t=time.time(); p=subprocess.run([X,mode,f'G:/strehl-work/qf-keyarea/in/{b}.tiff',f'rec/new/{b}-keep.strehl-edits.json',at,'full'],env=env,capture_output=True,text=True,creationflags=0x4000)
        print('==',mode,b,'exit',p.returncode,'%.0f s'%(time.time()-t)); print(p.stdout,p.stderr[-800:],flush=True)
