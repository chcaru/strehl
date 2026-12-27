from kit import *
import psutil
# a whole job is killed at each step; small jobs of old code and of new wait. How long until they go on, and what is left?
def run(name, when, extra=None, **o):
    c = Case('kill-' + name); t = time.time()
    if extra: extra(c)
    c.go('new', 'whole', 'W', 30, NEAR=3, spawn='.2', **o)
    if not c.until(lambda: when(c), 40): print(name, 'step not reached'); c.stop(); return
    w = psutil.Process(c.ps['W'].pid); kids = w.children(recursive=True)
    c.go('old', 'pace', 'old', .2); c.go('new', 'pace', 'new', .2); time.sleep(1.5)
    t = time.time(); w.kill()
    a = c.until(lambda: c.saw('in', 'old'), 40); ta = time.time() - t; b = c.until(lambda: c.saw('in', 'new'), 40); tb = time.time() - t; time.sleep(3)
    print(f'{name}: old goes on {a} after {ta:.1f} s, new {b} {tb:.1f} s; left {c.left()}; its programs live {[k.is_running() for k in kids]}'); c.stop()
flag = lambda c: (c.d / 'quiet.flag').exists()
run('ticket', lambda c: list(c.d.glob('whole/*.txt')) and not flag(c))
def small(c): c.go('new', 'pace', 'long', 14); c.until(lambda: c.saw('in', 'long'))
run('sign', flag, small)
run('locks-and-program', lambda c: c.saw('in', 'W'))
