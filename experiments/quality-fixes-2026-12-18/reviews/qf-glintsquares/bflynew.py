"""The butterfly's places counted only with the fix on, 24 drawn: default and fix in the finished HDR files, then the counted channel of the masters.
python bflynew.py OUT.png"""
import json, sys
import numpy as np
from PIL import Image, ImageDraw
from rl import LANE, S, finished, master, nits, show_hue, up
P = lambda f: json.load(open(LANE / 'counts' / f))['list']
old = np.array([(d['x'], d['y']) for d in P('bfly-c23.json')])
L = [d for d in P('bfly-rim.json') if not (np.abs(old - (d['x'], d['y'])).max(1) <= 6).any() and 20 < d['x'] < 9480 and 20 < d['y'] < 6310]
print(len(L), 'new'); rng = np.random.default_rng(3); L = [L[i] for i in sorted(rng.permutation(len(L))[:24])]
A = [finished(LANE / 'runs' / f) for f in ('bfly-off-hdr.avif', 'bfly-rim-hdr.avif')]
M = [master(S / 'runs/bfly-off/master.tiff'), master(LANE / 'runs/bfly-new-rim/master.tiff')]
cells = []
for i, d in enumerate(L):
    x, y = d['x'], d['y']; w = np.s_[y - 16:y + 16, x - 16:x + 16]; k = 'RGB'.index(d['channel'])
    c = [np.asarray(m[w])[..., k] for m in M]; s = max(np.percentile(np.stack(c), 99.5), 1e-6)
    im = np.concatenate([up(show_hue(nits(np.asarray(a[w])), 203), 5) for a in A] + [up(np.repeat((np.clip(v / s, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8)[..., None], 3, -1), 5) for v in c], 1)
    p = Image.fromarray(im); ImageDraw.Draw(p).text((2, 1), '%d (%d,%d) %s' % (i, x, y, d['channel']), fill=(255, 255, 0)); cells.append(np.asarray(p))
Image.fromarray(np.concatenate([np.concatenate(cells[j:j + 2], 1) for j in range(0, len(cells) - 1, 2)], 0)).save(sys.argv[1])
