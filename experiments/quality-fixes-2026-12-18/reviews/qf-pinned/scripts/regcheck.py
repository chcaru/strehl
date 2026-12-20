"""qf-review-pinned: registration check. For the frames named, the master's quads and the frame's quads placed at
its registered offset, side by side (log luma, same transform), plus the normalised correlation of log luma at the
registered offset and at offsets of +-1..+-8 quads around it.

    python -I regcheck.py <tag> <master.tiff> <out.png> <frame> [<frame> ...]
"""
import csv
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, 'C:/strehl-scratch/impl/qf-review-pinned/scripts')
import rawtruth as rt  # noqa: E402

tag, master, outp = sys.argv[1:4]
frames = [int(v) for v in sys.argv[4:]]
reg = {int(r['frame']): r for r in csv.DictReader(open(rt.ROOT / tag / 'reg.tsv'), delimiter='\t')}
rs = rt.rows(tag)
mq = np.moveaxis(rt.master_quads(master), 2, 0)
ml = rt.logl(mq, 4.0)
panels = []
for n in frames:
    q, _ = rt.quads(tag, rs[n])
    fl = rt.logl(np.minimum(q, rt.CPIN), rt.CPIN)
    dx, dy = int(reg[n]['dx']), int(reg[n]['dy'])
    hq, wq = fl.shape
    best = []
    for ey in range(-8, 9):
        for ex in range(-8, 9):
            y0, x0 = dy + ey, dx + ex
            if y0 < 0 or x0 < 0 or y0 + hq > ml.shape[0] or x0 + wq > ml.shape[1]:
                continue
            a = ml[y0:y0 + hq, x0:x0 + wq].ravel()
            b = fl.ravel()
            best.append((float(np.corrcoef(a, b)[0, 1]), ex, ey))
    best.sort(reverse=True)
    at0 = [c for c in best if c[1] == 0 and c[2] == 0]
    print('frame %d tier %s offset (%d, %d): r at offset %.4f; best %s' % (
        n, reg[n]['tier'], dx, dy, at0[0][0] if at0 else float('nan'), best[:3]))
    m = ml[dy:dy + hq, dx:dx + wq]

    def show(x):
        lo, hi = np.percentile(x, [1, 99.5])
        return (np.clip((x - lo) / (hi - lo), 0, 1) * 255).astype(np.uint8)
    panels.append(np.concatenate([show(m), np.full((hq, 4), 255, np.uint8), show(fl)], axis=1))
img = np.concatenate([np.concatenate([p, np.full((6, p.shape[1]), 128, np.uint8)]) for p in panels])
Image.fromarray(img).save(outp)
print('saved', outp)
