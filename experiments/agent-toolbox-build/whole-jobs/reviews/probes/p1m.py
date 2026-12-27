from kitm import *
# race: many wholes, new smalls and old smalls asked at once and in a stream; old and new mixed
c = Case('race'); random.seed(1)
for i in range(6): c.go('G:\\strehl-work\\tb-review-whole\\mend', 'whole', f'W{i}', 1.0)
for i in range(6): c.go('G:\\strehl-work\\tb-review-whole\\mend', 'pace' if i % 2 else 'render', f'n{i}', .7, times=3)
for i in range(6): c.go('old', 'pace' if i % 2 else 'render', f'o{i}', .7, times=3)
ok = c.until(lambda: all(p.poll() is not None for p in c.ps.values()), 170)
print('ended all', ok, c.overlaps(), 'codes', {p.poll() for p in c.ps.values()}); time.sleep(3); print('left', c.left())
