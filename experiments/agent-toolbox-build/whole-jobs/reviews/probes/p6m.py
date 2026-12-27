from kitm import *
import psutil
seed = int(sys.argv[1]); random.seed(seed); c = Case(f'storm{seed}')
for i in range(7): c.go('G:\\strehl-work\\tb-review-whole\\mend', 'whole', f'W{i}', .8, NEAR=3, times=2, lane=f'L{i%3}')
for i in range(12): c.go('old' if i % 3 == 0 else 'G:\\strehl-work\\tb-review-whole\\mend', 'pace' if i % 2 else 'render', f's{i}', .5, times=3)
killed = {}; time.sleep(4)
# only new code is killed: an old pace.held leaves its lock for a person, as before
for n in random.sample([n for n in c.ps if n[0] == 'W' or int(n[1:]) % 3], 8):
    time.sleep(random.uniform(.3, 2)); p = c.ps[n]
    if p.poll() is None: p.kill(); killed[n] = time.time()
ok = c.until(lambda: all(p.poll() is not None for p in c.ps.values()), 130); time.sleep(3)
print('seed', seed, 'killed while alive', len(killed), 'all ended', ok, c.overlaps(killed), 'left', c.left()); c.stop()
