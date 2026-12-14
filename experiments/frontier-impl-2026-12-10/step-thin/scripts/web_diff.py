"""Lane step-thin: how far each arm's Web-size picture is from the reference's, through the same emulation as crops.py
(gain, Mitchell resize to 2546 px, the preset's output sharpening, sRGB, 8 bit), inside each ROI scaled to the Web
size, placed by the pair's affine (scaled, whole pixels); tiles of the select set only (windowed arms: inside their
window). Reports the RMS difference and the largest and 95th-percentile 16 px block RMS, in 8-bit levels.

  python -I web_diff.py <prefix> <ref> <tag> [<tag> ...]
"""
import json
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import crops as CR
import measure as MS
import tiles as TL

SCR = pathlib.Path('C:/strehl-scratch/impl/step-thin')
prefix, ref = sys.argv[1], sys.argv[2]
sel = json.loads((SCR / 'results' / prefix / 'select.json').read_text())
g = sel['meta']['gain']
R = CR.web_display(np.load(SCR / 'out' / ref / 'web.npy'), g) * 255
ex = json.loads((SCR / 'out' / ref / 'extract.json').read_text())
f = ex['web_scale']
for tag in sys.argv[3:]:
    X = CR.web_display(np.load(SCR / 'out' / tag / 'web.npy'), g) * 255
    line = '%-10s vs %-8s web:' % (tag, ref)
    for roi in ('0', '1'):
        gm = CR.geom(prefix, ref, tag, int(roi))
        ro = ex['rois'][int(roi)]
        blocks = []
        for t in sel['rois'][roi]['tiles']:
            if not MS.in_window(prefix, (ref, tag), t):
                continue
            sy, sx = TL.shift_at(gm, t['y'] + 128, t['x'] + 128)
            y0, x0 = int(round((ro[0] + t['y']) * f)), int(round((ro[1] + t['x']) * f))
            dy, dx = int(round(sy * f)), int(round(sx * f))
            n = int(256 * f) // 16 * 16
            a = R[y0:y0 + n, x0:x0 + n]
            b = X[y0 + dy:y0 + dy + n, x0 + dx:x0 + dx + n]
            if a.shape != b.shape or a.size == 0:
                continue
            d = (b - a) ** 2
            k = n // 16
            blocks.append(np.sqrt(d.reshape(k, 16, k, 16, 3).mean((1, 3, 4))).ravel())
        if not blocks:
            line += ' roi%s none;' % roi
            continue
        bl = np.concatenate(blocks)
        line += ' roi%s rms %.2f, 16 px blocks p95 %.1f max %.1f;' % (roi, float(np.sqrt(np.mean(bl ** 2))),
                                                                     np.percentile(bl, 95), bl.max())
    print(line, flush=True)
    with open(SCR / 'results' / prefix / 'web.log', 'a', encoding='utf-8') as fh:
        fh.write(line + '\n')
