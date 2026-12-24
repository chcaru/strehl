"""What every timing of this lane stands behind: nobody at the PC, the quiet flag up, the lock held, the host's load before and after.
Nothing here times anything. `python gate.py` prints what the gate sees now, and whether it would let the timings start."""
import contextlib, ctypes, json, os, re, statistics, subprocess, sys, threading, time
sys.dont_write_bytecode = True
import psutil
import common
from common import say
from lock import LOCK, QUIET
PROBE = 'C:/strehl-scratch/impl/root/idle.ps1'
class Refused(SystemExit): pass
class Stopped(Exception): pass

class LII(ctypes.Structure): _fields_ = [('n', ctypes.c_uint32), ('t', ctypes.c_uint32)]
def idle():      # the probe's own reading, without the second that PowerShell takes: between samples
    i = LII(8); ctypes.windll.user32.GetLastInputInfo(ctypes.byref(i)); return ((ctypes.windll.kernel32.GetTickCount() - i.t) & 0xffffffff) / 1000
def probe():
    """The root's probe, then the whole host's load over three seconds in which nothing of this lane works."""
    o = subprocess.run(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', PROBE], capture_output=True, text=True).stdout
    m = re.search(r'idle_s=(-?[\d,.]+) wow=(\d+)', o)
    if not m: raise Refused('the idle probe gave no answer: ' + o[:200])
    return dict(idle_s=float(m[1].replace(',', '')), wow=int(m[2]), load=psutil.cpu_percent(3.0), free_gb=round(common.avail(), 1))
def why_not(p):
    return [w for bad, w in ((p['idle_s'] < 300, 'idle_s is %.0f, under 300' % p['idle_s']), (p['wow'] != 0, 'wow is %d' % p['wow']),
                             (not QUIET.exists(), 'the quiet flag is not up (only the root raises it)')) if bad]
def still():
    """Between samples: may this go on? Cheap, no process started."""
    if idle() < 300: raise Stopped('somebody is at the PC')
    if not QUIET.exists(): raise Stopped('the quiet flag came down')
@contextlib.contextmanager
def slot(what):
    """The gate, then the lock. Under the quiet flag nobody queues, so a lock that is held means that something still runs: refused."""
    p = probe(); no = why_not(p)
    if no: raise Refused('no timing is started: ' + '; '.join(no))
    try: LOCK.mkdir()
    except FileExistsError: raise Refused('no timing is started: the lock is held by ' + (LOCK / 'owner.txt').read_text() if (LOCK / 'owner.txt').exists() else 'no timing is started: the lock is held')
    try:
        (LOCK / 'owner.txt').write_text('qf-keyarea %s pid %d %s\n' % (what, os.getpid(), time.strftime('%Y-%m-%d %H:%M:%S')))
        yield p
    finally:
        (LOCK / 'owner.txt').unlink(missing_ok=True); LOCK.rmdir()

class Peak:
    """The most private memory and the largest working set of one process between `with` and its end, read every 10 ms. Windows' own peak
    of private bytes is read beside it: it never falls, so for a process watched from its start it misses nothing between two readings."""
    def __init__(self, pid): self.p, self.stop = psutil.Process(pid), threading.Event(); self.private = self.working = self.system = 0; self.n = 0
    def read(self):
        m = self.p.memory_info(); self.private, self.working, self.system = max(self.private, m.private), max(self.working, m.wset), max(self.system, m.peak_pagefile); self.n += 1
        return m.private
    def loop(self):
        with contextlib.suppress(psutil.Error):
            while not self.stop.wait(.01): self.read()
    def __enter__(self): self.before = self.read(); self.t = threading.Thread(target=self.loop, daemon=True); self.t.start(); return self
    def __exit__(self, *_): self.stop.set(); self.t.join()
GB = 1e9
def cpu(pid): t = psutil.Process(pid).cpu_times(); return t.user + t.system
def at_rest(pid, limit=120):
    """Until the process has worked less than a tenth of one processor for a whole second: nothing of the last change is left."""
    end, calm, was = time.time() + limit, 0, cpu(pid)
    while time.time() < end:
        time.sleep(.25); now = cpu(pid); calm = calm + 1 if now - was < .025 else 0; was = now
        if calm >= 4: return
    raise RuntimeError('the program does not come to rest')
def median(v): return statistics.median(v)
if __name__ == '__main__':
    p = probe(); no = why_not(p); print(json.dumps(p)); print('the timings would start' if not no else 'refused: ' + '; '.join(no))
