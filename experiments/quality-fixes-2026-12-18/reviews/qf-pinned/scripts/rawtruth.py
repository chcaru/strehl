"""qf-review-pinned: what the RAW frames say about the colour at the pinned stripe and at the "flames".

    python -I rawtruth.py reg  <tag> <groups.json> <master.tiff>     register every frame to the master
    python -I rawtruth.py ctl  <tag>                                 registration control (planted shift)

Input: qfr-rawdump regions in C:/strehl-scratch/impl/qf-review-pinned/raw/<tag>/ (u16 CFA as recorded, RGGB with
R at the region's even origin; dump.jsonl). A frame is a quad image: R, G = (G1 + G2) / 2, B, black subtracted,
white balanced with the decoder's gains (G = 1). A quad (qx, qy) covers photosites (x0 + 2 qx .. + 1, y0 + 2 qy
.. + 1).

reg: each frame's integer offset (in quads) to the master, by phase correlation of log luma (quads clipped at
their pin) against the master's luma box-averaged 2 x 2, over the master window (4300..5700, 4200..5200).
Written to raw/<tag>/reg.tsv: frame, tier (base = a four-shot group's member, else highlight), exposure ratio
to the frame's base (median of unpinned G over quads bright in both), dx, dy (quads; master quad = frame quad +
d), peak (correlation peak over the next best, a confidence), pinned G quads (companion pin 0.98 of the
container's range above black, as the engine).
"""
import json
import pathlib
import re
import sys

import numpy as np
import tifffile

ROOT = pathlib.Path('C:/strehl-scratch/impl/qf-review-pinned/raw')
import os
MX0, MY0, MX1, MY1 = (int(v) for v in os.environ.get('QFRP_WIN', '4300,4200,5700,5200').split(','))
FULL = 16383.0 - 512.0
CPIN = 0.98 * FULL


def num(s):
    return int(re.search(r'frame-(\d+)', s).group(1))


def rows(tag):
    out = {}
    for line in open(ROOT / tag / 'dump.jsonl', encoding='utf-8'):
        r = json.loads(line)
        out[num(r['frame'])] = r
    return out


def quads(tag, r):
    x0, y0, w, h = r['region']
    a = np.fromfile(ROOT / tag / 'u16' / (r['frame'].replace('.ARW.straw', '') + '.u16'), '<u2')
    a = a.reshape(h, w).astype(np.float32) - r['black']
    R, G1, G2, B = a[0::2, 0::2], a[0::2, 1::2], a[1::2, 0::2], a[1::2, 1::2]
    g = r['wb_gains']
    pin = np.stack([R >= CPIN, G1 >= CPIN, G2 >= CPIN, B >= CPIN])
    return np.stack([R * g[0] / g[1], 0.5 * (G1 + G2), B * g[2] / g[1]]), pin


def master_quads(path):
    m = tifffile.memmap(path, mode='r')
    sub = np.asarray(m[MY0:MY1, MX0:MX1], np.float32)
    h, w = sub.shape[0] // 2, sub.shape[1] // 2
    return sub[:2 * h, :2 * w].reshape(h, 2, w, 2, 3).mean(axis=(1, 3))


def logl(rgb, cap):
    y = 0.2126 * rgb[0] + 0.7152 * rgb[1] + 0.0722 * rgb[2]
    return np.log(np.clip(y, cap * 1e-3, cap))


def phase(a, b):
    """Shift d with b(y + dy, x + dx) ~ a(y, x), a and b the same shape; peak ratio."""
    win = np.outer(np.hanning(a.shape[0]), np.hanning(a.shape[1]))
    fa = np.fft.fft2((a - a.mean()) * win)
    fb = np.fft.fft2((b - b.mean()) * win)
    c = fb * np.conj(fa)
    c /= np.abs(c) + 1e-9
    r = np.real(np.fft.ifft2(c))
    i = np.unravel_index(np.argmax(r), r.shape)
    top = r[i]
    r2 = r.copy()
    r2[max(0, i[0] - 3):i[0] + 4, max(0, i[1] - 3):i[1] + 4] = -np.inf
    dy = i[0] if i[0] <= a.shape[0] // 2 else i[0] - a.shape[0]
    dx = i[1] if i[1] <= a.shape[1] // 2 else i[1] - a.shape[1]
    return int(dx), int(dy), float(top / max(r2.max(), 1e-9))


def reg(tag, groups, master):
    rs = rows(tag)
    base = {}
    for g in json.load(open(groups, encoding='utf-8'))['groups']:
        m1 = num(g['member1'])
        for k in range(4):
            base[m1 + k] = m1
    mq = master_quads(master)
    # master quad grid origin (MX0, MY0); frame quad grid origin (x0, y0) of the region.
    x0, y0, w, h = next(iter(rs.values()))['region']
    # Place the frame's quad image in a canvas the master's size, at its nominal photosite position.
    ox, oy = (x0 - MX0) // 2, (y0 - MY0) // 2
    ml = logl(np.moveaxis(mq, 2, 0), 4.0)
    out = open(ROOT / tag / 'reg.tsv', 'w')
    out.write('frame\ttier\tm1\tratio\tdx\tdy\tpeak\tpinnedG\tpinnedR\tpinnedB\tmaxG\n')
    gb = {}
    for n in sorted(rs):
        q, pin = quads(tag, rs[n])
        canvas = np.full(ml.shape, np.nan, np.float32)
        hq, wq = q.shape[1], q.shape[2]
        fl = logl(np.minimum(q, CPIN), CPIN)
        canvas[oy:oy + hq, ox:ox + wq] = fl - np.log(CPIN) + np.log(4.0)
        fill = np.nanmedian(canvas)
        canvas = np.where(np.isnan(canvas), fill, canvas)
        dx, dy, peak = phase(ml, canvas)
        tier = 'base' if n in base else 'highlight'
        m1 = base.get(n)
        if tier == 'highlight':
            prev = [b for b in sorted(set(base.values())) if b < n]
            m1 = prev[-1] if prev else None
        ratio = float('nan')
        if tier == 'base':
            gb[n] = q[1]
        elif m1 in gb:
            bg = gb[m1]
            ok = (bg > 0.2 * FULL) & (bg < 0.9 * FULL) & (q[1] > 0.02 * FULL)
            if ok.sum() > 50:
                ratio = float(np.median(bg[ok] / q[1][ok]))
        pg = int((pin[1] | pin[2]).sum())
        out.write('%d\t%s\t%s\t%.3f\t%d\t%d\t%.2f\t%d\t%d\t%d\t%.0f\n' % (
            n, tier, m1, ratio, -dx + ox, -dy + oy, peak, pg, int(pin[0].sum()), int(pin[3].sum()), q[1].max()))
    out.close()
    print('written', ROOT / tag / 'reg.tsv')


def ctl():
    rng = np.random.default_rng(1)
    a = rng.normal(size=(200, 300)).astype(np.float32)
    from scipy import ndimage as ndi
    a = ndi.gaussian_filter(a, 3)
    b = np.roll(np.roll(a, 7, axis=0), -11, axis=1)
    print('planted b = a shifted (dy 7, dx -11): phase gives', phase(a, b))


if __name__ == '__main__':
    if sys.argv[1] == 'reg':
        reg(sys.argv[2], sys.argv[3], sys.argv[4])
    elif sys.argv[1] == 'ctl':
        ctl()
