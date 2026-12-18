"""Review of qh-shadow, test 3: native crops of the eye's edge over the pronotum, today against the single planes,
one fixed display transform.

    python -I veil_crops.py <out.png> <x> <y> <size> <lift>

Panels: today (cu-def) | unrestored (cu-off) | plane 47 alone (the eye sharp) | plane 30 | plane 12 (the pronotum
sharp), single planes restoration off, base group only. The single planes are unaligned renders: each is moved onto
today's grid by a whole-pixel offset found by a coarse correlation search then phase correlation (green clipped at 0.5,
a 512 px window), recorded in the JSON; their far side is approximate (focus breathing differs with depth).
Display (v - 0.00025) / (1.1539 - 0.00025) x lift, sRGB curve.
"""
import json
import sys

import numpy as np
import tifffile

sys.path.insert(0, r'C:\strehl-scratch\impl\wt\qh-review-shadow\experiments\quality-hunt-2026-12-18\qh-shadow\scripts')
import shadow as S  # noqa: E402

out, x, y, s, lift = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), float(sys.argv[5])
P = [('today', r'C:\strehl-scratch\impl\qh-compute\render\cu-def\master.tiff'),
     ('unrestored', r'C:\strehl-scratch\impl\qh-compute\render\cu-off\master.tiff')]
P += [('plane %d' % p, r'C:\strehl-scratch\impl\qh-review-shadow\render\pp%d-off\master.tiff' % p) for p in (47, 30, 12)]
t = tifffile.memmap(P[0][1])
cy, cx = y + s // 2 - 256, x + s // 2 - 256
ref = np.minimum(np.asarray(t[cy:cy + 512, cx:cx + 512, 1], np.float64), 0.5)
panels, rec = [], []
for lab, p in P:
    m = tifffile.memmap(p)
    if lab in ('today', 'unrestored'):
        oy = ox = 0
    else:
        best = None
        for sy in range(-60, 61, 10):
            for sx in range(-20, 101, 10):
                mov = np.minimum(np.asarray(m[cy + sy:cy + sy + 512, cx + sx:cx + sx + 512, 1], np.float64), 0.5)
                cc = np.corrcoef(ref.ravel(), mov.ravel())[0, 1]
                if best is None or cc > best[0]:
                    best = (cc, sy, sx)
        _, sy, sx = best
        mov = np.minimum(np.asarray(m[cy + sy:cy + sy + 512, cx + sx:cx + sx + 512, 1], np.float64), 0.5)
        dy, dx = S.phase_corr(ref, mov, up=4)
        oy, ox = int(round(sy - dy)), int(round(sx - dx))
    c = np.asarray(m[y + oy:y + oy + s, x + ox:x + ox + s, :3], np.float64)
    panels.append(S.srgb_enc(lift * (c - 0.00025) / (1.1539 - 0.00025)))
    rec.append(dict(label=lab, master=p, origin_xy=[x + ox, y + oy]))
S.save_png(S.row(panels), out)
json.dump(dict(size=s, lift=lift, panels=rec), open(out[:-4] + '.json', 'w'), indent=1)
print(out, [r['origin_xy'] for r in rec])
