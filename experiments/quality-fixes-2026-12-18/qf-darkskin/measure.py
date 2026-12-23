"""Every cure on every subject: skin taken, skin that would have shown, ground at exact black, dots left.

    python measure.py [subject ...]     prints and writes prep/<s>-arms.json

Skin: the hand outline (stern, jav) or the focus outline (the rest), drawn in by 48 px. For the focus outline this counts against no arm
that uses it, so those columns say nothing about cure (a) there; keyed pieces known to be true gaps (GAPS) are left out.
Ground: 96 px clear of both outlines. Codes: the brightest channel of the owner's develop, 8 bit, by the numpy port.
"""
import json
import sys

import cv2
import numpy as np

import arms as A
import common as K
import look as L
import outline as O

GAPS = {'dfly': [(4414, 3506)], 'gw': [(6137, 1574), (7033, 3357), (5154, 4919), (3762, 2283)]}


def codes(s, yy, xx, m, ev, rec={}):
    if len(yy) == 0:
        return np.zeros(0)
    if (s, ev) not in rec:
        rec[s, ev] = (L.recipe(s, ev), L.baseline(s))
    r, b = rec[s, ev]
    v = np.asarray(K.master(s)[yy, xx]) * (1 - np.asarray(m))[:, None]
    o = np.clip(L.D.develop(v[:, None], ((xx + .5) / K.W)[:, None], ((yy + .5) / K.H)[:, None], r, b), 0, 1)[:, 0]
    return 255 * np.where(o <= .0031308, o * 12.92, 1.055 * o ** (1 / 2.4) - .055).max(-1)


def main(s):
    rng = np.random.default_rng(3)
    f = O.from_contrast(K.depthmap(s)[1])
    hp = K.S / 'prep' / ({'sternB': 'stern', 'u3hs': 'jav'}.get(s, s) + '-hand.npy')
    t = np.load(hp).reshape(396, 2, 594, 2).mean((1, 3)) >= .5 if hp.exists() else f
    skin = A.px(cv2.erode(t.astype(np.uint8), O.round_(3), borderValue=1)) > .5
    ground = A.px(cv2.dilate((t | f).astype(np.uint8), O.round_(6))) < .5
    today = np.load(K.S / 'prep' / (s + '-m.npy')) >= 1
    _, lab, _, _ = K.label(today, 4)
    for x, y in GAPS.get(s, []):
        g = lab == lab[y, x]
        assert lab[y, x]
        g = cv2.dilate(g.astype(np.uint8), O.round_(48)) > 0
        skin &= ~g
    ns, ng = skin.sum(), ground.sum()
    out = {'skin share': ns / skin.size, 'ground share': ng / skin.size}
    gy, gx = np.nonzero(ground)
    i = rng.integers(0, len(gy), 200000)
    gy, gx = gy[i], gx[i]
    for name, m, y in A.every(s, ONLY):
        b = m >= 1
        ty, tx = np.nonzero(skin & b)
        i = rng.integers(0, max(len(ty), 1), min(len(ty), 60000))
        r = dict(lost=100 * len(ty) / ns, dimmed=100 * (skin & (m > 0) & ~b).sum() / ns)
        for ev in (0, 3):
            c = codes(s, ty[i], tx[i], np.zeros(len(i)), ev)
            r['seen%d' % ev] = r['lost'] * float((c >= 5).mean()) if len(c) else 0.
        r['black'] = 100 * (ground & b).sum() / ng
        n, lab, st, _ = K.label(ground & ~b)
        if y is K.luminance(s) or name not in ('averaged', 'both'):
            v = np.asarray(y) * (1 - m) * ground
            idx = lab.ravel()
            o = np.flatnonzero(idx)
            o = o[np.argsort(v.ravel()[o])]
            peak = np.zeros(n, np.int64)
            peak[idx[o]] = o
            peak = peak[1:]
            for ev in (0, 3):
                c = codes(s, peak // K.W, peak % K.W, m.ravel()[peak], ev)
                r['dots%d' % ev] = float((c >= 5).sum() / (ng / 1e6))
                q = codes(s, gy, gx, m[gy, gx], ev)
                r['lit%d' % ev] = 100 * float((q >= 5).mean())
        else:
            r['pieces'] = float((n - 1) / (ng / 1e6))
        out[name] = r
        print('%-5s %-10s' % (s, name), ' '.join('%s %.3f' % (a, b) for a, b in r.items()), flush=True)
    p = K.S / 'prep' / (s + '-arms.json')
    p.write_text(json.dumps({**(json.loads(p.read_text()) if ONLY and p.exists() else {}), **out}, indent=1))


ONLY = [a[1:] for a in sys.argv[1:] if a[0] == '+']      # +name: these arms alone
for s in [a for a in sys.argv[1:] if a[0] != '+'] or K.SUBJ:
    main(s)
