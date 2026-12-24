"""The samples round every candidate site, over whole passes and dark sets: what both repairs are designed and judged on.

    python -X faulthandler patches.py scan CAPTURE OUT.npz            eight groups: the sites that stand out in each (rule.py)
    python -X faulthandler patches.py cut CAPTURE SCAN.npz OUT.npz    every base group: 9 x 9 samples round the sites, all four shots
    python -X faulthandler patches.py dark CAPTURE SCAN.npz OUT.npz   the same for a dark set
    python -X faulthandler patches.py glints CAPTURE SCAN.npz OUT.npz the scan's own groups: samples round every place that stands out in
                                                                      them, one row for each row of the scan (light, nearly all)
    python -X faulthandler patches.py short CAPTURE SCAN.npz OUT.npz  every 7th highlight group (both exposure times), the same sites as `cut`
    python -X faulthandler patches.py darkscan DARKSET OUT.npz        the sites that stand out in a dark set's groups of the shortest time

Sites cut: every one that stands out in three or more of the scan's eight groups (`n` says in how many), then 3,000 places drawn
with seed 20261223 whatever lies there (`n` = 0): the null, and the ground for plants. DN over black, int16. Reads only."""
import pathlib
import sys

import numpy as np

sys.dont_write_bytecode = True
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'qf-hotsites' / 'scripts'))
import hs  # noqa: E402

TOOL = hs.TOOL
hs.ROOT = pathlib.Path('G:/strehl-work/qf-hotguard')
import rule  # noqa: E402

hs.TOOL = TOOL
R = 4


def spread(n, k=8):
    """The engine's own choice of groups (hot-sites.rs `spread`)."""
    return list(range(n)) if n <= k else [(i * (n - 1) + (k - 1) // 2) // (k - 1) for i in range(k)]


def base(cap, every=False):
    return [g for g in hs.groups(cap) if every or g['tier'] == 'base']


def scan(cap, out, dark=False):
    gs, rows = base(cap, dark), []
    short = min(g['shutter'] for g in gs)
    if dark:
        gs = [g for g in gs if g['shutter'] == short]
    print(len(gs), 'groups of', short, 's')
    pick = spread(len(gs))
    for i in pick:
        x, y, lo, mean, md, hi, nb2 = rule.lists(hs.frames(cap, gs[i]['files']), gs[i]['iso'])
        rows.append(np.c_[np.full(len(x), i), x, y, lo, mean, md, hi, nb2].astype(np.float32))
        print('group', i, 'sites', len(x), flush=True)
    r = np.concatenate(rows)
    u, c = np.unique(r[:, 2].astype(np.int64) * hs.W + r[:, 1].astype(np.int64), return_counts=True)
    print('sites by number of groups', {int(k): int((c == k).sum()) for k in np.unique(c)})
    np.savez_compressed(out, rows=r, groups=pick, key=u, count=c, shutter=short)


def cut(cap, scanned, out, every, short=False):
    z = np.load(scanned)
    k = z['count'] >= 3
    x, y, n = z['key'][k] % hs.W, z['key'][k] // hs.W, z['count'][k]
    rng = np.random.default_rng(20261223)
    x = np.r_[x, rng.integers(R, hs.W - R, 3000)]
    y = np.r_[y, rng.integers(R, hs.H - R, 3000)]
    n = np.r_[n, np.zeros(3000, n.dtype)]
    ok = (x >= R) & (x < hs.W - R) & (y >= R) & (y < hs.H - R)
    x, y, n = x[ok], y[ok], n[ok]
    d = np.arange(-R, R + 1)
    yy, xx = y[:, None, None] + d[None, :, None], x[:, None, None] + d[None, None, :]
    gs = [g for g in hs.groups(cap) if g['tier'] == 'highlight'][::7] if short else base(cap, every)
    p = np.empty((len(gs), 4, len(x), 2 * R + 1, 2 * R + 1), np.int16)
    names = [f for g in gs for f in g['files']]
    for i, a in enumerate(hs.frames(cap, names)):
        p[i // 4, i % 4] = a[yy, xx]
        if i % 80 == 0:
            print(i, 'of', len(names), flush=True)
    np.savez_compressed(out, x=x, y=y, n=n, p=p, shutter=np.array([g['shutter'] or 0 for g in gs]), groups=z['groups'])
    print('cut', p.shape)


def glints(cap, scanned, out):
    z = np.load(scanned)
    r, gs = z['rows'], base(cap)
    d = np.arange(-R, R + 1)
    x, y = (np.clip(r[:, k].astype(int), R, m - R - 1) for k, m in ((1, hs.W), (2, hs.H)))
    p = np.empty((len(r), 4, 2 * R + 1, 2 * R + 1), np.int16)
    for i in z['groups']:
        k = np.flatnonzero(r[:, 0] == i)
        for m, a in enumerate(hs.frames(cap, gs[i]['files'])):
            p[k, m] = a[y[k][:, None, None] + d[None, :, None], x[k][:, None, None] + d[None, None, :]]
    np.savez_compressed(out, p=p)
    print('glints', p.shape)


if __name__ == '__main__':
    a = sys.argv
    if a[1] in ('scan', 'darkscan'):
        scan(a[2], a[3], a[1] == 'darkscan')
    elif a[1] == 'glints':
        glints(a[2], a[3], a[4])
    else:
        cut(a[2], a[3], a[4], a[1] == 'dark', a[1] == 'short')
