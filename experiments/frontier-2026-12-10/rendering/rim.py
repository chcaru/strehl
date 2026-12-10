"""The band beside the silhouette: light the key lets through around the subject, by rendering.

  python rim.py <name> <scene pickle>

Solid subject: de-veiled luminance over 12 sigma of the ground's noise, opened by 2 px. Band: pixels 3 to 24 px
outside the solid subject where the product's key matte is over 0.5 (the key's margin). Display code (0-255,
coded luma) in the band for: A product default; B product with exposure raised to the body target; C the
proposed chain (pedestal subtracted, shrink below the ground's noise, body gain). Also the band's mean
colour in B (it has the ground pedestal's colour) and the share of the band over 4 codes (a visible rim).
"""
import json, pathlib, pickle, sys
import numpy as np
from scipy import ndimage as ndi
import rl, matte, pipe

name, scp = sys.argv[1], sys.argv[2]
d = rl.SCRATCH / 'm' / name
m = rl.Master(d / 'master.tiff')
mt = matte.Matte(d / 'key-on.tiff', d / 'key-off.tiff')
S = pickle.load(open(scp, 'rb'))
sc = pipe.Scene.__new__(pipe.Scene)
sc.m, sc.mt, sc.ped, sc.sy, sc.gain, sc.median, sc.top_master, sc.target, sc.lat, sc.shrink_k = m, mt, S['ped'], S['sy'], S['gain'], S['median'], S['top'], S['target'], None, 3.0
prod_gain = sc.target / (sc.median / (m.white - m.black))
acc = {k: [] for k in 'ABC'}
cols = []
T = 1024
n = 0
for y in range(0, m.H - T + 1, T):
    for x in range(0, m.W - T + 1, T):
        k = mt.rows(y, y + T, x, x + T)
        if not (0.02 < (k > 0.5).mean() < 0.98):
            continue
        v = m.crop(x, y, T, T)
        yl = rl.luma(v - sc.ped)
        solid = ndi.binary_opening(yl > 12 * sc.sy, iterations=2)
        dist = ndi.distance_transform_edt(~solid)
        band = (dist >= 3) & (dist <= 24) & (k > 0.5)
        if band.sum() < 500:
            continue
        p = m.place(v)
        kk = k[..., None]
        A = m.display(p, placed=True) * kk
        B = m.display(p * np.float32(prod_gain), placed=True) * kk
        C = sc.render(v, relief=False, style_on='luma') * kk
        for tag, im in (('A', A), ('B', B), ('C', C)):
            acc[tag].append(rl.luma(im)[band] * 255)
        cols.append(B[band].mean(0))
        n += 1
res = {'tiles': n}
for tag in 'ABC':
    a = np.concatenate(acc[tag])
    res[tag] = {'median': float(np.median(a)), 'p90': float(np.percentile(a, 90)), 'p99': float(np.percentile(a, 99)), 'share_over_4_codes': float((a > 4).mean()), 'n': int(a.size)}
    print('%s band (%d px over %d tiles): median %.2f codes, p90 %.2f, p99 %.1f, over 4 codes: %.3f' % (tag, a.size, n, res[tag]['median'], res[tag]['p90'], res[tag]['p99'], res[tag]['share_over_4_codes']))
c = np.mean(cols, 0)
res['B_band_colour'] = c.tolist()
print('B band mean display colour (coded R G B):', np.round(c * 255, 1), '| ground pedestal (master R G B):', S['ped'])
(pathlib.Path(__file__).resolve().parent / 'results' / ('rim-%s.json' % name)).write_text(json.dumps(res, indent=1))
