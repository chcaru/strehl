"""The cause of the test that fails now and then, outside the test: a program starts a whole job in a child, then does small jobs of its own. The child that WAITS for its memory is ended by the refusal."""
import subprocess, sys, pathlib, time, os
B = 'C:/strehl-scratch/impl/wt/tb-review-wholejobs2/scripts/bench'; d = pathlib.Path('G:/strehl-work/tb-review-wholejobs2/tmp/parent'); import shutil; shutil.rmtree(d, ignore_errors=True); (d / 'queue').mkdir(parents=True); (d / 'slots.txt').write_text('3')
os.environ |= {'BENCH_LOCKS': str(d), 'BENCH_LANE': 'x'}; sys.path.insert(0, B); import pace
c = subprocess.Popen([sys.executable, '-c', f'''import sys, collections; sys.path.insert(0, {B!r}); import pace
pace.ONE = 'review2-parent'; pace.room = lambda: (30., 72.); pace.available = lambda: 60.
C = collections.namedtuple('C', 'private room free minutes least'); 
with pace.whole('a fill', C(34, 42, 27, '1', 37)): pass'''], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
time.sleep(6); print('the child waits:', c.poll() is None)
with pace.held('a small job of the parent', need=0): time.sleep(2.5)
time.sleep(1); print('after ONE small job of 2.5 s of its parent, the child still waits:', c.poll() is None); 
if c.poll() is None: c.kill()
print(c.stdout.read().strip()[-330:])
