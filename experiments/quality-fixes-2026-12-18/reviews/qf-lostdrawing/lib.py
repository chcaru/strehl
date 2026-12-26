"""Shared by the review of qf-lostdrawing. The lane's arrays are read only. Upright: rows y, columns x of the full picture. Folds lie 256 px inside the kept window."""
import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(5)
import json, os, pathlib
import numpy as np, cv2
ME = pathlib.Path('G:/strehl-work/qf-review-pitfit/ld'); OUT = ME / 'out'; HOME = ME / 'home'
L = pathlib.Path('G:/strehl-work/qf-lostdrawing/out'); KEPT = pathlib.Path('G:/strehl-work/tb3-window/store3')
W = pathlib.Path('C:/strehl-scratch/impl/wt/qf-review-pitdiscs'); sys.path.insert(0, str(W / 'scripts'))
os.environ.update(BENCH_STORE=str(HOME), BENCH_HOME=str(HOME), BENCH_LANE='qf-review-pitdiscs', BENCH_PROGRAM='G:/strehl-work/tb3-window/bin/strehl-f8.exe', BENCH_LOCKS='C:/strehl-scratch/impl/locks')
for k in ('LOCALAPPDATA', 'TEMP', 'TMP'): os.environ[k] = str(ME / 'local')
MASTER = {'scarab': 'G:/strehl-work/qf-glintring/out/unset-gs/master.tiff', 'dragonfly': 'G:/strehl-work/qf-glintring/out/unset-dfly/master.tiff', 'beetle': 'G:/strehl-work/qf-pitfloor/masters/be-off/master.tiff'}
OWN = {'scarab': .5, 'dragonfly': 0., 'beetle': 0.}
SUBJECTS = 'dragonfly', 'beetle', 'scarab'
OFF = 256
_h = {}
def head(n):
    if n not in _h: _h[n] = json.loads((KEPT / n / 'window.json').read_bytes())
    return _h[n]
def frame(n):
    X, Y, w, h = (2 * v for v in head(n)['rect']); return Y, 2 * head(n)['grid'][0] - w - X, h, w
slug = lambda s: s.replace(', ', '-').replace(' ', '-')
def arm(n, a): return np.load(OUT / n / 'form1.npy', mmap_mode='r') if a == 'form1' else np.load(L / n / (slug(a) + '.npy'), mmap_mode='r')
def fin(n, a): return np.load(L / n / (slug('finished ' + a) + '.npy'), mmap_mode='r')
def numbers(n): return [f['plane'] for f in head(n)['frames']]
_f = {}
def block(n, q):
    w, h = head(n)['rect'][2:]; N = w * h
    if n not in _f: _f[n] = open(KEPT / n / 'planes.bin', 'rb')
    g = _f[n]; g.seek(q[0]); l = q[1]
    if l > N: return np.frombuffer(g.read(4 * N), '<f4').reshape(h, w)
    p = np.frombuffer(g.read(2 * N), '<u2').astype('f4'); at = np.frombuffer(g.read(4 * l), '<u4'); p[at] = np.frombuffer(g.read(4 * l), '<f4'); return p.reshape(h, w)
def plane(n, k, colours=(0, 1, 2)):
    """The kept plane at index k, upright, [y, x, colour], sensor steps over black."""
    w, h = head(n)['rect'][2:]; out = np.empty((2 * h, 2 * w, len(colours)), 'f4')
    for (dx, dy, c), q in zip(head(n)['sites'], head(n)['frames'][k]['blocks']):
        if c in colours: out[dy::2, dx::2, colours.index(c)] = block(n, q)
    return np.ascontiguousarray(np.rot90(out))
def matrix(n): return np.load('G:/strehl-work/qf-review-joinblack/r4/matrix-%s.npy' % n).astype('f4')
def photograph(n):
    import bench, shutil
    e = {'renders': [MASTER[n]], 'turn': 1}
    if n == 'scarab': shutil.copyfile('G:/strehl-work/tb3-eye-and-hand/gs/owner-edits.json', HOME / 'scarab-edits.json'); e['settings'] = str(HOME / 'scarab-edits.json')
    (HOME / 'stacks.json').write_text(json.dumps({'stacks': {n: e}})); return bench.stack(n)
def drawn(S, x, y, a, box, ev):
    """8 bit picture of `box` (x, y, w, h) of the photograph with light `a` laid in at x, y."""
    from bench import develop
    def light(p):
        o = p.light.copy(); px, py = p.at; h, w = a.shape[:2]; x0, y0, x1, y1 = max(px, x), max(py, y), min(px + o.shape[1], x + w), min(py + o.shape[0], y + h)
        if x0 < x1 and y0 < y1: o[y0 - py:y1 - py, x0 - px:x1 - px] = a[y0 - y:y1 - y, x0 - x:x1 - x]
        return o
    return (np.asarray(develop(light, {'exposure': ev}, like=S).crop(box)) / 257).round().astype('u1')
def seen(n, a, t): return np.load(OUT / n / ('seen-%s-%s.npy' % (slug(a), t)), mmap_mode='r')       # upright, over the folds' own px
TONES = {'n': 0., 'd': -2.5, 'b': 2.}
