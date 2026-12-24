"""python measure.py : numbers on the files as handed over, opened again (TIFF, and the full JPEG for the ground). numbers.json"""
import sys, json, cv2, numpy as np, tifffile
from see import dec, load
from where import D, W
from hand_over import framed
a8 = framed(np.load(D + 'alpha.npy')); m = a8 > 127; far = cv2.dilate((a8 > 0).astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (41, 41))) == 0
u = np.load(D + 'up.npy', mmap_mode='r'); mir = np.concatenate([cv2.GaussianBlur(np.asarray(u[y:y + 1056]).max(-1), (0, 0), 3) * 14848 > 2048 for y in range(0, 9504, 1056)]); mir = framed(mir.astype(np.uint8)) & m > 0
hot = np.concatenate([cv2.GaussianBlur(np.asarray(u[y:y + 1056]).max(-1), (0, 0), 3) * 14848 > 14848 for y in range(0, 9504, 1056)]); hot = framed(hot.astype(np.uint8)) & m > 0
fill = framed((cv2.imread(D + 'fill.png', 0) > 0).astype(np.uint8)) > 0
print('ground %.1f %% of the frame, animal %.1f, mirrors %.2f %% of the animal, hottest %.2f, filled %.2f' % (100 * far.mean(), 100 * m.mean(), 100 * mir.sum() / m.sum(), 100 * hot.sum() / m.sum(), 100 * (fill & m).sum() / m.sum()))
half = np.zeros(m.shape, np.uint8); H = m.shape[0]
Y, X = np.mgrid[4500 - 604:7500 - 604, 0:m.shape[1]]; c = 3250 - 45 * (Y + 604 - 3400) / 4600 - 100                    # the two wing cases, rows 4500 to 7500, 100 to 900 px from the seam
res = {}
for n in sys.argv[2:] or ('bar', 'a-captured', 'b-lacquer', 'c-two-halves'):
    a = tifffile.imread(W + 'out/' + n + '.tiff'); v = a.max(-1); j = load(W + 'out/' + n + '.jpg').max(-1); l = np.empty(m.shape, np.float32); C = np.empty(m.shape, np.float32)
    for y in range(0, H, 500):
        t = cv2.cvtColor(a[y:y + 500].astype(np.float32) / 65535, cv2.COLOR_RGB2Lab); l[y:y + 500] = t[..., 0]; C[y:y + 500] = np.hypot(t[..., 1], t[..., 2])
    fine = np.concatenate([l[y:y + 1000] - cv2.GaussianBlur(l[y:y + 1000], (0, 0), 6) for y in range(0, H, 1000)])
    s = l[4500 - 604:7500 - 604]; ok = m[4500 - 604:7500 - 604]; L_, R_ = s[ok & (c - X > 100) & (c - X < 900)].mean(), s[ok & (X - c > 100) & (X - c < 900)].mean()
    r = dict(ground_zero=100 * (v[far] == 0).mean(), ground_max=v[far].max() / 257, jpeg_ground_max=int(j[far].max()), median=np.median(l[m]), p90=np.percentile(l[m], 90), under_1=100 * (l[m] < 1).mean(),
             white=100 * (a.min(-1)[m] > .98 * 65535).mean(), one_channel=100 * (v[m] > .996 * 65535).mean(), mirror_median=np.median(l[mir]), mirror_spread=np.percentile(l[mir], 95) - np.percentile(l[mir], 5), mirror_fine=fine[mir].std(),
             mirror_chroma=np.median(C[mir]), mirror_one_channel=100 * (v[mir] > .996 * 65535).mean(), hot_fine=fine[hot].std(), hot_chroma=np.median(C[hot]), hot_one_channel=100 * (v[hot] > .996 * 65535).mean(), chroma_15_35=np.median(C[m & (l > 15) & (l < 35)]), left_wing=L_, right_wing=R_)
    res[n] = {k: round(float(q), 2) for k, q in r.items()}; print(n, res[n], flush=True)
json.dump(res, open(W + (sys.argv[1] if len(sys.argv) > 1 else 'numbers.json'), 'w'), indent=1)
