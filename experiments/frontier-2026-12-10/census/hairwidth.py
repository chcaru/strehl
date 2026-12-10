"""Census lane: is a fine hair as sharp in the master as in its best single plane?

  python hairwidth.py <stack name> <x0> <y0> <w> <h> [axis=x] [block=8]

Box in crop coordinates holding one isolated hair running roughly along the other axis. Rows are grouped in
blocks; in each block the hair's centre is found on the master (centroid of the excess over the block's
median), and for the master and every plane: peak excess over the base (median of the columns 9..13 px from the
centre), width (second moment within 6 px of the centre) and the skirt (mean excess 6..10 px away / peak).
Per block the best plane is the one with the smallest width. Prints medians over the blocks.

The width is unit-free (it does not depend on the colour fit). It is fooled by a second hair inside the
window (raises every width, the master's and the planes' alike) and by noise on dim hairs (the second moment
of noise is large; blocks whose peak is under 8 times the base scatter are dropped).
"""
import pathlib, sys
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import edge
pos = [s for s in sys.argv[1:] if '=' not in s]
kv = dict(s.split('=', 1) for s in sys.argv[1:] if '=' in s)
name = pos[0]; x0, y0, w, h = (int(v) for v in pos[1:5]); blk = int(kv.get('block', 8))
SK = [float(v) for v in kv.get('skirt', '6,10').split(',')]; RG = [float(v) for v in kv.get('ring', '9,13').split(',')]; SHOW = [int(v) for v in kv.get('show', '').split(',') if v]
z, lum, mas = edge.load(name)
planes = z['planes'].tolist(); white = float(z['white'])
sub = lum[:, y0:y0 + h, x0:x0 + w]; ms = mas[y0:y0 + h, x0:x0 + w]
if kv.get('axis', 'x') == 'y':
    sub = sub.transpose(0, 2, 1); ms = ms.T
cols = np.arange(sub.shape[2])
rows = []; allp = []; mbase = []
def measure(v, c):
    d = cols - c
    ring = (np.abs(d) >= RG[0]) & (np.abs(d) <= RG[1])
    base = np.median(v[ring]); u = v - base
    core = np.abs(d) <= 6
    pk = u[core].max()
    uc = np.clip(u[core], 0, None)
    cc = (uc * d[core]).sum() / max(uc.sum(), 1e-12)
    wd = np.sqrt((uc * (d[core] - cc) ** 2).sum() / max(uc.sum(), 1e-12))
    sk = u[(np.abs(d) >= SK[0]) & (np.abs(d) <= SK[1])].mean() / pk if pk > 0 else np.nan
    return pk, wd, sk, np.std(u[ring]), base
for r0 in range(0, sub.shape[1] - blk + 1, blk):
    mb = ms[r0:r0 + blk].mean(axis=0)
    cb = sub[planes.index(int(kv['ref']))][r0:r0 + blk].mean(axis=0) if 'ref' in kv else mb
    ex = np.clip(cb - np.median(cb), 0, None) ** 2
    c = (ex * cols).sum() / max(ex.sum(), 1e-12)
    if c < RG[1] + 1 or c > cols[-1] - RG[1] - 1:
        continue
    pm = measure(mb, c)
    per = [measure(s[r0:r0 + blk].mean(axis=0), c) for s in sub]
    if 'ref' not in kv and pm[0] < 8 * pm[3]:
        continue
    best = int(np.argmin([p[1] for p in per]))
    rows.append((r0, pm[0] / white, pm[1], pm[2], planes[best], per[best][0] / white, per[best][1], per[best][2]))
    allp.append([(p[0] / white, p[1], p[2], p[4] / white) for p in per]); mbase.append(pm[4] / white)
r = np.array(rows)
print('%s box (%d, %d, %d, %d): %d blocks of %d rows' % (name, x0, y0, w, h, len(r), blk))
print('  master: peak %.4f (tone whites)  width %.2f px  skirt 6-10 px %.4f of peak' % tuple(np.median(r[:, 1:4], axis=0)))
print('  best single plane per block (median plane %.0f, range %d..%d): peak %.4f  width %.2f px  skirt %.4f' % (np.median(r[:, 4]), r[:, 4].min(), r[:, 4].max(), np.median(r[:, 5]), np.median(r[:, 6]), np.median(r[:, 7])))
print('  per-block ratio master / best plane: width median %.3f (quartiles %.3f %.3f)  peak median %.3f' % (np.median(r[:, 2] / r[:, 6]), np.percentile(r[:, 2] / r[:, 6], 25), np.percentile(r[:, 2] / r[:, 6], 75), np.median(r[:, 1] / r[:, 5])))
ap = np.array(allp)
print('  master base level (the ring) %.4f tone whites' % np.median(mbase))
for k in SHOW:
    i = planes.index(k)
    print('  plane %3d: peak %.4f  width %.2f px  skirt %.4f of its peak = %.5f tone whites  base %.4f' % (k, np.median(ap[:, i, 0]), np.median(ap[:, i, 1]), np.median(ap[:, i, 2]), np.median(ap[:, i, 2] * ap[:, i, 0]), np.median(ap[:, i, 3])))
print('  master skirt in tone whites %.5f' % np.median(r[:, 3] * r[:, 1]))
