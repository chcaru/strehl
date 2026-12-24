"""The winners of a window's fold on the processor against those the pit-floor lane copied out of a whole render on the
card.   python -B winner.py <kept folder> <program> <that lane's window folder> <scratch folder>"""
import json, pathlib, subprocess, sys
import numpy as np
kept, program, lane, out = [pathlib.Path(a) for a in sys.argv[1:5]]
if not (out / 'fold.json').is_file(): subprocess.run([program, 'window', kept, '--as-filled', '--on', 'processor', '--winner', '--out', out], check=True)
a, j = json.loads((out / 'fold.json').read_text()), json.loads((lane / 'window.json').read_text())
print('the lane filled under', {k: v for k, v in j['switches'].items() if 'PYRAMID' in k or 'EVID' in k}, 'mine', a['recipe'])
X, Y, W, H = j['rect_half_px']
P = {'P1': (4950, 3580), 'P2': (4587, 3810)}
for k, (w, h) in enumerate(a['levels']):
    mine = np.fromfile(out / f'winner-{k}.i32', '<i4').reshape(h, w)
    sure = np.fromfile(out / f'share-{k}.f32', '<f4').reshape(h, w)
    theirs = np.load(lane / f'took-{k}.npy')[0]
    # the samples both hold, 192 of the merge's pixels in from this window's edges
    dx, dy = (X - a['at'][0]) >> k, (Y - a['at'][1]) >> k; n = 192 >> k
    hh, ww = min(theirs.shape[0], h - n - dy), min(theirs.shape[1], w - n - dx)
    m, s, theirs = mine[dy:dy + hh, dx:dx + ww], sure[dy:dy + hh, dx:dx + ww], theirs[:hh, :ww]
    line = 'size %3d: the same plane in %.5f of %d samples' % (2 << k, (m == theirs).mean(), m.size)
    for p, (ux, uy) in P.items():
        x, y = (9503 - uy) // 2 - X >> k, ux // 2 - Y >> k; r = max(12 >> k, 1)
        q = np.s_[y - r:y + r, x - r:x + r]
        weight = np.bincount(m[q].ravel(), s[q].ravel())
        line += ' | %s same %.3f, most samples %d and %d, most share won %d' % (p, (m[q] == theirs[q]).mean(), np.bincount(m[q].ravel()).argmax(), np.bincount(theirs[q].astype(int).ravel()).argmax(), weight.argmax())
    print(line)
