"""The review's own scripts (reviews/qf-lostdrawing/ on its branch) over this lane's arms. They run as they are; what they write goes to this
lane's folder. REVIEW names their folder.
    python -B mine.py gates <subject> extent|cost <arm> ...        its lost cells, and new and gone smooth light
    python -B mine.py gates <subject> ground8 <arm> ...            dark places after Develop, 8 bits, as developed and 2 stops brighter"""
import os
import pathlib
import runpy
import shutil
import sys
import numpy as np
name, script, *arms = sys.argv[1:]
MINE, REVIEW = pathlib.Path(os.environ['PITCARD']), pathlib.Path(os.environ['REVIEW'])
sys.path.insert(0, str(REVIEW))
import lib                                                                      # noqa: E402
theirs, theirs_fin, was = lib.arm, lib.fin, lib.OUT
lib.OUT, lib.HOME = MINE / 'review', MINE / 'store'
os.environ.update(BENCH_LANE='qf-pitcard', BENCH_STORE=str(MINE / 'store'), BENCH_HOME=str(MINE / 'home'), LOCALAPPDATA=str(MINE / 'local'),
                  TEMP=str(MINE / 'tmp'), TMP=str(MINE / 'tmp'))
(lib.OUT / name).mkdir(parents=True, exist_ok=True)
lib.HOME.mkdir(exist_ok=True)
for f in ('extent.npz', 'cost.npz'):
    if not (lib.OUT / name / f).exists():
        shutil.copy2(was / name / f, lib.OUT / name / f)


def my(before, other):
    def a(n, arm):
        file = MINE / 'out' / n / (before + lib.slug(arm) + '.npy')
        return np.load(file, mmap_mode='r') if file.exists() and arm != 'pits' else other(n, arm)
    return a


lib.arm, lib.fin = my('', theirs), my('finished-', theirs_fin)
if script != 'ground8':
    sys.argv = [script + '.py', name, *arms]
    runpy.run_path(str(REVIEW / (script + '.py')), run_name='__main__')
    raise SystemExit
S = lib.photograph(name)
x0, y0, *_ = lib.frame(name)
for n, x, y, hx, hy, what in (('scarab', 4763, 5299, 90, 80, 'bare ground'), ('scarab', 4817, 5109, 60, 60, 'bare ground'), ('scarab', 4640, 5380, 40, 60, 'by the leg'),
                              ('beetle', 5198, 3032, 30, 30, 'dark skin'), ('beetle', 5310, 2913, 40, 40, 'bare ground'), ('dragonfly', 3330, 5000, 60, 60, 'dark')):
    if n != name:
        continue
    at = max(x - x0 - 256 - hx, 0), max(y - y0 - 256 - hy, 0)
    s = np.s_[at[1]:y - y0 - 256 + hy, at[0]:x - x0 - 256 + hx]
    seen = {}
    for a in ('today', *arms):
        v = np.ascontiguousarray(lib.fin(n, a)[s])
        box = (x0 + 256 + at[0], y0 + 256 + at[1], v.shape[1], v.shape[0])
        seen[a] = [lib.drawn(S, box[0], box[1], v, box, lib.OWN[n] + e).astype(int) for e in (0., 2.)]
    for a in arms:
        d = (np.asarray(lib.arm(n, a)[s]) - np.asarray(lib.arm(n, 'today')[s])).mean((0, 1)).round(2)
        print('%s %d,%d %-12s %-12s %s DN;' % (n, x, y, what, a, d), '; '.join('%s: mean %s to %s of 255, greatest change %d' % (t, u.mean((0, 1)).round(2), v.mean((0, 1)).round(2), np.abs(u - v).max())
              for t, u, v in zip(('as developed', '2 stops brighter'), seen['today'], seen[a])), flush=True)
