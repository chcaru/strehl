"""Blind pairs in the finished HDR pictures: python blind.py <picture> [tag] -> crops/blind-<picture>-<tag>-<k>.png, key in work/.

Per glint four panels, 32 px at x5: the two sides at 203 nits white, then the same two sides at 1000 nits white (hue kept, over
range scaled as a whole). Which side is the fix is drawn per glint from a seed and written to the key only."""
import json, sys
import numpy as np
from PIL import Image, ImageDraw
from rl import LANE, S, finished, nits, show_hue, up
pic, tag = sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else 'fix'
F = {'n11': ('n11-base-hdr.avif', 'n11-rim-hdr.avif'), 'gs': ('gs-off-hdr.avif', 'gs-rim-hdr.avif'), 'dfly': ('dfly-off-hdr.avif', 'dfly-rim-hdr.avif')}[pic.rstrip('o')]
a = finished(LANE / 'runs' / F[0])
b = finished(LANE / 'runs' / F[1]) if tag == 'fix' else finished(S / 'runs' / ('%s-%s-hdr.avif' % (pic.rstrip('o'), tag)))
L = json.load(open(S / 'work' / ('sample-%s.json' % pic)))
rng = np.random.default_rng(sum(map(ord, pic + tag)))
flip = rng.integers(0, 2, len(L)).tolist()
json.dump(flip, open(S / 'work' / ('key-%s-%s.json' % (pic, tag)), 'w'))
cells = []
for i, (g, f) in enumerate(zip(L, flip)):
    x, y = g['x'], g['y']
    c = [nits(np.asarray(m[y - 16:y + 16, x - 16:x + 16])) for m in ((b, a) if f else (a, b))]
    im = np.concatenate([up(show_hue(v, w), 5) for w in (203, 1000) for v in c], 1)
    im = np.pad(im, ((14, 0), (0, 12), (0, 0)))
    p = Image.fromarray(im); ImageDraw.Draw(p).text((2, 1), '%d   peak %.0f nits' % (i, max(v.max() for v in c)), fill=(255, 255, 0))
    cells.append(np.asarray(p))
for k in range(0, len(cells), 16):
    q = cells[k:k + 16]
    q += [np.zeros_like(q[0])] * (len(q) % 2)
    Image.fromarray(np.concatenate([np.concatenate(q[j:j + 2], 1) for j in range(0, len(q), 2)], 0)).save(S / 'crops' / ('blind-%s-%s-%d.png' % (pic, tag, k // 16)))
