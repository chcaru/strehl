"""Noise where a shorter exposure filled: two folds of disjoint planes of one kept window, their difference over the injected model.
    python -B noise.py [subject ...]
The planes go by pairs of neighbours, one pair to each half, so that both halves hold planes with their own shorter exposure and planes with a borrowed one.
Four kinds of site, by the kept planes alone, before any arm is looked at:
  core   the light lies over what the long exposure can hold: it can only come from a shorter one
  filled below that, but in the planes that hold this light (within 15 %) the noise is over three times the long exposure's in at least half of them
  edge   not filled, within 8 px of such a site
  plain  bright and far from both: the like to compare with
The figure is (A - B) squared over the two planes' noise power that the injected model gives at that light (for core and filled the shorter exposure's, as kept with the planes): its median over 0.455 and its mean. A single plane against another gives 1.
Must fail: B moved by one site."""
import hashlib

from scipy import ndimage as nd

from fin import *

READ2, GAIN = 1.7795560359954834, .40400001406669617
WHITE = 14848.


def half(name, k):
    d = OUT / name / ('half-%d' % k)
    if not (d / 'window.json').exists():
        d.mkdir(parents=True, exist_ok=True)
        h = head(name)
        h['frames'] = [f for n, f in enumerate(h['frames']) if (n // 2) % 2 == k]
        n = h['rect'][2] * h['rect'][3]
        end = max(b[0] + (4 * n if b[1] > n else 2 * n + 8 * b[1]) for b in h['frames'][-1]['blocks'])
        for f in ('planes.bin', 'map.txt'):
            if (KEPT[name] / f).exists() and not (d / f).exists():
                if f == 'planes.bin' and end != (KEPT[name] / f).stat().st_size:   # the engine wants the file to end with the last plane listed: a copy, never the kept file cut short
                    with open(KEPT[name] / f, 'rb') as r, open(d / f, 'wb') as w:
                        while end:
                            w.write(b := r.read(min(end, 1 << 26)))
                            end -= len(b)
                else:
                    os.link(KEPT[name] / f, d / f)
        text = json.dumps(h).encode()
        (d / 'window.json').write_bytes(text)
        (d / 'window.sha256').write_text(hashlib.sha256(text).hexdigest())      # this lane's own window, listed as made
    return d


def planes_noise(name):
    h = head(name)
    n = h['rect'][2] * h['rect'][3]
    with open(KEPT[name] / 'planes.bin', 'rb') as f:
        for fr in h['frames']:
            got = []
            for at, listed, _ in (fr['blocks'][1], fr['blocks'][2], fr['blocks'][12]):
                f.seek(at)
                if listed > n:
                    v = np.frombuffer(f.read(4 * n), '<f4')
                else:
                    b = f.read(2 * n + 8 * listed)
                    v = np.frombuffer(b, '<u2', n).astype('f4')
                    v[np.frombuffer(b, '<u4', listed, 2 * n)] = np.frombuffer(b, '<f4', listed, 2 * n + 4 * listed)
                got.append(v.reshape(h['rect'][3], h['rect'][2]))
            yield .5 * (got[0] + got[1]), got[2]


def merged(name, folder, sets, tag):
    """The merge's own green (mean of the two green sites, DN) and the finished green at the first green site."""
    v, _ = finish(name, folder, sets, tag=tag)
    m = np.fromfile(OUT / name / tag / 'light-processor.f32', '<f4').reshape(-1, head(name)['rect'][3], head(name)['rect'][2])
    g = .5 * (m[1] + m[2])
    f = .5 * (v[0::2, 1::2, 1] + v[1::2, 0::2, 1]) * WHITE
    return g, f


for name in sys.argv[1:] or SUBJECTS:
    got = {}
    with render.held('noise-' + name, 14):
        for a in ('today', 'rule', 'rule, no layer'):
            sets = NAMES[a]
            got[a] = [merged(name, half(name, k), sets, 'half') for k in (0, 1)] + [merged(name, KEPT[name], sets, 'whole')]
    for k in (0, 1):                                                              # derived windows, made again in a moment
        for f in ('planes.bin', 'map.txt', 'window.json', 'window.sha256'):
            (OUT / name / ('half-%d' % k) / f).unlink(missing_ok=True)
    ref = got['rule'][2][0]                                                       # the light there: the whole window's fold with the rule
    near, filled, power = np.zeros(ref.shape, 'i4'), np.zeros(ref.shape, 'i4'), np.zeros(ref.shape, 'f4')
    for l, v in planes_noise(name):
        own = .5 * (READ2 + GAIN * np.maximum(l, 0))
        k = np.abs(l - ref) < .15 * np.maximum(ref, 1)
        f = k & (v > 3 * own)
        near += k
        filled += f
        power += np.where(f, v, 0)
    lum = .5 * (READ2 + GAIN * np.maximum(ref, 0))
    core = (ref > WHITE) & (filled > 0)
    fill = ~core & (ref > 500) & (filled > 0) & (2 * filled >= near)
    zone = nd.distance_transform_edt(~(core | fill))
    edge = (zone > 0) & (zone <= 4)
    plain = (ref > 1500) & (zone > 12) & (filled == 0)
    P = np.where(core | fill, power / np.maximum(filled, 1), lum)
    e = np.zeros(ref.shape, bool)
    e[60:-60, 60:-60] = True
    print(name, 'sites:', {k: int((v & e).sum()) for k, v in dict(core=core, filled=fill, edge=edge, plain=plain).items()}, '| shorter exposure\'s power over the long one\'s, middle: %.0f' % np.median((P / lum)[(core | fill) & e]), flush=True)
    for a, ((ga, fa), (gb, fb), (gw, fw)) in got.items():
        row = []
        for kind, m in (('core', core), ('filled', fill), ('edge', edge), ('plain', plain)):
            m = m & e
            if m.sum() < 50:
                row.append('%s: %d sites only' % (kind, m.sum()))
                continue
            z, y = (ga - gb)[m] ** 2 / (2 * P[m]), (fa - fb)[m] ** 2 / (2 * P[m])
            bad = (ga - np.roll(gb, 1, 1))[m] ** 2 / (2 * P[m])
            rel = np.abs(ga - gb)[m] / np.maximum(gw[m], 1)
            row.append('%s: merge %.2f, mean %.1f; finished %.2f; apart by %.3f of the light; moved %.1f' % (kind, np.median(z) / .455, z.mean(), np.median(y) / .455, np.median(rel), np.median(bad) / .455))
        print('  %-15s' % a, ' | '.join(row), flush=True)
    np.savez_compressed(OUT / name / 'noise.npz', core=core, fill=fill, edge=edge, plain=plain, P=P, ref=ref, **{'%s %s' % (a, k): g for a, v in got.items() for k, (g, _) in zip(('even', 'odd', 'whole'), v)})
