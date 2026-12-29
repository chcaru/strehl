"""The discs of the green scarab's final against shots that went through the WHOLE finish. Shots are ranked by the ring alone (disc edge to 8 px beyond, only px where the final and the file from before agree), so neither side is favoured, and no map is fitted.
Then the disc: rms of the final (kept light) and of the file from before to the shot, over the px of the disc that differ, in steps of 255; within a tenth is alike. And `share`: how much of what the disc put back the shot holds (0: the file from before is right, 1: the kept light is).
A disc can be judged when the best shot fits its ring to within the distance of the two files, or 6 steps. The verdict is of the best shot; those within 1.25 of its mark vote beside it.
Control: a disc on untouched px 1.5 disc widths away, blurred by 1 px, or dulled (its height over its blur of 3 px cut by 40 %), against the untouched file, by the same shot: untouched must be nearer."""
import sys; sys.path.insert(0, __file__.replace('\\', '/').rsplit('/', 1)[0]); from importlib import import_module; z4 = import_module('z4-judge'); import numpy as np, json, cv2, re
O, D, rr, H, rms = z4.O, z4.D, z4.rr, z4.H, z4.rms; gi, gj = np.mgrid[-H:H + 1, -H:H + 1]; say = lambda k, b: 'alike' if .9 * b <= k <= b / .9 else 'nearer' if k < b else 'FARTHER'
can = {int(k): v for k, v in json.load(open(O / 'can.json')).items()}; rows = {r['q']: r for r in json.load(open(O / 'ring.json'))}; out = []; ctl = {'blurred': [], 'dulled': []}; inside = (abs(gi) <= 25) & (abs(gj) <= 25)
for q in can:
    r = rows[q]; d = D[q]; K = z4.cut('final', d); B = np.load(O / f'bef-{q}.npy'); part = np.abs(K - B).max(-1); ok = (part < .5) & (rr > r['r'] + 1) & inside; near = ok & (rr < r['r'] + 9); m = (rr <= r['r'] + 1) & (part > 1); e = []
    for f in O.glob(f'fs-*-{q}.npy'): S = np.float32(np.load(f)) / 257; dl = (K - B)[m]; e.append((rms(K - S, near), int(f.name.split('-')[1]), rms(K - S, m), rms(B - S, m), float(((S - B)[m] * dl).sum() / max((dl ** 2).sum(), 1e-6)), S))
    e.sort(key=lambda x: x[0]); g = e[0]; can_ = g[0] <= max(r['apart'], 6); votes = [say(x[2], x[3]) for x in e if x[0] <= 1.25 * g[0]]
    x = dict(q=q, kind=r['kind'], x=r['x'], y=r['y'], r=r['r'], own=bool(d.get('own')), apart=round(rms(K - B, m), 1), plane=g[1], ring=round(g[0], 1), kept=round(g[2], 1), before=round(g[3], 1), share=round(g[4], 2), says=say(g[2], g[3]), votes=votes, judged=bool(can_)); np.save(O / f'top-{q}.npy', g[5]); out.append(x)
    for a in np.arange(0, 6.28, .785):
        c = (np.sin(a) * (2 * r['r'] + 4), np.cos(a) * (2 * r['r'] + 4)); mm = np.hypot(gi - c[0], gj - c[1]) <= r['r'] + 1
        if (part[mm] < .5).all() and inside[mm].all():
            bl = cv2.GaussianBlur(K, (0, 0), 1); du = K - .4 * (K - cv2.GaussianBlur(K, (0, 0), 3))
            for n, v in (('blurred', bl), ('dulled', du)):
                if can_ and rms(K - v, mm) > 2: ctl[n].append(say(rms(K - g[5], mm), rms(v - g[5], mm)))
    print(x['kind'], x['x'], x['y'], 'r', x['r'], '| apart', x['apart'], '| shot', x['plane'], 'ring', x['ring'], '| kept', x['kept'], 'before', x['before'], 'share', x['share'], x['says'], '' if can_ else 'CANNOT TELL', '| votes', votes, '| next', [(y[1], round(y[0], 1)) for y in e[1:4]])
from collections import Counter; print({n: Counter(v) for n, v in ctl.items()}); json.dump(out, open(O / 'verdict.json', 'w'))
for k in (('MEND',), ('GRID', 'SPECK', 'BOTH')): z = [x for x in out if x['kind'] in k and x['judged']]; print(k, 'judged', len(z), Counter(x['says'] for x in z), 'not', [(x['x'], x['y']) for x in out if x['kind'] in k and not x['judged']])
