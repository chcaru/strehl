"""The known exception, on a real photograph: a TILTED photograph's edge with added black beside it.
None of the three animals reaches its photograph's edge, so the weevil's master is cut through its body (x from 4752) to
make an edge with animal on it. The uncut master, same frame position, is the truth. Each is exported plain, sharpened at
full size, and at a third of the size sharpened; an untilted frame beside it gives what an ordinary edge costs.
Only the global sliders are kept (no heals, key, Adaptive), so nothing but the edge differs between cut and uncut.
Then: how many lit pixels the three real plates have near the photograph's edge.   python -B tilt.py"""
import json
import math

import numpy as np
import tifffile
from PIL import Image

from common import *  # noqa: F403

CUT, C, S = 4752, (4752.0, 3500.0), 2400
CLI = REL / 'strehl.exe'
SH = ['--sharpen-amount', '0.5', '--sharpen-radius', '0.8', '--sharpen-threshold', '0.016']
PRE = ['--export-presets', SETTINGS / 'export-presets.json', '--preset', 'Print']
D = W / 'tilt'
D.mkdir(exist_ok=True)
run = W / 'runs-a' / RUN['glitter-weevil']
with tifffile.TiffFile(run / 'master.tiff') as t:
    desc = t.pages[0].tags['ImageDescription'].value
    full = t.pages[0].asarray()
H, WD = full.shape[:2]
if not (D / 'cut.tiff').exists():
    tifffile.imwrite(D / 'cut.tiff', full[:, CUT:].copy(), photometric='rgb', description=desc, metadata=None, rowsperstrip=16,
                     software='Strehl scene-linear master v1')
edits = json.loads((LIB / RUN['glitter-weevil'] / 'result.strehl-edits.json').read_text(encoding='utf-8'))
edits = {'version': edits['version'], 'global': edits['global'], 'ground_key_seeded': True}
res = {'cut at x': CUT, 'frame': [S, S], 'centre': C}
imgs, ends = {}, {}
with held('tilt'):
    # The frame ending at the lit edge: the right half of the untilted extended one.
    d = D / 'ends'
    d.mkdir(exist_ok=True)
    (d / 'result.strehl-edits.json').write_text(json.dumps(edits), encoding='utf-8')
    (d / 'result.strehl-plate.json').write_text(json.dumps({'format': 1, 'plate': {
        'min': [0.0, (C[1] - S / 2) / H], 'max': [S / 2 / (WD - CUT), (C[1] + S / 2) / H], 'angle_deg': 0.0, 'turns': 0}}), encoding='utf-8')
    for kind, extra in (('plain', []), ('full', SH), ('third', ['--long-edge', S // 3] + SH)):
        ends[kind] = tifffile.imread(develop(CLI, [D / 'cut.tiff', '--recipe', d / 'result.strehl-edits.json', '--side-files', *PRE] + extra,
                                             d / (kind + '.tif'))).astype(np.int32)
    for turn in (0.0, 20.0):
        for side in ('cut', 'uncut'):
            w, cx = (WD - CUT, C[0] - CUT) if side == 'cut' else (WD, C[0])
            d = D / ('%s-%g' % (side, turn))
            d.mkdir(exist_ok=True)
            (d / 'result.strehl-edits.json').write_text(json.dumps(edits), encoding='utf-8')
            (d / 'result.strehl-plate.json').write_text(json.dumps({'format': 1, 'plate': {
                'min': [(cx - S / 2) / w, (C[1] - S / 2) / H], 'max': [(cx + S / 2) / w, (C[1] + S / 2) / H],
                'angle_deg': -turn, 'turns': 0}}), encoding='utf-8')
            a = [D / 'cut.tiff' if side == 'cut' else run / 'master.tiff', '--recipe', d / 'result.strehl-edits.json', '--side-files', *PRE]
            for kind, extra in (('plain', []), ('full', SH), ('third', ['--long-edge', S // 3] + SH)):
                imgs[turn, side, kind] = tifffile.imread(develop(CLI, a + extra, d / (kind + '.tif'))).astype(np.int32)
for kind, e in ends.items():
    x = imgs[0.0, 'cut', kind][:, -e.shape[1]:]
    res['ends at the lit edge against extended, ' + kind] = {
        'size': [e.shape[1], e.shape[0]], 'pixels differing': int((e != x).any(2).sum()), 'largest': int(np.abs(e - x).max()),
        'lit pixels in the edge column': int((e[:, 0].max(1) > 0).sum()), 'their median code': float(np.median(e[:, 0].max(1)))}
for turn in (0.0, 20.0):
    for kind in ('plain', 'full', 'third'):
        a, b = imgs[turn, 'cut', kind], imgs[turn, 'uncut', kind]
        n = a.shape[0]
        yy, xx = np.mgrid[0:n, 0:n] + 0.5 - n / 2
        t = math.radians(turn)
        depth = xx * math.cos(t) + yy * math.sin(t)      # output pixels inside the photograph from the cut edge
        rim = np.maximum(abs(xx), abs(yy)) < n / 2 - 8
        d = np.abs(a - b).max(2)
        rows = {}
        for lo, hi in ((0.5, 1.5), (1.5, 2.5), (2.5, 4), (4, 8), (8, 1e9)):
            v = d[rim & (depth >= lo) & (depth < hi)]
            rows['%g to %g px' % (lo, hi) if hi < 1e8 else 'over %g px' % lo] = {'median': float(np.median(v)), '99 %': float(np.percentile(v, 99)),
                                                                             'largest': int(v.max()), 'differing, %': round(100 * float((v > 0).mean()), 3)}
        res['turn %g %s' % (turn, kind)] = {'codes of 65535, by distance from the edge': rows,
                                            'black outside': bool((a[rim & (depth < -1.5)] == 0).all())}
crops = D / 'crops'
crops.mkdir(exist_ok=True)
cap = ['Native crops, 384 x 384, 16-bit codes / 257, no resampling; both the same frame (turn 20 degrees, sharpened at full size).']
o = (S - 384) // 2
for side in ('cut', 'uncut'):
    Image.fromarray((imgs[20.0, side, 'full'][o:o + 384, o:o + 384] / 257).round().astype('u1')).save(crops / ('tilted-edge-%s.png' % side))
    cap.append('tilted-edge-%s.png  origin (%d, %d) of the %d x %d plate: %s' % (side, o, o, S, S, 'the cut photograph, added black beside it'
               if side == 'cut' else 'the uncut photograph, the truth'))
(crops / 'captions.txt').write_text('\n'.join(cap) + '\n', encoding='utf-8')
for name in RUN:
    g = geometry(name)
    p = tifffile.imread(W / 'plates' / (name + '-16bit.tif'), key=0)
    h, w = p.shape[:2]
    t = math.radians(g['turn_deg'])
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    xx += 0.5 - w / 2
    yy += 0.5 - h / 2
    px = g['center'][0] + xx * math.cos(t) + yy * math.sin(t)
    py = g['center'][1] - xx * math.sin(t) + yy * math.cos(t)
    depth = np.minimum.reduce([px, WD - px, py, H - py])
    lit = p.max(2) > 0
    res['lit within 8 px of the edge, ' + name] = int((lit & (depth > -1) & (depth < 8)).sum())
    res['lit beyond the edge, ' + name] = int((lit & (depth < -1)).sum())
out = json.loads((W / 'result.json').read_text())
out['tilt'] = res
(W / 'result.json').write_text(json.dumps(out, indent=1), encoding='utf-8')
say('tilt', json.dumps(res))
