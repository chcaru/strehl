"""Does the timing test of frame-trace fail on the lane's base too? Sixty runs with the machine loaded by eight spinning workers of my own,
then once with its 20 ms sleep made 45 ms (what a pause of 25 ms of the machine does)."""
import subprocess,sys,time,glob
from lock import held
B='C:/Program Files/Git/bin/bash.exe'; C='/c/strehl-scratch/impl/qf-review-keyarea/cargo-base.sh'; T='a_run_injects_due_events_at_their_targets_and_writes_once'
def cargo(*x): return subprocess.run([B,C,'test','--locked','-p','strehl-ui',*x],capture_output=True,text=True,encoding='utf8',errors='replace')
def build():
    r=cargo('--no-run'); print('build exit',r.returncode,(r.stderr or '')[-500:],flush=True); return r.returncode
if build(): sys.exit(1)
with held('flaky test on the base',6.0):
    r=cargo('--',T); print('plain:',r.returncode,[l for l in r.stdout.splitlines() if 'test result' in l and '0 passed' not in l or 'panicked' in l],flush=True)
    W=[subprocess.Popen([sys.executable,'-c','while 1: pass']) for _ in range(8)]
    try:
        n=0
        for i in range(60):
            r=cargo('--',T); n+=r.returncode!=0
        print('under load: failed',n,'of 60',flush=True)
    finally: [w.kill() for w in W]
p='G:/strehl-work/qf-review-keyarea/base/crates/strehl-ui/src/frame-trace-tests.rs'; s=open(p,encoding='utf8',newline='').read()
k=s.index('fn a_run_injects_due'); open(p,'w',encoding='utf8',newline='').write(s[:k]+s[k:].replace('from_millis(20)','from_millis(45)',1))
if build(): sys.exit(1)
with held('flaky test on the base, pause made',6.0):
    r=cargo('--',T); print('pause of 45 ms:',r.returncode,[l for l in (r.stdout+r.stderr).splitlines() if 'FAILED' in l or 'panicked' in l or 'left' in l or 'right' in l or 'not due' in l],flush=True)
