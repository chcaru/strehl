"""Review qf-restack: whole-frame comparison of two HDR exports, per 256 px tile, in PQ codes.

    python -I tiles.py <a.npy> <b.npy> <out.txt> [--shift dx dy] [--thr 6]
    python -I tiles.py --control <out.txt>

Both inputs are decoded PQ arrays (uint16, 10 bit, Rec.2020); a is the published file, b the fresh one. PQ
codes are near perceptually even, so one threshold serves the ground, the body and the highlights; a recovered
highlight shows as a change of level, not as a gain of fine band. Per tile:

  D     the mean over the tile of the largest channel |G2(b) - G2(a)| in codes (G2 a Gaussian of sigma 2 px:
        tolerant of the sub-pixel shifts between two stacks, so it reads changes of look, not of registration)
  dY    the change of mean PQ luma, codes
  F     the fine band of PQ luma, mean |Y - G1.5(Y)|, ratio b / a (up: crisper or noisier)
  C     the chroma speckle, mean |c - G1.5(c)| over the two PQ colour differences, ratio b / a
  Ya    the tile's mean PQ luma in a (codes; 0 is black, 520 is 203 nits)

A tile is listed when D > thr, or C > 1.5, or F < 0.8 with Ya > 150, or F > 1.5 with Ya <= 150 (a blur and a
zero-mean speckle do not move D, so they are tested by their own ratios). Its hint: `speckle` if C > 1.5, else `softer` if F < 0.8 and Ya > 150, else
`noisier` if F > 1.5 and Ya <= 150, else `level` if |dY| > thr, else `colour` (hue moved without level or
texture). The hint only orders the looking; every verdict is by eye.

Control: a synthetic texture b = a with one tile blurred, one given colour speckle, one darkened and one
shifted by 1 px everywhere: the blurred, speckled and darkened tiles are listed with the right hints and the
shift alone lists none.
"""
import sys

import numpy as np
from scipy import ndimage as ndi

T = 256
K = np.array([0.2627, 0.6780, 0.0593], np.float32)


def tile_stats(pa, pb):
    ga = ndi.gaussian_filter(pa, (2, 2, 0))
    gb = ndi.gaussian_filter(pb, (2, 2, 0))
    d = float(np.abs(gb - ga).max(axis=2).mean())
    ya, yb = pa @ K, pb @ K

    def fine(y):
        return float(np.abs(y - ndi.gaussian_filter(y, 1.5)).mean())

    def chroma(p, y):
        c = 0.0
        for ch in (0, 2):
            x = p[..., ch] - y
            c += float(np.abs(x - ndi.gaussian_filter(x, 1.5)).mean())
        return c

    fa, fb = fine(ya), fine(yb)
    ca, cb = chroma(pa, ya), chroma(pb, yb)
    return d, float(yb.mean() - ya.mean()), fb / max(fa, 1e-3), cb / max(ca, 1e-3), float(ya.mean())


def hint(row, thr):
    d, dy, fr, cr, ya = row
    if cr > 1.5:
        return 'speckle'
    if fr < 0.8 and ya > 150:
        return 'softer'
    if fr > 1.5 and ya <= 150:
        return 'noisier'
    if abs(dy) > thr:
        return 'level'
    return 'colour'


def compare(a, b, out, dx=0, dy=0, thr=6.0, label=''):
    h, w = a.shape[:2]
    rows = []
    for ty in range(max(0, -dy), h - T + 1 - max(0, dy), T):
        sa = np.asarray(a[ty:ty + T]).astype(np.float32)
        sb = np.asarray(b[ty + dy:ty + dy + T]).astype(np.float32)
        for tx in range(max(0, -dx), w - T + 1 - max(0, dx), T):
            pa = sa[:, tx:tx + T]
            pb = sb[:, tx + dx:tx + dx + T]
            if pa.max() == 0 and pb.max() == 0:
                continue
            rows.append((tx, ty) + tile_stats(pa, pb))
    listed = [r for r in rows if r[2] > thr or hint(r[2:], thr) in ('speckle', 'softer', 'noisier')]
    listed.sort(key=lambda r: -r[2])
    counts = {}
    for r in listed:
        counts[hint(r[2:], thr)] = counts.get(hint(r[2:], thr), 0) + 1
    with open(out, 'w', encoding='utf-8') as f:
        f.write('# %s\n# tiles %d (not all black); listed (D > %.1f codes or a texture ratio) %d; by hint %s\n' % (
            label, len(rows), thr, len(listed), dict(sorted(counts.items()))))
        f.write('# D quantiles over tiles: p50 %.2f p90 %.2f p99 %.2f max %.2f\n' % tuple(
            np.percentile([r[2] for r in rows], [50, 90, 99, 100])))
        f.write('# x y D dY F C Ya hint\n')
        for r in listed:
            f.write('%d %d %.1f %+.1f %.2f %.2f %.0f %s\n' % (r + (hint(r[2:], thr),)))
    print(out, 'tiles', len(rows), 'listed', len(listed), counts)


def control(out):
    rng = np.random.default_rng(3)
    base = ndi.gaussian_filter(rng.random((1024, 1280)).astype(np.float32), 1.0) * 300 + 250
    a = np.repeat(base[..., None], 3, -1) + rng.normal(0, 3, (1024, 1280, 3)).astype(np.float32)
    b = np.roll(a, 1, axis=1).copy()
    b[0:256, 0:256] = ndi.gaussian_filter(b[0:256, 0:256], (1.5, 1.5, 0))
    b[256:512, 256:512, 2] += rng.normal(0, 40, (256, 256)).astype(np.float32)
    b[512:768, 512:768] -= 40
    compare(a, b, out, 0, 0, 6.0, 'control: b = a shifted 1 px; tile (0,0) blurred, (256,256) blue speckle, '
            '(512,512) darker by 40 codes; expected: those three listed, no other')


def main():
    if sys.argv[1] == '--control':
        control(sys.argv[2])
        return
    a = np.load(sys.argv[1], mmap_mode='r')
    b = np.load(sys.argv[2], mmap_mode='r')
    args, dx, dy, thr = sys.argv[4:], 0, 0, 6.0
    i = 0
    while i < len(args):
        if args[i] == '--shift':
            dx, dy = int(args[i + 1]), int(args[i + 2])
            i += 3
        elif args[i] == '--thr':
            thr = float(args[i + 1])
            i += 2
        else:
            raise SystemExit('unknown ' + args[i])
    compare(a, b, sys.argv[3], dx, dy, thr, '%s against %s, shift %d %d' % (sys.argv[2], sys.argv[1], dx, dy))


if __name__ == '__main__':
    main()
