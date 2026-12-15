"""Review of the night 6 analysis: an absolute, cross-night stillness read for the fan question.

  python rv_fan.py > results/fan.txt

The A plan (32 planes 62 599..62 878, 1 s) was shot on night 3 (n1, fan on), night 5 (A1, fan on) and night 6 (arm
A, fan off). Between nights the image moved and the focal plane moved, so a frame-against-frame ratio at one focus
position mixes stillness with scene content. Here each super-tile (128 lattice px) is read at its own best focus:
- registration: each night's block-level detail map (the maximum over planes of the four members' mean energy) is
  matched to the other's by the integer block shift (16 lattice px) with the highest correlation;
- per super-tile and night: the plane p* with the most detail (Exx + Eyy, sigma 0.6); Y and X summed over p* - 1..
  p* + 1; r = Y / X;
- per pair of nights: d = 0.5 log(r_b / r_a) per super-tile kept in both (p* interior in both, lit, no clipped site,
  detail-to-noise in the top half), the median over super-tiles and a bootstrap 90 % interval over super-tiles.
  exp(d) reads like Q: under 1, night b has less detail along y relative to x than night a at best focus.
- also the level: 0.5 log(T_b / T_a) at best focus (isotropic detail over the mean level squared): sees an
  isotropic smear, but also the lamp, exposure and noise, so it is a weaker read.
Positive controls: arm A with a smear planted along y (kernel [a, 1 - 2a, a], a 0.01 and 0.02) against arm A
itself and against the other nights; S-on (furnace running, night 5, 16 planes) against A1 restricted to its planes.
"""
import collections

import numpy as np

import rv_common as R

K = 1


def by_plane(tag):
    frs = [f for f in R.frames(tag) if f['tier'] == 'base']
    d = collections.defaultdict(list)
    for f in frs:
        d[f['focus']].append(f)
    return d


def block_detail(tag):
    """Maximum over planes of the members' mean block energy (G1, sigma 0.6, noise removed), block grid."""
    P = by_plane(tag)
    best = None
    for foc, frs in P.items():
        acc = 0
        for f in frs:
            d = np.load(R.M / f['tag'] / (f['key'] + '.npz'))
            n = d['G1_nz'] * R.GAIN[1] * R.BB
            acc = acc + (d['G1_xx1'] - n + d['G1_yy1'] - n)
        acc = acc / len(frs)
        best = acc if best is None else np.maximum(best, acc)
    return best


def register(a, b, r=8):
    la, lb = np.log(np.maximum(a, 1) ), np.log(np.maximum(b, 1))
    best = None
    for sy in range(-r, r + 1):
        for sx in range(-r, r + 1):
            A = la[max(-sy, 0):la.shape[0] - max(sy, 0), max(-sx, 0):la.shape[1] - max(sx, 0)]
            B = lb[max(sy, 0):lb.shape[0] - max(-sy, 0), max(sx, 0):lb.shape[1] - max(-sx, 0)]
            c = np.corrcoef(A.ravel(), B.ravel())[0, 1]
            if best is None or c > best[0]:
                best = (c, sy, sx)
    return best


def tile_curves(tag, shift, planes=None):
    P = by_plane(tag)
    focs = sorted(P) if planes is None else [p for p in sorted(P) if p in planes]
    arr = []
    for foc in focs:
        mm = R.mean_maps(P[foc], shift)
        arr.append(np.stack([mm['G1'], mm['G2']]))   # (2, ty, tx, 11)
    return focs, np.stack(arr)                         # (planes, 2, ty, tx, 11)


def best_focus(cur):
    T = (cur[..., 3 * K] + cur[..., 3 * K + 1]).sum(1)            # (planes, ty, tx)
    p = np.argmax(T, 0)
    n = cur.shape[0]
    lo, hi = np.clip(p - 1, 0, n - 1), np.clip(p + 1, 0, n - 1)
    Y = np.zeros(p.shape)
    X = np.zeros(p.shape)
    S = np.zeros(p.shape)
    Nz = np.zeros(p.shape)
    clip = np.zeros(p.shape)
    mu = np.zeros(p.shape)
    for i in range(p.shape[0]):
        for j in range(p.shape[1]):
            sl = slice(lo[i, j], hi[i, j] + 1)
            c = cur[sl, :, i, j, :]
            Y[i, j] = c[..., 3 * K + 1].sum()
            X[i, j] = c[..., 3 * K].sum()
            S[i, j] = np.minimum(c[..., 7], c[..., 8]).sum()
            Nz[i, j] = c[..., 9].sum()
            clip[i, j] = c[..., 6].max()
            mu[i, j] = c[..., 10].mean()
    interior = (p > 0) & (p < n - 1)
    return dict(p=p, Y=Y, X=X, snr=S / np.maximum(Nz, 1e-9), clip=clip, mu=mu, interior=interior)


def compare(a, b, label, rng):
    ok = a['interior'] & b['interior'] & (a['clip'] == 0) & (b['clip'] == 0)
    ok &= (a['mu'] > 0.1 * np.percentile(a['mu'], 95)) & (b['mu'] > 0.1 * np.percentile(b['mu'], 95))
    snr = np.minimum(a['snr'], b['snr'])
    ok &= snr >= np.median(snr[ok])
    d = 0.5 * np.log((b['Y'][ok] / b['X'][ok]) / (a['Y'][ok] / a['X'][ok]))
    lv = 0.5 * np.log((b['Y'][ok] + b['X'][ok]) / (a['Y'][ok] + a['X'][ok]))
    bs = [np.median(d[rng.integers(0, len(d), len(d))]) for _ in range(2000)]
    bl = [np.median(lv[rng.integers(0, len(lv), len(lv))]) for _ in range(2000)]
    print('  %-34s tiles %3d | y/x at best focus %.4f [%.4f, %.4f] | level %.4f [%.4f, %.4f]' % (
        label, ok.sum(), np.exp(np.median(d)), np.exp(np.percentile(bs, 5)), np.exp(np.percentile(bs, 95)),
        np.exp(np.median(lv)), np.exp(np.percentile(bl, 5)), np.exp(np.percentile(bl, 95))))
    return np.exp(np.median(d))


def main():
    rng = np.random.default_rng(7)
    nights = {'n1': 'night 3, fan on', 'A1': 'night 5, fan on', 'A6': 'night 6, fan off'}
    det = {t: block_detail(t) for t in nights}
    print('1. Registration (block shift of the second against the first, 16 lattice px a block; correlation)')
    shifts = {}
    for a, b in (('A1', 'n1'), ('A1', 'A6'), ('n1', 'A6')):
        c, sy, sx = register(det[a], det[b])
        shifts[(a, b)] = (sy, sx)
        print('  %s -> %s: (%d, %d) blocks = (%d, %d) lattice px, r %.3f' % (a, b, sy, sx, 16 * sy, 16 * sx, c))
    print()
    print('2. Null: each night split by member (members 1+3 against 2+4), same planes, no registration needed')
    for t in nights:
        P = by_plane(t)
        cur = {}
        for half, mem in (('a', (1, 3)), ('b', (2, 4))):
            arr = []
            for foc in sorted(P):
                mm = R.mean_maps([f for f in P[foc] if f['member'] in mem])
                arr.append(np.stack([mm['G1'], mm['G2']]))
            cur[half] = best_focus(np.stack(arr))
        compare(cur['a'], cur['b'], '%s halves' % t, rng)
    print()
    print('3. Positive controls')
    base = best_focus(tile_curves('A6', (0, 0))[1])
    for pl in ('A6plant01', 'A6plant02'):
        compare(base, best_focus(tile_curves(pl, (0, 0))[1]), 'arm A planted %s vs arm A' % pl[-2:], rng)
    P5 = by_plane('Son')
    son_planes = set(P5)
    a1s = best_focus(tile_curves('A1', (0, 0), son_planes)[1])
    sons = best_focus(tile_curves('Son', (0, 0), son_planes)[1])
    compare(a1s, sons, 'S-on (furnace) vs A1, its 16 planes', rng)
    print()
    print('4. Across nights (second against first; under 1: the second has less y detail relative to x)')

    def pair(a, b, ta=None, tb=None):
        sy, sx = shifts[(a, b)]
        sa, sb = (max(-sy, 0), max(-sx, 0)), (max(sy, 0), max(sx, 0))
        ca = best_focus(tile_curves(ta or a, sa)[1])
        cb = best_focus(tile_curves(tb or b, sb)[1])
        h = min(ca['p'].shape[0], cb['p'].shape[0])
        w = min(ca['p'].shape[1], cb['p'].shape[1])
        ca = {k: v[:h, :w] for k, v in ca.items()}
        cb = {k: v[:h, :w] for k, v in cb.items()}
        return ca, cb

    for a, b in (('A1', 'n1'), ('A1', 'A6'), ('n1', 'A6')):
        ca, cb = pair(a, b)
        compare(ca, cb, '%s (%s) -> %s (%s)' % (a, nights[a], b, nights[b]), rng)
        for pl in ('A6plant01', 'A6plant02'):
            if b == 'A6':
                ca, cb = pair(a, b, tb=pl)
                compare(ca, cb, '%s -> arm A planted %s' % (a, pl[-2:]), rng)
    print()
    print('5. Arm A against each fan-on night by time inside the arm (planes 1-10, 11-21, 22-32)')
    for a in ('A1', 'n1'):
        sy, sx = shifts[(a, 'A6')]
        sa, sb = (max(-sy, 0), max(-sx, 0)), (max(sy, 0), max(sx, 0))
        fa, cur_a = tile_curves(a, sa)
        fb, cur_b = tile_curves('A6', sb)
        ca, cb = best_focus(cur_a), best_focus(cur_b)
        h = min(ca['p'].shape[0], cb['p'].shape[0])
        w = min(ca['p'].shape[1], cb['p'].shape[1])
        ca = {k: v[:h, :w] for k, v in ca.items()}
        cb = {k: v[:h, :w] for k, v in cb.items()}
        for lo, hi in ((1, 10), (11, 21), (22, 30)):
            sel = (ca['p'] >= lo) & (ca['p'] <= hi)
            cA = dict(ca)
            cA['interior'] = ca['interior'] & sel
            compare(cA, cb, '%s -> arm A, %s best planes %d-%d' % (a, a, lo + 1, hi + 1), rng)


if __name__ == '__main__':
    main()
