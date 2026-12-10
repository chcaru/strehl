"""Fine-detail transfer of the tone variants, by tone zone (the audit's coherent band gain).

  python measure_tone.py <name> <scene pickle> [c values ...]

Tiles: a 4 x 3 grid of 1024 px tiles over the frame. Zones from the product's default placement of the
master (luminance, Gaussian 4 px): dark < 0.02, mid 0.02-0.25, bright 0.25-1, glint > 1 (white = 1); subject
only (key matte > 0.99, eroded 4 px).

Two measures per variant and zone, finest band b0 (2-6 px periods) and b2 (8-25 px):
  log   coherent gain of the band of log2 luminance, output against input: 1 = local contrast kept in ratio
        terms, c = compressed like a global gamma would
  code  rms of the band of displayed coded luma (what the viewer sees), relative to the product default's
"""
import json
import pathlib
import pickle
import sys
import numpy as np
from scipy import ndimage as ndi
import rl, tone, matte, pipe

name, scp = sys.argv[1], sys.argv[2]
cs = [float(v) for v in sys.argv[3:]] or [0.6]
d = rl.SCRATCH / 'm' / name
m = rl.Master(d / 'master.tiff')
mt = matte.Matte(d / 'key-on.tiff', d / 'key-off.tiff')
S = pickle.load(open(scp, 'rb'))
sc = pipe.Scene.__new__(pipe.Scene)
sc.m, sc.mt, sc.ped, sc.sy, sc.gain, sc.median, sc.top_master, sc.target, sc.lat, sc.shrink_k = m, mt, S['ped'], S['sy'], S['gain'], S['median'], S['top'], S['target'], S['lat'], 3.0
prod_gain = sc.target / (sc.median / (m.white - m.black))
T = 1024
xs = [int(v) for v in np.linspace(200, m.W - T - 200, 4)]
ys = [int(v) for v in np.linspace(200, m.H - T - 200, 3)]
ZONES = [('dark', 0, 0.02), ('mid', 0.02, 0.25), ('bright', 0.25, 1.0), ('glint', 1.0, 1e9)]
acc = {}


def add(key, zone, band, ab, aa, bb, n):
    a = acc.setdefault((key, zone, band), np.zeros(4))
    a += (ab, aa, bb, n)


def lumacode(dv):
    return rl.luma(dv)


for y in ys:
    for x in xs:
        v = m.crop(x, y, T, T)
        k = mt.rows(y, y + T, x, x + T)
        subj = ndi.binary_erosion(k > 0.99, iterations=4)
        if subj.mean() < 0.05:
            continue
        p0 = m.place(v)
        y0 = ndi.gaussian_filter(rl.luma(p0), 4)
        variants = {'A default': (p0, m.display(p0, placed=True)),
                    'B exposure': (p0 * np.float32(prod_gain), m.display(p0 * np.float32(prod_gain), placed=True))}
        pb = sc.body(v)
        variants['C body+lum'] = (pb, pipe.finish_lum(pb, 0.5, sc.top(False), m.limit(), m.contrast))
        for c in cs:
            sc.set_relief(c)
            pr = tone.apply(sc.lat, pb, x, y)
            variants['D relief c%.2f' % c] = (pr, pipe.finish_lum(pr, 0.5, sc.top(True), m.limit(), m.contrast))
            pg = tone.global_curve(pb, np.log2(sc.target), np.log2(sc.target), c)
            # global gamma above the body only, to match the relief's asymmetric compression
            lg = tone.logl(pb)
            piv = np.log2(sc.target)
            ev = np.where(lg > piv, (c - 1) * (lg - piv), 0.0)
            pg = pb * np.exp2(ev)[..., None].astype(np.float32)
            variants['G gamma c%.2f' % c] = (pg, pipe.finish_lum(pg, 0.5, sc.top(True), m.limit(), m.contrast))
        lin = tone.logl(pb)
        bin_log = rl.bands(lin, [1, 2, 4])
        code0 = rl.bands(lumacode(variants['A default'][1]), [1, 2, 4])
        for key, (plin, disp) in variants.items():
            bl = rl.bands(tone.logl(plin), [1, 2, 4])
            bc = rl.bands(lumacode(disp), [1, 2, 4])
            for zn, lo, hi in ZONES:
                msk = subj & (y0 >= lo) & (y0 < hi)
                if msk.sum() < 2000:
                    continue
                for bi, bn in ((0, 'b0'), (2, 'b2')):
                    a, b = bin_log[bi][msk].astype(np.float64), bl[bi][msk].astype(np.float64)
                    add(key, zn, bn + ' log', float((a * b).sum()), float((a * a).sum()), 0.0, int(msk.sum()))
                    a, b = code0[bi][msk].astype(np.float64), bc[bi][msk].astype(np.float64)
                    add(key, zn, bn + ' code', float((a * b).sum()), float((a * a).sum()), float((b * b).sum()), int(msk.sum()))
res = {}
keys = []
for (key, zn, bn) in acc:
    if key not in keys:
        keys.append(key)
print('%-18s %-7s | log-contrast gain b0 b2 | displayed contrast rms vs default b0 b2 | coherent code gain b0 | share' % ('variant', 'zone'))
tot = sum(acc[(keys[0], zn, 'b0 log')][3] for zn, _, _ in ZONES if (keys[0], zn, 'b0 log') in acc)
for key in keys:
    for zn, _, _ in ZONES:
        if (key, zn, 'b0 log') not in acc:
            continue
        g0 = acc[(key, zn, 'b0 log')]; g2 = acc[(key, zn, 'b2 log')]
        c0 = acc[(key, zn, 'b0 code')]; c2 = acc[(key, zn, 'b2 code')]
        row = {'log_b0': g0[0] / g0[1], 'log_b2': g2[0] / g2[1], 'code_rms_b0': float(np.sqrt(c0[2] / c0[1])), 'code_rms_b2': float(np.sqrt(c2[2] / c2[1])),
               'code_gain_b0': c0[0] / c0[1], 'share': g0[3] / tot}
        res['%s | %s' % (key, zn)] = row
        print('%-18s %-7s |        %.3f %.3f       |            %.2f  %.2f              |       %.2f       | %.3f'
              % (key, zn, row['log_b0'], row['log_b2'], row['code_rms_b0'], row['code_rms_b2'], row['code_gain_b0'], row['share']))
out = pathlib.Path(__file__).resolve().parent / 'results'
out.mkdir(exist_ok=True)
(out / ('tone-transfer-%s.json' % name)).write_text(json.dumps(res, indent=1))
