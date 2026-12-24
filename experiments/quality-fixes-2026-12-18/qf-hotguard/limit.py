"""The guard over whole maps: every site seen in five or more groups, its median share over the groups that can be read.   python limit.py LIGHT.npz"""
import sys

import numpy as np

z = np.load(sys.argv[1])
for name in dict.fromkeys(k.rsplit('_', 1)[0] for k in z.files):
    n, own, b, clip, x, y, green, lv = (z[name + '_' + k] for k in ('n', 'own', 'beside', 'clip', 'x', 'y', 'green', 'level'))
    k = np.flatnonzero(n >= 5)
    key = y[k].astype(np.int64) * 9504 + x[k]
    o = np.argsort(key, kind='stable')
    k, key = k[o], key[o]
    cut = np.flatnonzero(np.diff(key)) + 1
    med, wit, e, lev = [], [], [], []
    for g in np.split(k, cut):
        v = g[~clip[g]]
        med.append(np.median(b[v] / own[v]) if len(v) else np.nan)
        wit.append(len(v))
        e.append(np.median(own[g]))
        lev.append(np.median(lv[g]))
    med, wit, e, lev = map(np.array, (med, wit, e, lev))
    f = wit > 0
    print('%-4s sites %5d; no group can be read %3d (level %s); some but not all clipped %d; median share: 99 %% %.2f, 99.9 %% %.2f, largest %s; over 0.2 / 0.25 / 0.3: %d / %d / %d' % (
        name, len(med), (~f).sum(), np.round(np.percentile(lev[~f], [0, 100])).tolist() if (~f).any() else '-', (f & (wit < 5)).sum(), *np.percentile(med[f], [99, 99.9]), np.sort(med[f])[-4:].round(2).tolist(), *[(med[f] > t).sum() for t in (.2, .25, .3)]))
    # still light in small: the places of one group, as if they rested (their one reading is every reading)
    w = (n == 1) & (own >= 60)
    s = b[w & ~clip] / own[w & ~clip]
    for t in np.flatnonzero(f & (med > .25))[:12]:
        g = np.split(k, cut)[t]
        print('     refused as light: (%d, %d) %s, excess %.0f DN at level %.0f, share %.2f in %d groups' % (x[g[0]], y[g[0]], 'green' if green[g[0]] else 'red or blue', e[t], lev[t], med[t], wit[t]))
    print('     light over 60 DN in one group: %d; cannot be read %.1f %%; read as light (over 0.25) %.1f %% of the rest; strong light under 0.25 is red or blue in %.0f %%' % (w.sum(), 100 * (w & clip).sum() / w.sum(), 100 * (s > .25).mean(), 100 * (~green[w & ~clip])[s <= .25].mean()))
