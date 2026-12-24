"""One word moved in the focus fold: the mean over planes taken of stops instead of light.
Votes, sizes and planes are the same. Compared with the engine's own finished planes.
    python make-folds.py"""
from common import *
import folds
from scipy.ndimage import gaussian_filter

PLACES = [(4431, 3248), (4431, 3280), (4239, 3088), (4655, 1776), (5775, 2576), (6559, 3552)]
CROPS = {'razor': (4231, 3064), 'pit': (4455, 1576), 'dust': (5575, 2376), 'edge': (6359, 3352)}
W, H = 1792, 1408
maps = [np.memmap(f, np.float32, 'r', shape=(13, H, W)) for f in sorted(folds.glob.glob(folds.DUMP + '/p2-f*-r0.f32'))]
fine = lambda v: (lambda l: l - gaussian_filter(l, 2.0))(np.log2(np.maximum(v, 0) + folds.FLOOR))
master = tifffile.memmap(MASTERS['jewel'], mode='r')
shade = lambda v: (lambda g: (g / (1 + g)) ** (1 / 2.2))(np.maximum(v, 0) / 0.03)
engine = np.fromfile(folds.DUMP + '/finish3-r0.f32', np.float32).reshape(12, H, W)[[i for q in folds.SITES for i in q]]

s = Session(EXE)
rng = np.random.default_rng(3)
sheets = []
print('agreement of fine detail (in stops) with the one plane it agrees with best; 48 x 48 merge places')
for name, (px, py) in CROPS.items():
    mx, my = (px + 200) // 2 - 1792, (py + 200) // 2 - 640
    x0, y0 = min(max(0, mx - 256), W - 512), min(max(0, my - 256), H - 512)
    crop = [x0, y0, x0 + 512, y0 + 512]
    folds.open_planes(s, 'p', 0, crop)
    arms = {'engine': np.moveaxis(engine[:, y0:y0 + 512, x0:x0 + 512], 0, 2)}
    for a in ('in_light', 'in_stops'):
        arms[a] = s.run(lambda w: folds.all_sites(w, getattr(folds, a)), planes='p')
        print(name, a, 'below -1 DN:', f'{(arms[a] < -1).mean():.2%}', 'least', round(float(arms[a].min())), 'run', round(s.last['run_ms']), 'ms')
    s.ask(cmd='drop', name='p')
    ox, oy = (1792 + x0) * 2, (640 + y0) * 2
    # The planes are in the camera's own colours: one 3 x 3 matrix, fitted from the engine's fold to
    # the finished master on this crop, serves all three arms.
    done = np.asarray(master[oy:oy + 1024, ox:ox + 1024])
    e, t = folds.weave(arms['engine']).reshape(-1, 3), done.reshape(-1, 3)
    ok = (e.min(1) > 5) & (e.max(1) < 3000)
    k = 1 / (e[ok].max(1, keepdims=True) + 20)
    M = np.linalg.lstsq(e[ok] * k, t[ok] * k, rcond=None)[0]
    cut = np.s_[py - oy:py - oy + 400, px - ox:px - ox + 400]
    sheets.append(row(shade(done[cut]), *[shade(folds.weave(v)[cut] @ M) for v in arms.values()]))
    spots = [('hard', p) for p in PLACES if ox + 60 < p[0] < ox + 960 and oy + 60 < p[1] < oy + 960]
    bad = (arms['in_light'].min(2) < 0) | (np.abs(np.log2((np.maximum(arms['in_light'], 0) + 24) / (np.maximum(arms['engine'], 0) + 24))).max(2) > 0.3)
    n = 0
    while n < 6:
        qx, qy = rng.integers(30, 482, 2)
        if bad[qy - 24:qy + 24, qx - 24:qx + 24].mean() < 0.02: spots.append(('plain', (ox + 2 * qx, oy + 2 * qy))); n += 1
    for kind, (qx, qy) in spots:
        cx, cy = (qx - ox) // 2, (qy - oy) // 2
        win = np.s_[cy - 24:cy + 24, cx - 24:cx + 24]
        pl = [fine(np.asarray(m[1, y0 + cy - 32:y0 + cy + 32, x0 + cx - 32:x0 + cx + 32]))[8:-8, 8:-8].ravel() for m in maps]
        out = []
        for v in arms.values():
            d = fine(v[..., 5])[win].ravel()          # green, site (1, 0), which is plane 1
            c = [np.corrcoef(d, q)[0, 1] for q in pl]
            out.append(f'{max(c):.3f} (plane {int(np.argmax(c))})')
        print(f'  {name} {kind:5} {qx},{qy}: ' + '  '.join(f'{k} {o}' for k, o in zip(arms, out)))
save(np.concatenate([np.concatenate([q, np.ones_like(q[:8])]) for q in sheets])[:-8], 'pictures/fold-in-stops.png')
s.close()
