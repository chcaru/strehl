"""Optics lane, part 3: does the FOLD deliver the aperture ratio the single planes show?

  python dense_master.py <out.json> <crop folder> <lo> <hi> <ref>=<tag folder>=<master.tiff> <arm>=<tag folder>=<master.tiff>

Two engine renders of the same chunk of tonight's dense stacks (same positions lo..hi, two
apertures), restoration off (a single chunk has too few in-focus tiles for it, so both masters are
the unrestored fold). On the 64-px tiles whose fitted B2 best focus lies at least 18 units inside
lo..hi in BOTH arms (from the whole stacks' reductions), the green of each linear master gives a
ring power spectrum of contrast (Hann window, image / mean - 1), pooled over the tiles.

A single master has no second copy, so signal and noise are not separated: the white floor is taken
as the mean of rings 0.45-0.49 (past both apertures' signal) and removed from every ring. Crude,
and stated: where the floor is more than a third of a ring's power the ratio is printed in
brackets. The masters are warped onto each stack's own reference frame, so a tile holds the same
subject patch only to a few pixels; the tiles are 64 px, and the ratio is pooled over all of them.

Also writes one native crop per arm (400 px, the same place, one display transform) for the eye.
"""
import json
import pathlib
import sys

import numpy as np
import tifffile

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import dense_analyse as da  # noqa: E402
import r1_transfer as rt  # noqa: E402

T = 64
FR = np.hypot(np.fft.fftfreq(T)[:, None], np.fft.fftfreq(T)[None, :])
RING = np.digitize(FR, rt.EDGES) - 1
WIN = np.outer(np.hanning(T), np.hanning(T))
WE = float((WIN ** 2).sum())


def ring_power(t):
    m = float(t.mean())
    F = np.abs(np.fft.fft2((t / max(m, 1e-9) - 1) * WIN)) ** 2 / (WE * T * T) * T * T
    return np.array([F[RING == r].sum() for r in range(len(rt.CENTRES))]), m


def main():
    out, crops, lo, hi = sys.argv[1], pathlib.Path(sys.argv[2]), float(sys.argv[3]), float(sys.argv[4])
    specs = [s.split('=', 2) for s in sys.argv[5:7]]
    fits = {}
    for lab, tag, _ in specs:
        a = da.load(tag, 64)
        Z, A, W, ok, step = rt.tile_fits(a)
        fits[lab] = (Z[..., 1], ok)
        print('%s: tiles with a valid B2 peak %d' % (lab, int(ok.sum())), flush=True)
    use = np.ones_like(fits[specs[0][0]][1])
    for lab in fits:
        Z, ok = fits[lab]
        use &= ok & (Z >= lo + 18) & (Z <= hi - 18)
    tiles = list(zip(*np.nonzero(use)))
    print('tiles in focus inside %.0f..%.0f in both arms: %d' % (lo, hi, len(tiles)), flush=True)
    P, L, G = {}, {}, {}
    for lab, _, path in specs:
        g = np.asarray(tifffile.imread(path)[..., 1], dtype=np.float32)
        G[lab] = g
        pw = np.zeros(len(rt.CENTRES))
        lv = []
        for j, i in tiles:
            y, x = 2 + j * T, 2 + i * T
            p, m = ring_power(g[y:y + T, x:x + T])
            pw += p
            lv.append(m)
        P[lab] = pw / max(len(tiles), 1)
        L[lab] = float(np.median(lv))
        print('%s: master %s, median tile level %.5g' % (lab, g.shape, L[lab]), flush=True)
    (ra, _, _), (rb, _, _) = specs
    c = rt.CENTRES
    floor = {l: float(P[l][(c > 0.44)].mean()) for l in P}
    print('white floor (mean of rings 0.45-0.49): ' + ', '.join('%s %.3e' % kv for kv in floor.items()))
    print('   f    %s power   %s power   %s / %s raw   floor removed' % (ra, rb, rb, ra))
    res = {'centres': c.tolist(), 'tiles': len(tiles), 'power': {l: P[l].tolist() for l in P}, 'floor': floor, 'level': L}
    for r in range(len(c)):
        if not 0.06 < c[r] < 0.44:
            continue
        sa, sb = P[ra][r] - floor[ra], P[rb][r] - floor[rb]
        weak = floor[ra] > P[ra][r] / 3 or floor[rb] > P[rb][r] / 3
        s = ('%.2f' % (sb / sa)) if sa > 0 and sb > 0 else '-'
        print('  %.2f  %.3e   %.3e   %.2f        %s' % (c[r], P[ra][r], P[rb][r], P[rb][r] / P[ra][r], ('(' + s + ')') if weak else s))
    json.dump(res, open(out, 'w'))
    # one native crop: the tile nearest the median of the used tiles, 400 px around it
    if tiles:
        jj, ii = np.median([t[0] for t in tiles]), np.median([t[1] for t in tiles])
        j, i = min(tiles, key=lambda t: (t[0] - jj) ** 2 + (t[1] - ii) ** 2)
        cy, cx = 2 + j * T + T // 2, 2 + i * T + T // 2
        H, Wd = G[ra].shape
        y0, x0 = int(np.clip(cy - 200, 0, H - 400)), int(np.clip(cx - 200, 0, Wd - 400))
        white = float(np.quantile(G[ra][y0:y0 + 400, x0:x0 + 400], 0.995))
        crops.mkdir(parents=True, exist_ok=True)
        import imageio.v3 as iio
        for lab in G:
            v = np.clip(G[lab][y0:y0 + 400, x0:x0 + 400] / white, 0, 1)
            srgb = np.where(v <= 0.0031308, 12.92 * v, 1.055 * v ** (1 / 2.4) - 0.055)
            iio.imwrite(crops / ('dense-c2-%s-unrestored-x%d-y%d.png' % (lab, x0, y0)), (srgb * 255 + 0.5).astype(np.uint8))
        print('crops at x %d y %d, 400 px, green of the linear master / %.5g, sRGB curve, both arms alike' % (x0, y0, white))


if __name__ == '__main__':
    main()
