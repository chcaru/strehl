"""python make.py MASTER.tiff : from the linear master (9504 x 6336, lying on its side) to the three pictures in out/. The bar: bars.py, under the lock."""
import os, sys, subprocess, time
import numpy as np, tifffile, psutil
from where import D, W
env = dict(os.environ, OMP_NUM_THREADS='4', OPENBLAS_NUM_THREADS='4'); here = os.path.dirname(os.path.abspath(__file__)); os.makedirs(D, exist_ok=True); os.makedirs(W + 'out', exist_ok=True)
def go(*a):
    t = time.time(); p = psutil.Popen([sys.executable, os.path.join(here, a[0]), *a[1:]], env=env); top = 0
    while p.poll() is None:
        try: top = max(top, p.memory_info().rss)
        except psutil.Error: pass
        time.sleep(.1)
    assert not p.returncode; print(a[0], a[1:2], '%.0f s, working set at most %.1f GB' % (time.time() - t, top / 2 ** 30), flush=True)
np.save(D + 'up.npy', np.ascontiguousarray(np.rot90(tifffile.TiffFile(sys.argv[1]).pages[0].asarray(), 1)))
for s in ('mask.py', 'matte.py', 'clean.py'): go(s)
for look, n in (('tone_only', 'a-captured'), ('deep', 'b-lacquer'), ('matched', 'c-two-halves')):
    f = W + 'look/' + look + '.tiff'; go('grade.py', look, f); go('hand_over.py', f, n)
