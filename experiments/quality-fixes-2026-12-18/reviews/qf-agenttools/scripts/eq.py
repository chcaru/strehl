"""The author's own probe (its built program, read only) on two stacks it never saw: device fold against CPU fold, seven levels, a formula in a region."""
import subprocess,os
from jobs import *
P='G:/strehl-work/qf-agenttools/target/release/examples/probe.exe'; Q='C:/strehl-scratch/impl/qf-agenttools/'
t=acquire('formula-equality',27)
try:
    for st,c in (('jav',(128,128,1024,1024)),('dfly',(128,128,1024,1024))):
        d,n,rs=D[st]; w,h=rs[0]
        for hook,f in (('h-c0.03.wgsl','0'),('h-c0.03.wgsl','64'),('power','0')):
            if QUIET.exists(): note('quiet'); break
            e=dict(os.environ,PROBE_LEVELS='7',LOCALAPPDATA=str(S/'local')); 
            if f!='0': e['PROBE_FEATHER']=f
            hk=hook if hook=='power' else Q+hook
            p=subprocess.run([P,'fold',d,str(w),str(h),str(n),*map(str,c),str(S/'out/eq.f32'),hk,'256,256,512,512'],env=e,capture_output=True,text=True)
            note(f'{st} {hook} fade {f} exit {p.returncode} | '+' / '.join(l for l in p.stdout.splitlines() if 'values' in l or 'CPU fold' in l or 'round 2' in l or 'one core' in l)+(p.stderr[-300:] if p.returncode else ''))
finally: release(t)
