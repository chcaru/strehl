"""qf-review-pinned: the dim glow beside the right-hand stripe, masters against the RAW frames.

    QFRP_WIN=5200,4200,6300,5200 python -I glowraw.py <tag> <off master> <white master> <out.txt>

Frames registered by rawtruth reg (same window). The window's 40 base frames sharpest in the glow area (G
gradient energy over quads 16 to 256 px from the fused plateau) and the highlight frames of their planes. Colour
transform M fitted on the sharpest of them against the off master (as rawflame.py; level and colour of the
engine's own rendering of unclipped data). Blocks of 16 x 16 master px between 16 and 400 px from the plateau
(G >= 5 in off) whose off luma is 0.003 to 0.3: per block, the RAW level = the mean over the window's frames of
M x (camera WB quads) x exposure ratio, over quads with nothing pinned (blocks where under 80 % of quad samples are
usable are skipped). Reported per distance ring: blocks, median off / raw and white / raw luma, white nearer in
%, and the same for the change white / off against raw / off. Control: the off master against itself scaled by
1.05 beyond 64 px must read white/raw = 1.05 x off/raw there.
"""
import csv
import sys

import numpy as np
import tifffile
from scipy import ndimage as ndi

sys.path.insert(0, 'C:/strehl-scratch/impl/qf-review-pinned/scripts')
import rawtruth as rt  # noqa: E402

tag, offp, whtp, outp = sys.argv[1:5]
CTL = len(sys.argv) > 5 and sys.argv[5] == 'control'


def win(p):
    return np.asarray(tifffile.memmap(p, mode='r')[rt.MY0:rt.MY1, rt.MX0:rt.MX1], np.float32)


off = win(offp)
wht = off * 1.0 if CTL else win(whtp)
core = off[..., 1] >= 5.0
dist = ndi.distance_transform_edt(~core)
if CTL:
    wht = np.where((dist >= 64)[..., None], off * 1.05, off)
offq = rt.master_quads(offp)
reg = {int(r['frame']): r for r in csv.DictReader(open(rt.ROOT / tag / 'reg.tsv'), delimiter='\t')}
rs = rt.rows(tag)
ml = rt.logl(np.moveaxis(offq, 2, 0), 4.0)
good = {}
cache = {}
for n, r in reg.items():
    q, pin = rt.quads(tag, rs[n])
    dx, dy = int(r['dx']), int(r['dy'])
    hq, wq = q.shape[1], q.shape[2]
    if dy < 0 or dx < 0 or dy + hq > ml.shape[0] or dx + wq > ml.shape[1]:
        continue
    fl = rt.logl(np.minimum(q, rt.CPIN), rt.CPIN)
    if np.corrcoef(ml[dy:dy + hq, dx:dx + wq].ravel(), fl.ravel())[0, 1] >= 0.9:
        good[n] = (dx, dy)
keys = np.array(sorted(good))
offs = {n: good[keys[np.argmin(np.abs(keys - n))]] for n in reg}
dq = dist[::2, ::2][:offq.shape[0], :offq.shape[1]]
ring = (dq >= 8) & (dq <= 128)
# sharpness in the glow area, base frames
e = {}
for n, r in reg.items():
    if r['tier'] != 'base':
        continue
    q, _ = rt.quads(tag, rs[n])
    dx, dy = offs[n]
    g = np.minimum(q[1], rt.CPIN)
    gm = np.zeros(ml.shape, np.float32)
    hq, wq = g.shape
    y0, x0 = max(dy, 0), max(dx, 0)
    y1, x1 = min(dy + hq, ml.shape[0]), min(dx + wq, ml.shape[1])
    gm[y0:y1, x0:x1] = g[y0 - dy:y1 - dy, x0 - dx:x1 - dx]
    gy, gx = np.gradient(gm)
    e[n] = float(np.mean((gx * gx + gy * gy)[ring]))
top = sorted(e, key=lambda n: -e[n])[:40]
m1s = {int(reg[t]['m1']) for t in top}
frames = [n for n in reg if n in top or (reg[n]['tier'] == 'highlight' and reg[n]['m1'] not in ('None', '')
                                          and int(reg[n]['m1']) in m1s)]
# colour transform on the sharpest frame
n0 = top[0]
q, pin = rt.quads(tag, rs[n0])
dx, dy = offs[n0]
hq, wq = q.shape[1], q.shape[2]
y0, x0 = max(dy, 0), max(dx, 0)
y1, x1 = min(dy + hq, ml.shape[0]), min(dx + wq, ml.shape[1])
mq = offq[y0:y1, x0:x1]
qq = q[:, y0 - dy:y1 - dy, x0 - dx:x1 - dx]
pp = pin.any(axis=0)[y0 - dy:y1 - dy, x0 - dx:x1 - dx]
my = mq @ np.array([0.2126, 0.7152, 0.0722], np.float32)
smooth = np.abs(my - ndi.uniform_filter(my, 3)) <= 0.1 * np.maximum(my, 1e-6)
lev = qq[1] / rt.CPIN
ok = smooth & ~ndi.binary_dilation(pp, iterations=2) & (lev > 0.02) & (lev < 0.8)
M = np.linalg.lstsq(qq[:, ok].T, mq[ok], rcond=None)[0].T
# accumulate the RAW level per master quad
acc = np.zeros(ml.shape, np.float64)
cnt = np.zeros(ml.shape, np.float64)
tried = np.zeros(ml.shape, np.float64)
for n in frames:
    r = reg[n]
    ratio = 1.0 if r['tier'] == 'base' else float(r['ratio'])
    if np.isnan(ratio):
        continue
    q, pin = rt.quads(tag, rs[n])
    dx, dy = offs[n]
    y0, x0 = max(dy, 0), max(dx, 0)
    y1, x1 = min(dy + hq, ml.shape[0]), min(dx + wq, ml.shape[1])
    c = ((np.array([0.2126, 0.7152, 0.0722]) @ M) @ q.reshape(3, -1)).reshape(q.shape[1:]) * ratio
    usable = ~pin.any(axis=0)
    acc[y0:y1, x0:x1] += np.where(usable, c, 0)[y0 - dy:y1 - dy, x0 - dx:x1 - dx]
    cnt[y0:y1, x0:x1] += usable[y0 - dy:y1 - dy, x0 - dx:x1 - dx]
    tried[y0:y1, x0:x1] += 1
raw = np.where(cnt > 0, acc / np.maximum(cnt, 1), np.nan)
use = (cnt >= 0.8 * tried) & (tried > 0)
yo = off @ np.array([0.2126, 0.7152, 0.0722], np.float32)
yw = wht @ np.array([0.2126, 0.7152, 0.0722], np.float32)
B = 8  # quads per block side = 16 master px
H, W = ml.shape[0] // B, ml.shape[1] // B
rows = []
for by in range(H):
    for bx in range(W):
        sl = (slice(by * B, by * B + B), slice(bx * B, bx * B + B))
        if not use[sl].all():
            continue
        msl = (slice(2 * by * B, 2 * by * B + 2 * B), slice(2 * bx * B, 2 * bx * B + 2 * B))
        d = dist[msl].min()
        lo = yo[msl].mean()
        if d < 16 or d > 400 or not (0.003 <= lo <= 0.3):
            continue
        rows.append((d, lo, yw[msl].mean(), np.nanmean(raw[sl]), bx, by))
rows = np.array(rows)
out = open(outp, 'w')
out.write('# %s window %s: %d frames (40 base sharpest in the glow, their highlight groups); M from frame %d; %d '
          'blocks\n' % (tag, (rt.MX0, rt.MY0, rt.MX1, rt.MY1), len(frames), n0, len(rows)))
out.write('# ring px | blocks | off luma median | off/raw median | white/raw median | white/off median | white nearer '
          'raw (%%) | corr of log(white/off) with log(raw/off)\n')
for a, b in ((16, 32), (32, 64), (64, 128), (128, 256), (256, 400)):
    s = (rows[:, 0] >= a) & (rows[:, 0] < b)
    if s.sum() < 3:
        continue
    o, w_, rw = rows[s, 1], rows[s, 2], rows[s, 3]
    near = np.abs(np.log(w_ / rw)) < np.abs(np.log(o / rw))
    cc = np.corrcoef(np.log(w_ / o), np.log(rw / o))[0, 1]
    out.write('%d-%d\t%d\t%.4f\t%.3f\t%.3f\t%.4f\t%.1f\t%.2f\n' % (a, b, s.sum(), np.median(o), np.median(o / rw),
                                                             np.median(w_ / rw), np.median(w_ / o),
                                                             100.0 * near.mean(), cc))
big = rows[np.argsort(-(rows[:, 2] / rows[:, 1]))[:10]]
out.write('# blocks white brightened most: x y (master) dist off white raw\n')
for r in big:
    out.write('B\t%d\t%d\t%.0f\t%.4f\t%.4f\t%.4f\n' % (rt.MX0 + 16 * r[4], rt.MY0 + 16 * r[5], r[0], r[1], r[2], r[3]))
out.close()
print(open(outp).read())
