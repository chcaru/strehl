"""The level fault of the fold in stops, and two repairs: does the level come right, and is the detail kept?
    python probe-repair.py"""
from common import *
import folds
from scipy.ndimage import gaussian_filter
PLACES = [(4431, 3248), (4431, 3280), (4239, 3088), (4655, 1776), (5775, 2576), (6559, 3552)]
CROPS = {'razor': (4231, 3064), 'pit': (4455, 1576), 'dust': (5575, 2376), 'edge': (6359, 3352)}
W, H = 1792, 1408
maps = [np.memmap(f, np.float32, 'r', shape=(13, H, W)) for f in sorted(folds.glob.glob(folds.DUMP + '/p2-f*-r0.f32'))]
engine = np.fromfile(folds.DUMP + '/finish3-r0.f32', np.float32).reshape(12, H, W)[[i for q in folds.SITES for i in q]]
master = tifffile.memmap(MASTERS['jewel'], mode='r')
fine = lambda v: (lambda l: l - gaussian_filter(l, 2.0))(np.log2(np.maximum(v, 0) + folds.FLOOR))
shade = lambda v: (lambda g: (g / (1 + g)) ** (1 / 2.2))(np.maximum(v, 0) / 0.03)
box = lambda v: v.astype(np.float64).reshape(16, 32, 16, 32).mean((1, 3))
s = Session(EXE); sheets = []
for name, (px, py) in CROPS.items():
    mx, my = (px + 200) // 2 - 1792, (py + 200) // 2 - 640
    x0, y0 = min(max(0, mx - 256), W - 512), min(max(0, my - 256), H - 512)
    folds.open_planes(s, 'p', 0, [x0, y0, x0 + 512, y0 + 512])
    arms = {'engine': np.moveaxis(engine[:, y0:y0 + 512, x0:x0 + 512], 0, 2)}
    for a in ('in_light', 'in_stops', 'held', 'levelled'): arms[a] = s.run(lambda w: folds.all_sites(w, getattr(folds, a)), planes='p')
    s.ask(cmd='drop', name='p')
    cube = np.stack([np.asarray(m[1, y0:y0 + 512, x0:x0 + 512]) for m in maps])
    P = np.stack([box(c) for c in cube]); mid = P.mean((1, 2))
    ox, oy = (1792 + x0) * 2, (640 + y0) * 2
    print(f'{name}: mean of the crop over the planes {mid.min():.0f} to {mid.max():.0f}')
    for k, v in arms.items():
        B = box(v[..., 5]); out = []
        for qx, qy in PLACES:
            if not (ox + 60 < qx < ox + 960 and oy + 60 < qy < oy + 960): continue
            cx, cy = (qx - ox) // 2, (qy - oy) // 2
            d = fine(v[..., 5])[cy - 24:cy + 24, cx - 24:cx + 24].ravel()
            out.append('%.3f' % max(np.corrcoef(d, fine(c[cy - 32:cy + 32, cx - 32:cx + 32])[8:-8, 8:-8].ravel())[0, 1] for c in cube))
        print(f'  {k:9} mean {v[..., 5].mean():7.1f}; blocks over every plane {(B > P.max(0) * 1.02).mean():6.1%}, under every plane {(B < P.min(0) * 0.98).mean():6.1%}; detail at the hard places {" ".join(out)}')
    e, t = folds.weave(arms['engine']).reshape(-1, 3), np.asarray(master[oy:oy + 1024, ox:ox + 1024]).reshape(-1, 3)
    ok = (e.min(1) > 5) & (e.max(1) < 3000); k = 1 / (e[ok].max(1, keepdims=True) + 20)
    M = np.linalg.lstsq(e[ok] * k, t[ok] * k, rcond=None)[0]
    cut = np.s_[py - oy:py - oy + 400, px - ox:px - ox + 400]
    sheets.append(row(*[shade(folds.weave(arms[a])[cut] @ M) for a in ('engine', 'in_stops', 'held', 'levelled')]))
save(np.concatenate([np.concatenate([q, np.ones_like(q[:8])]) for q in sheets])[:-8], 'pictures/fold-repair.png')
s.close()
