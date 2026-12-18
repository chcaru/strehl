"""Lane qh-shadow: native-scale and Web-size crops of developed 16-bit sRGB TIFFs (strehl-cli develop, same recipe
for every panel), side by side.

    python -I devcrops.py <out dir> <tag> <name=dev.tiff> ... -- <y,x[,size]> ... [--lift K] [--diff K] [--web]

Panels left to right in the order given; --lift K multiplies the decoded linear value before re-encoding (a
fixed transform, the same for every panel, to make dark tones legible; marked in the file name); --diff K adds
(last - first) x K about mid grey in the encoded space. --web: also writes the Web-size view of the same region
(Mitchell reduction by 9504/2546 in linear light from the developed sRGB, then the preset's sharpening on sRGB
codes; DERIVED emulation), the crop being the master region of size x size reduced to size/3.733 px and shown
enlarged 3x nearest-neighbour so it can be seen.
"""
import os
import sys

import numpy as np
import tifffile

import shadow as S

args = sys.argv[1:]
lift, diff, web = 1.0, None, False
if '--lift' in args:
    i = args.index('--lift'); lift = float(args[i + 1]); del args[i:i + 2]
if '--diff' in args:
    i = args.index('--diff'); diff = float(args[i + 1]); del args[i:i + 2]
if '--web' in args:
    args.remove('--web'); web = True
out, tag = args[0], args[1]
sep = args.index('--')
devs = [a.split('=', 1) for a in args[2:sep]]
specs = args[sep + 1:]
mm = [(n, tifffile.memmap(p)) for n, p in devs]
for spec in specs:
    v = [int(t) for t in spec.split(',')]
    y, x = v[0], v[1]
    s = v[2] if len(v) > 2 else 400
    encs = []
    webs = []
    for n, m in mm:
        e = np.asarray(m[y:y + s, x:x + s, :3], dtype=np.float64) / 65535.0
        lin = S.srgb_dec(e)
        encs.append(S.srgb_enc(lift * lin))
        if web:
            w = S.web_sharpen_srgb(S.srgb_enc(S.web_lin(lin)))
            w = S.srgb_enc(lift * S.srgb_dec(w))
            webs.append(np.repeat(np.repeat(w, 3, 0), 3, 1))
    panels = list(encs)
    if diff:
        panels.append(np.clip(0.5 + diff * (encs[-1] - encs[0]), 0, 1))
    lt = '' if lift == 1 else '-lift%g' % lift
    fn = os.path.join(out, '%s-%s-x%d-y%d-%dpx%s.png' % (tag, '-'.join(n for n, _ in mm), x, y, s, lt))
    S.save_png(S.row(panels), fn)
    print(fn)
    if web:
        wp = list(webs)
        if diff:
            wp.append(np.clip(0.5 + diff * (webs[-1] - webs[0]), 0, 1))
        fn = os.path.join(out, '%s-web-%s-x%d-y%d-%dmaster%s.png' % (tag, '-'.join(n for n, _ in mm), x, y, s, lt))
        S.save_png(S.row(wp), fn)
        print(fn)
