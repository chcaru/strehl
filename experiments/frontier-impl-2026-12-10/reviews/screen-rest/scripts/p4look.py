"""Review of lane screen-rest, P4's exact assembly against the default, chosen adversarially.

  python p4look.py <tag-default> <tag-exact>

Develops both masters (out/<tag>/master.tiff) with the default recipe by candidate 10's CLI. Then, over 200 px
tiles of the subject (mean display level over 3 codes on 60 % of the tile, so edges against the ground count):
- the rms difference of luminance and of chroma (OKLab a, b) between the two pictures, 8-bit units x 100 for chroma;
- the fine-band power (display-linear luminance less a 1 px Gaussian) of exact over default: under 1 means less
  grain or less detail in exact;
- native 400 px crops, default beside exact, at the tile of largest luminance difference, of largest chroma
  difference, and at the tile of lowest level among the subject's tiles (the dim tile where grain shows first).
"""
import json
import pathlib
import subprocess
import sys

import numpy as np
import scipy.ndimage as ndi
import tifffile

sys.path.insert(0, 'C:/strehl-scratch/impl/review-screen/scripts')
import d3spec  # noqa: E402

SCR = pathlib.Path('C:/strehl-scratch/impl/review-screen')
ta, tb = sys.argv[1], sys.argv[2]
for t in (ta, tb):
    d = SCR / 'dev' / t
    d.mkdir(parents=True, exist_ok=True)
    if not (d / 'full.tiff').exists():
        cmd = [str(SCR / 'bin' / 'strehl-cli.exe'), 'develop', '--out', str(d / 'full.tiff'), str(SCR / 'out' / t / 'master.tiff')]
        r = subprocess.run(cmd, capture_output=True, text=True)
        print(t, 'develop exit', r.returncode, flush=True)
        if r.returncode:
            sys.exit(r.stderr[-2000:])
A = tifffile.memmap(str(SCR / 'dev' / ta / 'full.tiff'))
B = tifffile.memmap(str(SCR / 'dev' / tb / 'full.tiff'))
H, W, _ = A.shape
rows = []
for y in range(0, H - 199, 200):
    a = np.asarray(A[y:y + 200]).astype(np.float64)
    b = np.asarray(B[y:y + 200]).astype(np.float64)
    la, lb = d3spec.dec(a / 65535), d3spec.dec(b / 65535)
    Ya = la @ np.array([0.2126, 0.7152, 0.0722])
    Yb = lb @ np.array([0.2126, 0.7152, 0.0722])
    fa = Ya - ndi.gaussian_filter(Ya, 1.0)
    fb = Yb - ndi.gaussian_filter(Yb, 1.0)
    oa, ob = d3spec.oklab(la), d3spec.oklab(lb)
    for x in range(0, W - 199, 200):
        sl = np.s_[:, x:x + 200]
        lit = (a[sl].mean(-1) / 257 > 3)
        if lit.mean() < 0.6:
            continue
        dl = (a[sl] - b[sl]).mean(-1) / 257
        dc = 100 * np.hypot(*(oa[sl][..., 1:] - ob[sl][..., 1:]).transpose(2, 0, 1))
        pa, pb = (fa[sl][lit] ** 2).mean(), (fb[sl][lit] ** 2).mean()
        rows.append((x, y, float(np.sqrt((dl[lit] ** 2).mean())), float(np.sqrt((dc[lit] ** 2).mean())),
                     float(pb / max(pa, 1e-20)), float(a[sl].mean() / 257)))
r = np.array(rows)
res = {'tiles': len(rows),
       'fine_power_exact_over_default': {'p5': float(np.percentile(r[:, 4], 5)), 'median': float(np.median(r[:, 4])),
                                         'p95': float(np.percentile(r[:, 4], 95))},
       'dim_tiles_fine_power_median': float(np.median(r[r[:, 5] < np.percentile(r[:, 5], 20), 4])),
       'lum_rms_codes_max': float(r[:, 2].max()), 'chroma_rms_x100_max': float(r[:, 3].max())}
picks = {'lum': r[np.argmax(r[:, 2])], 'chroma': r[np.argmax(r[:, 3])], 'dim': r[np.argmin(r[:, 5])]}
res['picks'] = {}
for k, (x, y, dl, dc, pr, lv) in picks.items():
    x0, y0 = int(max(0, min(W - 400, x - 100))), int(max(0, min(H - 400, y - 100)))
    p = d3spec.panel(f'p4-{ta}-vs-{tb}-{k}-full-x{x0}-y{y0}-s400', [np.asarray(A[y0:y0 + 400, x0:x0 + 400]),
                     np.asarray(B[y0:y0 + 400, x0:x0 + 400])], ['default', 'exact assembly'])
    res['picks'][k] = {'x': x0, 'y': y0, 'tile_lum_rms_codes': dl, 'tile_chroma_rms_x100': dc,
                       'tile_fine_power_exact_over_default': pr, 'tile_level_codes': lv, 'panel': str(p)}
print(json.dumps(res, indent=1))
(SCR / f'p4-{ta}-vs-{tb}.json').write_text(json.dumps(res, indent=1))
