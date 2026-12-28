"""Line A: the worst twenty that `lost` names, and the worst twenty of the first round's order, shuffled into one set of sheets for a reader.

    python -B worst.py beetle|scarab|scarab-2|scarab-3|dragonfly -> out/worst-NAME-1.png and on, out/worst-NAME-key.json: not for the reader before he has read
    python -B worst.py NAME count 0 3 5 ...               the numbers that the reader called real, counted for each list

Each place twice: the merge at the left, the sharp plane at the right, 60 px at 4:1, one brightness for both. Real is: the plane has drawing inside the circle
that the merge lacks. No card."""
from setup import *                                                             # noqa: F403
import json
import cv2

NAME = sys.argv[1]
KEY = OUT / f'worst-{NAME}-key.json'
if 'count' in sys.argv:
    key, real = json.loads(KEY.read_text()), {int(v) for v in sys.argv[3:]}
    for which in ('now', 'first round'):
        print(f'{which}: {sum(q in real for q in key[which])} of {len(key[which])} are real')
    sys.exit()
w = opened(dict(zip(('scarab', 'scarab-2', 'scarab-3'), SCARAB)).get(NAME, NAME), 500)
g = lost(w, at='grid')
now = [tuple(p[:4]) for p in g.places]
before = [tuple(p[:4]) for p in g._joined(sorted(g.cells, key=lambda c: c[3]), g.cell)[:20]]
some = sorted({*now, *before})
some = [some[k] for k in np.random.default_rng(20261228).permutation(len(some))]
KEY.write_text(json.dumps({'now': [some.index(p) for p in now], 'first round': [some.index(p) for p in before]}))
half, (x0, y0), whole = 30, w.where(0, 0), np.asarray(w.whole)
cut = lambda v, x, y: np.pad(v, ((half, half), (half, half), (0, 0)))[y - y0:y - y0 + 2 * half, x - x0:x - x0 + 2 * half]
cells = []
for k, (x, y, r, plane) in enumerate(some):
    two = [cut(whole, x, y), cut(w.planes[w.numbers.index(plane)], x, y)]
    white = max(float(np.quantile(np.stack(two)[..., 1], .99)), 60.)
    page = np.zeros((248, 60 + 2 * 248, 3), np.uint8)
    cv2.putText(page, str(k), (6, 40), cv2.FONT_HERSHEY_DUPLEX, .9, (255, 255, 255), 1, cv2.LINE_AA)
    for n, v in enumerate(two):
        c = (np.clip(v * [1.9, 1, 1.6] / white, 0, 1) ** (1 / 2.4) * 255).astype(np.uint8).repeat(4, 0).repeat(4, 1).copy()
        cv2.circle(c, (4 * half, 4 * half), 4 * r, (255, 0, 255), 1)
        page[:240, 60 + n * 248:300 + n * 248] = c
    cells.append(page)
for n in range(0, len(cells), 10):
    ten = cells[n:n + 10] + [np.zeros_like(cells[0])] * (10 - len(cells[n:n + 10]))
    cv2.imwrite(str(OUT / f'worst-{NAME}-{n // 10 + 1}.png'), np.hstack([np.vstack(ten[:5]), np.vstack(ten[5:])])[..., ::-1])
print(f'{len(some)} places on {(len(cells) + 9) // 10} sheets, {len(set(now) & set(before))} of them in both lists')
