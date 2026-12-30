"""h4.py: nearer at 5104,3520 with the finish's px held as the older mask held them, and as today's does; the shot freed and not; and the same picture given as an array, which cannot know. And finished= with the scarab's cut file."""
import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
import json, os, pathlib, pickle, shutil
sys.path.insert(0, 'C:/strehl-scratch/impl/wt/tb-near3-read/scripts')
import numpy as np
import bench
from bench import stack, through, nearer, sharpest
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
a = pickle.loads((R / f"fold-mended-{said['key']}.pkl").read_bytes()); base = pickle.loads((R / 'fold-base.pkl').read_bytes())['light']
P = [(5104, 3520, 23)]
s = sharpest(w, at=P, into=base)
T = sys.modules['bench.through']
other = pathlib.Path('G:/strehl-work/tb-review-near2/store-held') / t._folder.name
if not other.exists():
    other.mkdir(parents=True)
    for f in t._folder.iterdir():
        if f.is_file() and not f.name.startswith('laid-') and f.name != 'held.npy': os.link(f, other / f.name)
    shutil.copyfile('G:/strehl-work/qf-mends2/store/through/black-jewel-beetle-b-deep-2880e8cc6074-de78cbee/drawn.npy', other / 'held.npy')
for name, one in (('as today holds', t), ('as the older mask held', T.Through(t.finish, S, other))):
    m = one.lay((w, a['light'], P), bare=True)
    for freed in (False, True):
        shot = one.lay((w, s, P), bare=True, freed=freed)
        q = nearer(one, m, P, shots=w, sharp=shot)
        print(name, '| shot freed' if freed else '| shot not freed', '| kept', m.drawn, '|', [dict(vars(p)) if hasattr(p, '__dict__') else p for p in (getattr(q, 'places', None) or getattr(q, 'all', []) or [])][:1], '\n', repr(q)[:900], flush=True)
    q = nearer(np.asarray(one.codes), np.asarray(m.codes), P, shots=w, sharp=np.asarray(shot.codes))
    print(name, '| given as arrays, shot freed |', repr(q)[:500], flush=True)
