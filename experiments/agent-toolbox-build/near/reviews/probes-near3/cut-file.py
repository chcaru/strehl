"""h3.py: fold(finished=) with the green scarab's own cut file: without an address, with the right one, and with a wrong one; the steps read off it beside those of the picture that through gave."""
import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
import json, pathlib
sys.path.insert(0, 'C:/strehl-scratch/impl/wt/tb-near3-read/scripts')
import numpy as np
import bench
from bench import stack, through
def opened(folder, off=256):
    w = bench.window(folder).wide
    (x, y, a, b), (W, H) = w._rect, w._size
    left, top, right, low = off * bool(x), off * bool(y), off * (x + a < W), off * (y + b < H)
    w._place = [x + left, y + top, a - left - right, b - top - low]
    return w
S = stack('G:/strehl-work/qf-scarabglints/mixed-final/master.tiff')
t = through('green-scarab-a2', on=S, **json.loads(pathlib.Path('G:/strehl-work/qf-scarabglints/final/answers.json').read_text('utf-8')))
sys.path.insert(0, 'C:/strehl-scratch/impl/wt/tb-near3-read/experiments/agent-toolbox-build/near')
import tifffile
file = 'G:/strehl-work/qf-scarabglints/final/green-scarab-a2-glints.tif'
its = tifffile.imread(file); frame = t._told['frame']; print('the file', its.shape, 'the frame', frame, 'the photograph', S.size, flush=True)
W = pathlib.Path('G:/strehl-work/tb3-window/store3')
for d in ('0d51e890', '300be2a2'):
    f = next(p for p in W.iterdir() if p.name.startswith(d)); w = opened(f)
    size = tuple(w._size[::-1] if w.turn % 2 else w._size)
    print('window', d, w.where(0, 0), w.shape, 'of', size, flush=True)
    if size != tuple(S.size): continue
    whole = bench._finished(w, t); at = np.s_[0:w.shape[0], 0:w.shape[1]]
    cut = lambda a: a.cut(tuple(slice(o - c + q.start, o - c + q.stop) for o, c, q in zip(w.where(0, 0)[::-1], a.corner[::-1], at)))
    ref = cut(whole)
    for what in (file, its, (file, tuple(frame[:2])), (its, tuple(frame[:2])), (file, (0, 0)), (file, (frame[0] + 1, frame[1]))):
        try:
            a = bench._finished(w, what); got = cut(a)
            print('  ', type(what).__name__, what[1] if isinstance(what, tuple) else '', '-> read; px that differ from the right ones', int((np.abs(got - ref) > .5).any(-1).sum()), 'of', got.shape[0] * got.shape[1])
        except ValueError as why: print('  ', type(what).__name__, what[1] if isinstance(what, tuple) else '', '-> refused:', str(why)[:210])
