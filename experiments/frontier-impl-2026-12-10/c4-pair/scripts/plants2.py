"""Lane c4-pair, after the review: the level and misregistration plants on G1's kept master (no render).

    python -I plants2.py make          writes plants/rigG1-lev0953.npy and plants/rigG1-warp03c8.npy
    then: c4an.py pair rigG3 rigG1-lev0953 rigG1-warp03c8 ; c4rep.py <set> rigG1 rigG2 rigG3 <plant>

- lev0953: G1's green x 0.953 (G2's RAW level against G1's). Expected g 0.953 in every band if g is linear in level.
- warp03c8: G1's green resampled (cubic, scipy map_coordinates) through a smooth random displacement field, each
  component white Gaussian noise blurred by a Gaussian of 8 px and scaled to 0.3 px rms; analysis box only. Seed
  20261217. Expected: g below 1 by what sub-tile misregistration costs (the review: 1.9 % of B2 at 8 px).
- shift03: the same resampler with a uniform 0.3 px shift (the resampler's own cost, a control for warp03c8).
"""
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import c4an  # noqa: E402
import numpy as np  # noqa: E402
from scipy import ndimage  # noqa: E402

import an  # noqa: E402


def main():
    sel = c4an.load_sel()
    img = np.asarray(an.green('rigG1'), dtype=np.float32)
    c4an.PL.mkdir(parents=True, exist_ok=True)
    np.save(c4an.PL / 'rigG1-lev0953.npy', img * np.float32(0.953))
    y0, y1, x0, x1 = c4an.box_of(sel)
    crop = img[y0:y1, x0:x1].astype(np.float64)
    rng = np.random.default_rng(20261217)
    H, W = crop.shape
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float64)
    for name, rms, corr in (('warp03c8', 0.3, 8.0), ('shift03', 0.3, None)):
        if corr is None:
            dy = np.full((H, W), rms / np.sqrt(2))
            dx = np.full((H, W), rms / np.sqrt(2))
        else:
            dy = ndimage.gaussian_filter(rng.normal(size=(H, W)), corr)
            dx = ndimage.gaussian_filter(rng.normal(size=(H, W)), corr)
            dy *= rms / dy.std()
            dx *= rms / dx.std()
        out = img.copy()
        out[y0:y1, x0:x1] = ndimage.map_coordinates(crop, [yy + dy, xx + dx], order=3, mode='reflect').astype(np.float32)
        np.save(c4an.PL / ('rigG1-%s.npy' % name), out)
        print(name, 'rms dy %.3f dx %.3f' % (dy.std() if corr else rms / np.sqrt(2), dx.std() if corr else rms / np.sqrt(2)))


if __name__ == '__main__':
    main()
