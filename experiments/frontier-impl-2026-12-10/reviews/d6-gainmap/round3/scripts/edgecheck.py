"""Review of the d6-gainmap round 3: headless Edge 159 (fresh scratch profile, network closed, device scale 1).

1. Does Edge apply a round-3 map? The role-swapped fixtures written by round 3's own test (`write_swapped_fixture`,
   HDR base with horizontal bars, SDR alternate with vertical bars; offsets 1/64 and 0): on an SDR screen a viewer
   that applies the map shows vertical bars, and with offsets read the dark bars are 63 (72 if the offsets are
   ignored, the lane's DERIVED figure).
2. Does the gain-map file's SDR view equal the SDR export's? Two 400 px windows side by side at 1:1 for each
   picture, at the owner page's window and at its darkest place; max and mean absolute 8-bit difference.

  python edgecheck.py
"""
import json
import pathlib
import subprocess

import numpy as np
from PIL import Image

S = pathlib.Path('C:/strehl-scratch/impl/review-d6c')
P = S / 'pages'
P.mkdir(exist_ok=True)
SH = S / 'shots'
SH.mkdir(exist_ok=True)


def shoot(page, w, h, png):
    subprocess.run(['python', str(S / 'scripts' / 'edgeshot.py'), str(page), str(w), str(h), str(png)], capture_output=True)
    return np.asarray(Image.open(png).convert('RGB')).astype(int) if png.exists() else None


res = {}
fx = [S / 'fix' / 'swapped-offset64.avif', S / 'fix' / 'swapped-offset0.avif']
body = ''.join(f'<img src="{f.as_uri()}" style="display:block;margin-bottom:6px">' for f in fx)
page = P / 'fixtures.html'
page.write_text(f'<!doctype html><html><body style="margin:0;background:rgb(90,90,90)">{body}</body></html>')
a = shoot(page, 512, 524, SH / 'edge-fixtures.png')
for i, f in enumerate(fx):
    g = a[i * 262:i * 262 + 256, :, 1]
    res[f.name] = {'columns_contrast': float(np.abs(np.diff(g.mean(0))).max()), 'rows_contrast': float(np.abs(np.diff(g.mean(1))).max()),
                   'green_at_bar_centres': [int(g[16, 16]), int(g[16, 48]), int(g[48, 16]), int(g[48, 48])]}
WIN = {'moth': [(1950, 0), (650, 1100)], 'scarab': [(1350, 650), (1800, 700)], 'harl': [(1600, 550), (350, 0)]}
for tag, wins in WIN.items():
    for x, y in wins:
        def w(f):
            return (f'<div style="width:400px;height:400px;overflow:hidden;display:inline-block;margin-right:6px">'
                    f'<img src="{(S / "web" / tag / f).as_uri()}" style="display:block;margin-left:-{x}px;margin-top:-{y}px"></div>')
        page = P / f'{tag}-x{x}-y{y}.html'
        page.write_text('<!doctype html><html><body style="margin:0;background:rgb(90,90,90);white-space:nowrap">'
                        + w('web-gm.avif') + w('web-sdr.avif') + '</body></html>')
        a = shoot(page, 806, 400, SH / f'edge-{tag}-x{x}-y{y}-gm-vs-sdr.png')
        dlt = np.abs(a[:, :400] - a[:, 406:806])
        res[f'{tag} x{x} y{y}'] = {'max_abs_code': int(dlt.max()), 'mean_abs_code': float(dlt.mean())}
print(json.dumps(res, indent=1))
(S / 'results').mkdir(exist_ok=True)
(S / 'results' / 'edge.json').write_text(json.dumps(res, indent=1))
