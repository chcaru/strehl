"""The twelve faults of the scarab's kept window (qf-pitdiscs, round 4), by the arms of this lane: strength and likeness of the fine detail
against the plane that is sharp there, green, over 48 px, moved up to 1 px. Whole-window folds, for some places lie near its cut edge.
    python -B mine.py twelve scarab <arm> ...            folds what is not there yet, prints the table, writes a sheet;
    'small' before the arms takes the arrays of `folds`"""
import cv2
from common import *
from folds import folder, slug
K = {(4276, 4444): 134, (3950, 3940): 142, (4137, 4517): 140, (4484, 5320): 124, (4371, 4937): 131, (3990, 4785): 144,
     (4190, 5240): 138, (4290, 4640): 134, (3960, 4561): 142, (3889, 5698): 142, (4866, 4974): 91, (4500, 4720): 126}
name, *arms = sys.argv[1:]
SMALL = arms[0] == 'small'                                                      # the arrays of `folds`: the places that lie in them, no new fold
arms = arms[SMALL:]
f = folder(name)
w = opened(name)
file = lambda a: f / (('' if SMALL else 'all-') + slug(a) + '.npy')
owed = [a for a in arms if not file(a).exists()]
if owed:
    with held('the whole window, ' + name):
        for a in owed:
            np.save(file(a), bench.fold(w, ARMS[a], on='card', filled_by=w.build).light)
            print(a, 'folded', flush=True)
X, Y = w.where(0, 0)
if SMALL:
    from folds import inner
    w = inner(name)
    X, Y = w.where(0, 0)
A = {a: np.load(file(a), mmap_mode='r') for a in arms}


def fine(a):
    """As blocks.py of round 3."""
    blur_of = lambda s: cv2.GaussianBlur(np.ascontiguousarray(a), (0, 0), s, borderType=cv2.BORDER_REPLICATE)
    return blur_of(.8) - blur_of(3)


def at(a, x, y, h=32):
    return np.ascontiguousarray(a[y - Y - h:y - Y + h, x - X - h:x - X + h])


def tex(a, q):
    a, g, best = fine(a[..., 1])[8:-8, 8:-8], fine(q[..., 1]), (-9, 0)
    for i in (-1, 0, 1):
        for j in (-1, 0, 1):
            z = g[8 + i:56 + i, 8 + j:56 + j]
            c = np.corrcoef(a.ravel(), z.ravel())[0, 1]
            best = max(best, (c, a.std() / z.std()))
    return best[1], best[0]


rows = []
print('%-22s' % 'place', ' '.join('%-16s' % a for a in arms))
for (x, y), k in K.items():
    high, wide = A[arms[0]].shape[:2]
    if not (32 <= x - X <= wide - 32 and 32 <= y - Y <= high - 32):
        print('%d,%d lies outside these arrays' % (x, y))
        continue
    q = at(w.planes[k], x, y)
    c = [at(A[a], x, y) for a in arms]
    print('%d,%d plane %-4d' % (x, y, k), ' '.join('%.2f/%.2f       ' % tex(v, q) for v in c), flush=True)
    top = float(np.clip(5 * np.median(c[0][..., 1]), 150, 6000))
    show = lambda v: (255 * np.clip(v * (2, 1, 1.6) / top, 0, 1) ** (1 / 2.2)).astype(np.uint8).repeat(3, 0).repeat(3, 1)
    rows.append(np.concatenate([np.pad(show(v), ((0, 6), (0, 6), (0, 0)), constant_values=90) for v in (q, *c)], 1))
for s in range((len(rows) + 3) // 4):
    cv2.imwrite(str(f / ('twelve-%d.png' % (s + 1))), np.concatenate(rows[4 * s:4 * s + 4])[..., ::-1])
print('columns: the sharp plane,', ', '.join(arms))
