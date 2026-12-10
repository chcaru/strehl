"""Census lane: nominate native 400 px crops per defect class from the developed picture and the depth map.
Detectors only nominate; verdicts come from looking.

  python nominate.py <tag> [n=6]

Per tile of a 400 px grid on the desktop's default export (8-bit): mean and 99th percentile code, share of
exact zeros, fine luma energy (I - Gaussian 1 px, rms codes), fine chroma energy (R-G and B-G minus their
2 px Gaussian, rms codes), smoothness (gradient under 0.5 code/px share), and from the depth map (cells of
16 master px) the depth step: the 95th percentile of |focus difference| between adjacent cells that both
hold a measured peak. Prints the top n tiles per class (non-adjacent) and writes <tag>-tiles.json.
"""
import json
import pathlib
import sys

import numpy as np
import tifffile
from scipy import ndimage as ndi

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import look  # noqa: E402

tag = sys.argv[1]
kv = dict(s.split('=', 1) for s in sys.argv[2:] if '=' in s)
n = int(kv.get('n', 6))
T = 400
a = look.cache8(tag, 'dev')
H, W = a.shape[:2]
out = look.SCR / 'out' / tag
depth = tifffile.imread(str(out / 'result.depth.tif')) if (out / 'result.depth.tif').exists() else None
rows = []
for ty in range(0, H - T + 1, T):
    for tx in range(0, W - T + 1, T):
        c = np.asarray(a[ty:ty + T, tx:tx + T]).astype(np.float32)
        y = 0.2126 * c[..., 0] + 0.7152 * c[..., 1] + 0.0722 * c[..., 2]
        fine = y - ndi.gaussian_filter(y, 1.0)
        rg, bg = c[..., 0] - c[..., 1], c[..., 2] - c[..., 1]
        chroma = np.sqrt(((rg - ndi.gaussian_filter(rg, 2.0)) ** 2 + (bg - ndi.gaussian_filter(bg, 2.0)) ** 2).mean() / 2)
        gy, gx = np.gradient(ndi.gaussian_filter(y, 2.0))
        smooth = float(((np.hypot(gx, gy) < 0.5) & (y > 4)).mean())
        step = 0.0
        if depth is not None:
            cy0, cx0 = ty // 16, tx // 16
            f = depth[0, cy0:cy0 + T // 16, cx0:cx0 + T // 16]
            k = depth[1, cy0:cy0 + T // 16, cx0:cx0 + T // 16]
            ok = k > 0.5
            d = []
            for ax in (0, 1):
                df = np.abs(np.diff(f, axis=ax))
                both = ok[1:, :] & ok[:-1, :] if ax == 0 else ok[:, 1:] & ok[:, :-1]
                d.append(df[both])
            d = np.concatenate(d) if d else np.zeros(0)
            step = float(np.percentile(d, 95)) if d.size > 20 else 0.0
            span = float(np.percentile(f[ok], 95) - np.percentile(f[ok], 5)) if ok.sum() > 20 else 0.0
        else:
            span = 0.0
        rows.append({'x': tx, 'y': ty, 'mean': float(y.mean()), 'p99': float(np.percentile(y, 99)),
                     'zero': float((c.max(axis=2) == 0).mean()), 'fine': float(np.sqrt((fine ** 2).mean())),
                     'chroma': float(chroma), 'smooth': smooth, 'step': step, 'span': span,
                     'sat': float((c.max(axis=2) >= 255).mean())})
(look.SH / ('%s-tiles.json' % tag)).write_text(json.dumps(rows))


def top(key, cond, rev=True):
    picked = []
    for r in sorted([r for r in rows if cond(r)], key=key, reverse=rev):
        if all(abs(r['x'] - p['x']) > T or abs(r['y'] - p['y']) > T for p in picked):
            picked.append(r)
        if len(picked) == n:
            break
    return picked


def show(title, rs):
    print(title)
    for r in rs:
        print('   x %5d y %5d  mean %5.1f p99 %5.1f zero %.2f fine %5.2f chroma %5.2f smooth %.2f step %5.1f span %5.1f sat %.4f'
              % (r['x'], r['y'], r['mean'], r['p99'], r['zero'], r['fine'], r['chroma'], r['smooth'], r['step'], r['span'], r['sat']))


subj = lambda r: r['zero'] < 0.2  # noqa: E731
show('depth steps (subject tiles, largest adjacent-cell focus step)', top(lambda r: r['step'], lambda r: subj(r) and r['mean'] > 8))
show('depth span (largest 5-95 % focus range)', top(lambda r: r['span'], lambda r: subj(r) and r['mean'] > 8))
show('glints (brightest p99, then saturated share)', top(lambda r: (r['sat'], r['p99']), subj))
show('dark body (subject, lowest mean with texture)', top(lambda r: r['mean'], lambda r: r['zero'] < 0.05 and r['fine'] > 0.8, rev=False))
show('fine chroma (highest chroma / luma fine ratio)', top(lambda r: r['chroma'] / (r['fine'] + 0.5), lambda r: subj(r) and r['mean'] > 10))
show('smooth subject (banding candidates)', top(lambda r: r['smooth'], lambda r: r['zero'] < 0.05 and r['mean'] > 6))
show('silhouette (zero share 0.3-0.7)', top(lambda r: -abs(r['zero'] - 0.5), lambda r: 0.3 < r['zero'] < 0.7))
show('ground (zero share > 0.97): residual non-zero', top(lambda r: 1 - r['zero'], lambda r: r['zero'] > 0.97))
print('ground tiles', sum(r['zero'] > 0.97 for r in rows), 'of', len(rows), '; exact-zero share over them',
      np.mean([r['zero'] for r in rows if r['zero'] > 0.97]) if any(r['zero'] > 0.97 for r in rows) else None)
