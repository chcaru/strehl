"""Lane d6-gainmap: where each picture's deep shadows are, for the owner's dark-room check. From the uncoded HDR
rendition (web/<tag>/hdr.f32): the 400 x 400 window with the most pixels between 0.02 and 1 nit (lit, not the
keyed ground, which is exactly 0 and decodes to 0), in steps of 50 px; and the gain-map file's error there against
today's (deltaE ITP median of those pixels, by roundtrip.py's formulas, libavif's decode at full headroom).

  python darkest.py
"""
import json
import pathlib
import subprocess
import sys

import imagecodecs
import numpy as np

sys.path.insert(0, 'C:/strehl-scratch/impl/d6-gainmap/scripts')
import roundtrip as R  # noqa: E402

S = pathlib.Path('C:/strehl-scratch/impl/d6-gainmap')
res = {}
for tag in ('harl', 'moth', 'scarab'):
    d = S / 'web' / tag
    info = json.loads((d / 'report.json').read_text())
    w, h = info['renditions']['width'], info['renditions']['height']
    ref = np.fromfile(d / 'hdr.f32', '<f4').reshape(h, w, 3).astype(np.float64)
    y = ref @ R.Y2020
    deep = ((y > 0.02) & (y < 1.0)).astype(np.float64)
    c = np.cumsum(np.cumsum(np.pad(deep, ((1, 0), (1, 0))), 0), 1)
    best = None
    for yy in range(0, h - 400 + 1, 50):
        for xx in range(0, w - 400 + 1, 50):
            n = c[yy + 400, xx + 400] - c[yy, xx + 400] - c[yy + 400, xx] + c[yy, xx]
            if best is None or n > best[0]:
                best = (n, xx, yy)
    n, x, y0 = best
    subprocess.run([str(R.AV / 'avifgainmaputil.exe'), 'tonemap', str(d / 'web-gm.avif'), str(d / 'hfull.png'),
                    '--headroom', '2.3', '--cicp-output', '9/16/9', '-d', '10'], capture_output=True, check=True)
    gm = R.pq_decode(imagecodecs.png_decode((d / 'hfull.png').read_bytes())[..., :3].astype(np.float64) / 65535)
    today = R.pq_decode(imagecodecs.avif_decode((d / 'web-hdr.avif').read_bytes()).astype(np.float64) / 1023)
    win = (slice(y0, y0 + 400), slice(x, x + 400))
    m = deep[win] > 0
    res[tag] = {'x': x, 'y': y0, 'size': 400, 'share_deep': float(n / 160000), 'image': [w, h],
                'median_nits_there': float(np.median((ref @ R.Y2020)[win][m])),
                'dE_ITP_median_gain_map': float(np.median(R.de_itp(gm[win][m], ref[win][m]))),
                'dE_ITP_median_today': float(np.median(R.de_itp(today[win][m], ref[win][m])))}
    print(tag, res[tag], flush=True)
(S / 'results' / 'darkest.json').write_text(json.dumps(res, indent=1))
