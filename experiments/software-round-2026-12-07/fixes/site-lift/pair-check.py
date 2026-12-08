import sys, numpy as np, tifffile
o = sys.argv[1]
r = lambda t: tifffile.imread(f'{o}/{t}/master.tiff').astype(np.float64)
on, off, hon, hoff = r('id-pair-on-free'), r('id-pair-off-free'), r('id-pair-on-hull'), r('id-pair-off-hull')
print('hull arms identical:', np.array_equal(hon, hoff))
d = np.abs(on - off)
scale = np.maximum(np.abs(off), 1e-3)
for thr in (1e-5, 1e-4, 1e-3):
    m = d / scale > thr
    print(f'rel diff > {thr:g}: {int(m.sum())} samples')
m = d / scale > 1e-4
print('|on - hull| mean over those', float(np.abs(on - hoff)[m].mean()), ' |off - hull|', float(np.abs(off - hoff)[m].mean()))
print('whole frame: max |off - hull|', float(np.abs(off - hoff).max()), ' max |on - hull|', float(np.abs(on - hoff).max()))
y, x = 1746, 5094
print('at (5094,1746) on/off/hull', on[y, x], off[y, x], hoff[y, x])
