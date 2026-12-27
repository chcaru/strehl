from kit import *
import psutil
# small jobs of other lanes keep the slots busy; a detached program asks: a new one each time, or the same one again
c = Case('never'); 
for i in range(4): c.go('new', 'pace', f's{i}', 2.0, times=30)
c.until(lambda: len(list(c.d.glob('gpu*.lock'))) >= 2, 10); time.sleep(2)
B = 'C:/Program Files/Git/usr/bin/bash.exe'; tree = pathlib.Path(r'C:\strehl-scratch\impl\wt\tb-review-whole\scripts\bench').as_posix()
code = f'''import sys, time, collections
sys.path.insert(0, {tree!r}); import pace
pace.ONE = 'review-never'; pace.NEAR = 2; pace.room = lambda: (200., 200.); pace.available = lambda: 60.; pace.guard = lambda r: None
C = collections.namedtuple('C', 'planes short twice private room free minutes said'); cost = C(9, True, False, 34, 42, 27, '1', None)
again = int(sys.argv[1]); t = time.time()
for n in range(again):
    try:
        with pace.whole('detached', cost, say=lambda s: None): print('RAN after', n, 'refusals,', round(time.time() - t, 1), 's', flush=True)
        break
    except pace.Inside: print('refused', flush=True); time.sleep(1)
'''
(c.d / 'ask.py').write_text(code)
def ask(n, log): subprocess.Popen([B, '-c', f'export PATH=/usr/bin:$PATH; nohup "{sys.executable.replace(chr(92), "/")}" -B {c.d.as_posix()}/ask.py {n} > {c.d.as_posix()}/{log} 2>&1 &'], env=dict(c.env, BENCH_LANE='det'))
for i in range(12): ask(1, f'n{i}.txt'); time.sleep(1.2)
time.sleep(2); r = [(c.d / f'n{i}.txt').read_text().strip() for i in range(12)]; print('a new detached program each time, 12 tries:', r.count('refused'), 'refused;', [x for x in r if x != 'refused'])
ask(40, 'same.txt'); c.until(lambda: 'RAN' in (c.d / 'same.txt').read_text() if (c.d / 'same.txt').exists() else False, 40); print('the same program asks again:', (c.d / 'same.txt').read_text().split('\n')[-2:])
c.stop() if hasattr(c, 'stop') else None; print('left', c.left())
p = [q for q in psutil.process_iter(['cmdline']) if any(x.endswith('go.py') for x in q.info['cmdline'] or []) and 'python' in q.name()]
print('my waiting program: line of parents', [[x.name() for x in q.parents()] for q in p])
