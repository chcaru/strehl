"""qf-hotsites: how strongly each mapped site is drawn in a finished picture, switch off against on.

    python lines.py <hot-sites.txt> <warp map> <cover> <out json> <name>=<off avif>,<on avif> [...]

Along the site's path (paths.py, one place a plane): the brightest channel within 2 px of the place (1 px in a reduced file),
less the median of the brightest channel in the ring 4 to 6.5 px from it. `excess` is the median over the planes, `p90` the
90th percentile, `most` the maximum, nits. The same is read on 24 decoys, the true path moved by 10 to 24 px (half that in a
reduced file) in every direction, in the same file; `z` is (p90 - the decoys' median p90) over the decoys' scatter (1.48 MAD,
at least 0.002 nits), `beats` the decoys whose p90 it beats. `around` is the ring's median light. Ground: under 0.02 nits."""
import json
import sys

import numpy as np

sys.dont_write_bytecode = True
sys.path.insert(0, __file__.replace('\\', '/').rsplit('/', 1)[0])
import pairs
import paths

dy, dx = np.mgrid[-6:7, -6:7]
RR = np.hypot(dx, dy)
RING = (RR >= 4) & (RR <= 6.5)


def along(a, x, y, core):
    """Core maximum less ring median, and ring median, nits, for places x, y of any shape; NaN outside."""
    h, w = a.shape
    u, v = np.rint(x).astype(int), np.rint(y).astype(int)
    ok = (u >= 6) & (u < w - 6) & (v >= 6) & (v < h - 6)
    u, v = np.where(ok, u, 6), np.where(ok, v, 6)
    c = a[v[..., None] + dy[core], u[..., None] + dx[core]].max(-1)
    r = np.median(a[v[..., None] + dy[RING], u[..., None] + dx[RING]], -1)
    return np.where(ok, c - r, np.nan), np.where(ok, r, np.nan)


ANG = 2 * np.pi * np.arange(24) / 24
D = np.r_[0, 10 + 7 * (np.arange(24) % 3)]
OX, OY = D * np.r_[0, np.cos(ANG)], D * np.r_[0, np.sin(ANG)]


def light(f):
    """The brightest channel: nits of an AVIF, thousandths of white of a linear master (.tiff)."""
    if f.endswith('.tiff'):
        import tifffile
        return 1000 * tifffile.imread(f)[..., :3].max(-1).astype(np.float32)
    return pairs.load(f).max(-1)


def read(a, x, y, k):
    """x, y: the path in this file's pixels, k its scale."""
    s = 1 if k > .9 else .5
    t, r = along(a, x + s * OX[:, None], y + s * OY[:, None], RR <= (2.01 if k > .9 else 1.01))
    n = (~np.isnan(t)).sum(1)
    if n[0] < 5:
        return None
    keep = n >= 5
    p90, med = np.nanpercentile(t[keep], 90, axis=1), np.nanmedian(t[keep], axis=1)
    dec = p90[1:]
    mad = max(1.4826 * np.median(np.abs(dec - np.median(dec))), .002)
    return dict(excess=round(float(med[0]), 4), p90=round(float(p90[0]), 4), most=round(float(np.nanmax(t[0])), 3),
                around=round(float(np.nanmedian(r[0])), 4), decoy90=round(float(np.median(dec)), 4),
                z=round(float((p90[0] - np.median(dec)) / mad), 1), beats=int((p90[0] > dec).sum()), of=len(dec), planes=int(n[0]))


if __name__ == '__main__':
    S = np.loadtxt(sys.argv[1], skiprows=2, ndmin=2)
    X, Y = paths.forward(S[:, 0], S[:, 1], paths.placements(sys.argv[2]), float(sys.argv[3]))
    out = [dict(x=int(s[0]), y=int(s[1]), colour='RGB'[int(s[0]) % 2 + int(s[1]) % 2], mapped=round(float(s[2] + s[3]) / 2, 1),
                groups=int(s[4])) for s in S]
    for spec in sys.argv[5:]:
        name, files = spec.split('=', 1)
        for arm, f in zip(('off', 'on'), files.split(',')):
            a = light(f)
            k = a.shape[1] / paths.SW
            for i, o in enumerate(out):
                o['%s_%s' % (name, arm)] = read(a, (X[:, i] + .5) * k - .5, (Y[:, i] + .5) * k - .5, k)
            del a
    json.dump(out, open(sys.argv[4], 'w', newline='\n'), indent=0)
