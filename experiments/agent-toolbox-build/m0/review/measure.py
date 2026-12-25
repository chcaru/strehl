"""The measure's table, run again with the calls, and the same job by hand without them.
Run: python measure.py <bench scripts folder> <scratch>   (BENCH_PROGRAM named)"""
import json, os, pathlib, subprocess, sys, time
import numpy as np
sys.path.insert(0, sys.argv[1])
work = pathlib.Path(sys.argv[2]); work.mkdir(parents=True, exist_ok=True)
import bench
m = bench.made_stack()
X, Y = 390, 650
def floor(g, x, y):
    i, j = np.mgrid[:g.shape[0], :g.shape[1]]
    v = g[np.hypot(i - y, j - x) < 7]
    return round(float(v.mean()), 1), round(float(v.std()), 1)
w = bench.window(m.stack, at=(X, Y), size=200, store=m.store)
base = bench.fold(w)
print('by the calls')
for k in range(3, 9):
    print('  plane', k, floor(w.planes[w.numbers.index(k)][..., 1], 100, 100))
print('  merge', floor(base.light[..., 1], 100, 100), 'worst', w.worst)
haze = bench.fold(w, w.recipe | {'STREHL_PYRAMID_COARSE_EVIDENCE': 'relative-contrast'}).light
print('  haze', floor(haze[..., 1], 100, 100), 'mean change', round(float(abs(haze - base.light)[..., 1].mean()), 1),
      'over all colours', round(float(abs(haze - base.light).mean()), 1))
for part in ('clamp', 'gate', 'lift', 'noise', 'pooled'):
    print('  without', part, floor(bench.fold(w, without=part, on='processor').light[..., 1], 100, 100))
print('pits near', [(n, p) for n, p in m.places.items() if abs(p[0] - X) < 40 and abs(p[1] - Y) < 60])

print('by hand')
for name, more in (('plain', {}), ('haze', {'STREHL_PYRAMID_COARSE_EVIDENCE': 'relative-contrast'})):
    out = work / name; out.mkdir(exist_ok=True)
    if not (out / 'master.tiff').exists():
        t = time.time()
        done = subprocess.run([os.environ['BENCH_PROGRAM'], 'stack', str(m.stack), '--merge', 'pyramid', '--srgb', '--out',
                               str(out / 'photo.tiff'), '--linear-master', str(out / 'master.tiff')],
                              env=bench._environment(out, bench.RENDER | bench.PACE | more), capture_output=True)
        (out / 'log.txt').write_bytes(done.stdout + done.stderr)
        print('  render', name, 'rc', done.returncode, round(time.time() - t, 1), 's')
    import tifffile
    a = np.rot90(tifffile.imread(out / 'master.tiff'))
    print('  ', name, a.shape, a.dtype, floor(a[..., 1] * 1e4, X, Y))
