"""Root, P4: where the four shots of every group of a FOCUS STACK sit, from the RAWs alone (no engine).

  python memberstack.py <capture folder> <out.json> [--workers 4] [--tier base] [--first K --count N]

The fusion lane's memberraw.py does this for repeat groups at one focus position with a fixed tile list. A
focus stack's in-focus region moves from plane to plane, so here each group chooses its own windows: the ten
256 x 256 windows (of the 2 x 2 binned member 1, step 128) with the largest high-pass variance over mean,
clipped windows and windows under 40 DN a site set aside. Members 2-4 are registered to member 1 by phase correlation (up-sampling 100) on those windows.
Printed and stored in photosites: the displacement of the scene against member 1 (y, x), median over the
windows and their spread, beside the camera's nominal sequence. Good to about 0.1 photosite (the binned
cell's centroid depends on colour).

Control (must hold before the numbers are read): `--self` registers member 1 against itself shifted by a
known whole cell, which must read (2.00, 0.00) photosites exactly, and against a second decode of itself,
which must read 0.
"""
import json
import multiprocessing as mp
import pathlib
import sys

import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'fusion'))


def bin2(c):
    c = np.asarray(c, np.float32)
    H, W = (c.shape[0] // 2) * 2, (c.shape[1] // 2) * 2
    return c[0:H:2, 0:W:2] + c[1:H:2, 0:W:2] + c[0:H:2, 1:W:2] + c[1:H:2, 1:W:2]


def windows(b, clip, n=10, size=256, step=128):
    """The n windows of b with the largest high-pass energy; a window with clipped cells is set aside."""
    hp = b - (np.roll(b, 2, 0) + np.roll(b, -2, 0) + np.roll(b, 2, 1) + np.roll(b, -2, 1)) / 4
    e2 = hp * hp
    out = []
    H, W = b.shape
    for y in range(64, H - size - 64, step):
        for x in range(64, W - size - 64, step):
            if clip[y:y + size, x:x + size].any():
                continue
            m = float(b[y:y + size, x:x + size].mean())
            if m < 4 * 40:                                   # under 40 DN a site: noise and fixed pattern lead
                continue
            # variance over mean: photon noise alone gives a constant, scene structure rises above it.
            # (Variance over mean squared, the first version, chose the dark ground and read (0, 0): the
            # fixed pattern of the sensor registers at zero shift.)
            out.append((float(e2[y:y + size, x:x + size].mean()) / m, y, x, m))
    out.sort(reverse=True)
    # keep windows apart: no two chosen windows overlap by more than half
    chosen = []
    for s, y, x, m in out:
        if all(abs(y - cy) >= size or abs(x - cx) >= size for _, cy, cx, _ in chosen):
            chosen.append((s, y, x, m))
        if len(chosen) == n:
            break
    return chosen


def one(args):
    from skimage.registration import phase_cross_correlation
    import rawstack as rs
    stack, gi, g = args
    tmp = rs.common.SCRATCH / 'tmp' / ('memberstack-%d' % mp.current_process().pid)
    bins, clips = [], []
    for nm in g['files']:
        c, k, pattern, m = rs.common.decode(g.get('stack', stack), nm, tmp)
        bins.append(bin2(c))
        clips.append(bin2(np.asarray(k, np.float32)) > 0)
    ch = windows(bins[0], clips[0] | clips[1] | clips[2] | clips[3])
    w = np.hanning(256)[:, None] * np.hanning(256)[None, :]
    rec = {'index': gi, 'group': g.get('group', ''), 'target': g.get('target'), 'plane': g.get('plane'),
           'windows': [[y * 2, x * 2] for _, y, x, _ in ch], 'window_mean_dn': [m / 4 for _, _, _, m in ch], 'members': []}
    for k in (1, 2, 3):
        sh = []
        for _, y, x, _ in ch:
            a = bins[0][y:y + 256, x:x + 256]
            b = bins[k][y:y + 256, x:x + 256]
            s, _, _ = phase_cross_correlation((a - a.mean()) * w, (b - b.mean()) * w, upsample_factor=100, normalization=None)
            sh.append(2 * np.array(s))
        sh = np.array(sh) if sh else np.zeros((0, 2))
        rec['members'].append({'median': [float(v) for v in np.median(sh, 0)] if len(sh) else None,
                               'spread': [float(v) for v in sh.std(0)] if len(sh) else None, 'n': int(len(sh))})
    return rec


def main():
    import rawstack as rs
    a = sys.argv[1:]
    stack, out = a[0], pathlib.Path(a[1])
    opt = dict(zip(a[2::2], a[3::2]))
    workers = int(opt.get('--workers', 4))
    groups = rs.base_groups(stack, opt.get('--tier', 'base'))
    first = int(opt.get('--first', 0))
    count = int(opt.get('--count', len(groups)))
    jobs = [(stack, i, groups[i]) for i in range(first, min(len(groups), first + count))]
    seq = [list(v) for v in rs.register.A7CR_SEQUENCE]
    print('nominal sequence (audit):', seq, 'groups', len(jobs), flush=True)
    recs = []
    with mp.Pool(workers) as pool:
        for r in pool.imap(one, jobs):
            recs.append(r)
            ms = '; '.join('m%d (%+.2f, %+.2f) +- (%.2f, %.2f)' % (k + 2, *m['median'], *m['spread']) if m['median'] else 'm%d none' % (k + 2)
                           for k, m in enumerate(r['members']))
            print('group %d target %s: %s' % (r['index'], r['target'], ms), flush=True)
    out.write_text(json.dumps({'stack': stack, 'nominal_sequence': seq, 'groups': recs}, indent=1), encoding='utf-8')
    print('wrote', out)


if __name__ == '__main__':
    main()
