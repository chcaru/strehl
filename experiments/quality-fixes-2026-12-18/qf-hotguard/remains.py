"""What a hot site leaves in the highlight frames, which the correction does not touch.   python remains.py CUT.npz SHORT.npz TELL.json

The real sites of the pass (tell.py). For each: its excess over the median of its eight neighbours in the base frames and in the highlight
frames of every eighth highlight group, medians over the shots whose ring is dim enough to tell (under 300 DN), and the same in terms of the
scene's light: a highlight frame's excess counts times the ratio of the exposure times when the frames are brought together."""
import json
import sys

import numpy as np

import light

a, b, tell = np.load(sys.argv[1]), np.load(sys.argv[2]), json.load(open(sys.argv[3]))
real = {(r['x'], r['y']) for r in tell if r['hot']}
rows = []
for x, y in sorted(real):
    v = []
    for c in (a, b):
        i = np.flatnonzero((c['x'] == x) & (c['y'] == y))[0]
        p = c['p'][:, :, i].reshape(-1, 9, 9).astype(np.float32)
        o = light.GR if (x + y) % 2 else light.RB
        r = np.median(np.stack([p[:, 4 + dy, 4 + dx] for dy, dx in o], 1), 1)
        k = r < 300
        v += [np.median((p[:, 4, 4] - r)[k]) if k.sum() >= 8 else np.nan, int(k.sum())]
    rows.append((x, y, *v))
r = np.array(rows, float)
ok = np.isfinite(r[:, 2]) & np.isfinite(r[:, 4])
r = r[ok]
print('real sites with enough dim shots in both: %d of %d' % (len(r), len(real)))
for x, y, e, n, h, m in r[np.argsort(-r[:, 2])][:12]:
    print('(%d, %d) base %6.1f DN in %d shots, highlight %5.1f DN in %d shots' % (x, y, e, n, h, m))
s = r[:, 2] >= 60
print('sites over 60 DN in the base frames: %d, highlight over base: median %.3f; summed %.3f' % (s.sum(), np.median(r[s, 4] / r[s, 2]), r[s, 4].sum() / r[s, 2].sum()))
print('all: base median %.1f largest %.1f; highlight median %.1f largest %.1f DN; read noise 1.3 DN' % (np.median(r[:, 2]), r[:, 2].max(), np.median(r[:, 4]), r[:, 4].max()))
