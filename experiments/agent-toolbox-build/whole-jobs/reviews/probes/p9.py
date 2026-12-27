from kit import *
import unittest.mock as mock, psutil, threading, contextlib
# 1. what running jobs give back: can it be read too high?  2. a wrapper chain counted twice  3. a holder's program that outlives the hold
c = Case('gives'); os.environ.update(BENCH_LOCKS=str(c.d), BENCH_HOME=str(c.d / 'home'), BENCH_LANE='x')
import pace
c.go('new', 'pace', 'plain', 12, spawn=1.0); c.until(lambda: c.saw('in', 'plain')); time.sleep(2)
print('one job whose program holds 1.0 GB -> gives', [round(v, 2) for v in pace._gives(c.d)]); c.stop(); time.sleep(3)
c = Case('gives2'); inner = '|'.join([sys.executable, '-B', str(G / 'job.py'), 'new', 'pace', 'inner', '10', str(c.log), 'spawn=1.0'])
c.go('new', 'pace', 'outer', .1, child=inner); c.until(lambda: c.saw('in', 'inner')); time.sleep(2)
print('a hold whose program takes a second hold, 1.0 GB in all -> gives', [round(v, 2) for v in pace._gives(c.d)])
for p in psutil.Process(c.ps['outer'].pid).children(recursive=True): p.kill()
c.stop()
