from kitm import *
# planted: the exact instant. The watcher of a dead job has read "ours", then another takes the dead one's lock/sign away and a living one stands there.
c = Case('plant', '1'); d = c.d; os.environ.update(BENCH_LOCKS=str(d), BENCH_HOME=str(d / 'home'), BENCH_LANE='x')
import pace, render
dead = 'dead job\nborn 999999 1700000000.123\nthread 1\nall that it started ends with it\n'
for what, new in (('gpu.lock', 'a living job\n' + pace.born() + '\n'), ('quiet.flag', 'raised by the waiter of the root, by hand\n'), ('quiet.flag', pace.FLAG + ': another whole job\n' + pace.born() + '\n')):
    f = d / what / 'owner.txt' if what == 'gpu.lock' else d / what; f.parent.mkdir(exist_ok=True); f.write_text(dead)
    real, n = pace._sure, [0]
    def sure(file):
        if file == f and not n[0]: n[0] = 1; f.write_text(new)          # what the others did meanwhile
        return real(file)
    pace._sure = sure; render._drop(999999, 1700000000.123); pace._sure = real
    print(what, 'of', new.splitlines()[0], '->', 'STILL THERE' if f.exists() else 'TAKEN AWAY BY THE WATCHER OF THE DEAD ONE')
    shutil.rmtree(d / 'gpu.lock', ignore_errors=True); (d / 'quiet.flag').unlink(missing_ok=True)
# planted: psutil refuses once while the job lives: does the watcher end the living job's programs and take its lock?
import psutil
p = subprocess.Popen([sys.executable, '-c', 'import subprocess, sys, time; subprocess.Popen([sys.executable, "-c", "import time; time.sleep(30)"]); time.sleep(30)']); time.sleep(1.5)
q = psutil.Process(p.pid); (d / 'gpu.lock').mkdir(); (d / 'gpu.lock/owner.txt').write_text('living\n' + pace.born(p.pid) + '\n')
kids = q.children(); real, n = psutil.Process.children, [0]
def children(self, recursive=False):
    n[0] += 1
    if n[0] == 2: raise psutil.AccessDenied(self.pid)
    return real(self, recursive)
psutil.Process.children = children; t = time.time(); render._watch(p.pid, q.create_time()); psutil.Process.children = real
print('watcher ended after %.1f s; job lives:' % (time.time() - t), p.poll() is None, '; its programs live:', [k.is_running() for k in kids], '; its lock:', (d / 'gpu.lock').exists())
p.kill(); [k.kill() for k in kids if k.is_running()]
