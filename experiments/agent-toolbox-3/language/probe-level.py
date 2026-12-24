"""Does the fold in stops lift the darks or the brights? Its levels against the engine's fold of the same
planes, in counts, in four crops of 512 x 512 merge places; then the memory of a session.
Reference: blur spreads light but keeps its sum, so the mean of a crop is nearly the same in every plane;
only what crosses the crop's border changes it. `blocks` compares 32 x 32 blocks with the planes' own range.
    python probe-level.py"""
import os, psutil
from common import *
import folds, looks
maps = [np.memmap(f, np.float32, 'r', shape=(13, 1408, 1792)) for f in sorted(folds.glob.glob(folds.DUMP + '/p2-f*-r0.f32'))]

CROPS = {'razor': (4231, 3064), 'pit': (4455, 1576), 'dust': (5575, 2376), 'edge': (6359, 3352)}
W, H = 1792, 1408
engine = np.fromfile(folds.DUMP + '/finish3-r0.f32', np.float32).reshape(12, H, W)[[i for q in folds.SITES for i in q]]
s = Session(EXE)
print('green, site (1, 0), in counts; the places are sorted into fifths by the engine\'s own light')
for name, (px, py) in CROPS.items():
    mx, my = (px + 200) // 2 - 1792, (py + 200) // 2 - 640
    x0, y0 = min(max(0, mx - 256), W - 512), min(max(0, my - 256), H - 512)
    folds.open_planes(s, 'p', 0, [x0, y0, x0 + 512, y0 + 512])
    b = s.run(lambda w: folds.all_sites(w, folds.in_stops), planes='p')[..., 5].ravel()
    a = engine[5, y0:y0 + 512, x0:x0 + 512].ravel()
    s.ask(cmd='drop', name='p')
    q = np.array_split(np.argsort(a), 5)
    print(f'  {name:6} median engine {np.median(a):7.1f}, in stops {np.median(b):7.1f}; mean {a.mean():7.1f}, {b.mean():7.1f}; fifths by median: '
          + ', '.join(f'{np.median(a[i]):.0f} -> {np.median(b[i]):.0f}' for i in q))
    box = lambda v: v.reshape(16, 32, 16, 32).mean((1, 3))
    P = np.stack([box(np.asarray(m[1, y0:y0 + 512, x0:x0 + 512], np.float64)) for m in maps])
    t = P.mean((1, 2))
    A, B = box(a.reshape(512, 512).astype(np.float64)), box(b.reshape(512, 512).astype(np.float64))
    mid = np.median(P, 0)
    print(f'         planes: mean of the crop, least {t.min():.1f}, middle {np.median(t):.1f}, greatest {t.max():.1f}; blocks over the brightest plane: engine {(A > P.max(0) * 1.02).mean():.1%}, in stops {(B > P.max(0) * 1.02).mean():.1%}; '
          f'under the darkest: engine {(A < P.min(0) * 0.98).mean():.1%}, in stops {(B < P.min(0) * 0.98).mean():.1%}; block level against the middle plane, stops, median: engine {np.median(np.log2((A + 24) / (mid + 24))):+.2f}, in stops {np.median(np.log2((B + 24) / (mid + 24))):+.2f}')
s.close()
s = Session(EXE); open_subject(s, 'jewel'); s.run(looks.shown(looks.opened), 'jewel', zoom=1)
for p in psutil.Process(os.getpid()).children():
    if p.name() == 'look-session.exe':
        print(f'session, jewel master, look run once at half size: peak {p.memory_info().peak_wset / 2**30:.2f} GB, {p.num_threads()} threads of {psutil.cpu_count()} logical processors')
s.close()
