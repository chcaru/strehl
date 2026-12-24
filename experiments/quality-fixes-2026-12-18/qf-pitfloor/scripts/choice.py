"""Forms of the choice, on every cell that the independent review judged.    FOLD_DEV=cpu python -B choice.py <tag> <set>      (or under render.py cmd, on the card)

The cells, their pair of sharp planes A and B, and the measures are the review's (its judge.py's files, read only), so nothing here is chosen by this lane. Cells of 48 px.
  lost      kept under 0.7 in the engine's fold (553 in the four windows); the replay stands for the engine there
  grain, r  in DN, not divided by the light: 1 = the grain of one plane is in the picture; the cell holds with grain over 0.7 at r over 0.8
  light     over plane A's
  better    / worse, all judged cells where the replay stands, against today: kept by over 0.1, and alike by over 0.05
Then the named places (kept/alike, as in stage.py's table) and the ground: px over 60 px from anything brighter than 60 DN (Gauss 4 px) and under 25 DN; mean and 99 %."""
import os
import sys

import numpy as np
from scipy.ndimage import binary_dilation, distance_transform_edt, gaussian_filter

import fold
import stage

J = 'G:/strehl-work/qf-review-pitfloor/out/judge-%s.npz'
NAME = {'cyA': 'cy-w0', 'cyB': 'cy-w1', 'beP': 'be-w0', 'beF': 'beF'}
RCF, F5 = stage.RCF, dict(floor=stage.F5)
Q = lambda c, a=2, l=(2, 3, 4): dict(foreign=(c, a, l))      # noqa: E731
SURE = dict(scales=(1, 7, 'sure'))
NEW = lambda c: RCF | SURE | dict(low=1, foreign=(c, 2, (2, 3, 4), 1))      # noqa: E731
SETS = {'one': {'today': {}, 'scales 1': dict(scales=(1, 7)), 'scales 2': dict(scales=(2, 7)), 'rule cf': RCF, 'cf, scales 1': RCF | dict(scales=(1, 7)), 'cf, foreign .03': RCF | Q(.03)},
        'two': {'today': {}, 'rule cf': RCF, 'cf, scales': RCF | dict(scales=(1, 7)), 'cf, scales sure': RCF | SURE, 'cf, scales sure 96 off': RCF | dict(scales=(1, 7, 96)),
                'cf from 1': RCF | dict(low=1), 'cf from 0': RCF | dict(low=0), 'cf from 1, F5': RCF | F5 | dict(low=1), 'cf from 1, foreign .03': RCF | Q(.03) | dict(low=1),
                'cf, sure, foreign .03': RCF | Q(.03) | SURE, 'cf 1, sure, foreign .03': RCF | Q(.03) | SURE | dict(low=1)},
        'three': {'today': {}, 'rule cf': RCF, 'cf from 1': RCF | dict(low=1), 'cf 1, sure': RCF | SURE | dict(low=1), 'cf 1, sure, F5': RCF | F5 | SURE | dict(low=1), 'all, foreign .03': NEW(.03),
                  'all, foreign .01': NEW(.01), 'all, foreign .1': NEW(.1)}}
f64 = lambda v: v.astype(np.float64)      # noqa: E731


def dog(v, rel):
    lo = gaussian_filter(f64(v), 3)
    d = gaussian_filter(f64(v), .8) - lo
    return d / np.maximum(lo, 1.) if rel else d


class Judge:
    def __init__(s, tag, today, device):
        j = np.load(J % NAME[tag])
        s.a, s.b, (s.R, s.K) = j['A'], j['B'], j['pair'].shape
        s.F = {q: (dog(s.a, q), dog(s.b, q)) for q in (0, 1)}
        l3 = gaussian_filter(f64(s.a), 3)
        med = np.kron(np.median(s.cut(l3), (1, 3)), np.ones((48, 48)))
        m = ~binary_dilation(l3[:s.R * 48, :s.K * 48] > 2 * med, iterations=4)
        s.m = np.pad(m, [(0, p - q) for p, q in zip(s.a.shape, m.shape)]).astype(float)
        s.n = s.cut(s.m).sum((1, 3)).clip(1)
        s.all = (j['r'] >= .5) & (j['light'] > 5) & (j['pair'] > 1) & (s.n > 500)
        s.all[:2], s.all[-2:], s.all[:, :2], s.all[:, -2:] = [False] * 4
        c = s.cov(*s.F[0], 1) / np.sqrt(s.cov(s.F[0][0], s.F[0][0], 1) * s.cov(s.F[0][1], s.F[0][1], 1))
        s.all &= (c > .5) & (s.mean((np.abs(today - device) > .05 * np.maximum(device, 5)).astype(float), 0) < .05)
        s.lost = s.all & (j['engine today|fine'][0] < .7)
        s.pair, s.today = j['pair'].astype(int), s.score(today)

    def cut(s, v):
        return v[:s.R * 48, :s.K * 48].reshape(s.R, 48, s.K, 48)

    def mean(s, v, calm):
        return s.cut(v * s.m).sum((1, 3)) / s.n if calm else s.cut(v).mean((1, 3))

    def cov(s, a, b, calm):
        return s.mean(a * b, calm) - s.mean(a, calm) * s.mean(b, calm)

    def score(s, v):
        o = {}
        for q in (0, 1):
            d, (a, b) = dog(v, q), s.F[q]
            c, z = s.cov(a, b, not q), (s.cov(d, a, not q) + s.cov(d, b, not q)) / 2
            o[q] = z / c, z / np.sqrt(np.maximum(s.cov(d, d, not q), 1e-12) * np.maximum(c, 1e-12))
        return *o[0], *o[1], s.mean(f64(v), 1) / s.mean(f64(s.a), 1)

    def line(s, v):
        g, r, k, al, L = s.score(v)
        t, m, a = s.today, s.lost, s.all
        return 'holds %3d of %3d, grain %5.2f r %.2f light %.2f | lost: kept %3d better %3d worse | all %d: kept %3d better %3d worse, alike %3d better %3d worse' % (
            ((g > .7) & (r > .8) & m).sum(), m.sum(), np.median(g[m]), np.median(r[m]), np.median(L[m]), (k - t[2] > .1)[m].sum(), (k - t[2] < -.1)[m].sum(), a.sum(), (k - t[2] > .1)[a].sum(),
            (k - t[2] < -.1)[a].sum(), (al - t[3] > .05)[a].sum(), (al - t[3] < -.05)[a].sum())


class Places:
    """The named places of a window by stage.py's figure."""

    def __init__(s, S, tag, half=24):
        import json
        s.at, s.w = {}, {}
        H, f = half + 12, json.load(open('G:/strehl-work/qf-pitfloor/stage/%s-%s.json' % (tag, 'depth')))
        for q, (y, x) in f['here'].items():
            y, x = (y + 256, x + 2048) if tag == 'beF' else (y, x)          # that file counts from the cut of cells.py
            c = np.s_[y - H:y + H, x - H:x + H]
            a, b = (f64(fold.picture(S.raw(f['best'][q] + i)[:12], 1)[c]) for i in (0, 1))
            lo, inner = gaussian_filter(a, 3), np.zeros(a.shape, bool)
            inner[12:-12, 12:-12] = True
            s.at[q], s.w[q] = c, (stage.band(a), stage.band(b), inner & ~binary_dilation(lo > 2 * np.median(lo[inner]), iterations=4))

    def line(s, v):
        o = []
        for q, c in s.at.items():
            a, b, m = s.w[q]
            u = stage.band(f64(v[c]))
            cov = lambda p, r: float(((p[m] - p[m].mean()) * (r[m] - r[m].mean())).mean())      # noqa: E731
            o.append('%s %.2f/%.2f' % (q, cov(u, a) / cov(a, b), cov(u, a) / np.sqrt(cov(u, u) * cov(a, b))))
        return '  '.join(o)


def ground(v):
    s = gaussian_filter(v, 4)
    d = (distance_transform_edt(s < 60) > 60) & (s < 25)
    d[:80], d[-80:], d[:, :80], d[:, -80:] = [False] * 4
    return d


def main(tag, name, arms=None):
    fold.CUT.clear()                       # the whole dump, not the cut of cells.py, where the replay was not the engine's picture
    S = fold.opened(tag)
    arms = arms or SETS[name]
    maps = stage.depth(S) if any('depth' in str(a) for a in arms.values()) else {}
    g, few, names = {}, (3 if tag == 'beF' or fold.DEV == 'cpu' else 5), list(arms)          # a few at a time, for the memory
    for i in range(0, len(names), few):
        g |= {n: fold.picture(v, 1) for n, v in fold.fold(S, {n: arms[n] for n in names[i:i + few]}, maps)[0].items()}
    dev, places = fold.picture(S.device(), 1), Places(S, tag)
    inner = (lambda v: v[256:2816, 2048:]) if tag == 'beF' else (lambda v: v)
    js, G = Judge(tag, inner(g['today']), inner(dev)), ground(dev)
    print('%s: replay against the engine, 99 %%: %.2f DN; ground %d px' % (tag, np.percentile(np.abs(g['today'] - dev)[160:-160, 160:-160], 99), G.sum()))
    for n, v in {'engine': dev, **g}.items():
        print('  %-20s %s' % (n, js.line(inner(v))))
        print('  %-20s %s | ground mean %.2f, 99 %% %.1f' % ('', places.line(v), v[G].mean() if G.any() else -1, np.percentile(v[G], 99) if G.any() else -1), flush=True)
    np.savez('G:/strehl-work/qf-pitfloor/stage/choice-%s-%s.npz' % (tag, name), **{n: v.astype(np.float32) for n, v in g.items()})
    import psutil
    print('  (peak %.1f GB)' % (psutil.Process().memory_info().peak_wset / 2 ** 30), file=sys.stderr)


def light_only(most=3.8):
    """On the processor: low priority, six threads, and an end to this process before it passes 4 GB, for that needs the lock."""
    import threading
    import time

    import psutil
    import torch
    me = psutil.Process()
    me.nice(psutil.BELOW_NORMAL_PRIORITY_CLASS)
    torch.set_num_threads(6)

    def look():
        while True:
            i = me.memory_info()
            if max(i.wset, i.private) > most * 2 ** 30:
                print('ENDED: over %.1f GB without the lock' % most, flush=True)
                os._exit(3)
            time.sleep(.2)
    threading.Thread(target=look, daemon=True).start()


if fold.DEV == 'cpu':
    light_only()
if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
