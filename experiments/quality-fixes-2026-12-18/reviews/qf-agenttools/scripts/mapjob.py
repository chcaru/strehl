"""The map door on real planes, under the lock."""
import subprocess,os
from jobs import *
X='G:/strehl-work/qf-review-agenttools/target/release/examples/mapdoor.exe'
t=acquire('map-door',27)
try:
    note('map door start load %.0f %%'%psutil.cpu_percent(1))
    for st,r,arms in (('dfly',0,['=none','=tool:0.03:32:512,64,768,512','none','tool:0.03:0:512,64,768,512','tool:0.01:32:512,64,768,512','zero:0-20','absent:0-20','zero:30-30','absent:30-30']),
                      ('jav',1,['none','zero:0-8','absent:0-8','zero:0-40','absent:0-40'])):
        if QUIET.exists(): note('quiet'); break
        d,n,rs=D[st]; w,h=rs[r]; q=time.time()
        p=subprocess.run([X,d,str(r),str(w),str(h),str(n),str(S/'out'/f'M-{st}'),*arms],env=dict(os.environ,LOCALAPPDATA=str(S/'local')),capture_output=True,text=True)
        print(p.stdout); note(f'{st} map door exit {p.returncode} {time.time()-q:.0f} s '+(p.stderr[-500:] if p.returncode else '')); open(S/'mapdoor.txt','a').write(st+'\n'+p.stdout)
finally: release(t)
