"""Off, on, on, off on the green scarab in one hold, with the fold's trace; load noted. python timing.py"""
import re, subprocess, sys, os, time, shutil
import psutil
sys.argv = [sys.argv[0], 'empty.txt']
import run
def idle():
    return subprocess.run(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', 'C:/strehl-scratch/impl/root/idle.ps1'], capture_output=True, text=True).stdout.strip()
os.environ['TICKET'] = ''
t = run.acquire('timing')
real_acquire, real_release = run.acquire, run.release
run.acquire, run.release = (lambda tag: t), (lambda t: None)
try:
    for tag, on in (('t-off1', 0), ('t-on1', 1), ('t-on2', 1), ('t-off2', 0)):
        s = idle(); run.note('timing %s before: %s' % (tag, s))
        if int(re.search(r'idle_s=([\d,]+)', s).group(1).replace(',', '')) < 300 or run.QUIET.exists():
            run.note('timing stopped: the PC is in use'); break
        w = {'STREHL_ALIGN_CHOICE': '-', 'STREHL_WARPMAP': 'C:\\strehl-scratch\\impl\\qf-review-glintsquares\\maps\\%s\\warpmap.txt' % tag, 'STREHL_FOLD_TRACE': '1'}
        if on: w['STREHL_GLINT_LAYER_RIM'] = 'measured'
        psutil.cpu_percent()
        run.job(tag, 'D:\\StrehlCaptures\\stack-1796268703331-23913', w)
        run.note('timing %s host cpu over the run %.0f %%' % (tag, psutil.cpu_percent()))
        (run.SCR / 'runs' / tag / 'master.tiff').unlink(missing_ok=True)
finally:
    real_release(t)
