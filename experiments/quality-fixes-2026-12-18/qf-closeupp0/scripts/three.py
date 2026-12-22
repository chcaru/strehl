"""qf-closeupp0: one region from several finished HDR files at the first file's scale, one display transform.

    python -I three.py <out dir> <size> <x,y>[;<x,y>...] <label=export.avif[@reg.json]> [...]     (x, y: corners)

The first file is not resampled; the others are (Lanczos), with the fitted similarity corrected round each place
(pairs.local). With STREHL_THREE_WEB=1 each region is cut 3.733 times larger and brought to Web size by the preset's own
route (Mitchell, then the output sharpening), so the panels are what the owner's Web export would show. Writes three-<x>-<y>.png and three.json with origins, scales and corrections.
"""
import json
import os
import pathlib
import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, __file__.replace('\\', '/').rsplit('/', 1)[0])
import pairs as P

out, n, places, *files = sys.argv[1:]
out, n = pathlib.Path(out), int(n)
out.mkdir(parents=True, exist_ok=True)
F = []
for f in files:
    lab, p = f.split('=', 1)
    p, _, reg = p.partition('@')
    M = np.array(json.load(open(reg))['M_close_to_wide']) if reg else None
    F.append((lab, p, P.load(p), M, 1 / abs(np.linalg.det(M[:, :2])) ** .5 if reg else 1.0))
rec = []
web = os.environ.get('STREHL_THREE_WEB') == '1'
N = int(round(n * 9504 / 2546)) if web else n
for pl in places.split(';'):
    x, y = (int(v) for v in pl.split(','))
    im = Image.new('RGB', (len(F) * (n + 6) - 6, n + 18))
    d = ImageDraw.Draw(im)
    for k, (lab, p, a, M, m) in enumerate(F):
        how = {}
        if M is None:
            t = a[y:y + N, x:x + N]
        else:
            C, how = P.local(F[0][2], a, M, x + N / 2, y + N / 2, m)
            t = np.maximum(cv2.warpAffine(a, C @ np.array([[1, 0, x], [0, 1, y], [0, 0, 1.0]]), (N, N), flags=cv2.INTER_LANCZOS4 | cv2.WARP_INVERSE_MAP), 0)
        if web:
            t = P.sharpen(P.resize(t, n, n))
        im.paste(P.show(t), (k * (n + 6), 18))
        d.text((k * (n + 6) + 3, 3), lab, fill=(255, 255, 255))
        rec.append(dict(origin=[x, y], size=N, shown=n, label=lab, file=p, enlarged=round(m, 4), **how))
    im.save(out / (('web-%d-%d.png' if web else 'three-%d-%d.png') % (x, y)))
(out / ('web.json' if web else 'three.json')).write_text(json.dumps(rec, indent=1) + '\n', newline='\n')
for r in rec:
    print(r['origin'], r['label'], {k: v for k, v in r.items() if k not in ('origin', 'label', 'file', 'size', 'shown')})
