"""Lane gate-windows, the owner's pictures after the flip: noise and detail of B (round 3) and C (the shipped
combination) over A (today's installed render) at the pictures' place, with the replicate instrument (lane pair's
`masters.py`: the captures B5 and B6 of one plan; detail = their cross power, noise = half their difference power).

  python place-figures.py <out.json> <y> <x> <px>

Renders (C:/strehl-scratch/impl/gate-windows/out/<tag>/master.tiff): p-b5-A p-b6-A (A), p-b5-B p-b6-B (B),
p-b5-C p-b6-C (C), p-b5-D p-b6-D (D: windows-first, empty store, unrestored; the matched mask's base).

Tiles, 256 px on p-b5-A's grid:
- flat ROI first (the control): the stack's smooth subject tiles (lowest third of the cross texture in
  0.15-0.35 cycles/px), where a restoration that only sharpens noise shows as noise with no detail;
- the place: the four 256 px tiles inside the pictures' `px` window at (x, y), corners (0, 0), (0, px-256),
  (px-256, 0), (px-256, px-256); they overlap, so they are not independent.

Per arm, rings 0.05-0.15 / 0.15-0.25 / 0.25-0.35 / 0.35-0.50 cycles/px, medians over the tiles of (arm over A):
noise power, detail amplitude sqrt(C_arm / C_A); and at the place, detail over a blind unsharp mask of D,
H = 1 + k (1 - exp(-2 pi^2 f^2)) (Gaussian sigma 1 px), with k chosen so the mask's ring-3 noise over A equals the
arm's at the place (restore-gear's measure4.py `pair`). Over the mask 1 means no more than sharpening at that noise.
How it can be fooled: C counts anything both captures share as detail, a restoration halo included; four
overlapping tiles are a small sample.
"""
import json
import pathlib
import sys

import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / 'pair' / 'scripts'))
import masters as M  # noqa: E402

M.SCR = pathlib.Path('C:/strehl-scratch/impl/gate-windows')
M.OUT = M.SCR / 'out'
M.TIL = M.SCR / 'tiles-place'
ARMS = {'A': ('p-b5-A', 'p-b6-A'), 'B': ('p-b5-B', 'p-b6-B'), 'C': ('p-b5-C', 'p-b6-C'), 'D': ('p-b5-D', 'p-b6-D')}


def select(y0, x0, px):
    p = M.TIL / 'tiles.json'
    if p.exists():
        return json.loads(p.read_text())
    ref = ARMS['A'][0]
    ref_img = M.load(ref)
    h, w = ref_img.shape[:2]
    imgs = {t: (M.geometry(t, ref), M.load(t)) for t in (ARMS['A'][0], ARMS['A'][1])}
    ring = (M.FR >= 0.15) & (M.FR < 0.35)

    def texture(y, x):
        cs = []
        for t in ARMS['A']:
            g, img = imgs[t]
            c = M.cut(img, g, y, x)
            if c is None:
                return None
            cs.append((c / np.array(g['scale'], np.float32)).mean(2))
        lvl = float(np.mean([c.mean() for c in cs]))
        Fa = np.fft.fft2((cs[0] - cs[0].mean()) * M.HANN)
        Fb = np.fft.fft2((cs[1] - cs[1].mean()) * M.HANN)
        return lvl, float((Fa[ring] * np.conj(Fb[ring])).real.sum() / max(lvl, 1e-9) ** 2)

    rows = []
    for y, x in M.grid(h, w):
        t = texture(y, x)
        if t is not None:
            rows.append(dict(y=y, x=x, level=t[0], texture=t[1], place=False))
    top = np.percentile([r['level'] for r in rows], 99)
    subj = [r for r in rows if r['level'] > M.GROUND_FRAC * top]
    t33 = np.percentile([r['texture'] for r in subj], 33.3)
    for r in subj:
        r['smooth'] = bool(r['texture'] <= t33)
    d = px - M.T
    for dy, dx in ((0, 0), (0, d), (d, 0), (d, d)):
        t = texture(y0 + dy, x0 + dx)
        subj.append(dict(y=y0 + dy, x=x0 + dx, level=t[0], texture=t[1], place=True, smooth=False))
    sel = dict(meta=dict(ref=ref, place=[y0, x0, px], smooth=int(sum(r['smooth'] for r in subj)), place_tiles=4),
               tiles=subj)
    M.TIL.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(sel))
    return sel


def main(out, y0, x0, px):
    sel = select(y0, x0, px)
    M.extract([t for a in ARMS.values() for t in a])
    smooth = np.array([t['smooth'] for t in sel['tiles']])
    place = np.array([t['place'] for t in sel['tiles']])
    NA, CA, _, _ = M.pair_terms(*ARMS['A'])
    nr = len(M.RINGS)

    def ratios(N, C, m):
        noise = [float(np.median(M.chsum(N)[m, r] / M.chsum(NA)[m, r])) for r in range(nr)]
        det = [float(np.median(np.sqrt(np.clip(M.chsum(C)[m, r], 0, None) / np.clip(M.chsum(CA)[m, r], 1e-30, None))))
               for r in range(nr)]
        return noise, det

    F5, l5 = M.spectra(ARMS['D'][0])
    F6, l6 = M.spectra(ARMS['D'][1])
    Hg = np.exp(-2 * np.pi ** 2 * M.FR ** 2)

    def usm(k):
        H = (1 + k * (1 - Hg)).astype(np.complex64)
        N, C, _, _ = M.pair_terms(ARMS['D'][0], ARMS['D'][1], F1=(F5 * H, l5), F2=(F6 * H, l6))
        return N, C

    res = dict(meta=sel['meta'], rings=M.RINGS, arms={})
    f = lambda v: '/'.join('%.2f' % x for x in v)  # noqa: E731
    for arm in ('B', 'C'):
        N, C, _, _ = M.pair_terms(*ARMS[arm])
        fn, fd = ratios(N, C, smooth)
        pn, pd = ratios(N, C, place)
        lo, hi = 0.0, 8.0
        for _ in range(30):
            mid = 0.5 * (lo + hi)
            if ratios(*usm(mid), place)[0][2] < pn[2]:
                lo = mid
            else:
                hi = mid
        k = 0.5 * (lo + hi)
        un, ud = ratios(*usm(k), place)
        over = [a / b for a, b in zip(pd, ud)]
        res['arms'][arm] = dict(flat=dict(noise=fn, detail=fd), place=dict(noise=pn, detail=pd),
                                mask=dict(k=k, noise=un, detail=ud), over_mask=over)
        print('%s over A: flat ROI (%d smooth tiles) noise %s detail %s | place (4 tiles) noise %s detail %s | '
              'over a blind unsharp mask of D matched in ring-3 noise (k %.2f) %s' % (
                  arm, int(smooth.sum()), f(fn), f(fd), f(pn), f(pd), k, f(over)), flush=True)
    pathlib.Path(out).write_text(json.dumps(res, indent=1) + '\n')


if __name__ == '__main__':
    main(sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]))
