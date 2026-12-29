"""steps.py THROUGH-FOLDER BARS.json OUT.json : each bar taken through the look one step at a time.

THROUGH-FOLDER is where through('black-jewel-beetle-b-deep', on=...) keeps what the last row reads. The merge's own light comes first, shown
plainly; then its own colour at the lightness of the picture; then each step of the colour is added in its order. The last must be the picture."""
import json, os, pathlib, sys
import numpy as np
D, bars, out = sys.argv[1:4]; os.environ['REMAKE_WORK'] = D.rstrip('/\\'); here = pathlib.Path(__file__).resolve().parent; sys.path[:0] = [str(here.parents[2] / 'finishes/black-jewel-beetle-b-deep'), str(here)]
from bars import find
import grade; from see import enc
src = open(sys.modules['grade'].__file__.replace('grade.py', 'look.py'), encoding='utf-8').read().split('SRGB =')[0]; ns = {}; exec(compile(src, 'look.py', 'exec'), ns); p = ns['p']
M = np.load(D + '/clean-deep.npy', mmap_mode='r'); F = grade.wide(p); F['cut'] = np.load(D + '/cut.npy', mmap_mode='r'); F['alpha'] = np.load(D + '/alpha.npy', mmap_mode='r'); F['same'] = np.load(D + '/alpha-same.npy') & (F['alpha'] == np.load(D + '/alpha-own.npy', mmap_mode='r')); p['fields'](F)
P = np.load(D + '/picture.npy', mmap_mode='r'); clip = lambda v, Y, knee=0: np.clip(v, 0, 1); soft = grade.into
STEPS = {'colour of the merge, cut off at white': (dict(sat=1., satlow=1., cnoise=0., white=(84, 98, 0.)), clip), 'and led into the colours of a screen (into)': (dict(sat=1., satlow=1., cnoise=0., white=(84, 98, 0.)), soft),
         'and colour of dark px from beside (csoft)': (dict(sat=1., satlow=1., white=(84, 98, 0.)), soft), 'and colour stronger (sat 1.75)': (dict(white=(84, 98, 0.)), soft), 'and light px paler (white): the picture': ({}, soft)}
own = p['own']; res = []; R = 24
for b in json.load(open(bars))[:int(sys.argv[4]) if len(sys.argv) > 4 else None]:
    x, y = b['x'] - R, b['y'] - R; c = np.maximum(np.asarray(M[y:y + 2 * R, x:x + 2 * R]) * grade.DN, 0); at = (R, R); d = (0, 1) if b['way'] == 'upright' else (1, 0); row = dict(x=b['x'], y=b['y'], way=b['way'])
    def told(a):
        a = a / 257.; e = a[..., 1] - (a[..., 0] + a[..., 2]) / 2; n = [e[R + k * d[0], R + k * d[1]] for k in (-1, 0, 1)]; hit = [q for q in find(np.float32(a)) if (b['x'] - x, b['y'] - y) in q['px'] and q['way'] == b['way']]
        return [round(float(n[1]), 1), round(float(n[1] - max(n[0], n[2])), 1), len(hit)]
    row['the light of the merge, plainly'] = told(enc(c / np.percentile(c[R - 6:R + 7, R - 6:R + 7].max(-1), 90)) * 65535)
    for name, (change, into) in STEPS.items():
        grade.into = into; q = dict(p, **change)
        if 'sat' in change: q.pop('own')
        o = (enc(grade.window(M, F, q, x, y, 2 * R, 2 * R)[0]) * 65535 + .5).astype(np.uint16); row[name] = told(o)
    row['equals the picture'] = bool((o == P[y:y + 2 * R, x:x + 2 * R]).all()); res.append(row)
json.dump(res, open(out, 'w')); print(len(res), 'bars; the last step equals the picture at', sum(r['equals the picture'] for r in res))
for k in [k for k in res[0] if isinstance(res[0][k], list)]:
    t = np.array([r[k] for r in res]); print(f'{k:48} greenness of the bar, middle {np.median(t[:, 0]):6.1f}; stands out by, middle {np.median(t[:, 1]):6.1f}; green and stands out by 20: {((t[:, 0] >= 8) & (t[:, 1] >= 20)).sum():3}; called a bar {(t[:, 2] > 0).sum():3}')
