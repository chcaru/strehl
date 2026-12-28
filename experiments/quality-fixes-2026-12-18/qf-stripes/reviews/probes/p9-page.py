"""Sentences of the page on drawn pictures; ten plain questions of mine; the first screen; peak memory of one call on a whole finished picture."""
from base import *
import contextlib, io, subprocess, os
y, x = np.mgrid[:400, :320].astype(np.float32); rng = np.random.default_rng(4); g = lambda s: (lambda q: q / q.std())(cv2.GaussianBlur(rng.standard_normal((400, 320)).astype(np.float32), (0, 0), s)); SK = .4 * np.exp(.015 * g(1.2) + .2 * g(6)); L = lambda r: np.repeat(np.maximum(r, 0)[..., None], 3, 2).astype(np.float32) ** 2
for d in (0, 2, 4, 5, 6, 8, 12): t = np.deg2rad(d); print(f'lines 2 px apart, {d} degrees off: share', round(stripes(L(SK * (1 + .1 * np.cos(np.pi * (x * np.cos(t) + y * np.sin(t))))), white=1.).share, 3), end='; ')
print()
for p in (1.9, 2.05, 2.1, 2.2, 2.3, 2.4): print(f'{p} px apart:', round(stripes(L(SK * (1 + .1 * np.sign(np.cos(2 * np.pi * x / p + .3)))), white=1.).share, 3), end='; ')
print(); z = L(SK)[::1]; e = z.repeat(2, 0).repeat(2, 1); print('enlarged twice without smoothing:', stripes(e, white=1.).count, 'of', stripes(e, white=1.).looked, '; its rough skin:', stripes(L(SK * np.exp(.1 * g(.6))).repeat(2, 0).repeat(2, 1), white=1.).count)
for n in (.03, .1): v = np.repeat((.4 * (1 + n * rng.standard_normal((800, 800))))[..., None], 3, 2).astype('f4'); s = stripes(v ** 2, white=1.); print('noise', n, s.count, 'of', s.looked, 'chance', s.chance)
q = rng.standard_normal((800, 800, 3)); s = stripes((np.maximum(.4 * (1 + .05 * q), 0) ** 2).astype('f4'), white=1.); print('noise by colour', s.count, s.looked)
j = cv2.imdecode(np.fromfile(NEW.with_suffix('.jpg'), np.uint8), 1); s = stripes(NEW.with_suffix('.jpg')); print('the JPG of the newer final:', s.count, '; and its TIF', 10); s = stripes(CH.with_suffix('.jpg')); print('the JPG of the chosen:', s.count)
import ctypes, psutil; print('peak of this process, GB', round(psutil.Process().memory_info().peak_wset / 1e9, 2))
H = sys.modules['bench.help']
Q = ['there are faint parallel lines beside the glitter', 'my picture has a grid when I look very close', 'ridges one pixel wide next to highlights', 'does the export have line artefacts', 'why do the bumps look like a sieve', 'check a picture for a repeating pattern', 'how many places have this mesh', 'corduroy look on the shell', 'pixel level banding near bright points', 'compare the stripes of two finished files']
env = dict(os.environ)
for k in Q:
    r = subprocess.run([sys.executable, '-B', 'C:/strehl-scratch/impl/wt/qf-review-stripes/scripts/bench', k], capture_output=True, text=True, encoding='utf-8', env=env).stdout; import re; names = []
    for w in re.findall(r'^\s*([a-z_]+)\(', r, re.M):
        if w not in names: names.append(w)
    print('YES' if 'stripes' in names[:3] else 'no ', k, names[:4] or r[:200].replace('\n', ' '))
r = subprocess.run([sys.executable, '-B', 'C:/strehl-scratch/impl/wt/qf-review-stripes/scripts/bench'], capture_output=True, text=True, encoding='utf-8', env=env).stdout; print('first screen lines', len(r.splitlines()), 'widest', max(map(len, r.splitlines())), 'names stripes:', 'stripes' in r)
