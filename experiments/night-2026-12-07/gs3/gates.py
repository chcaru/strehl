# python gates.py <base master.tiff> <arm master.tiff> [<glint-layer dump prefix>] [--crops scarab|none]
"""GS3's image gates between a base render and an arm, read from the linear masters.

* Identity outside the mask: samples (pixel x channel) that differ, and how many of them lie where
  the arm's glint-layer mask (STREHL_GLINT_LAYER_DUMP, plane grid, 2 x 2 master px a plane px) is
  zero. The gate: none.
* GS5 (specular plan, as specular-subject-impl-2026-12-04/analysis/next/gsmeas.py), scarab crops:
  elytra green p99 and share above 1.0; detail (top quartile of 16 px block |Laplacian| of green
  capped at 0.5); haze (median green of the darkest 10 % of 32 px blocks, tarsus and hind leg, not
  above the base); flat noise (robust sd of the green Laplacian over the flattest 10 % of 16 px
  blocks, within +3 % of the base).
* Black ground: share of the darkest decile of 32 px blocks (whole frame) whose median moved.
"""
import json, sys
import numpy as np, tifffile
from scipy import ndimage

base_p, arm_p = sys.argv[1], sys.argv[2]
dump = sys.argv[3] if len(sys.argv) > 3 and not sys.argv[3].startswith('--') else None
crops = 'scarab' if '--crops' not in sys.argv else sys.argv[sys.argv.index('--crops') + 1]
CROPS = {"elytra": (4600, 2700, 900, 600), "tarsus": (8000, 1700, 900, 600), "hindleg": (1700, 4700, 900, 600)}
A = tifffile.memmap(base_p)
B = tifffile.memmap(arm_p)
assert A.shape == B.shape, (A.shape, B.shape)
H, W = A.shape[:2]
res = {'shape': list(A.shape)}

mask = None
if dump:
    meta = json.loads(open(dump + '.json').read())
    mw, mh = meta['w'], meta['h']
    mask = np.fromfile(dump + '-mask.f32', np.float32).reshape(mh, mw)
    res['mask_plane_grid'] = [mw, mh]
    res['mask_share_positive'] = float((mask > 0).mean())
    # master px -> plane px: the master is the analysis domain at twice the plane grid
    assert (2 * mh, 2 * mw) == (H, W), ('master is not twice the plane grid', H, W, mh, mw)

diff = 0
outside = 0
rows = 512
for y0 in range(0, H, rows):
    a = np.asarray(A[y0:y0 + rows, :, :3])
    b = np.asarray(B[y0:y0 + rows, :, :3])
    d = (a.view(np.uint32) != b.view(np.uint32))
    diff += int(d.sum())
    if mask is not None:
        m = mask[y0 // 2:(y0 + a.shape[0] + 1) // 2]
        mm = np.repeat(np.repeat(m, 2, 0), 2, 1)[:a.shape[0], :W]
        outside += int((d & (mm[..., None] <= 0)).sum())
res['samples_differing'] = diff
res['samples_differing_outside_mask'] = outside if mask is not None else None
res['share_differing'] = diff / (H * W * 3)


def blocks(a, b):
    h, w = a.shape[0] // b * b, a.shape[1] // b * b
    return a[:h, :w].reshape(h // b, b, w // b, b).swapaxes(1, 2).reshape(-1, b, b)


def gs5(m):
    d = {k: np.asarray(m[y:y + h, x:x + w, 1]).astype(np.float64) for k, (x, y, w, h) in CROPS.items()}
    g = d['elytra']
    o = {'elytra_p99': float(np.percentile(g, 99)), 'elytra_above_1_pct': float(100 * (g > 1).mean())}
    lap = ndimage.laplace(np.minimum(g, 0.5))
    bl = blocks(np.abs(lap), 16).mean(axis=(1, 2))
    o['detail'] = float(np.mean(np.sort(bl)[-len(bl) // 4:]))
    for k in ('tarsus', 'hindleg'):
        g = d[k]
        bm = np.median(blocks(g, 32), axis=(1, 2))
        o[f'haze_{k}'] = float(np.median(np.sort(bm)[:max(1, len(bm) // 10)]))
        lp = ndimage.laplace(g)
        bb = blocks(g, 16)
        flat = np.argsort(bb.std(axis=(1, 2)))[:max(1, len(bb) // 10)]
        lb = blocks(lp, 16)[flat]
        o[f'flat_noise_{k}'] = float(1.4826 * np.median(np.abs(lb - np.median(lb))))
    return o


if crops == 'scarab':
    ga, gb = gs5(A), gs5(B)
    res['gs5_base'], res['gs5_arm'] = ga, gb
    res['gs5_ratio'] = {k: gb[k] / ga[k] if ga[k] else None for k in ga}
    res['gs5_pass'] = {
        'haze_not_higher': all(gb[f'haze_{k}'] <= ga[f'haze_{k}'] for k in ('tarsus', 'hindleg')),
        'flat_noise_within_3pct': all(gb[f'flat_noise_{k}'] <= 1.03 * ga[f'flat_noise_{k}'] for k in ('tarsus', 'hindleg')),
        'detail_at_least_0.98': gb['detail'] >= 0.98 * ga['detail'],
    }
# black ground: the darkest decile of 32 px blocks of the base's green (subsampled rows of blocks)
g_a = np.asarray(A[::4, ::4, 1]).astype(np.float64)
g_b = np.asarray(B[::4, ::4, 1]).astype(np.float64)
ba = np.median(blocks(g_a, 8), axis=(1, 2))
bb = np.median(blocks(g_b, 8), axis=(1, 2))
dark = np.argsort(ba)[:max(1, len(ba) // 10)]
res['ground_dark_decile_median_base'] = float(np.median(ba[dark]))
res['ground_dark_decile_median_arm'] = float(np.median(bb[dark]))
res['ground_blocks_moved'] = int((ba[dark] != bb[dark]).sum())
print(json.dumps(res, indent=1))
