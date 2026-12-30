"""Line 0 of the lane, and what must fail it: python -B line0.py, by the launcher, with GUARD_GB=6.

1. All steps, nothing changed: against the finished file and its kept array. 2. One px of the kept light changed by 1 part in 100.
3. One mend left out in each window: does the picture differ there, and how far beyond the mask does the last row carry it? Written: line-0.json."""
import hashlib
import json
import sys

import walk as W
from walk import both, cv2, np

if not W.FRESH:
    sys.exit('the store is not empty: line 0 would not be a proof')
OUT, ONE = W.HERE / 'line-0.json', (4000, 4600)
array = np.load(both.OUT / 'finished-both-5.npy', mmap_mode='r')
tiff = both.tifffile.imread(W.FINAL)
told = {'the finished file': list(tiff.shape), 'the picture in it': list(array.shape)}
X, (high, wide) = both.X, array.shape[:2]
beyond = tiff.any(-1)
beyond[:high, X:X + wide] = False
told['px of the file beyond the photograph that are not black'] = int(beyond.sum())
own, kept = tiff[:high, X:X + wide], W.t._folder
parts = W.grid() + W.mends()
left, masks = [], []
for name in both.WINDOWS:                                                       # the mend of middle size of those that stand 150 px from any other; if none does, the one whose nearest other is farthest
    w, (_, m, who, rows) = both.opened(name), both.state(name)
    x0, y0 = w.where(0, 0)
    size = {r['n']: int(((who == r['n']) & (m > 0)).sum()) for r in rows}
    apart = {r['n']: min((float(np.hypot(q['x'] - r['x'], q['y'] - r['y'])) for q in rows if q is not r and size[q['n']]), default=1e6) for r in rows if size[r['n']]}
    alone = [r for r in rows if apart.get(r['n'], 0) > 150] or [r for r in rows if r['n'] == max(apart, key=apart.get)]
    r = sorted(alone, key=lambda r: size[r['n']])[len(alone) // 2]
    i, j = np.nonzero((who == r['n']) & (m > 0))
    left.append((name, r['n']))
    masks.append((r['x'], r['y'], i + y0 + both.Y, j + x0, round(apart[r['n']], 1)))
print('left out', [(n, q[:2], len(q[2]), 'px of mask, the nearest other mend', q[4], 'px off') for (n, _), q in zip(left, masks)], flush=True)

control = W.discs(W.made(parts))
told['1 nothing changed'] = {'px': high * wide, 'px that differ from the finished file': int(W.differ(control, own).sum()), 'and from its kept array': int(W.differ(control, array).sum())}
print(told, flush=True)

x, y = ONE                                                                      # of the upright merge
light = np.load(kept / 'up-clean.npy', mmap_mode='r')
if np.load(kept / 'held.npy', mmap_mode='r')[y, x] or any(i <= y < i + m.shape[0] and j <= x < j + m.shape[1] and m[y - i, x - j] for i, j, _, m in parts):
    sys.exit('the one px is held or mended: name another')
d = W.differ(W.discs(W.made(parts + [(y, x, np.array(light[y:y + 1, x:x + 1]) * np.float32(1.01), np.ones((1, 1), np.float32))])), control)
i, j = np.nonzero(d)
told['2 one px of the light changed by 1 in 100'] = {'its light': np.asarray(light[y, x]).round(5).tolist(), 'px that differ': len(i), 'farthest, px': round(float(np.hypot(j - x, i - both.Y - y).max()), 1) if len(i) else None}
print(told, flush=True)

new = W.discs(W.made(W.grid() + W.mends(left)))
d, told['3 one mend left out in each window'] = W.differ(new, control), []
rest = d.copy()
for (name, n), (x, y, i, j, near) in zip(left, masks):
    R = 200
    a, b = max(i.min() - R, 0), max(j.min() - R, 0)
    c = np.s_[a:i.max() + R, b:j.max() + R]
    mask = np.ones(d[c].shape, np.uint8)
    mask[i - a, j - b] = 0
    far, off = cv2.distanceTransform(mask, cv2.DIST_L2, 5), np.abs(new[c].astype(np.int32) - control[c]).max(-1) / 257
    ring = lambda p, q: {'px that differ': int(((off > 0) & (far > p) & (far <= q)).sum()), 'by over 1 step': int(((off > 1) & (far > p) & (far <= q)).sum()), 'most, steps': round(float(off[(far > p) & (far <= q)].max()), 2)}
    told['3 one mend left out in each window'].append({
        'window': name, 'mend at, merge': [x, y], 'px of its mask': len(i), 'nearest other mend, px': near, 'of them differ': int((off[mask == 0] > 0).sum()), 'most in it, steps': round(float(off[mask == 0].max()), 1),
        'from 0 to 3 px outside': ring(0, 3), '3 to 20': ring(3, 20), '20 to 48': ring(20, 48), 'beyond 48': ring(48, 1e9), 'farthest px that differs': round(float(far[off > 0].max()), 1),
        'farthest by over 1 step': round(float(far[off > 1].max()), 1)})
    rest[c] = False
told['px that differ over 200 px from all three'] = int(rest.sum())


def sha(file):
    with open(file, 'rb') as g:
        return hashlib.file_digest(g, 'sha256').hexdigest()


stripes = sys.modules.get('common')
read = {'the kept run: ' + q.name: q for q in W.RUN} | {n: both.OUT / n for name in both.WINDOWS for n in (f'light-{name}.npz', f'mends-{name}-chosen.npz', f'mends-{name}-chosen.json')} | {
    'carry.npz': both.OUT / 'carry.npz', 'the merge under the older final': both.MIX / 'master.tiff', 'the merge without the grid, made again': both.NOGRID / 'merge/master.tiff', 'the answers': both.WORDS}
told['read, sha256'] = {k: sha(v) for k, v in read.items()}
told['held against, sha256'] = {'the finished file': sha(W.FINAL), 'its kept array': sha(both.OUT / 'finished-both-5.npy')}
told['one of the files that were read is the final or its array'] = bool(set(told['read, sha256'].values()) & set(told['held against, sha256'].values()))
OUT.write_text(json.dumps(told, indent=1) + '\n', 'utf-8', newline='\n')
print(json.dumps({k: v for k, v in told.items() if k != 'read, sha256'}, indent=1))
