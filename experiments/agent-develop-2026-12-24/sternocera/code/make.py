"""python make.py MASTER.tiff NAME : from a linear master to the pictures, in out/NAME/ . Every hand-set number: hand.py.
Four threads; the grading step was measured at 1.6 GB, the others were not. The bar is Strehl's own develop and is not made here."""
import os, sys, subprocess
from where import W
src, name = sys.argv[1:3]; here = os.path.dirname(os.path.abspath(__file__)); o = W + 'out/' + name + '/'; os.makedirs(o, exist_ok=True)
env = dict(os.environ, MASTER=name, OMP_NUM_THREADS='4', OPENBLAS_NUM_THREADS='4', MKL_NUM_THREADS='4')
def go(*a): print(*a, flush=True); subprocess.check_call([sys.executable, os.path.join(here, a[0]), *a[1:]], env=env)
go('prepare.py', src, name); go('clean.py'); go('mend.py')
for look, f in (('tone_only', 'a-tone-only'), ('showpiece', 'b-showpiece'), ('deep', 'b-deep'), ('full_light', 'c-full-light')):
    go('grade.py', look, o + f + '.tiff'); go('hand_over.py', o + f + '.tiff', name + '/' + f)
