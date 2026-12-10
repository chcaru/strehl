"""Planted-texture transfer: how much of a small fine texture each tone variant shows, by tone zone.

  python measure_plant.py <name> <scene pickle> <c> [tiles]

A band-limited texture t (periods about 3-8 px, 0.05 stop rms) is multiplied into the master crop
(v' = v 2^t). Each variant renders v and v'. Reported per zone (zones from the product's default placement,
subject only):
  log gain    <log2 Y_out' - log2 Y_out, t> / <t, t> at the operator's output (before the finish): 1 = the
              texture's contrast kept in ratio terms
  code/stop   rms of the displayed coded-luma difference divided by the plant's rms: display codes (0..255)
              per stop of fine contrast, i.e. how visible a given fine contrast is on screen
Variants: A product default; B product with exposure raised to the body target; C de-veiled body placement,
luminance shoulder, path to white (global); G C with a global gamma c above the body; D C with the lattice
relief (c); E C with a local Laplacian filter (sigma 1 stop, beta c) on log luminance, subject-normalised.
Control: the plant rendered through an identity chain reads log gain 1.000.
"""
import json
import pathlib
import pickle
import sys
import numpy as np
from scipy import ndimage as ndi
import rl, tone, matte, pipe, llf

name, scp, c = sys.argv[1], sys.argv[2], float(sys.argv[3])
ntiles = int(sys.argv[4]) if len(sys.argv) > 4 else 6
d = rl.SCRATCH / 'm' / name
m = rl.Master(d / 'master.tiff')
mt = matte.Matte(d / 'key-on.tiff', d / 'key-off.tiff')
S = pickle.load(open(scp, 'rb'))
sc = pipe.Scene.__new__(pipe.Scene)
sc.m, sc.mt, sc.ped, sc.sy, sc.gain, sc.median, sc.top_master, sc.target, sc.lat, sc.shrink_k = m, mt, S['ped'], S['sy'], S['gain'], S['median'], S['top'], S['target'], S['lat'], 3.0
sc.set_relief(c)
prod_gain = sc.target / (sc.median / (m.white - m.black))
piv = float(np.log2(sc.target))
T = 1024
rng = np.random.default_rng(11)
ZONES = [('dark', 0, 0.02), ('mid', 0.02, 0.25), ('bright', 0.25, 1.0), ('glint', 1.0, 1e9)]
SIG = 1.0
top_llf = 2.0 ** (piv + SIG + c * max(np.log2(sc.top_master * sc.gain) - piv - SIG, 0))


def llf_apply(pb, k):
    l = tone.logl(pb)
    o = llf.llf(l, sigma=SIG, alpha=1.0, beta=c, step=0.5, pivot=piv, mask=(k > 0.5))
    return pb * np.exp2(o - l)[..., None].astype(np.float32)


def variants(v, x, y, k):
    p0 = m.place(v)
    pb = sc.body(v)
    lg = tone.logl(pb)
    pg = pb * np.exp2(np.where(lg > piv, (c - 1) * (lg - piv), 0.0))[..., None].astype(np.float32)
    pr = tone.apply(sc.lat, pb, x, y)
    pe = llf_apply(pb, k)
    fin = lambda q, top: pipe.finish_lum(q, 0.5, top, m.limit(), m.contrast)
    return {'A default': (p0, m.display(p0, placed=True)),
            'B exposure': (p0 * np.float32(prod_gain), m.display(p0 * np.float32(prod_gain), placed=True)),
            'C global': (pb, fin(pb, sc.top(False))),
            'G gamma': (pg, fin(pg, sc.top(True))),
            'D lattice': (pr, fin(pr, sc.top(True))),
            'E laplacian': (pe, fin(pe, top_llf))}


# candidate tiles: those with the most subject
cands = []
for y in range(256, m.H - T - 255, 768):
    for x in range(256, m.W - T - 255, 768):
        k = mt.rows(y, y + T, x, x + T)[::8, ::8]
        cands.append((float((k > 0.99).mean()), x, y))
cands.sort(reverse=True)
step = max(1, len([q for q in cands if q[0] > 0.3]) // ntiles)
tiles = [q for q in cands if q[0] > 0.3][::step][:ntiles]
acc = {}
for share, x, y in tiles:
    v = m.crop(x, y, T, T)
    k = mt.rows(y, y + T, x, x + T)
    t = ndi.gaussian_filter(rng.normal(0, 1, (T, T)), 1.0) - ndi.gaussian_filter(rng.normal(0, 1, (T, T)), 3.0)
    t = (t / t.std() * 0.05).astype(np.float32)
    v2 = v * np.exp2(t)[..., None]
    subj = ndi.binary_erosion(k > 0.99, iterations=4)
    subj[:32] = subj[-32:] = False
    subj[:, :32] = subj[:, -32:] = False
    y0 = ndi.gaussian_filter(rl.luma(m.place(v)), 4)
    a, b = variants(v, x, y, k), variants(v2, x, y, k)
    for key in a:
        dl = tone.logl(b[key][0]) - tone.logl(a[key][0])
        dc = (rl.luma(b[key][1]) - rl.luma(a[key][1])) * 255.0
        for zn, lo, hi in ZONES:
            msk = subj & (y0 >= lo) & (y0 < hi)
            if msk.sum() < 2000:
                continue
            tt = t[msk].astype(np.float64)
            q = acc.setdefault((key, zn), np.zeros(4))
            q += (float((dl[msk] * tt).sum()), float((tt * tt).sum()), float((dc[msk].astype(np.float64) ** 2).sum()), int(msk.sum()))
    print('tile', x, y, 'subject share %.2f' % share, flush=True)
res = {}
print('%-13s %-7s | log gain | codes per stop | vs default' % ('variant', 'zone'))
base = {}
for (key, zn), q in acc.items():
    cps = np.sqrt(q[2] / q[3]) / 0.05
    if key == 'A default':
        base[zn] = cps
for (key, zn), q in acc.items():
    cps = np.sqrt(q[2] / q[3]) / 0.05
    res['%s | %s' % (key, zn)] = {'log_gain': q[0] / q[1], 'codes_per_stop': float(cps), 'vs_default': float(cps / base[zn]), 'pixels': int(q[3])}
    print('%-13s %-7s |  %.3f   |     %6.1f     |   %.2f' % (key, zn, q[0] / q[1], cps, cps / base[zn]))
out = pathlib.Path(__file__).resolve().parent / 'results'
out.mkdir(exist_ok=True)
(out / ('plant-transfer-%s-c%.2f.json' % (name, c))).write_text(json.dumps({'tiles': tiles, 'c': c, 'rows': res}, indent=1))
