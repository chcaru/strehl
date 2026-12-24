"""When is each mapped site hot, and what does the repair take when it is not?   python onset.py MAP.txt CUT.npz [OUT.json]

A second writing of `HotSites::repaired` (strehl-core/src/hot-sites.rs), over every shot of every plane, from patches.py's samples. For each
mapped site: the excess it shows over its ring's median in the shots where the ring is quiet (its scatter within three times the injected
noise), how many such shots show none (nearer to 0 than to the map's range), and what today's repair and the new one (`new`, as designed; the engine's is hot-sites.rs) leave there,
over the ring's median. A hole is a repaired sample more than 4 sigma of the injected noise under its quiet ring."""
import json
import sys

import numpy as np

RB = [(-2, -2), (-2, 0), (-2, 2), (0, -2), (0, 2), (2, -2), (2, 0), (2, 2)]
GR = [(-1, -1), (-1, 1), (1, -1), (1, 1), (-2, 0), (2, 0), (0, -2), (0, 2)]
G, R0, WHITE = .404, 1.334, 15360 - 512
var = lambda v: G * np.maximum(v, 0) + R0 ** 2      # noqa: E731


def load(path):
    """x, y, low, high, seen and, with the new program's map, the groups in which the site was quiet."""
    r = [x.split() for x in open(path).read().split('\n')[2:] if x]
    return [dict(x=int(v[0]), y=int(v[1]), low=float(v[2]), high=float(v[3]), seen=int(v[4]), quiet=int(v[5]) if len(v) > 5 else 0) for v in r]


def ring_of(p, s, places):
    """Shots (flat), the ring's samples without mapped neighbours: value, median, sample variance."""
    o = GR if (s['x'] + s['y']) % 2 else RB
    keep = [(dy, dx) for dy, dx in o if (s['x'] + dx, s['y'] + dy) not in places]
    v = p[:, 4, 4]
    if len(keep) < 4:
        return v, None, None
    r = np.stack([p[:, 4 + dy, 4 + dx] for dy, dx in keep], 1)
    return v, np.median(r, 1), r.var(1, ddof=1)


def factors(sites, rings):
    """Each shot's common factor: the median of excess shown over excess mapped at the strong sites with a quiet ring."""
    q = []
    for s, (v, m, sc) in zip(sites, rings):
        mid = (s['low'] + s['high']) / 2
        if m is None:
            continue
        vr = var(m)
        ok = (mid * mid >= 100 * vr) & (sc <= 3 * vr) & (v < WHITE)
        q.append(np.where(ok, (v - m) / mid, np.nan))
    q = np.array(q)
    n = np.isfinite(q).sum(0)
    return np.where(n >= 8, np.maximum(np.nanmedian(q, 0), 0), 1.0) if len(q) else 1.0


def today(s, ring, f):
    v, m, sc = ring
    low, high = s['low'] * f, s['high'] * f
    mid = (low + high) / 2
    if m is None:
        return np.maximum(np.round(v - mid), -512)
    sg = np.sqrt(var(np.maximum(m, 0) + high))
    shown = np.maximum(np.clip(v - m, low - 3 * sg, high + 3 * sg), 0)
    detail, unsure = np.maximum(sc - 2 * var(m), 0), ((high - low) / 2) ** 2
    t = unsure / np.maximum(unsure + detail, 1e-30)
    return np.where(v >= WHITE, v, np.maximum(np.round(v - (mid + t * (shown - mid))), -512))


def new(s, ring, f):
    """The second repair: a shot whose samples rule the mapped excess out keeps what it shows, less what it clearly shows over its ring."""
    v, m, sc = ring
    a = today(s, ring, f)
    low, high = s['low'] * f, s['high'] * f
    dark = v < low - 3 * np.sqrt(var(high))                       # the whole sample is less than the excess
    if m is None:
        return np.where(dark, v, a)
    detail = np.maximum(sc - 2 * var(m), 0)
    out = dark | (v - m < low - 3 * np.sqrt(var(np.maximum(m, 0) + high) + detail))
    less = v - m > 3 * np.sqrt(var(m) + detail)
    return np.where(v >= WHITE, v, np.where(out, np.where(less, np.round(m), v), a))


if __name__ == '__main__':
    sites, c = load(sys.argv[1]), np.load(sys.argv[2])
    at = {(int(x), int(y)): i for i, (x, y) in enumerate(zip(c['x'], c['y'])) if c['n'][i] >= 3}
    missing = [s for s in sites if (s['x'], s['y']) not in at]
    sites = [s for s in sites if (s['x'], s['y']) in at]
    print('sites', len(sites), 'without samples', [(s['x'], s['y']) for s in missing])
    places = {(s['x'], s['y']) for s in sites}
    P = c['p']
    planes = len(P)
    rings = [ring_of(P[:, :, at[(s['x'], s['y'])]].reshape(planes * 4, 9, 9).astype(np.float32), s, places) for s in sites]
    f = factors(sites, rings)
    out, tot, left = [], np.zeros(7, int), np.zeros(3, int)
    for s, r in zip(sites, rings):
        v, m, sc = r
        if m is None:
            continue
        vr = var(m)
        quiet = (sc <= 3 * vr) & (v < WHITE)
        d = v - m
        low, high = s['low'] * f, s['high'] * f
        sh = np.sqrt(var(np.maximum(m, 0) + high))
        off = quiet & (d < low - 3 * sh) & (np.abs(d) < 4 * np.sqrt(vr))      # clearly none
        part = quiet & (d < low - 3 * sh) & ~off                              # clearly less than the map says, not none
        a = today(s, r, f)
        hole = quiet & (a - m < -4 * np.sqrt(vr))
        b = new(s, r, f)
        hole_new = quiet & (b - m < -4 * np.sqrt(vr)) & (b != v)
        left += [np.sum(quiet & (k - m > 4 * np.sqrt(vr))) for k in (v, a, b)]
        tot += [quiet.sum(), off.sum(), part.sum(), hole.sum(), (~quiet).sum(), hole_new.sum(), (a != b).sum()]
        mid = (s['low'] + s['high']) / 2
        per = lambda k: k.reshape(planes, 4).sum(1)      # noqa: E731
        out.append(dict(x=s['x'], y=s['y'], map=[round(s['low'], 1), round(s['high'], 1)], seen=s['seen'], quiet=int(quiet.sum()), none=int(off.sum()), less=int(part.sum()), detail=int((~quiet).sum()), hole=int(hole.sum()),
                        deepest=round(float((a - m)[quiet].min()), 1) if quiet.any() else None, level_there=round(float(np.median(m[hole])), 1) if hole.any() else None,
                        shown=[int(np.median(d[k * 4:k * 4 + 4])) if quiet[k * 4:k * 4 + 4].any() else None for k in range(planes)], detail_planes=int((per(~quiet) > 0).sum()), mid=mid))
    print('shots with a quiet ring %d, of them none shown %d, less than mapped %d, holes left today %d; shots on detail %d; holes with the new repair %d; samples the two repairs differ in %d' % tuple(tot))
    print('quiet shots that still stand over their ring by 4 sigma: unrepaired %d, today %d, new %d' % tuple(left))
    for r in sorted(out, key=lambda r: -(r['none'] + r['less']) * r['mid'])[:25]:
        print(r['x'], r['y'], r['map'], 'seen', r['seen'], 'quiet', r['quiet'], 'none', r['none'], 'less', r['less'], 'detail', r['detail'], 'holes', r['hole'], 'deepest', r['deepest'], 'level', r['level_there'])
        if r['none'] + r['less'] > 8:
            print('    shown by plane', r['shown'])
    if len(sys.argv) > 3:
        json.dump(out, open(sys.argv[3], 'w'))
