"""Review of the night 6 analysis: where in the frame is the soft blocks' loss?

  python rv_where.py > results/where.txt   (also writes pictures/where-P2.png)

Per super-tile (128 lattice px): Q and level of P2 (and P1) pooled over all 32 frames against P3 to P5 pooled, beside
the null (P3 against P4 + P5 pooled) and the failing input (F-on 2 against C7). The two tile choices of rv_common
are marked. A whole-stand shake moves every tile alike; a loss in only some tiles is a part of the subject moving.
"""
import pathlib

import numpy as np

import rv_common as R

OUT = pathlib.Path(__file__).resolve().parents[1]


def tile_stats(a, r, k=1):
    q = np.ones(a['G1'].shape[:2])
    lv = np.ones(a['G1'].shape[:2])
    qs, ls = [], []
    for g in ('G1', 'G2'):
        A, B = a[g], r[g]
        qs.append(0.5 * np.log((A[..., 3 * k + 1] / B[..., 3 * k + 1]) / (A[..., 3 * k] / B[..., 3 * k])))
        ls.append(0.5 * np.log((A[..., 3 * k] + A[..., 3 * k + 1]) / (B[..., 3 * k] + B[..., 3 * k + 1])))
    with np.errstate(invalid='ignore'):
        return np.exp(np.mean(qs, 0)), np.exp(np.mean(ls, 0))


def usable(r):
    s = None
    for g in ('G1', 'G2'):
        a = r[g]
        v = np.minimum(a[..., 7], a[..., 8]) / np.maximum(a[..., 9], 1e-9)
        lit = a[..., 10] >= 0.1 * np.percentile(a[..., 10], 95)
        v = np.where((a[..., 6] > 0) | ~lit, -np.inf, v)
        s = v if s is None else np.minimum(s, v)
    return s


def main():
    F = {t: [f for f in R.frames(t) if f['tier'] == 'base'] for t in ('P1', 'P2', 'P3', 'P4', 'P5', 'C7', 'Fon2')}
    late = R.mean_maps(F['P3'] + F['P4'] + F['P5'])
    snr = usable(late)
    ok = snr >= 3.0                                  # detail at least 3 times its noise energy on both axes
    print('super-tiles with detail at least 3 x noise on both axes:', int(ok.sum()), 'of', ok.size)
    null_q, null_l = tile_stats(R.mean_maps(F['P3']), R.mean_maps(F['P4'] + F['P5']))
    print('null P3 vs P4+P5 over those tiles: Q p5 %.4f p50 %.4f p95 %.4f; level p5 %.4f p50 %.4f p95 %.4f' % (
        *np.percentile(null_q[ok], [5, 50, 95]), *np.percentile(null_l[ok], [5, 50, 95])))
    lo_q, lo_l = np.percentile(null_q[ok], 1), np.percentile(null_l[ok], 1)
    refC = R.mean_maps(F['C7'])
    okC = usable(refC) >= 3.0
    fq, fl = tile_stats(R.mean_maps(F['Fon2']), refC)
    print('Fon2 vs C7: Q p5 %.3f p50 %.3f p95 %.3f; level p50 %.3f; tiles under the null 1st pct: Q %.2f, level %.2f' % (
        *np.percentile(fq[okC], [5, 50, 95]), np.median(fl[okC]), (fq[okC] < lo_q).mean(), (fl[okC] < lo_l).mean()))
    maps = {}
    for b in ('P1', 'P2'):
        q, l = tile_stats(R.mean_maps(F[b]), late)
        maps[b] = (q, l)
        print('%s vs P3-P5: Q p5 %.4f p50 %.4f p95 %.4f | level p5 %.4f p50 %.4f p95 %.4f | share under the null 1st pct:'
              ' Q %.2f, level %.2f' % (b, *np.percentile(q[ok], [5, 50, 95]), *np.percentile(l[ok], [5, 50, 95]),
                                       (q[ok] < lo_q).mean(), (l[ok] < lo_l).mean()))
        # which tiles: by detail-to-noise rank (top quarter vs the rest) and by mean level (dark vs bright)
        s = snr[ok]
        mu = late['G1'][..., 10][ok]
        for lab, sel in (('top quarter by detail-to-noise', s >= np.percentile(s, 75)),
                         ('bottom half by detail-to-noise', s < np.percentile(s, 50)),
                         ('brightest quarter', mu >= np.percentile(mu, 75)),
                         ('darkest quarter (lit)', mu <= np.percentile(mu, 25))):
            print('   %-32s n %3d  Q median %.4f  level median %.4f' % (lab, sel.sum(), np.median(q[ok][sel]),
                                                                     np.median(l[ok][sel])))
    for mode in ('snr', 'norm'):
        R.MODE = mode
        tl = R.choose(late, 1)
        print('tiles chosen by "%s" (24): P2 Q median %.4f, level %.4f; mean level of the tiles %.0f DN (all lit: %.0f)' % (
            mode, np.median(maps['P2'][0][tl]), np.median(maps['P2'][1][tl]), late['G1'][..., 10][tl].mean() / 64,
            late['G1'][..., 10][ok].mean() / 64))
    R.MODE = 'snr'
    try:
        import matplotlib
        matplotlib.use('Agg')
        import matplotlib.pyplot as plt
        fig, ax = plt.subplots(1, 3, figsize=(9, 2.6), dpi=130)
        bright = late['G1'][..., 10]
        ax[0].imshow(bright, cmap='gray')
        ax[0].set_title('Late blocks, mean level (G1)', fontsize=8)
        for i, (b, (q, l)) in enumerate(maps.items()):
            pass
        q, l = maps['P2']
        im = ax[1].imshow(np.where(ok, q, np.nan), cmap='RdBu', vmin=0.95, vmax=1.05)
        ax[1].set_title('P2 vs P3-P5: y over x (Q)', fontsize=8)
        im2 = ax[2].imshow(np.where(ok, l, np.nan), cmap='RdBu', vmin=0.85, vmax=1.15)
        ax[2].set_title('P2 vs P3-P5: level', fontsize=8)
        fig.colorbar(im, ax=ax[1], fraction=0.03)
        fig.colorbar(im2, ax=ax[2], fraction=0.03)
        for a in ax:
            a.set_xticks([])
            a.set_yticks([])
        fig.text(0.01, 0.01, 'Super-tiles of 128 lattice px; blank: detail under 3 x noise. Orientation only.',
                 fontsize=6)
        fig.tight_layout()
        fig.savefig(OUT / 'pictures' / 'where-P2.png')
        print('wrote pictures/where-P2.png')
    except ImportError as e:
        print('no figure:', e)


if __name__ == '__main__':
    main()
