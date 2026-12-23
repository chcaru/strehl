"""What each error of the piece rule costs, and the border guard.

    python cost.py        for the pieces named in PICK: thickness, codes of 255 without the key at the recipe and at +3; then, for every
                          picture surveyed, the pieces under 80 px that touch the photograph's border
"""
import json

import numpy as np

import common as K
import look as L

PICK = {'svp': ['skin', (5148, 5863), (7593, 5608), (140, 6335)], 'bfly': ['gap', (8972, 3914), (9503, 3384), (9442, 3590), (5139, 6211), (5352, 6335), (9258, 3856)],
        'n11': ['gap', (987, 1566), (4939, 2299), (4906, 2661)]}
for s, (kind, *pts) in PICK.items():
    b = np.load(K.S / 'prep' / (s + '-m.npy')) >= 1
    _, lab, st, _ = K.label(b, 4)
    th = {tuple(p['at']): p['thick'] for p in json.loads((K.S / 'prep' / (s + '-pieces.json')).read_text())['pieces']}
    for x, y in pts:
        yy, xx = np.nonzero(lab == lab[y, x])
        i = np.random.default_rng(2).integers(0, len(yy), min(len(yy), 20000))
        yy, xx = yy[i], xx[i]
        r = []
        for ev in (0, 3):
            v = np.asarray(K.master(s)[yy, xx])[:, None]
            o = np.clip(L.D.develop(v, ((xx + .5) / K.W)[:, None], ((yy + .5) / K.H)[:, None], L.recipe(s, ev), L.baseline(s)), 0, 1)[:, 0]
            c = 255 * np.where(o <= .0031308, o * 12.92, 1.055 * o ** (1 / 2.4) - .055).max(-1)
            r += list(np.percentile(c, (50, 99)))
        print('%-5s %-4s at %5d %5d thick %6.1f area %7d  codes 50/99 %%: owner %.1f / %.1f, +3 %.1f / %.1f' % (s, kind, x, y, th[x, y], st[lab[y, x], 4], *r), flush=True)
for s in [*K.SUBJ, *K.HELD, 'bfly', 'n11', 'svp']:
    p = K.S / 'prep' / (s + '-pieces.json')
    if p.exists():
        print(s, 'under 80 px, on the border:', [(q['at'], q['area'], q['thick']) for q in json.loads(p.read_text())['pieces'] if q['border'] and q['thick'] < 80])
