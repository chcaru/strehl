"""Candidates for a disc by hand, in the mask outside the windows: python -B spots.py <folder of the mix>       it finds, an eye decides
violet  px that hold less than half of the least green that the cure has within 2 px, and are red, violet or blue; joined over 2 px gaps
flat    dim skin (under .3) where the drawing of 1 to 3 px of the mix is under .45 of the cure's over 7 px, 60 px joined or more
pale    skin or scale of little colour in the cure (least over most over .45), blurred by 2 px, that is under .75 as light in the mix, 40 px joined or more"""
from base import *
import csv, json                                                                # noqa: E401
import mask as M

folder = pathlib.Path(sys.argv[1]); m = np.rot90(np.load(folder / 'mask.npy', mmap_mode='r'), 1); on = np.ascontiguousarray(m >= 26).astype(np.uint8)
for n in ('scarab-1', 'scarab-2', 'scarab-3'):
    w = arms.place(n, 256); (x, y), (h, wd) = w.where(0, 0), w.shape; on[y:y + h, x:x + wd] = 0
n, lab, st, _ = cv2.connectedComponentsWithStats(cv2.dilate(on, M.disc(6)), None, None, None, 8, cv2.CV_32S); found = {'violet': [], 'flat': [], 'pale': []}
d = lambda v: blur(np.sqrt(np.maximum(v[..., 1], 0)), .8) - blur(np.sqrt(np.maximum(v[..., 1], 0)), 3.); rms = lambda v: np.sqrt(cv2.blur(v * v, (7, 7)))
for i in range(1, n):
    x, y, w, h = (int(v) for v in st[i][:4]); x, y = max(0, x - 8), max(0, y - 8); w, h = w + 16, h + 16; c, v = (strip(f, y, x, h, w) for f in (MASTER['cure'], folder / 'master.tiff')); mine = (on[y:y + h, x:x + w] > 0) & (lab[y:y + h, x:x + w] == i)
    least = cv2.erode(c[..., 1], M.disc(2)); r, g, b = np.moveaxis(v, -1, 0); q = mine & (g < .5 * least) & (np.maximum(r, b) > 1.25 * np.maximum(g, 0)) & (least > .004)
    a, z = rms(d(v)), rms(d(c)); f = mine & (blur(c.max(2), 2) < .3) & (a < .45 * z) & (z > .006)
    B, V = blur(c, 2), blur(v, 2); p = mine & (B.min(2) > .45 * B.max(2)) & (B.max(2) > .015) & (V.max(2) < .75 * B.max(2))
    for what, t, least_px in (('violet', cv2.dilate(q.astype(np.uint8), M.disc(1)), 1), ('flat', f.astype(np.uint8), 60), ('pale', p.astype(np.uint8), 40)):
        k, l, s, mid = cv2.connectedComponentsWithStats(t, None, None, None, 8, cv2.CV_32S)
        for j in range(1, k):
            px = int({'violet': q, 'flat': f, 'pale': p}[what][l == j].sum())
            if px >= least_px: yy, xx = np.nonzero(l == j); found[what].append((x + round(xx.mean()), y + round(yy.mean()), px, int(np.ceil(np.hypot(xx - xx.mean(), yy - yy.mean()).max()))))
for k in found: found[k].sort(key=lambda t: -t[2]); print(k, len(found[k]), 'places,', sum(t[2] for t in found[k]), 'px:', found[k][:70])
json.dump(found, open(folder / 'spots.json', 'w'))
