"""How much FLAT fill is there, and which arm takes it away?    python -B flat.py      (after judge.py; light)
Blocks of 16 px. A block is judged if its cell's two planes agree in it at r >= 0.7 (so the capture holds grain there). Flat: kept under 0.35. 'by a rim': some px within 40 px has 10 times the block's
light. Placebo: a copy of the plane blurred by 1 px must give no flat blocks, noise of the grain's strength must give nearly all."""
import cv2
import numpy as np
from scipy.ndimage import gaussian_filter, maximum_filter
import os
import own
Q = 16
for name, tag in (('cy/w0', 'cyA'), ('cy/w1', 'cyB'), ('be/w0', 'beP'), ('beF', 'beF')):
    f = own.OUT + 'out/judge-%s.npz' % name.replace('/', '-')
    if not os.path.exists(f):
        continue
    j = np.load(f)
    A, B = j['A'], j['B']
    H, V = [48 * s for s in j['pair'].shape]
    L = np.load('G:/strehl-work/qf-pitfloor/stage/cells-%s.npz' % tag)
    F = own.opened(name).fold
    today = own.pic(F)
    arms = {'engine today': today, 'replay today': L['today'], 'held': L['least held'], 'haze': L['rule cf'], 'haze, held': L['cf, least held'], 'haze + F5': L['cf + F5'], 'haze + F5, held': L['cf + F5, least held'],
            'placebo: blur 1 px': gaussian_filter(B, 1), 'placebo: noise': gaussian_filter(A, 3) * (1 + .2 * np.random.default_rng(1).standard_normal(A.shape))}
    if tag == 'cyA':
        arms['engine haze'] = own.pic(own.Win('cyR/w0').fold)
    c = lambda v: v[:H, :V].reshape(H // Q, Q, V // Q, Q).mean((1, 3), dtype=np.float64)      # noqa: E731
    cov = lambda a, b: c(a * b) - c(a) * c(b)      # noqa: E731
    a, b = own.dog(A), own.dog(B)
    s = cov(a, b)
    ok = (s > 0) & (s / np.sqrt(cov(a, a) * cov(b, b)) >= .7) & (c(A) > 5)
    e = 6
    ok[:e], ok[-e:], ok[:, :e], ok[:, -e:] = [False] * 4
    # only where the replay stands for the engine
    same = c((np.abs(L['today'] - today) > .05 * np.maximum(today, 5)).astype(float)) < .05
    rim = c((maximum_filter(gaussian_filter(today, 1), 81)).astype(np.float64)) > 10 * c(A)
    k = {n: cov(own.dog(v), a) / np.maximum(s, 1e-12) for n, v in arms.items()}
    t = k['engine today'] < .35
    print('%s: %d blocks judged, replay stands for the engine at %.3f of them; flat today %d (%.1f %%), by a rim %d of %d; in blocks the replay stands for:' % (name, ok.sum(), same[ok].mean(), (t & ok).sum(), 100 * t[ok].mean(), (t & ok & rim).sum(), (ok & rim).sum()))
    for n in arms:
        q = k[n] < .35
        o = ok & same if n != 'engine today' else ok
        bs = cv2.connectedComponents((q & o).astype(np.uint8))[1]
        big = np.isin(bs, np.nonzero(np.bincount(bs.ravel()) >= 4)[0][1:])
        print('    %-20s flat %5d | of today\'s flat still flat %.2f, by a rim %.2f, elsewhere %.2f | newly flat %4d | in patches of 4 blocks and more %5d' % (
            n, (q & o).sum(), (q & t & o).sum() / max((t & o).sum(), 1), (q & t & o & rim).sum() / max((t & o & rim).sum(), 1), (q & t & o & ~rim).sum() / max((t & o & ~rim).sum(), 1), (q & ~t & o).sum(), (big & o).sum()))
