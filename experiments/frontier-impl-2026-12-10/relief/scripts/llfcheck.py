"""Lane relief: the product's operator against the research round's llf.py on one real window.

Same input both sides: the master's log2 norm over a window, a matte (norm over a level), beta 0.6, a pivot.
  python llfcheck.py <tag> <x> <y> <s>
"""
import json
import pathlib
import subprocess
import sys

import numpy as np
import tifffile

WT = pathlib.Path('C:/strehl-scratch/impl/wt/relief')
sys.path.insert(0, str(WT / 'experiments/frontier-2026-12-10/rendering'))
import llf  # noqa: E402

SCR = pathlib.Path('C:/strehl-scratch/impl/relief')
tag = sys.argv[1]
x, y, s = map(int, sys.argv[2:5])
m = tifffile.memmap(str(SCR / 'photos' / tag / 'master.tiff'))
win = np.asarray(m[y:y + s, x:x + s], np.float32)
W8 = np.array([0.2126, 0.7152, 0.0722], np.float32)
n = np.maximum(win @ W8, 0.0722 * win.max(-1))
l = np.log2(np.maximum(n, 1e-9)).astype(np.float32)
mask = n > np.percentile(n, 20)
pivot = float(np.median(l[mask]))
work = SCR / 'llfcheck'
work.mkdir(exist_ok=True)
l.tofile(work / 'l.f32')
mask.astype(np.uint8).tofile(work / 'm.u8')
exe = WT / 'target/release/examples/relief-llf.exe'
r = subprocess.run([str(exe), str(s), str(s), str(work / 'l.f32'), str(work / 'm.u8'), '0.6', repr(pivot),
                    str(work / 'o.f32')], capture_output=True, text=True)
print('rust exit', r.returncode, r.stderr[-300:])
o_rust = np.fromfile(work / 'o.f32', np.float32).reshape(s, s)
o_py = llf.llf(l, sigma=1.0, alpha=1.0, beta=0.6, pivot=pivot, mask=mask)
d = np.abs(o_rust - o_py)[mask]
g_r = (o_rust - l)[mask]
res = {'tag': tag, 'x': x, 'y': y, 's': s, 'pivot': pivot, 'matte_px': int(mask.sum()),
       'max_abs_diff_stops': float(d.max()), 'p99_abs_diff_stops': float(np.percentile(d, 99)),
       'gain_stops_p5_p50_p95': [float(np.percentile(g_r, q)) for q in (5, 50, 95)]}
print(json.dumps(res))
(work / f'llfcheck-{tag}-x{x}-y{y}-s{s}.json').write_text(json.dumps(res, indent=1))
