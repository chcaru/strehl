"""The engine's own choice (window.py's took-k.npy) held against the replay in fold.py.    python -B took.py <window folder>    on the card, under render.py cmd"""
import sys

import numpy as np

import fold

S = fold.Window(sys.argv[1])
rule = {'relative': 'exact', 'relative-contrast': 'cf'}.get(S.j['switches'].get('STREHL_PYRAMID_COARSE_EVIDENCE'))
t = {}
out, _ = fold.fold(S, {'a': dict(rule=rule) if rule else {}}, took=t)
d = np.abs(out['a'] - S.device())[:, 32:-32, 32:-32]
print('fold, replay against the program, DN, 64 px in: median %.4f, 99 %% %.3f, most %.1f' % (np.median(d), np.percentile(d, 99), d.max()))
for k in range(8):
    c = max(32 >> k, 1)
    e, r = np.load(S.dir / ('took-%d.npy' % k))[:, c:-c, c:-c], np.stack(t['a'][k])[:, c:-c, c:-c]
    has = (e[0] >= 0) & (r[0] >= 0)
    print('scale %d: same plane %.4f of px, within 1 %.4f; none in one but not the other %.5f; mean plane differs by over 0.5 at %.4f' % (
        k, (e[0] == r[0]).mean(), (np.abs(e[0] - r[0])[has] <= 1).mean() if has.any() else 1, ((e[0] < 0) != (r[0] < 0)).mean(), (np.abs(e[1] - r[1])[has] > .5).mean() if has.any() else 0))
lo = np.asarray(S.a[:, :12]).min(0)
print('share of px the last clamp set to the least value: %.3f' % (S.device() == lo).mean())
