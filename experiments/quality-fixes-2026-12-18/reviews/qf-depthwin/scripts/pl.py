"""qf-review-depthwin: measures for the stage-one pass lines that the author's scripts do not cover, and their
failing inputs. Linear masters (float TIFF, RGB, BT.709, white = 1.0) and HDR AVIF exports, all opened read only.

    python -I pl.py clamp <clamped master> <unclamped master> [label]
        The input-range clamp's engagement: share of pixels where the two differ by over 2 % (and 1e-4 of white),
        in the ladder's band-edge box, its inside box, flat controls 1 and 3, and per 64 px tile over the frame
        (tiles where over 20 % of pixels are held, counted).
    python -I pl.py bluerim <today master> <arm master> [plant]
        Dark-blue rims at glints: pixels within 1..8 px of today's glints (largest channel over 1), where the arm's
        luma is under 0.7 of today's and its blueness log2(B / max(R, G)) is up by 0.3 stops or more over today's.
        8-connected components of 4 px or more, listed. `plant`: the arm is today with a planted dark-blue rim at
        three glint edges (the failing input of the measure itself).
    python -I pl.py expdiff <today avif> <arm avif> [mid_lo mid_hi]
        Codes moved by 4 or more (any channel); among today's mid tones (max channel code mid_lo..mid_hi, default
        64..400) the mean signed change of the max channel and the share moved; 256 px tiles with the largest mean
        signed change; the four 256 px corners' largest code in each.
    python -I pl.py peaks <today master> <arm master> [scale]
        Fused glints: connected components of today's luma over 2; per component the peak and the integrated
        luma over the component, arm over today; `scale` multiplies the arm's pixels over luma 2 in memory (the
        failing input: 0.9).
"""
import pathlib
import sys

import numpy as np
import tifffile
from scipy import ndimage as ndi

LUMA = np.array([0.2126, 0.7152, 0.0722], np.float32)
STRICT = False
EDGE, INSIDE = (5500, 4760, 80, 230), (5420, 4790, 60, 120)
FLATS = {'flat1': (4080, 5320, 80, 230), 'flat2': (6400, 4040, 80, 230), 'flat3': (3880, 5120, 80, 230), 'flat4': (3520, 4400, 80, 230)}


def luma(m, rows=512):
    H, W = m.shape[:2]
    y = np.empty((H, W), np.float32)
    for r in range(0, H, rows):
        y[r:r + rows] = np.asarray(m[r:r + rows]).astype(np.float32) @ LUMA
    return y


def held(a, b):
    d = np.abs(a - b).max(-1)
    s = np.maximum(np.abs(b).max(-1), 1e-4)
    return (d > 0.02 * s) & (d > 1e-4)


def cmd_clamp(pc, pu, label=''):
    mc, mu = tifffile.memmap(pc, mode='r'), tifffile.memmap(pu, mode='r')
    out = []
    for name, (x, y, w, h) in [('edge', EDGE), ('inside', INSIDE)] + list(FLATS.items()):
        a = np.asarray(mc[y:y + h, x:x + w]).astype(np.float32)
        b = np.asarray(mu[y:y + h, x:x + w]).astype(np.float32)
        out.append('%s %.3f' % (name, held(a, b).mean()))
    H, W = mc.shape[:2]
    T = 64
    tiles = np.zeros((H // T, W // T))
    for r in range(0, H // T * T, 512):
        a = np.asarray(mc[r:r + 512, :W // T * T]).astype(np.float32)
        b = np.asarray(mu[r:r + 512, :W // T * T]).astype(np.float32)
        hh = held(a, b)
        tiles[r // T:(r + hh.shape[0]) // T] = hh.reshape(hh.shape[0] // T, T, W // T, T).mean(axis=(1, 3))
    print('%s clamp-held share: %s; frame %.4f; tiles over 0.2: %d' % (
        label or pc, ', '.join(out), tiles.mean(), int((tiles > 0.2).sum())))


def blueness(a):
    return np.log2(np.maximum(a[..., 2], 1e-5) / np.maximum(np.maximum(a[..., 0], a[..., 1]), 1e-5))


def plant_rims(a, ya):
    """Plant a dark-blue rim 2 px wide along the lower edge of three glints (in a copy of the strip)."""
    b = a.copy()
    lab, n = ndi.label(ya > 1.0)
    if n == 0:
        return b, 0
    sizes = ndi.sum(np.ones_like(ya), lab, np.arange(1, n + 1))
    planted = 0
    for i in np.argsort(sizes)[::-1][:3]:
        g = lab == (i + 1)
        ring = ndi.binary_dilation(g, iterations=3) & ~ndi.binary_dilation(g, iterations=1)
        ys, xs = np.nonzero(ring)
        sel = ys > np.median(ys)
        ys, xs = ys[sel], xs[sel]
        b[ys, xs] = np.stack([0.05 * a[ys, xs, 0], 0.15 * a[ys, xs, 1], 1.2 * a[ys, xs, 2] + 0.02], -1) * 0.5
        planted += len(ys)
    return b, planted


def cmd_bluerim(pt, pa, plant=False):
    mt = tifffile.memmap(pt, mode='r')
    ma = None if plant else tifffile.memmap(pa, mode='r')
    H, W = mt.shape[:2]
    S, P = 512, 12
    mask = np.zeros((H, W), bool)
    planted_total = 0
    for r in range(0, H, S):
        r0, r1 = max(r - P, 0), min(r + S + P, H)
        a = np.asarray(mt[r0:r1]).astype(np.float32)
        ya = a @ LUMA
        if plant:
            # Plant only in one strip in eight, so the planted rims are few and countable.
            b, n = plant_rims(a, ya) if (r // S) % 4 == 1 else (a, 0)
            planted_total += n
        else:
            b = np.asarray(ma[r0:r1]).astype(np.float32)
        yb = b @ LUMA
        g = a.max(-1) > 1.0
        if not g.any():
            continue
        dist = ndi.distance_transform_edt(~g)
        near = (dist >= 1) & (dist <= 8)
        m = near & (yb < 0.7 * ya) & (ya > 0.005) & (blueness(b) - blueness(a) >= 0.3)
        mask[r:min(r + S, H)] = m[r - r0:r - r0 + min(S, H - r)]
    lab, n = ndi.label(mask, structure=np.ones((3, 3)))
    sizes = ndi.sum(mask, lab, np.arange(1, n + 1)) if n else np.zeros(0)
    objs = ndi.find_objects(lab)
    big = np.nonzero(sizes >= 4)[0]
    print('%s vs %s: dark-blue rim pixels %d in %d components; components of 4 px or more %d (largest %d)%s' % (
        pt, 'planted' if plant else pa, int(mask.sum()), n, len(big), int(sizes.max()) if n else 0,
        '; planted %d px' % planted_total if plant else ''))
    for i in big[np.argsort(sizes[big])[::-1]][:12]:
        sy, sx = objs[i]
        print('  component %d px at (%d, %d)' % (sizes[i], sx.start, sy.start))


def load_avif(path):
    import imagecodecs
    return imagecodecs.avif_decode(pathlib.Path(path).read_bytes())


def cmd_expdiff(pa, pb, lo=64, hi=400):
    A, B = load_avif(pa).astype(np.int32)[..., :3], load_avif(pb).astype(np.int32)[..., :3]
    assert A.shape == B.shape, (A.shape, B.shape)
    mv = np.abs(A - B).max(-1) >= 4
    ma, mb = A.max(-1), B.max(-1)
    mid = (ma >= lo) & (ma <= hi)
    d = (mb - ma).astype(np.float64)
    h, w = mv.shape
    T = 256
    th, tw = h // T, w // T
    dm = np.where(mid, d, np.nan)[:th * T, :tw * T].reshape(th, T, tw, T)
    cnt = np.sum(~np.isnan(dm), axis=(1, 3))
    tmean = np.where(cnt > 0.2 * T * T, np.nansum(dm, axis=(1, 3)) / np.maximum(cnt, 1), 0.0)
    print('%s vs %s: %d x %d; moved by 4 codes or more %.4f; mid tones (%d..%d) %.3f of the frame, mean signed '
          'change %+.2f codes, share moved %.4f; 256 px tiles (mostly mid tone) with mean change over +4: %d, under '
          '-4: %d of %d' % (pa, pb, w, h, mv.mean(), lo, hi, mid.mean(), d[mid].mean(), mv[mid].mean(),
                            int((tmean > 4).sum()), int((tmean < -4).sum()), th * tw))
    order = np.argsort(np.abs(tmean), axis=None)[::-1][:8]
    print('  largest tile mean changes: ' + ' '.join('(%d,%d)%+.1f' % (
        (o % tw) * T, (o // tw) * T, tmean.ravel()[o]) for o in order))
    for name, (y, x) in {'tl': (0, 0), 'tr': (0, w - T), 'bl': (h - T, 0), 'br': (h - T, w - T)}.items():
        print('  corner %s largest code: today %d arm %d' % (name, A[y:y + T, x:x + T].max(), B[y:y + T, x:x + T].max()))


def cmd_peaks(pt, pa, scale=1.0):
    mt = tifffile.memmap(pt, mode='r')
    ya = luma(mt)
    if pa == 'self':
        yb = ya.copy()
    else:
        yb = luma(tifffile.memmap(pa, mode='r'))
    if scale != 1.0:
        yb = np.where(yb > 2.0, yb * np.float32(scale), yb)
    lab, n = ndi.label(ya > 2.0)
    idx = np.arange(1, n + 1)
    pr = ndi.maximum(yb, lab, idx) / ndi.maximum(ya, lab, idx)
    ir = ndi.sum(yb, lab, idx) / ndi.sum(ya, lab, idx)
    pk = ndi.maximum(ya, lab, idx)
    print('%s vs %s (arm scale over 2: %g): fused glints %d; peak ratio p5 %.3f p50 %.3f p95 %.3f; integrated ratio '
          'p5 %.3f p50 %.3f p95 %.3f; peaks over 16: n %d p50 %.3f' % (
              pt, pa, scale, n, *np.percentile(pr, [5, 50, 95]), *np.percentile(ir, [5, 50, 95]),
              int((pk > 16).sum()), float(np.median(pr[pk > 16])) if (pk > 16).any() else float('nan')))


def classes_of(a, glint_near):
    """False-colour classes at fused highlights, per pixel (no reference needed).
    magenta: the review's rule (largest channel over white, not a neutral plateau, G under 0.85 (R + B) / 2);
    deep blue: within 8 px of a glint (largest channel over white), B over 4 x max(R, G) and B over 0.05."""
    R, G, B = a[..., 0], a[..., 1], a[..., 2]
    mx = a.max(-1)
    plateau = (np.abs(R - G) < 1e-3) & (np.abs(B - G) < 1e-3) & (mx > 1)
    mag = (mx > 1) & ~plateau & (G < 0.85 * (R + B) / 2)
    if STRICT:
        # Strict magenta: red and blue both over 1.25 x green (the lane's rule also takes orange and red).
        mag = (mx > 1) & (R > 1.25 * G) & (B > 1.25 * G)
    deep = glint_near & (B > 4 * np.maximum(R, G)) & (B > 0.05)
    return mag, deep


def class_masks(m, plant=False):
    H, W = m.shape[:2]
    S, P = 512, 12
    mag = np.zeros((H, W), bool)
    deep = np.zeros((H, W), bool)
    for r in range(0, H, S):
        r0, r1 = max(r - P, 0), min(r + S + P, H)
        a = np.asarray(m[r0:r1]).astype(np.float32)
        if plant and (r // S) % 4 == 1:
            a, _ = plant_rims(a, a @ LUMA)
        g = a.max(-1) > 1.0
        near = ndi.binary_dilation(g, iterations=8) & ~g if g.any() else np.zeros(g.shape, bool)
        mg, dp = classes_of(a, near)
        k = slice(r - r0, r - r0 + min(S, H - r))
        mag[r:min(r + S, H)], deep[r:min(r + S, H)] = mg[k], dp[k]
    return mag, deep


def comps(mask, top=8):
    lab, n = ndi.label(mask, structure=np.ones((3, 3)))
    if not n:
        return 0, 0, []
    sizes = ndi.sum(mask, lab, np.arange(1, n + 1))
    objs = ndi.find_objects(lab)
    big = np.nonzero(sizes >= 4)[0]
    lst = ['%d px at (%d, %d)' % (sizes[i], objs[i][1].start, objs[i][0].start)
           for i in big[np.argsort(sizes[big])[::-1]][:top]]
    return len(big), int(sizes.max()), lst


def cmd_classes(pt, pa):
    """Class pixels in today and the arm; new = in the arm and not within 2 px of the class in today."""
    mt = tifffile.memmap(pt, mode='r')
    tm, td = class_masks(mt)
    if pa == 'plant':
        am, ad = class_masks(mt, plant=True)
    else:
        am, ad = class_masks(tifffile.memmap(pa, mode='r'))
    for name, t, a in (('magenta', tm, am), ('deep blue', td, ad)):
        new = a & ~ndi.binary_dilation(t, iterations=2)
        nb, big, lst = comps(new)
        print('%s: today %d px, arm %d px; new in the arm %d px, components of 4 px or more %d (largest %d)' % (
            name, t.sum(), a.sum(), new.sum(), nb, big))
        for s in lst:
            print('  new ' + s)


def cmd_gainset(pt, pa, out, minpx=1000):
    """The glare set: void components (arm under half of today, today over the frame's 20th luma percentile and
    over 0.005) of minpx or more, as a boolean mask saved to out (npz, packed)."""
    mt, ma = tifffile.memmap(pt, mode='r'), tifffile.memmap(pa, mode='r')
    yt, ya = luma(mt), luma(ma)
    vfloor = max(float(np.percentile(yt[::8, ::8], 20)), 0.005)
    void = (ya < 0.5 * yt) & (yt > vfloor)
    lab, n = ndi.label(void, structure=np.ones((3, 3)))
    sizes = ndi.sum(void, lab, np.arange(1, n + 1))
    keep = np.zeros(n + 1, bool)
    keep[1:] = sizes >= minpx
    mask = keep[lab]
    objs = ndi.find_objects(lab)
    np.savez_compressed(out, mask=np.packbits(mask), shape=np.array(mask.shape))
    print('glare set from %s vs %s: %d components of %d px or more, %d px' % (pt, pa, int(keep.sum()), minpx,
                                                                         int(mask.sum())))
    for i in np.nonzero(sizes >= minpx)[0]:
        print('  %d px at (%d, %d)' % (sizes[i], objs[i][1].start, objs[i][0].start))


def cmd_gain(maskfile, pt, arms):
    z = np.load(maskfile)
    shape = tuple(z['shape'])
    mask = np.unpackbits(z['mask'])[:shape[0] * shape[1]].reshape(shape).astype(bool)
    yt = luma(tifffile.memmap(pt, mode='r'))
    base = float(yt[mask].mean())
    print('glare set %s: %d px; today mean luma %.5f' % (maskfile, mask.sum(), base))
    for p in arms:
        ya = luma(tifffile.memmap(p, mode='r'))
        print('  %s: mean luma over the set %.5f, over today %.3f' % (p, float(ya[mask].mean()),
                                                                    float(ya[mask].mean()) / base))


if __name__ == '__main__':
    c = sys.argv[1]
    if c == 'gainset':
        cmd_gainset(sys.argv[2], sys.argv[3], sys.argv[4], int(sys.argv[5]) if len(sys.argv) > 5 else 1000)
    if c == 'gain':
        cmd_gain(sys.argv[2], sys.argv[3], sys.argv[4:])
    if c in ('classes', 'classes-strict'):
        STRICT = c == 'classes-strict'
        cmd_classes(sys.argv[2], sys.argv[3])
    elif c == 'clamp':
        cmd_clamp(sys.argv[2], sys.argv[3], sys.argv[4] if len(sys.argv) > 4 else '')
    elif c == 'bluerim':
        cmd_bluerim(sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else '', len(sys.argv) > 3 and sys.argv[3] == 'plant')
    elif c == 'expdiff':
        cmd_expdiff(sys.argv[2], sys.argv[3], *(int(v) for v in sys.argv[4:6]))
    elif c == 'peaks':
        cmd_peaks(sys.argv[2], sys.argv[3], float(sys.argv[4]) if len(sys.argv) > 4 else 1.0)
