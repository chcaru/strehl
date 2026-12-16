"""Lane step-pair: the transfer at the owner's Web size, on the developed Web pictures.

    python -I web.py <R tag> <X tag> [<X tag> ...]

Pictures: C:/strehl-scratch/impl/step-pair/dev/<tag>-web.tiff (the product's SDR export at 2546 px, sharpened as the
Web preset, the weevil look; step-pair-develop.rs). Green channel of the sRGB-coded values over 65535 (what a screen
shows, not linear light). Tiles: 64 px on a 32 px grid of the Web picture (one tile covers about 239 full-size px).
A Web tile is read when at least half of its footprint lies on kept detail tiles of an.py select (the band's
in-focus places, chosen on F1); glint footprints are not split out at this size. Placement and transfer as an.py
(affine, local field, own refinement); bands in cycles per Web px: B1 0.06-0.15, B2 0.15-0.30, B3 0.30-0.41.
Appends to an/web.log.
"""
import json
import pathlib
import sys

import numpy as np
import tifffile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import an  # noqa: E402

DEV = pathlib.Path(an.os.environ.get('STEP_PAIR_DEV', str(an.SCR / 'dev')))


def load(tag):
    m = tifffile.memmap(str(DEV / ('%s-web.tiff' % tag)))
    return np.asarray(m[..., 1], dtype=np.float32) / 65535.0


def main(R, Xs):
    sel = an.load_sel()
    Rimg = load(R)
    H, W = Rimg.shape
    k = W / 9504.0
    det = sel['kept'] & ~sel['glint']
    cell = np.zeros((6336 // an.G + 2, 9504 // an.G + 2), np.float32)
    cell[(sel['ys'][det] + 32) // an.G, (sel['xs'][det] + 32) // an.G] = 1
    ys, xs = np.meshgrid(np.arange(16, H - an.S - 16 + 1, an.G), np.arange(16, W - an.S - 16 + 1, an.G),
                         indexing='ij')
    ys, xs = ys.ravel(), xs.ravel()
    keep = []
    for y, x in zip(ys, xs):
        c = cell[int(y / k) // an.G:int((y + an.S) / k) // an.G, int(x / k) // an.G:int((x + an.S) / k) // an.G]
        keep.append(c.size > 0 and c.mean() >= 0.5)
    keep = np.array(keep)
    ys, xs = ys[keep], xs[keep]
    FW = an.spectra(Rimg, ys, xs)
    box = (0, H, 0, W)
    ones = np.ones(len(ys), bool)
    for X in Xs:
        Ximg = load(X)
        gm = an.geom(Rimg, Ximg, box)
        field = an.local_field(Rimg, Ximg, gm, ys, xs, ones)
        FXf = an.cut(Ximg, gm, ys, xs, field[:2])
        ry, rx = an.refine(FW, FXf)
        FXl = FXf * np.exp(2j * np.pi * (an.FY[None] * ry[:, None, None] + an.FX[None] * rx[:, None, None])).astype(
            np.complex64)
        t = an.transfer(FW, FXl)
        r = {b: an.stats(t['T' + b]) for b in ('B1', 'B2', 'B3')}
        line = 'web %-10s vs %-6s n %d geom %.3f scatter %.3f | T1 %.4f [p10 %.3f] T2 %.4f [p10 %.3f p1 %.3f min ' \
               '%.3f] T3 %.4f' % (X, R, r['B2']['n'], gm['rms'], field[2]['scatter_rms'], r['B1']['median'],
                                  r['B1']['p10'], r['B2']['median'], r['B2']['p10'], r['B2']['p1'], r['B2']['min'],
                                  r['B3']['median'])
        print(line, flush=True)
        with open(an.AN / 'web.log', 'a', encoding='utf-8') as f:
            f.write(line + '\n')
        (an.AN / 'pairs' / ('web-%s__%s.json' % (R, X))).write_text(json.dumps(dict(geom=gm, field=field[2], T=r)))


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2:])
