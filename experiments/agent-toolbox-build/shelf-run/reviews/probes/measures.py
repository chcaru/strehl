"""Do the tools that measure tell a planted fault on a REAL picture, and not only on a made one?

    python measures.py SIGNED RUNS        SIGNED: a copy where the tools are signed. RUNS: the folder of places.py, for its before.npy

Each line gives what was planted and what the tool said. Nothing is judged here.
"""
import importlib, os, pathlib, sys
if os.environ.get('MEMGUARD'):
    sys.path.insert(0, os.environ['MEMGUARD']); import memguard; memguard.limit(2.5)
sys.path.insert(0, str(pathlib.Path(sys.argv[1]) / 'scripts'))
import cv2
import numpy as np
importlib.import_module('bench'); S = importlib.import_module('bench.shelf')
runs, use = pathlib.Path(sys.argv[2]), lambda n: S.use(n, quiet=True)
scarab = np.load(runs / 'square-count-S/before.npy')
wing = np.array(np.load(runs / 'square-count-D/before.npy', mmap_mode='r')[2000:2900, 300:1200])

# 1. squares: a glint with a thin square line round it, laid over dark places of the real window
sq = use('square-count')
y, x = np.mgrid[-20:21, -20:21]
for name, pic in (('the scarab', scarab), ('the wing', wing)):
    top = np.maximum(pic, 0).max(-1); wide = cv2.blur(top, (41, 41)); level = float(np.median(top))
    rng = np.random.default_rng(3)
    for n in (0, 5, 20):
        for kind in ('square', 'round'):
            out, done = np.maximum(pic, 0).copy(), []
            for _ in range(5000):
                if len(done) == n: break
                i, j = int(rng.integers(45, pic.shape[0] - 45)), int(rng.integers(45, pic.shape[1] - 45))
                if wide[i, j] > 1.5 * level or any(abs(i - a) < 60 and abs(j - b) < 60 for a, b in done): continue
                box = np.s_[i - 20:i + 21, j - 20:j + 21]
                out[box] += (75 * level * np.exp(-(y ** 2 + x ** 2) / 9.7))[..., None].astype(np.float32)
                far = np.maximum(abs(y), abs(x)) if kind == 'square' else np.hypot(y, x)
                line = (far == 4) if kind == 'square' else abs(far - 5) < .6
                part = out[box]; part[line, 0] = np.minimum(part.max(2), 12 * level)[line] + 11 * level; part[far < (4 if kind == 'square' else 4.4), 0] *= .2
                done.append((i, j))
            got = sq(out)
            hit = sum(any(abs(a - b[1]) < 5 and abs(c - b[0]) < 5 for b in got['places']) for a, c in done)
            print(f'square-count, {name}: {len(done)} {kind} ones laid in -> {got["squares"]} squares of {got["glints"]} glints, {hit} of them at the places')

# 2. two versions of one picture
cp = use('compare-parts')
curve = lambda v: np.where(v <= .0031308, v * 12.92, 1.055 * np.maximum(v, 1e-9) ** (1 / 2.4) - .055)
back = lambda c: np.where(c <= .04045, c / 12.92, ((np.maximum(c, 0) + .055) / 1.055) ** 2.4)
for name, pic in (('the scarab', scarab), ('the wing', wing)):
    pic = np.clip(pic, 0, None); top = float(np.percentile(pic[::2, ::2], 99.5)); h, w = pic.shape[:2]
    for stops in (.25, .5, 1):
        other = pic.copy(); other[h // 4:h // 2, w // 2:3 * w // 4] *= 2 ** stops
        got = cp(pic, other); print(f'compare-parts, {name}: one sixteenth {stops} stops lighter -> {got["parts"][:3]}, {got["edges"]} edges')
    for codes in (12, 25):
        for soft in (0, 8, 20):
            m = np.zeros((h, w), np.float32); m[h // 2 - 100:h // 2 - 60, w // 3:w // 3 + 40] = 1
            m = cv2.blur(m, (soft, soft)) if soft else m
            other = (back(np.minimum(curve(np.minimum(pic / top, 1)), 1) + codes / 255 * m[..., None]) * top).astype(np.float32); base = (np.minimum(pic / top, 1) * top).astype(np.float32)
            got = cp(base, other); print(f'compare-parts, {name}: a patch of 40 px, {codes} codes, soft over {soft} px -> {got["edges"]} edges {got["new edges"][:2]}')
    print(f'compare-parts, {name}: the same picture twice -> {cp(pic, pic.copy())["parts"]}, {cp(pic, pic.copy())["edges"]} edges')

# 3. how faint a hair may be: more noise, a stronger hair
pl = use('plant')
for name, pic in (('the scarab', scarab), ('the wing', wing)):
    n = np.maximum(pic, 0).mean(-1); rng = np.random.default_rng(5); said = []
    for k in (0, .1, .2, .4):
        rough = (n * np.exp(k * rng.normal(size=n.shape))).astype(np.float32)
        got = pl(np.repeat(rough[..., None], 3, 2)); said.append((k, got['hair'], got['speck'], got['hairs found again, three times as strong']))
    print(f'plant, {name}: grain added, the least hair, the least speck, found:', said)

# 4. a mask by touches: what else it takes
mask = np.load(runs / 'like-these-S/mask.npy') > .5; n = np.maximum(scarab, 0); g = cv2.GaussianBlur(n, (0, 0), 1.5)
gold = (g[..., 1] > .12) & (g[..., 1] > 2.5 * g[..., 2])
near = cv2.dilate(gold.astype(np.uint8), np.ones((9, 9), np.uint8)) > 0
print(f'like-these, the scarab: it takes {mask.mean():.3f} of the picture; {(mask & gold).sum() / gold.sum():.2f} of the gold light; {(mask & ~near).sum() / mask.sum():.2f} of what it takes lies more than 4 px off any gold')
