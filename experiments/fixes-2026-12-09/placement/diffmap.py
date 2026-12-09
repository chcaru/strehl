"""Where two arms differ most (placement lane): windows ranked by fine-band difference energy.

  python diffmap.py <tag a> <tag b> [--win=128] [--top=8]

Linear green of out/<tag>/master.tiff; per win x win window the energy of HP(a - b) (HP = minus a
Gaussian of 1.5 px) over the energy of HP(a), with the window's mean level; prints the top windows
(master px, top-left) so crops can be taken where the field changes the picture, not where it is
assumed to. Orientation only: the ranking is a choice of where to look, not a score.
"""
import pathlib
import sys

import numpy as np
import tifffile
from scipy import ndimage

O = pathlib.Path('C:/strehl-scratch/sw/placement/out')
args = [a for a in sys.argv[1:] if not a.startswith('--')]
opt = dict(a[2:].split('=', 1) for a in sys.argv[1:] if a.startswith('--'))
W, TOP = int(opt.get('win', 128)), int(opt.get('top', 8))
a = np.asarray(tifffile.memmap(O / args[0] / 'master.tiff')[:, :, 1], np.float32)
b = np.asarray(tifffile.memmap(O / args[1] / 'master.tiff')[:, :, 1], np.float32)
hp = lambda g: g - ndimage.gaussian_filter(g, 1.5)
d, ha = hp(a - b) ** 2, hp(a) ** 2
H, Wd = (a.shape[0] // W) * W, (a.shape[1] // W) * W
red = lambda m: m[:H, :Wd].reshape(H // W, W, Wd // W, W).sum(axis=(1, 3))
D, A, M = red(d), red(ha), red(a) / (W * W)
lvl = np.percentile(M, 90)
score = np.where(M > 0.05 * lvl, D / np.maximum(A, 1e-12), 0)
print('windows with any difference: %.1f %%; median ratio over lit windows %.4f' % (
    100 * (D > 0).mean(), np.median(score[M > 0.05 * lvl])))
for k in np.argsort(score.ravel())[::-1][:TOP]:
    y, x = divmod(k, score.shape[1])
    print('x %5d y %5d  diff/detail %.3f  level %.4f' % (x * W, y * W, score[y, x], M[y, x]))
