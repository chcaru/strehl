from kitm import *
import psutil
# two lanes that each ask for whole jobs in a row, and small jobs that wait: how long is the longest time in which no small job starts?
c = Case('row')
c.go('G:\\strehl-work\\tb-review-whole\\mend', 'pace', 's1', .2, times=400); c.go('old', 'pace', 's2', .2, times=400); time.sleep(3)
for l in ('A', 'B'): c.go('G:\\strehl-work\\tb-review-whole\\mend', 'whole', l, 2.0, times=12, ROW_S=20, REST_S=6)
c.until(lambda: c.saw('end', 'A') and c.saw('end', 'B'), 150)
e = c.ev(); w = [t for t, b, k, n in e if k == 'whole' and b == 'in']; s = [t for t, b, k, n in e if k != 'whole' and b == 'in']
t0, t1 = w[0], [t for t, b, k, n in e if k == 'whole' and b == 'out'][-1]
print(f'{len(w)} whole jobs in {t1 - t0:.0f} s; small jobs that started in that time: {sum(t0 < t < t1 for t in s)}'); c.stop()
# one lane alone, asking in a row
c = Case('row1'); c.go('G:\\strehl-work\\tb-review-whole\\mend', 'pace', 's1', .2, times=400); time.sleep(2); c.go('G:\\strehl-work\\tb-review-whole\\mend', 'whole', 'A', 2.0, times=5); c.until(lambda: c.saw('end', 'A'), 120)
e = c.ev(); w = [t for t, b, k, n in e if k == 'whole' and b == 'in']; s = [t for t, b, k, n in e if k != 'whole' and b == 'in']
print(f'one lane: {len(w)} whole jobs in {w[-1] - w[0]:.0f} s; small jobs started between them: {sum(w[0] < t < w[-1] for t in s)}'); c.stop()
# what a watcher holds
c = Case('hold'); c.go('G:\\strehl-work\\tb-review-whole\\mend', 'whole', 'W', 6); c.until(lambda: c.saw('in', 'W')); time.sleep(1)
for p in psutil.process_iter(['cmdline']):
    if '_watch' in (p.info['cmdline'] or []) and str(c.ps['W'].pid) in p.info['cmdline']:
        m = p.memory_info(); a = p.cpu_times(); time.sleep(4); b = p.cpu_times()
        print(f'watcher: private {m.private / 2**20:.0f} MB, in use {m.rss / 2**20:.0f} MB, {p.num_threads()} threads, {100 * (sum(b[:2]) - sum(a[:2])) / 4:.1f} % of one core'); q = p
c.until(lambda: c.ps['W'].poll() is not None); t = time.time(); print('ends', q.wait(20), f'{time.time() - t:.1f} s after its job')
