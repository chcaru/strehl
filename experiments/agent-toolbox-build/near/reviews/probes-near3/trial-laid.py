"""h2.py old|new: the 122 mends laid by the bench of 500e00fc0 and by the head, each from its own store, without the card (bare: the folded light as it is, by the trial's own mask). Prints the name of the laid picture, which is a hash of all that went in, and the sha of its px."""
import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
import hashlib, json, os, pathlib, pickle
which = sys.argv[1]
sys.path.insert(0, {'new': 'C:/strehl-scratch/impl/wt/tb-near3-read/scripts', 'old': 'G:/strehl-work/tb-review-near2/old/scripts'}[which])
import numpy as np, cv2
import bench
from bench import stack, through
def opened(folder, off=256):
    w = bench.window(folder).wide
    (x, y, a, b), (W, H) = w._rect, w._size
    left, top, right, low = off * bool(x), off * bool(y), off * (x + a < W), off * (y + b < H)
    w._place = [x + left, y + top, a - left - right, b - top - low]
    return w
S = stack('G:/strehl-work/qf-pitcard/whole/beetle-unset/master.tiff')
t = through('black-jewel-beetle-b-deep', on=S)
R = pathlib.Path('G:/strehl-work/qf-mends2/clean-122n'); said = json.loads((R / 'record.json').read_text('utf-8'))
w = opened('G:/strehl-work/qf-mends2/store-clean/14889b9a5701f28257c2f7ca')
a = pickle.loads((R / f"fold-mended-{said['key']}.pkl").read_bytes())
x0, y0 = w.where(0, 0)
import ast
src = pathlib.Path('G:/strehl-work/tb-review-near2/n3/mends.py').read_text('utf-8')      # the trial's own way to its mask
space = {'np': np, 'cv2': cv2, 'SOFT': 6}
for node in ast.parse(src).body:
    if isinstance(node, ast.FunctionDef) and node.name in ('mask', 'left'): exec(compile(ast.Module([node], []), 'mends', 'exec'), space)
m = space['mask'](a['laid'], said['discs'], x0, y0)
print(which, len(said['mends']), 'mends;', int((m > 0).sum()), 'px of mask', flush=True)
one = t.lay((w, a['light'], m), bare=True)
sha = lambda f: hashlib.sha256(pathlib.Path(f).read_bytes()).hexdigest()
print('held.npy', sha(t._folder / 'held.npy')[:16], 'the lane\'s', sha('G:/strehl-work/qf-mends2/store/through/black-jewel-beetle-b-deep-2880e8cc6074-de78cbee/held.npy')[:16])
for n in ('toned.npy', 'picture.npy', 'clean-deep.npy', 'held-by.npy'): print(n, sha(t._folder / n)[:16], 'the lane\'s', sha('G:/strehl-work/qf-mends2/store/through/black-jewel-beetle-b-deep-2880e8cc6074-de78cbee/' + n)[:16], flush=True)
print('laid as', one._file, 'px', hashlib.sha256(np.ascontiguousarray(one.codes).tobytes()).hexdigest()[:16], '; px kept', one.drawn, '; stumps', len(one.stumps), hashlib.sha256(json.dumps(one.stumps, default=str).encode()).hexdigest()[:12])
b = np.asarray(t.codes[y0:y0 + w.shape[0], x0:x0 + w.shape[1]]); c = np.asarray(one.codes[y0:y0 + w.shape[0], x0:x0 + w.shape[1]])
print('px moved', int((b != c).any(-1).sum()))
seven = np.load('G:/strehl-work/qf-mends2/edges-122b/beetle-seven.npy', mmap_mode='r')
v = np.asarray(seven[y0:y0 + w.shape[0], x0:x0 + w.shape[1]])
print('beside the trial itself (with the glint layer and the restoration): px that differ', int((c != v).any(-1).sum()), 'px that the trial moved', int((b != v).any(-1).sum()))
print(repr(one)[-1500:])
