"""The dark line, counted: python line.py <master.tiff> [...]    (also the 0.6 s and 6 s raws at the flakes' sharpest plane)
Round the two flakes (one outline for all, camera green over 0.15 of white in the 6 s picture without groups), camera green is read outward along the
normal, 0 to 10 px in half pixels. A dark line is there when the light falls to a minimum within 6 px and rises again by
over 15 % and 0.004 of white within the next 3 px. Also the light inside, 6 to 12 px from the edge, over the raws'."""
import pathlib, sys
import numpy as np, tifffile
from scipy import ndimage as ndi
from prof import C
import rawpic
X, Y, W, H = 3170, 4990, 220, 220
F = 'C:/strehl-scratch/impl/qf-javanicafinish/runs/'
def cam(f):
    return np.asarray(tifffile.memmap(f, mode='r')[Y:Y+H, X:X+W]).astype(float) @ C.T
ref = cam(F + 'p1-nohl/master.tiff')[..., 1]
lab, n = ndi.label(ndi.binary_fill_holes(ndi.gaussian_filter(ref, .7) > .15))
size = ndi.sum(np.ones_like(ref), lab, range(1, n + 1)); mask = np.isin(lab, 1 + np.argsort(size)[-2:])
d = ndi.distance_transform_edt(~mask) - ndi.distance_transform_edt(mask) + np.where(mask, .5, -.5)
gy, gx = np.gradient(ndi.gaussian_filter(d, 1.5)); g = np.hypot(gx, gy) + 1e-9
ys, xs = np.nonzero((d > 0) & (d < 1.2)); t = np.arange(0, 10.01, .5)
def lines(G):
    P = np.stack([ndi.map_coordinates(G, [ys + t_ * (gy / g)[ys, xs], xs + t_ * (gx / g)[ys, xs]], order=1) for t_ in t], 1)
    dip = np.zeros(len(P), bool)
    for j in range(1, 13):
        lo = P[:, j]; up = P[:, j+1:j+7].max(1)
        dip |= (lo <= P[:, :j+1].min(1) + 1e-9) & (up > 1.15 * lo) & (up > lo + .004)
    return P, dip
inside = mask & (d < -6) & (d > -12)
if __name__ == '__main__':
    print('flakes px %s, outline %d px' % (np.sort(size)[-2:], len(ys)))
    plane = int(__import__('os').environ.get('PLANE', 74))
    items = [('0.6 s raws', rawpic.gather('flakes', 'short', plane, X, Y, W, H)[0][..., 1] * 9.94), ('6 s raws', rawpic.gather('flakes', 'base', plane, X, Y, W, H)[0][..., 1])]
    base = items[0][1]
    items += [(pathlib.Path(f).parent.name, cam(f)[..., 1]) for f in sys.argv[1:]]
    for n_, G in items:
        P, dip = lines(G)
        print('%-14s dark line on %5.1f %% of the outline; median light 0..6 px out x1000 %s; inside 6 to 12 px: %.3f (x%.3f of the 0.6 s)' % (
            n_, 100 * dip.mean(), np.round(1000 * np.median(P[:, :13:1], 0)).astype(int), np.median(G[inside]), np.median(G[inside] / base[inside])))
