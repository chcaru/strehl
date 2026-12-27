from kit import *
import threading, contextlib, unittest.mock as mock
# clock jumps, sleep of the PC, seen by one whole job that waits for a small job of 60 s: patched clock inside the child
c = Case('clock'); src = (G / 'job.py').read_text()
(G / 'job-clock.py').write_text(src.replace("turn = {", "_t = time.time; _j = pathlib.Path(opt['jump'])\nclass Clock:\n    def __getattr__(s, n): return getattr(time, n)\n    def time(s):\n        return _t() + (float(_j.read_text() or 0) if _j.exists() else 0)\npace.time = Clock()\nturn = {", 1))
def one(jump, name):
    c = Case(name); j = c.d / 'jump.txt'
    c.go('new', 'pace', 'long', 25); c.until(lambda: c.saw('in', 'long'))
    p = subprocess.Popen([sys.executable, '-B', str(G / 'job-clock.py'), 'new', 'whole', 'W', '1', str(c.log), f'jump={j}', 'SETTLE_S=8', 'BACK_S=6', 'AGAIN_S=3', 'NEAR=2'], env=dict(c.env, BENCH_LANE='W'), stdout=open(c.d / 'out-W.txt', 'w'), stderr=subprocess.STDOUT); c.ps['W'] = p
    f = c.d / 'quiet.flag'; c.until(f.exists); t = time.time(); j.write_text(str(jump)); up = 0; ups = []; last = None
    while time.time() - t < 40 and not c.saw('in', 'W'):
        if f.exists() != last: last = f.exists(); ups.append((round(time.time() - t), 'up' if last else 'down'))
        time.sleep(.1)
    print(name, jump, 's:', ups, 'ran', c.saw('in', 'W'), f'after {time.time() - t:.0f} s; ended by itself', c.until(lambda: p.poll() is not None, 10), 'left', c.left()); c.stop()
one(3600, 'forward'); one(-3600, 'back')
