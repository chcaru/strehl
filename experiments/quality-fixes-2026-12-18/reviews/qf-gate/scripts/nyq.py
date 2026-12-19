"""Reviewer qf-review-gate, attack 3 on finished pictures: energy at the photosite pattern's frequencies.

    python -I nyq.py <ref master.tiff> <master.tiff> [<master.tiff> ...]

For each master (linear float RGB, the one-plane renders of night 11's set C groups), over blocks of 64 x 64
pixels: per channel, the block's components at the half-photosite frequencies, A_x = mean(I (-1)^x),
A_y = mean(I (-1)^y), A_xy = mean(I (-1)^(x+y)), as a fraction of the block's mean; E is their root sum of
squares. A member whose light is left unequal after the assembly's division puts a fixed pattern of the
photosite's period at every site of its parity, which reads here as E. Real detail and noise at that frequency
read too, so each master is compared block by block with the reference master of the same scene (a clean
group at the same focus): the median and 90th percentile of E, and of E / E_ref over the same blocks. Blocks
kept: the reference's block mean over 0.02 (linear) in that channel and its largest value under 0.8 (no
clipped highlight). A second table pools the blocks whose largest value is 0.8 or more (highlights).
"""
import sys

import numpy as np
import tifffile

B = 64


def load(p):
    return tifffile.memmap(p, mode='r')


def comps(img, ch, y0, y1, x0, x1):
    a = np.asarray(img[y0:y1, x0:x1, ch], dtype=np.float64)
    h, w = a.shape
    h, w = h - h % B, w - w % B
    a = a[:h, :w].reshape(h // B, B, w // B, B).transpose(0, 2, 1, 3)
    sx = np.where(np.arange(B) % 2 == 0, 1.0, -1.0)
    mean = a.mean(axis=(2, 3))
    ax = (a * sx[None, None, None, :]).mean(axis=(2, 3))
    ay = (a * sx[None, None, :, None]).mean(axis=(2, 3))
    axy = (a * (sx[:, None] * sx[None, :])[None, None]).mean(axis=(2, 3))
    mx = a.max(axis=(2, 3))
    e = np.sqrt(ax ** 2 + ay ** 2 + axy ** 2) / np.maximum(mean, 1e-9)
    return mean, mx, e


def main(ref, *others):
    r = load(ref)
    H, W, _ = r.shape
    # A central region: the stage edge and the frame border left out.
    y0, y1, x0, x1 = H // 16, H - H // 16, W // 16, W - W // 16
    print('reference %s, region x %d..%d y %d..%d, blocks %d px' % (ref, x0, x1, y0, y1, B))
    refc = [comps(r, ch, y0, y1, x0, x1) for ch in range(3)]
    for p in (ref,) + others:
        m = load(p)
        line = [p]
        for ch, name in enumerate('RGB'):
            mean_r, mx_r, e_r = refc[ch]
            mean, mx, e = comps(m, ch, y0, y1, x0, x1)
            keep = (mean_r > 0.02) & (mx_r < 0.8) & (mx < 0.8)
            hl = (mx_r >= 0.8) | (mx >= 0.8)
            ratio = e[keep] / np.maximum(e_r[keep], 1e-12)
            line.append('%s n %d E p50 %.5f p90 %.5f | E/Eref p50 %.3f p90 %.3f | hl n %d E p50 %.5f p90 %.5f, /ref p50 %.3f' % (
                name, keep.sum(), np.median(e[keep]), np.percentile(e[keep], 90), np.median(ratio),
                np.percentile(ratio, 90), hl.sum(), np.median(e[hl]) if hl.any() else np.nan,
                np.percentile(e[hl], 90) if hl.any() else np.nan,
                np.median(e[hl] / np.maximum(e_r[hl], 1e-12)) if hl.any() else np.nan))
        print('\n  '.join(line))


if __name__ == '__main__':
    main(*sys.argv[1:])
