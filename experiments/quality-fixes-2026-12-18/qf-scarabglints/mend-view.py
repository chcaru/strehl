"""One place in merge light: the cure, the one-exposure master, the mix, and the cure with the mask's lines at 1, 50 and 99 %: python -B mend-view.py <folder of the mix> <out.png> <times> <stops brighter> x,y,half ..."""
from base import *
F = pathlib.Path(sys.argv[1]); S, up = int(sys.argv[3]), 2 ** float(sys.argv[4]); new = next(G.glob('whole/green-scarab/*/master.tiff')); mask = np.rot90(np.load(F / 'mask.npy', mmap_mode='r'), 1); rows = []
for p in sys.argv[5:]:
    x, y, r = map(int, p.split(',')); t = [strip(f, y - r, x - r, 2 * r, 2 * r) for f in (MASTER['cure'], new, F / 'master.tiff')]; w = float(np.quantile(t[0].max(2), .98)) / up; m = cv2.resize(np.array(mask[y - r:y + r, x - r:x + r]), None, fx=S, fy=S, interpolation=cv2.INTER_NEAREST)
    t = [cv2.resize((np.clip(np.maximum(v, 0) / w, 0, 1) ** (1 / 2.2) * 255).round().astype(np.uint8)[..., ::-1], None, fx=S, fy=S, interpolation=cv2.INTER_NEAREST) for v in (*t, t[0])]
    for level, colour in ((3, (255, 0, 255)), (128, (255, 255, 255)), (252, (0, 0, 255))): cv2.drawContours(t[3], cv2.findContours((m >= level).astype(np.uint8), cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)[0], -1, colour, 1)
    rows.append(np.hstack([np.pad(v, ((0, 6), (0, 4), (0, 0))) for v in t]))
W = max(r.shape[1] for r in rows); cv2.imwrite(sys.argv[2], np.vstack([np.pad(r, ((0, 0), (0, W - r.shape[1]), (0, 0))) for r in rows]))
if len(sys.argv) > 5 and sys.argv[5].startswith('1887,'):                       # the hollow of the blue band: drawing over light in strips 5 px wide, as in mend-try.py, of the mix as it was written
    v = strip(F / 'master.tiff', 7784, 1818, 148, 148); g = np.sqrt(np.maximum(v[..., 2], 0)); d = (blur(g, .6) - blur(g, 1.6)) ** 2
    print(*(f'{a},{b}: {np.sqrt(d[s].mean()) / g[s].mean():.3f}' for a, b in ((1893, 7861), (1897, 7861), (1901, 7861), (1905, 7861), (1892, 7880)) for s in [np.s_[b - 7784 - 5:b - 7784 + 6, a - 1818 - 2:a - 1818 + 3]]))
