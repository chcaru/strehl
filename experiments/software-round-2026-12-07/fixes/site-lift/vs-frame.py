import sys, numpy as np, tifffile
o = sys.argv[1]
r = lambda t: tifffile.imread(f'{o}/{t}/master.tiff').astype(np.float64)
for p in ('site', 'pair'):
    on, off, h = r(f'id-{p}-on-free'), r(f'id-{p}-off-free'), r(f'id-{p}-off-hull')
    for name, a in (('on', on), ('off', off)):
        d = np.abs(a - h)
        rel = d / np.maximum(np.abs(h), 1e-3)
        print(f'{p} {name}-free vs the frame (hull arm): differing {int((d > 0).sum())}, max |d| {d.max():.3g}, max rel {rel.max():.3g}, rel>1e-5 {int((rel > 1e-5).sum())}, rel>1e-4 {int((rel > 1e-4).sum())}')
