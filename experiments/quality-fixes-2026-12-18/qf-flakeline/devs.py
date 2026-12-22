"""Several short develops under one hold of the lock: python -I devs.py <batch of @develop lines> (run.py's own develop, 12 minutes at most in one hold)."""
import sys, time, types
src = open('C:/strehl-scratch/impl/qf-glintsquares/flakes/run.py', encoding='utf-8').read().split("\nfor ln in open(sys.argv[1]")[0]
R = types.ModuleType('R'); exec(src, R.__dict__)
L = [l.split() for l in open(sys.argv[1], encoding='utf-8') if l.startswith('@develop')]
import pathlib
real_a, real_r = R.acquire, R.release
while True:
    L = [w for w in L if not pathlib.Path(w[1]).exists()]
    if not L: break
    t = real_a('develops ' + sys.argv[1].split('/')[-1]); t0 = time.time()
    try:
        R.acquire = lambda tag: t; R.release = lambda t: None
        while L and time.time() - t0 < 300: w = L.pop(0); R.develop(*w[1:5], dict(x.split('=', 1) for x in w[5:]))
    finally: real_r(t)
R.note('batch done ' + sys.argv[1])
