"""Line 7 of lines-4.md, counted by its words: an edge that the freed shot has not. python -B new-edges.py [beetle | scarab]

No call of the bench names an edge yet, so this is the count that a judge will have to match, and not a count of a call. The freed shots, the masks and the px that the
finish held are those that the picture lane kept, only read. Steps of 255 of finished pictures. Left: half of the chain's sides or more have such a side of the old
picture within 1 px. The lot for the places is drawn with the seed below."""
import json
import pathlib
import sys
import cv2
import numpy as np
import tifffile
G = pathlib.Path('G:/strehl-work')
LAB, FINALS = G / 'qf-mends2/edges', G / 'finals-2026-12-26'
STEP, LONG, PAST, SEED = 10, 8, 4, 20261229


def pictures(which):
    """(freed shot, old picture, mended picture, held px, mends as (x, y, r)): each picture a way to a square of it in steps of 255."""
    shot = np.load(LAB / f'{which}-shot-free.npy', mmap_mode='r')
    if which == 'beetle':
        run = G / 'qf-mends2/clean'
        old, new = tifffile.memmap(FINALS / 'sternocera-b-deep.tiff'), tifffile.memmap(run / 'files/black-jewel-beetle-b-deep.tiff')
        store, name, top = G / 'qf-mends2/store/through', 'black-jewel-beetle-b-deep-2880', 0
        mends = [(m['x'], m['y'], m['r']) for m in json.loads((run / 'record.json').read_text('utf-8'))['mends']]
    else:                                                                       # the scarab's pictures begin at row 181 and column 0 of the merge; the finals have 44 columns more to the left
        file = G / 'finals-2026-12-28-revised/green-scarab-a2-no-grid-mended-r2.tif'
        old, new = (tifffile.imread(f)[:shot.shape[0], 44:44 + shot.shape[1]] for f in (FINALS / 'green-scarab-a2.tif', file))
        store, name, top = G / 'qf-mends/store/through', 'green-scarab-a2-af04', 181
        mends = [(m['x in the merge'], m['y in the merge'] - top, m['px to each side']) for m in json.loads(pathlib.Path(f'{file}.made.json').read_text('utf-8'))['change two, the mends']['mends']]
    held = np.load(next(d for d in store.iterdir() if d.name.startswith(name)) / 'drawn.npy', mmap_mode='r')[top:]
    return shot, old, new, held, mends


def over(v, ref):
    """The sides over which one colour of `v` steps by more than STEP beyond what `ref` steps there in the same direction within 1 px: (to the right, down)."""
    out = []
    for axis in (1, 0):
        a, b = np.diff(v, axis=axis), np.diff(ref, axis=axis)
        most = lambda q: np.maximum(cv2.dilate(np.ascontiguousarray(q), np.ones((3, 3), np.uint8)), 0)
        out.append((np.maximum(a - most(b), -a - most(-b)) > STEP).any(-1))
    return out


def chains(sides, on):
    """[the sides of one edge]: rows and columns on a grid of twice the size, where px stand at odd places. Sides touch where they share a corner."""
    h, w = on.shape
    g = np.zeros((2 * h + 1, 2 * w + 1), np.uint8)
    g[1:-1:2, 2:-1:2] = sides[0] & (on[:, 1:] | on[:, :-1])
    g[2:-1:2, 1:-1:2] = sides[1] & (on[1:] | on[:-1])
    side = g > 0
    g[::2, ::2] = cv2.dilate(g, np.array([[0, 1, 0], [1, 0, 1], [0, 1, 0]], np.uint8))[::2, ::2]
    lab = cv2.connectedComponents(g, connectivity=4)[1] * side
    size = np.bincount(lab.ravel())
    return [np.argwhere(lab == k) for k in np.flatnonzero(size >= LONG) if k]


def main(which):
    shot, old, new, held, mends = pictures(which)

    def at(x, y, r):
        h = int(r) + 24
        c = np.s_[max(int(y) - h, 0):int(y) + h + 1, max(int(x) - h, 0):int(x) + h + 1]
        i, j = np.ogrid[:shot[c].shape[0], :shot[c].shape[1]]
        far = np.hypot(i + c[0].start - y, j + c[1].start - x)
        return c, far <= r + PAST, far <= r

    cut = lambda v, c: np.asarray(v[c], np.float32) / 257
    pick = [mends[q] for q in np.random.default_rng(SEED).permutation(len(mends))[:40]]
    n = dict.fromkeys(('25 steps', '40 steps', 'faded, 25 steps', 'faded, 40 steps', 'the freed shot against itself', 'the old picture against itself'), 0)
    for x, y, r in pick:
        c, on, _ = at(x, y, r)
        s, i, j = cut(shot, c), int(y) - c[0].start, int(x) - c[1].start
        m = np.maximum(*map(abs, np.ogrid[-i:s.shape[0] - i, -j:s.shape[1] - j]))
        up = 1 if s[m <= 5].mean() < 128 else -1
        for name, shape in (('', np.float32(m <= 5)), ('faded, ', np.float32(np.clip((13 - m) / 8, 0, 1)))):
            for by in (25, 40):
                n[f'{name}{by} steps'] += bool(chains(over(np.clip(s + up * by * shape[..., None], 0, 255), s), on))
        n['the freed shot against itself'] += bool(chains(over(s, s), on))
        n['the old picture against itself'] += bool(chains(over(cut(old, c), cut(old, c)), on))
    print(which, '7b, 7c, 7d: named at so many of 40:', n, flush=True)

    rows, tried, named, fresh = [], 0, 0, 0
    for x, y, r in (mends[q] for q in np.random.default_rng(SEED + 1).permutation(len(mends))):
        c, on, inside = at(x, y, r)
        s, a, b, own = cut(shot, c), cut(old, c), cut(new, c), np.asarray(held[c])
        there, was = chains(over(b, s), on), over(a, s)
        before = np.zeros((2 * own.shape[0] + 1, 2 * own.shape[1] + 1), np.uint8)
        before[1:-1:2, 2:-1:2], before[2:-1:2, 1:-1:2] = was
        before = cv2.dilate(before, np.ones((5, 5), np.uint8)) > 0
        left = [before[tuple(e.T)].mean() >= .5 for e in there]
        meets = 0
        for e in there:
            for i, j in e:
                p, q = ((i // 2, j // 2 - 1), (i // 2, j // 2)) if i % 2 else ((i // 2 - 1, j // 2), (i // 2, j // 2))
                meets += own[p] != own[q]
        rows.append((x, y, sum(left), len(left) - sum(left), sum(map(len, there)), sum(len(e) for e, k in zip(there, left) if not k), meets, sum(map(len, chains(was, on)))))
        hard = max(np.abs(np.diff(s, axis=q)).max(-1)[inside[:, 1:] if q else inside[1:]].max(initial=0) for q in (0, 1))
        if tried < 40 and not (own & on).any() and hard >= 25:
            tried, named, fresh = tried + 1, named + bool(there), fresh + (not all(left))
    print(which, f'7e: an edge named at {named} of the {tried} mended places with no held px and a hard edge of the shot; at {fresh} of them one that the old picture had not')
    new_ones = [q for q in rows if q[3]]
    print(which, f'7f: of {len(rows)} mends with an edge {sum(bool(q[2] + q[3]) for q in rows)}; one left at {sum(bool(q[2]) for q in rows)}, a new one at {len(new_ones)}; sides {sum(q[4] for q in rows)}, of new ones {sum(q[5] for q in rows)}, '
          f'between a held px and a laid one {sum(q[6] for q in rows)}; the old picture has {sum(q[7] for q in rows)}')
    print('   the most sides of new edges:', [(round(q[0]), round(q[1]), q[5]) for q in sorted(rows, key=lambda q: -q[5])[:8]])
    if which == 'beetle':
        q, = [q for q in rows if abs(q[0] - 4324) < 2 and abs(q[1] - 3228) < 2]
        print(f'beetle 7a: at 4324,3228: left {q[2]}, new {q[3]}; sides {q[4]}, of new ones {q[5]}, {q[6]} between a held px and a laid one; the old picture has {q[7]}')


if __name__ == '__main__':
    for name in sys.argv[1:] or ('beetle', 'scarab'):
        main(name)
