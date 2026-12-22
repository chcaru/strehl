"""python harm.py <default master> <other> [...]: what changes away from replaced light. Camera green; per level of the default, over the whole picture, the share of px
changed by over 2 % and the high-frequency energy (picture less 1 px blur, squared, sum) other/default."""
import sys, pathlib, numpy as np, tifffile
from scipy import ndimage as ndi
from prof import C
g = C.T[:, 1].astype(np.float32)
def cam(f):
    m = tifffile.memmap(f, mode='r'); return np.concatenate([np.asarray(m[y:y+512], np.float32) @ g for y in range(0, m.shape[0], 512)])
A = cam(sys.argv[1]); ha = (A - ndi.gaussian_filter(A, 1)) ** 2; near = ndi.maximum_filter(A[::4, ::4], 31).repeat(4, 0).repeat(4, 1)[:A.shape[0], :A.shape[1]] > .6
for f in sys.argv[2:]:
    B = cam(f); hb = (B - ndi.gaussian_filter(B, 1)) ** 2; d = np.abs(B - A); print(pathlib.Path(f).parent.name, 'over 0.5 in default / here: %d / %d px; light sum %.5f' % ((A > .5).sum(), (B > .5).sum(), B.sum(dtype=np.float64) / A.sum(dtype=np.float64)))
    for nm, z in (('within 60 px of light over 0.6', near), ('elsewhere', ~near)):
        for lo, hi in ((0, .02), (.02, .1), (.1, .3), (.3, .75), (.75, 9)):
            m = z & (A >= lo) & (A < hi)
            if m.sum() > 1000: print('  %-32s %4.2f-%4.2f %9d px; changed by over 2 %%: %6.3f %%; light %.4f; fine energy %.4f' % (nm, lo, hi, m.sum(), 100 * (d[m] > .02 * A[m]).mean(), B[m].sum(dtype=np.float64) / A[m].sum(dtype=np.float64), hb[m].sum(dtype=np.float64) / ha[m].sum(dtype=np.float64)))
