"""P4's exact assembly against today's default, as finished pictures (lane screen-rest).

  python p4cmp.py <tag-default> <tag-exact> [recipe]

Develops both masters from out/<tag>/master.tiff with the same recipe (none: the default recipe) by the installed
build's CLI, makes both Web copies, then: the difference between the two developed pictures in 8-bit codes over the
subject; the three 400 px tiles where it is largest (and where the picture is lit); native full-size and Web crops of
those tiles, default left, exact right, one transform.
"""
import json
import pathlib
import subprocess
import sys

import numpy as np
import tifffile

import sr
import webcopy

SCR = sr.SCR
CLI = SCR / 'bin' / 'strehl-cli.exe'
ta, tb = sys.argv[1], sys.argv[2]
recipe = sys.argv[3] if len(sys.argv) > 3 else None
for t in (ta, tb):
    d = SCR / 'dev' / t
    d.mkdir(parents=True, exist_ok=True)
    if not (d / 'full.tiff').exists():
        cmd = [str(CLI), 'develop', '--out', str(d / 'full.tiff')] + (['--recipe', recipe] if recipe else []) + \
              [str(SCR / 'out' / t / 'master.tiff')]
        r = subprocess.run(cmd, capture_output=True, text=True)
        print(t, 'develop exit', r.returncode, flush=True)
        if r.returncode:
            sys.exit(r.stderr[-2000:])
    if not (d / 'web.tiff').exists():
        tifffile.imwrite(str(d / 'web.tiff'), webcopy.web(tifffile.imread(str(d / 'full.tiff'))))
res = {}
for kind in ('full', 'web'):
    a = sr.load(ta, kind).astype(np.float64) / 257
    b = sr.load(tb, kind).astype(np.float64) / 257
    lit = a.mean(-1) > 8
    d = np.abs(a - b).max(-1)
    res[kind] = {'lit_px': int(lit.sum()), 'mean_abs_diff_codes': float(d[lit].mean()),
                 'p99_abs_diff_codes': float(np.percentile(d[lit], 99)),
                 'share_over_2_codes': float((d[lit] > 2).mean()), 'share_over_5_codes': float((d[lit] > 5).mean())}
a = sr.load(ta, 'full').astype(np.float64) / 257
b = sr.load(tb, 'full').astype(np.float64) / 257
d2 = ((a - b) ** 2).mean(-1)
lit = a.mean(-1) > 20
H, W = d2.shape
tiles = []
for y in range(0, H - 400, 200):
    for x in range(0, W - 400, 200):
        if lit[y:y + 400, x:x + 400].mean() > 0.8:
            tiles.append((float(np.sqrt(d2[y:y + 400, x:x + 400].mean())), x, y))
tiles.sort(reverse=True)
chosen = []
for v, x, y in tiles:
    if all(abs(x - cx) >= 400 or abs(y - cy) >= 400 for _, cx, cy in chosen):
        chosen.append((v, x, y))
    if len(chosen) == 3:
        break
res['tiles'] = []
for v, x, y in chosen:
    fa, fb = sr.crop(sr.load(ta, 'full'), x, y, 400), sr.crop(sr.load(tb, 'full'), x, y, 400)
    p1 = sr.panel(f'p4-{ta}-vs-exact-full-x{x}-y{y}-s400', [fa, fb], ['default', 'exact'])
    wx, wy = int(round(x / sr.WEB_SCALE)), int(round(y / sr.WEB_SCALE))
    wa, wb = sr.crop(sr.load(ta, 'web'), wx, wy, 107), sr.crop(sr.load(tb, 'web'), wx, wy, 107)
    p2 = sr.panel(f'p4-{ta}-vs-exact-web-x{wx}-y{wy}-s107', [wa, wb], ['default', 'exact'])
    res['tiles'].append({'x': x, 'y': y, 'rms_diff_codes': v, 'full': str(p1), 'web': str(p2)})
print(json.dumps(res, indent=1))
(SCR / 'results' / f'p4-{ta}-vs-{tb}.json').write_text(json.dumps(res, indent=1))
