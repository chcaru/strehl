import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5, 1)
import os, time, json, pathlib, subprocess, collections, threading
# job.py tree kind name seconds log [key=value ...]
tree, kind, name, dur, log = sys.argv[1:6]; opt = dict(a.split('=', 1) for a in sys.argv[6:])
T = {'new': r'C:\strehl-scratch\impl\wt\tb-review-whole', 'old': r'G:\strehl-work\tb-review-whole\main'}.get(tree, tree)
sys.path.insert(0, T + r'\scripts\bench')
import pace, render
for k, v in opt.items():
    if hasattr(pace, k): setattr(pace, k, type(getattr(pace, k))(float(v)))
sim = opt.get('sim')
if sim:
    def told(i):
        for _ in range(50):
            try: return float(pathlib.Path(sim).read_text().split()[i])
            except Exception: time.sleep(.01)
    pace.room = lambda: (told(0), 200.); pace.available = lambda: told(1); render.available = pace.available
def ev(w):
    with open(log, 'a') as f: f.write(f'{time.time():.3f} {w} {kind} {name} {os.getpid()}\n')
Cost = collections.namedtuple('Cost', 'planes short twice private room free minutes said')
need = float(opt.get('need', 1)); cost = Cost(9, True, False, need, need, need, '1', None)
_t = time.time; _j = pathlib.Path(opt['jump'])
class Clock:
    def __getattr__(s, n): return getattr(time, n)
    def time(s):
        return _t() + (float(_j.read_text() or 0) if _j.exists() else 0)
pace.time = Clock()
turn = {'whole': lambda: pace.whole(name, cost), 'pace': lambda: pace.held(name, need), 'render': lambda: render.held(name, need)}[kind]
ev('ask')
for n in range(int(opt.get('times', 1))):
    with turn():
        ev('in')
        if opt.get('child'): subprocess.run(opt['child'].split('|'))
        if opt.get('spawn'):
            with pace.Started([sys.executable, '-c', f'import time; x = bytearray(int({opt["spawn"]} * 2**30)); time.sleep({dur})']) as p: p.wait()
        else: time.sleep(float(dur))
        ev('out')
ev('end')
