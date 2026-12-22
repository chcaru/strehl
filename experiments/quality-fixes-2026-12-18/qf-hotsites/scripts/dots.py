"""qf-hotsites: the dots on open ground of a linear master: which lie on a hot site's track, and what they do to the ground key.

    python dots.py <warp map> <cover> <all sites txt> <mapped sites txt> <out json> <name>=<master.tiff> [...]

Open ground: 32 px blocks whose median light is at most twice the 10th percentile of all blocks, in regions of 0.2 % of the
frame or more, with every neighbour the same (dark alone, so that dots do not choose the blocks). The ground is fixed from the
first master. A dot: a local maximum (3 x 3) of the light over its 9 x 9 median, over 151e-6 (eight deviations of the finish
lane's measure) or over 50e-6. On a track: within 1.5 px of a place where the alignment puts a site in some plane; the
strong sites are asked first. Chance: the same with the tracks moved by eight offsets of 9 to 15 px. The key: the engine's block
rule, written again after ground-key.rs as the finish lane's groundfit.py has it (regions dark and flat; flat = 95th percentile at
most 1.5 times the median)."""
import json
import sys

import cv2
import numpy as np
import tifffile

sys.dont_write_bytecode = True
sys.path.insert(0, __file__.replace('\\', '/').rsplit('/', 1)[0])
import paths

LUM = np.array([.2126, .7152, .0722], np.float32)
P, cover = paths.placements(sys.argv[1]), float(sys.argv[2])
S, M = (np.loadtxt(f, skiprows=2, ndmin=2) for f in sys.argv[3:5])
strong = {(int(a), int(b)) for a, b in M[:, :2]}
is_strong = np.array([(int(a), int(b)) in strong for a, b in S[:, :2]])
X, Y = paths.forward(S[:, 0], S[:, 1], P, cover)
OFF = [(9, 0), (-9, 0), (0, 9), (0, -9), (11, 10), (-11, 10), (11, -10), (-11, -10)]
ground, out, keep = None, {}, {}


def track(k, h, w, dx=0, dy=0):
    """Where a place of the sites k lies within 1.5 px."""
    m = np.ones((h, w), np.uint8)
    x, y = np.rint(X[:, k] + dx).astype(int).ravel(), np.rint(Y[:, k] + dy).astype(int).ravel()
    q = (x >= 0) & (x < w) & (y >= 0) & (y < h)
    m[y[q], x[q]] = 0
    return cv2.distanceTransform(m, cv2.DIST_L2, 5) <= 1.5


for spec in sys.argv[6:]:
    name, f = spec.split('=', 1)
    y = tifffile.imread(f)[..., :3].astype(np.float32) @ LUM
    h, w = y.shape
    q = y.reshape(h // 2, 2, w // 2, 2).mean((1, 3))
    bh, bw = q.shape[0] // 16, q.shape[1] // 16
    b = q[:bh * 16, :bw * 16].reshape(bh, 16, bw, 16).transpose(0, 2, 1, 3).reshape(bh, bw, 256)
    med, p95 = np.median(b, 2), np.percentile(b, 95, axis=2)
    rec = {}
    for pct in (5, 10, 15, 20, 25):
        fl = np.percentile(med, pct)
        c = ((med > 0) & (med <= 2 * fl) & (p95 <= 1.5 * med)).astype(np.uint8)
        st = cv2.connectedComponentsWithStats(c, connectivity=4)[2]
        rec['largest dark and flat region at %d %%' % pct] = round(100 * float(st[1:, 4].max(initial=0)) / med.size, 2)
    if ground is None:
        dark = ((med > 0) & (med <= 2 * np.percentile(med, 10))).astype(np.uint8)
        n, lab, st, _ = cv2.connectedComponentsWithStats(dark, connectivity=4)
        big = np.isin(lab, [i for i in range(1, n) if st[i, 4] >= .002 * med.size]).astype(np.uint8)
        big = cv2.erode(big, np.ones((3, 3), np.uint8), borderValue=1)
        ground = np.zeros((h, w), bool)
        ground[:bh * 32, :bw * 32] = np.kron(big, np.ones((32, 32), np.uint8)) > 0
        blocks = big > 0
        print('open ground %.1f %% of the frame, %.2f megapixels' % (100 * ground.mean(), ground.sum() / 1e6))
        T1, T2 = track(is_strong, h, w), track(~is_strong, h, w)
        C = [(track(is_strong, h, w, *o), track(~is_strong, h, w, *o)) for o in OFF]
    rec['blocks of open ground that are flat, %'] = round(100 * float((p95 <= 1.5 * med)[blocks].mean()), 1)
    # The 9 x 9 median, in steps of 4e-6 from -200e-6 on: OpenCV has it for bytes only.
    s = np.clip(np.rint(y / 4e-6) + 50, 0, 255).astype(np.uint8)
    r = y - (cv2.medianBlur(s, 9).astype(np.float32) - 50) * 4e-6
    top = (r == cv2.dilate(r, np.ones((3, 3), np.uint8))) & ground
    for t in (151e-6, 50e-6):
        d = top & (r > t)
        if t > 1e-4:
            v, u = np.nonzero(d)
            keep[name + '_xy'] = np.c_[u, v].astype(np.int32)
            keep[name + '_on'] = (T1 | T2)[v, u]
            keep[name + '_over'] = r[v, u]
        n = int(d.sum())
        a, c = int((d & T1).sum()), int((d & T2 & ~T1).sum())
        ca = [(int((d & p).sum()), int((d & q_ & ~p).sum())) for p, q_ in C]
        rec['dots over %de-6' % round(t * 1e6)] = dict(
            dots=n, a_megapixel=round(n / ground.sum() * 1e6), on_mapped_37=round(100 * a / max(n, 1), 1), on_other_sites=round(100 * c / max(n, 1), 1),
            chance_37=round(100 * np.mean([p for p, _ in ca]) / max(n, 1), 2), chance_other=round(100 * np.mean([p for _, p in ca]) / max(n, 1), 1))
    out[name] = rec
    print(name, json.dumps(rec, indent=1))
np.savez_compressed(sys.argv[5].replace('.json', '.npz'), ground=np.packbits(ground), shape=ground.shape, **keep)
json.dump(out, open(sys.argv[5], 'w', newline='\n'), indent=1)
