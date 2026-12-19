"""Reviewer qf-review-hdrneg: pass and odd against hue-keeping references.

Reads a dump of qrv_dump (crates/strehl-edit/src/qf-review-hdrneg-tests.rs):
<name>.idx (u32, high bit = a channel of `pre` under zero) and <name>.rec
(18 f32 per record: placed, pre, light pass, light odd, light refY, light refM;
light = Rec.2020 nits after hdr_gamut, as the export codes it).

usage: python analyse.py <name> [<name> ...]
"""
import json
import sys

import numpy as np

D = 'C:/strehl-scratch/impl/qf-review-hdrneg/dump/'

M709_2020 = np.array([[0.6274040, 0.3292820, 0.0433136],
                      [0.0690970, 0.9195400, 0.0113612],
                      [0.0163916, 0.0880132, 0.8955950]], dtype=np.float64)
M2020_709 = np.linalg.inv(M709_2020)
LMS = np.array([[1688, 2146, 262], [683, 2951, 462], [99, 309, 3688]], dtype=np.float64) / 4096


def pq(y):
    m1, m2 = 2610 / 16384, 2523 / 4096 * 128
    c1, c2, c3 = 3424 / 4096, 2413 / 4096 * 32, 2392 / 4096 * 32
    y = np.clip(y / 10000.0, 0, None) ** m1
    return ((c1 + c2 * y) / (1 + c3 * y)) ** m2


def itp(rgb2020_nits):
    lms = rgb2020_nits @ LMS.T
    l, m, s = [pq(lms[:, k]) for k in range(3)]
    i = 0.5 * l + 0.5 * m
    ct = (6610 * l - 13613 * m + 7003 * s) / 4096
    cp = (17933 * l - 17390 * m - 543 * s) / 4096
    return np.stack([i, 0.5 * ct, cp], axis=1)  # I, T, P (BT.2124)


def de(a, b):
    return 720.0 * np.sqrt(((a - b) ** 2).sum(axis=1))


def chroma(x):
    return np.hypot(x[:, 1], x[:, 2])


def hue(x):
    return np.degrees(np.arctan2(x[:, 2], x[:, 1]))


def dhue(a, b):
    d = hue(a) - hue(b)
    return (d + 180) % 360 - 180


def pc(v, ps=(5, 50, 95)):
    if v.size == 0:
        return 'n/a'
    return ' / '.join(f'{np.percentile(v, p):.3g}' for p in ps)


def load(name):
    idx = np.fromfile(D + name + '.idx', dtype=np.uint32)
    rec = np.fromfile(D + name + '.rec', dtype=np.float32).reshape(-1, 21).astype(np.float64)
    meta = json.load(open(D + name + '.json'))
    return idx, rec, meta


def controls(ref):
    """The metric given inputs whose answer is known."""
    lum = ref @ np.array([0.2627, 0.6780, 0.0593])
    grey = np.repeat(lum[:, None], 3, axis=1)
    out = {}
    r = itp(ref)
    out['self'] = de(r, r)
    sat = np.clip(grey + 1.3 * (ref - grey), 0, None)
    out['chroma x1.3 (linear)'] = (sat, None)
    white = grey + 0.7 * (ref - grey)
    out['30 % toward grey'] = (white, None)
    lines = [f"  self: dE p50/p99 {np.percentile(out['self'], 50):.3g} / {np.percentile(out['self'], 99):.3g}"]
    for k in ('chroma x1.3 (linear)', '30 % toward grey'):
        x = itp(out[k][0])
        ok = chroma(r) > 0.01
        lines.append(f'  {k}: chroma ratio p5/50/95 {pc(chroma(x)[ok] / chroma(r)[ok])}; '
                     f'|hue turn| p50/95 {pc(np.abs(dhue(x, r))[ok], (50, 95))} deg; dE p50 {np.percentile(de(x, r), 50):.3g}')
    # A hue turn of 10 degrees in the T-P plane must read 10.
    t = np.radians(10.0)
    rot = r.copy()
    rot[:, 1] = r[:, 1] * np.cos(t) - r[:, 2] * np.sin(t)
    rot[:, 2] = r[:, 1] * np.sin(t) + r[:, 2] * np.cos(t)
    ok = chroma(r) > 0.01
    lines.append(f'  hue +10 deg in T-P: hue turn p5/50/95 {pc(dhue(rot, r)[ok])}')
    return '\n'.join(lines)


GAIN = None


def compare(lp, lo, ref, label, mask):
    a, b, r = itp(lp[mask]), itp(lo[mask]), itp(ref[mask])
    dp, do = de(a, r), de(b, r)
    dg = de(itp(GAIN[mask]), r) if GAIN is not None else np.zeros(0)
    ok = chroma(r) > 0.005
    cp_, co_ = chroma(a)[ok] / chroma(r)[ok], chroma(b)[ok] / chroma(r)[ok]
    hp, ho = np.abs(dhue(a, r))[ok], np.abs(dhue(b, r))[ok]
    nearer = np.mean(do < dp) if dp.size else float('nan')
    return (f'  vs {label} (n={mask.sum()}): dE p50/p95/p99 pass {pc(dp, (50, 95, 99))} | odd {pc(do, (50, 95, 99))}; '
            f'odd nearer on {100 * nearer:.1f} %; gain form dE p50/p95 {pc(dg, (50, 95))}\n'
            f'    chroma/ref p5/50/95 pass {pc(cp_)} | odd {pc(co_)}; |hue turn| p50/95 pass {pc(hp, (50, 95))} | odd {pc(ho, (50, 95))}')


def main():
    for name in sys.argv[1:]:
        idx, rec, meta = load(name)
        neg = (idx & 0x80000000) != 0
        placed, pre, lp, lo, ly, lm, lg = [rec[:, 3 * k:3 * k + 3] for k in range(7)]
        global GAIN
        GAIN = lg
        print(f'=== {name}: {meta}')
        print(f'records {len(idx)}, negative {neg.sum()} ({100 * meta["negative"] / meta["pixels"]:.2f} % of the frame)')
        ctl = ~neg
        print('metric controls on the in-gamut sample (refY as the input):')
        print(controls(ly[ctl][:2_000_000]))
        # In gamut: pass == odd; the per-channel curve's own offset from the
        # hue-keeping references (the look inside sRGB).
        vis = (ly @ np.array([0.2627, 0.6780, 0.0593])) > 0.5  # above 0.5 nit
        for ref, lab in ((ly, 'refY'), (lm, 'refM')):
            m = ctl & vis
            r, a = itp(ref[m]), itp(lp[m])
            ok = chroma(r) > 0.005
            print(f'  in gamut, today vs {lab} (n={m.sum()}): dE p50/p95 {pc(de(a, r), (50, 95))}; '
                  f'chroma/ref p5/50/95 {pc(chroma(a)[ok] / chroma(r)[ok])}; |hue| p50/95 {pc(np.abs(dhue(a, r))[ok], (50, 95))}')
        # The ground: negative pixels under 0.5 nit (noise in a dark ground).
        dark = neg & ~vis
        if dark.sum():
            ch = np.abs(lo[dark] - lp[dark]).max(axis=1)
            pb, ob = (lp[dark] == 0).all(axis=1), (lo[dark] == 0).all(axis=1)
            print(f'  ground (negative, under 0.5 nit, n={dark.sum()}): |light change| p50/p99/max nits '
                  f'{np.median(ch):.2g}/{np.percentile(ch, 99):.2g}/{ch.max():.2g}; black in today, not in odd: '
                  f'{(pb & ~ob).sum()}; black in odd, not in today: {(ob & ~pb).sum()}; '
                  f'odd light max over these {lo[dark].max():.3g} nits (today {lp[dark].max():.3g})')
        # Negative pixels, visible.
        m = neg & vis
        print('negative pixels, visible (refY over 0.5 nit):')
        print(compare(lp, lo, ly, 'refY', m))
        print(compare(lp, lo, lm, 'refM', m))
        # By light: which arm is nearer refY depends on the tone gain T(Y)/Y.
        # Also a look-matched reference: refY with its ITP chroma scaled by the
        # median chroma ratio today/refY of in-gamut pixels in the same band
        # (today's look applied to the hue-keeping colour).
        yl = ly @ np.array([0.2627, 0.6780, 0.0593])
        print('by refY light (nits): n; dE ITP p50 to refY pass/odd/gain; odd nearer than pass %; '
              'look gain s; dE p50 to look-matched pass/odd/gain; chroma/look p50 pass/odd/gain')
        for b0, b1 in ((0.5, 5), (5, 20), (20, 50), (50, 100), (100, 203), (203, 1e9)):
            band = (yl >= b0) & (yl < b1)
            mn, mc = neg & band, ctl & band
            if mn.sum() < 50 or mc.sum() < 50:
                print(f'  [{b0},{b1}) n={mn.sum()} (control {mc.sum()}): too few')
                continue
            rc, ac = itp(ly[mc]), itp(lp[mc])
            okc = chroma(rc) > 0.005
            s = np.median(chroma(ac)[okc] / chroma(rc)[okc])
            r, a, o, g = itp(ly[mn]), itp(lp[mn]), itp(lo[mn]), itp(lg[mn])
            look = r.copy()
            look[:, 1:] *= s
            ok = chroma(look) > 0.005
            print(f'  [{b0},{b1}) n={mn.sum()}: {np.median(de(a, r)):.2f}/{np.median(de(o, r)):.2f}/{np.median(de(g, r)):.2f}; '
                  f'{100 * np.mean(de(o, r) < de(a, r)):.0f} %; s {s:.3f}; '
                  f'{np.median(de(a, look)):.2f}/{np.median(de(o, look)):.2f}/{np.median(de(g, look)):.2f}; '
                  f'{np.median(chroma(a)[ok] / chroma(look)[ok]):.3f}/{np.median(chroma(o)[ok] / chroma(look)[ok]):.3f}/'
                  f'{np.median(chroma(g)[ok] / chroma(look)[ok]):.3f}')
        # Continuity across the gamut boundary: min/max channel ratio of pre.
        mx = pre.max(axis=1)
        q = np.where(mx > 0, pre.min(axis=1) / np.where(mx > 0, mx, 1), 0)
        print('continuity: chroma/refY p50 by min/max of pre (just inside vs just outside sRGB):')
        for lo_, hi_ in ((0.05, 0.10), (0.0, 0.05), (-0.05, 0.0), (-0.10, -0.05), (-0.3, -0.10), (-10, -0.3)):
            mm = vis & (q >= lo_) & (q < hi_)
            if mm.sum() < 50:
                continue
            r, a, b = itp(ly[mm]), itp(lp[mm]), itp(lo[mm])
            ok = chroma(r) > 0.005
            print(f'    [{lo_:+.2f},{hi_:+.2f}) n={mm.sum():>8}: pass {np.median(chroma(a)[ok] / chroma(r)[ok]):.3f} '
                  f'odd {np.median(chroma(b)[ok] / chroma(r)[ok]):.3f}; dE to refY p50 pass {np.median(de(a, r)):.2f} odd {np.median(de(b, r)):.2f}')
        # Bright negative pixels (glints): refY over 203 nits (reference white).
        yl = ly @ np.array([0.2627, 0.6780, 0.0593])
        for lo_, hi_, lab in ((50, 203, '50-203 nits'), (203, 1e9, 'over 203 nits (glints)')):
            g = neg & (yl >= lo_) & (yl < hi_)
            if g.sum() < 20:
                print(f'  {lab}: {g.sum()} pixels')
                continue
            print(f'  bright negative, {lab}:')
            print(compare(lp, lo, ly, 'refY', g))
            print(compare(lp, lo, lm, 'refM', g))
            # Ratios R:G:B (sRGB primaries, normalised to G) of the master,
            # pre, and the two arms brought back to BT.709 primaries.
            def ratio(x):
                x = np.asarray(x)
                return np.median(x / x[:, 1:2], axis=0)
            back = lambda L: L @ M2020_709.T
            print(f'    R:G:B median (G=1): master {np.round(ratio(placed[g]), 3)}, pre {np.round(ratio(pre[g]), 3)}, '
                  f'pass {np.round(ratio(back(lp[g])), 3)}, odd {np.round(ratio(back(lo[g])), 3)}, refY {np.round(ratio(back(ly[g])), 3)}')
            lum = lambda L: L @ np.array([0.2627, 0.6780, 0.0593])
            print(f'    light nits p50/p99: pass {pc(lum(lp[g]), (50, 99))} odd {pc(lum(lo[g]), (50, 99))} refY {pc(lum(ly[g]), (50, 99))}; '
                  f'peak-clamped channel: pass {np.mean(lp[g].max(axis=1) >= 999.9) * 100:.1f} % odd {np.mean(lo[g].max(axis=1) >= 999.9) * 100:.1f} %')
        print()


if __name__ == '__main__':
    main()
