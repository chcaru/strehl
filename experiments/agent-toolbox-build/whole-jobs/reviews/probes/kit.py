import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5, 1)
import os, time, pathlib, subprocess, shutil, random
sys.path.insert(0, r'C:\strehl-scratch\impl\wt\tb-review-whole\scripts\bench')
G = pathlib.Path(r'G:\strehl-work\tb-review-whole')
class Case:
    def __init__(s, name, slots='3'):
        s.d = G / 'locks' / f'{name}-{time.strftime("%H%M%S")}'; (s.d / 'queue').mkdir(parents=True); (s.d / 'home').mkdir()
        if slots: (s.d / 'slots.txt').write_text(slots)
        s.log = s.d / 'log.txt'; s.log.write_text(''); s.ps = {}
        s.env = dict(os.environ, BENCH_LOCKS=str(s.d), BENCH_HOME=str(s.d / 'home'))
    def go(s, tree, kind, name, dur, lane=None, **opt):
        p = subprocess.Popen([sys.executable, '-B', str(G / 'job.py'), tree, kind, name, str(dur), str(s.log), *(f'{k}={v}' for k, v in opt.items())],
             env=dict(s.env, BENCH_LANE=lane or name), stdout=open(s.d / f'out-{name}.txt', 'w'), stderr=subprocess.STDOUT)
        s.ps[name] = p; return p
    def ev(s): return [(float(a), b, k, n) for a, b, k, n, _ in (l.split() for l in s.log.read_text(errors='replace').splitlines() if len(l.split()) == 5)]
    def saw(s, what, name): return any(b == what and n == name for _, b, _, n in s.ev())
    def until(s, f, t=60):
        end = time.time() + t
        while time.time() < end:
            if f(): return True
            time.sleep(.05)
        return False
    def out(s, name): return (s.d / f'out-{name}.txt').read_text(errors='replace')
    def left(s): return sorted(p.relative_to(s.d).as_posix() for p in (*s.d.glob('*.lock'), *s.d.glob('quiet*'), *s.d.glob('.*'), *s.d.glob('queue/*'), *s.d.glob('whole/*')) if p.name not in ('.sweep.lock',))
    def overlaps(s, killed={}):
        """most wholes at once, most smalls at once, times a whole ran beside anything. killed: name -> when."""
        spans, open_ = [], {}
        for t, b, k, n in s.ev():
            if b == 'in': open_[n] = (t, k)
            if b == 'out' and n in open_: a, k2 = open_.pop(n); spans.append((a, t, k2, n))
        for n, (a, k) in open_.items(): spans.append((a, killed.get(n, time.time()), k, n))
        w = m = bad = 0; pairs = []
        for a, _, k, n in spans:
            now = [x for x in spans if x[0] <= a < x[1]]
            wn = sum(x[2] == 'whole' for x in now); sn = len(now) - wn
            w, m = max(w, wn), max(m, sn)
            if wn and len(now) > 1: bad += 1; pairs.append([x[3] for x in now])
        return dict(jobs=len(spans), whole_at_once=w, small_at_once=m, whole_beside_other=bad, pairs=pairs[:3])
    def stop(s):
        for p in s.ps.values():
            if p.poll() is None: p.kill()
