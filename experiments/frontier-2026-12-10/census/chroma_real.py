"""Census lane: is the fine colour grain of a patch in the scene or in the noise?

  python chroma_real.py <tag> <stack> <x> <y> [size=256]

Two adjacent single planes at the patch's in-focus plane (independent noise, the same scene, nearly the same
focus) and the master. Fine band = Gaussian sigma 0.7 minus sigma 2.5 px. Chroma = (R - G, B - G) of the planes
through the colour fit into master units; luma = G. Prints the correlation of the fine chroma and fine luma
between the two planes and between each plane and the master, and the rms of the fine chroma in the master in
units of the patch's mean G, with the share of it the two planes agree on (correlation x geometric mean rms).
A correlation near 1 means scene; near 0 means noise. Control: the same statistic on a plane against a plane
three planes farther must drop only by the defocus (reported), and on the ground (no scene) reads about 0.
"""
import pathlib, sys
import numpy as np, tifffile
from scipy import ndimage as ndi
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import frames
pos = [s for s in sys.argv[1:] if '=' not in s]
kv = dict(s.split('=', 1) for s in sys.argv[1:] if '=' in s)
tag, stack, x, y = pos[0], pos[1], int(pos[2]), int(pos[3]); size = int(kv.get('size', 256))
P = frames.Placer(tag, stack)
m = tifffile.memmap(str(frames.SCR / 'out' / tag / 'master.tiff'), mode='r')
mc = np.asarray(m[y:y + size, x:x + size, :3], np.float64)
d = tifffile.imread(str(frames.SCR / 'out' / tag / 'result.depth.tif'))
k0 = int(round(float(np.median(d[0, y // 16:(y + size) // 16, x // 16:(x + size) // 16]))))
ks = [int(v) for v in kv['planes'].split(',')] if 'planes' in kv else [k0, k0 + 1, k0 + 3]
crops = {}
for k in ks:
    rgb, clip, wb = P.plane_crop(k, x, y, size, size)
    crops[k] = (rgb.astype(np.float64), clip)
ok = ~np.any([c[1] for c in crops.values()], axis=0)
M = frames.fit_colour(crops[ks[0]][0][ok], mc[ok])
band = lambda a: ndi.gaussian_filter(a, 0.7) - ndi.gaussian_filter(a, 2.5)
def parts(rgb):
    return band(rgb[..., 1]), band(rgb[..., 0] - rgb[..., 1]), band(rgb[..., 2] - rgb[..., 1])
pm = parts(mc); pp = {k: parts(crops[k][0] @ M.T) for k in ks}
inner = np.zeros(ok.shape, bool); inner[8:-8, 8:-8] = True; s = ok & inner
cor = lambda a, b: float(np.corrcoef(a[s], b[s])[0, 1])
mean_g = float(mc[..., 1][s].mean())
print('%s (%d, %d) size %d: in-focus plane %d, clipped share %.4f, mean G %.4f' % (tag, x, y, size, k0, 1 - ok.mean(), mean_g))
for a, b in ((ks[0], ks[1]), (ks[0], ks[2])):
    print('  plane %d vs plane %d: luma %.3f  R-G %.3f  B-G %.3f' % (a, b, cor(pp[a][0], pp[b][0]), cor(pp[a][1], pp[b][1]), cor(pp[a][2], pp[b][2])))
print('  master vs plane %d: luma %.3f  R-G %.3f  B-G %.3f' % (ks[0], cor(pm[0], pp[ks[0]][0]), cor(pm[1], pp[ks[0]][1]), cor(pm[2], pp[ks[0]][2])))
rms = lambda a: float(np.sqrt((a[s] ** 2).mean()))
print('  fine rms / mean G: master luma %.4f R-G %.4f B-G %.4f | plane %d luma %.4f R-G %.4f B-G %.4f' % (rms(pm[0]) / mean_g, rms(pm[1]) / mean_g, rms(pm[2]) / mean_g, ks[0], rms(pp[ks[0]][0]) / mean_g, rms(pp[ks[0]][1]) / mean_g, rms(pp[ks[0]][2]) / mean_g))
