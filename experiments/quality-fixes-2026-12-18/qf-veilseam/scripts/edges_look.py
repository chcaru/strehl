"""qf-veilseam: per-row edge of the eye over the pronotum on the eye truth (P41to52) and on the others, over a wide
row range, to define a 2-D side mask. Largest 8 px rise of the 5 px row mean in a column window (veil_profile's rule).
Also prints a crop of the eye truth at 8x reduction around the corner as numbers (orientation only).
"""
import numpy as np
from scipy.ndimage import uniform_filter1d

D = 'C:/strehl-scratch/impl/qf-veilseam/data'
Y0 = 2900
eye = np.load(D + '/eye.npy')
bright = np.load(D + '/bright.npy')
today = np.load(D + '/today.npy')


def edge_rows(img, rows, lo, hi):
    out = []
    for r in rows:
        s = uniform_filter1d(img[r - Y0], 5)
        g = s[8:] - s[:-8]
        e = lo + int(np.argmax(g[lo:hi])) + 4
        out.append((r, e, float(g[e - 4]), float(img[r - Y0, e - 40:e - 20].mean()), float(img[r - Y0, e + 8:e + 30].mean())))
    return out


print('row  eye-edge rise  left  right | bright-edge | today-edge')
for r in range(3900, 4900, 25):
    a = edge_rows(eye, [r], 650, 950)[0]
    b = edge_rows(bright, [r], 650, 950)[0]
    c = edge_rows(today, [r], 650, 950)[0]
    print('%d  %4d %.4f %.4f %.4f | %4d %.4f | %4d %.4f' % (r, a[1], a[2], a[3], a[4], b[1], b[2], c[1], c[2]))

print('\nrow means of eye truth, 16 px columns 560..1000 (x10000), rows 3950..4400 step 25')
cols = list(range(560, 1000, 16))
print('      ' + ' '.join('%5d' % c for c in cols))
for r in range(3950, 4400, 25):
    print('%5d ' % r + ' '.join('%5d' % int(eye[r - Y0:r - Y0 + 25, c:c + 16].mean() * 10000) for c in cols))
