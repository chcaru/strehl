"""qf-review-specks: the sites an engine log says it repaired, as an array.

    python -I sites.py <capture> <render log> <out npy>

Columns: plane index in the stack, shot, x, y, value over black, repaired over black, excess, second look."""
import re
import sys

import numpy as np

sys.path.insert(0, __file__.replace('\\', '/').rsplit('/', 1)[0])
import cap


def read(capture, log):
    base, _ = cap.tiers(cap.CAPS.get(capture, capture))
    order = sorted(base)
    where = {f.split('.')[0]: (i, m) for i, p in enumerate(order) for m, f in enumerate(base[p]['files'])}
    seen = {}
    for line in open(log, encoding='utf-8', errors='replace'):
        if not line.startswith('site hits       : plane '):
            continue
        for f, x, y, v, r, e, two in re.findall(r'(frame-\d+)\.ARW\S* \((\d+), (\d+)\) (\d+) -> (\d+) \(\+(\d+) DN(, second look)?\)', line):
            i, m = where[f]
            seen[(i, m, int(x), int(y))] = (int(v) - 512, int(r) - 512, int(e), int(bool(two)))
    return np.array(sorted(k + v for k, v in seen.items()), np.int64).reshape(-1, 8)


def events(S, reach=4):
    """Label sites of one shot that stand within `reach` of each other as one event."""
    lab, n = np.full(len(S), -1), 0
    for i in range(len(S)):
        if lab[i] >= 0:
            continue
        todo, lab[i] = [i], n
        while todo:
            j = todo.pop()
            q = np.nonzero((S[:, 0] == S[j, 0]) & (S[:, 1] == S[j, 1]) & (lab < 0) & (abs(S[:, 2] - S[j, 2]) <= reach) & (abs(S[:, 3] - S[j, 3]) <= reach))[0]
            lab[q] = n
            todo += q.tolist()
        n += 1
    return lab


if __name__ == '__main__':
    S = read(sys.argv[1], sys.argv[2])
    np.save(sys.argv[3], S)
    print(len(S), 'sites;', int((S[:, 7] == 0).sum()), 'on the first look;', len(set(events(S))), 'events')
