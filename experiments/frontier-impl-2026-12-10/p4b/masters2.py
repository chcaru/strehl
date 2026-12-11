"""Lane p4b, bar 6: two linear masters compared in noise and in detail, flat tiles first.

  python masters2.py pair <reference master> <arm master> <out.json>       # the same stack, default against exact
  python masters2.py equal <1 s master> <3.2 s master> <out.json>          # the equal-time pair, one arm

Tiles of 256 px on a grid every 192 px, level 5 to 60 % of the reference's 99.9th percentile. Flat tiles: the 60
with the least fine-detail power over their level (ranked on the mean of the two masters); textured: the 60 with
the most. Ring power per
channel (R, G, B) of the mean-removed, Hann-windowed tile, rings 0.05-0.15 / 0.15-0.25 / 0.25-0.35 / 0.35-0.50
cycles/px.

`pair`. Noise (read first): each arm's flat-tile power, the arm over the reference, median over tiles. Detail by a
measure noise does not inflate: per arm and ring, the flat tiles' power fitted as a + b * level (shot and read noise),
and a textured tile's detail = its power less that fit at its level; reported as the arm's detail over the
reference's, median over the textured tiles whose reference detail is at least three times its noise. A rigid shift
between masters does not change a ring's power. How it can be fooled: structure on the flat tiles reads as noise in
both arms; a difference of sharpness is detail, whatever made it.

`equal`. The flat tiles of the first master, the same places in the second; each tile's relative noise power (ring
power over its level squared); the second over the first, median over tiles.
"""
import json
import sys

import numpy as np
import tifffile

RINGS = [(0.05, 0.15), (0.15, 0.25), (0.25, 0.35), (0.35, 0.50)]
T, STEP, NT = 256, 192, 60


def load(p):
    return tifffile.imread(p).astype(np.float32)[..., :3]


def tiles(ref, arm=None):
    """Flat and textured tiles, ranked on the mean of both masters when `arm`
    is given (a ranking on one arm alone favours tiles where that arm's noise
    or aliasing reads as detail)."""
    lum = ref.mean(2) if arm is None else 0.5 * (ref.mean(2) + arm.mean(2))
    h, w = lum.shape
    top = np.percentile(lum, 99.9)
    cand = []
    for y in range(64, h - T - 64, STEP):
        for x in range(64, w - T - 64, STEP):
            t = lum[y:y + T, x:x + T]
            lvl = float(t.mean())
            if not (0.05 * top <= lvl <= 0.6 * top):
                continue
            hp = t[1:-1, 1:-1] - 0.25 * (t[:-2, 1:-1] + t[2:, 1:-1] + t[1:-1, :-2] + t[1:-1, 2:])
            cand.append(((hp ** 2).mean() / lvl, y, x))
    cand.sort()
    return cand[:NT], cand[-NT:]


_f = np.fft.fftfreq(T)
_fr = np.hypot(_f[:, None], _f[None, :])
_hann = np.hanning(T)[:, None] * np.hanning(T)[None, :]
_masks = [(_fr >= lo) & (_fr < hi) for lo, hi in RINGS]


def power(img, y, x):
    """(3 channels, rings) power and (3,) levels of one tile."""
    out = np.zeros((3, len(RINGS)))
    lv = np.zeros(3)
    for c in range(3):
        t = img[y:y + T, x:x + T, c].astype(np.float64)
        lv[c] = t.mean()
        F = np.abs(np.fft.fft2((t - t.mean()) * _hann)) ** 2
        out[c] = [F[m].sum() for m in _masks]
    return out, lv


def cmd_pair(ref_p, arm_p, out_p):
    ref, arm = load(ref_p), load(arm_p)
    flat, tex = tiles(ref, arm)
    res = {'rings': RINGS}
    fp = {k: [] for k in ('ref', 'arm')}
    for _, y, x in flat:
        for k, img in (('ref', ref), ('arm', arm)):
            fp[k].append(power(img, y, x))
    noise_ratio = np.median(np.array([a[0] / r[0] for a, r in zip(fp['arm'], fp['ref'])]), 0)
    res['noise_arm_over_ref'] = {ch: noise_ratio[c].tolist() for c, ch in enumerate('RGB')}
    # noise model per arm: power = a + b level, per channel and ring
    fits = {}
    for k in ('ref', 'arm'):
        P = np.array([p[0] for p in fp[k]])          # (n, 3, rings)
        L = np.array([p[1] for p in fp[k]])          # (n, 3)
        fit = np.zeros((3, len(RINGS), 2))
        for c in range(3):
            A = np.stack([np.ones(len(L)), L[:, c]], 1)
            for r in range(len(RINGS)):
                fit[c, r] = np.linalg.lstsq(A, P[:, c, r], rcond=None)[0]
        fits[k] = fit
    det = {k: [] for k in ('ref', 'arm')}
    for _, y, x in tex:
        for k, img in (('ref', ref), ('arm', arm)):
            P, L = power(img, y, x)
            noise = fits[k][:, :, 0] + fits[k][:, :, 1] * L[:, None]
            det[k].append((P - noise, noise))
    ratio = np.full((3, len(RINGS)), np.nan)
    count = np.zeros((3, len(RINGS)), int)
    for c in range(3):
        for r in range(len(RINGS)):
            v = [a[0][c, r] / b[0][c, r] for a, b in zip(det['arm'], det['ref']) if b[0][c, r] > 3 * b[1][c, r]]
            count[c, r] = len(v)
            if v:
                ratio[c, r] = float(np.median(v))
    res['detail_arm_over_ref'] = {ch: ratio[c].tolist() for c, ch in enumerate('RGB')}
    res['detail_tiles'] = {ch: count[c].tolist() for c, ch in enumerate('RGB')}
    print('flat tiles (%d), noise power arm over reference, median, rings %s' % (len(flat), RINGS))
    for c, ch in enumerate('RGB'):
        print('   %s  %s' % (ch, ' / '.join('%.3f' % v for v in noise_ratio[c])))
    print('textured tiles (%d), detail (power less the noise fit) arm over reference, median [tiles used]' % len(tex))
    for c, ch in enumerate('RGB'):
        print('   %s  %s' % (ch, ' / '.join('%.3f [%d]' % (ratio[c, r], count[c, r]) for r in range(len(RINGS)))))
    json.dump(res, open(out_p, 'w'), indent=1)


def cmd_equal(a_p, b_p, out_p):
    a, b = load(a_p), load(b_p)
    flat, _ = tiles(a)
    rel = []
    lv = []
    for _, y, x in flat:
        pa, la = power(a, y, x)
        pb, lb = power(b, y, x)
        rel.append((pb / lb[:, None] ** 2) / (pa / la[:, None] ** 2))
        lv.append(lb / la)
    rel = np.median(np.array(rel), 0)
    lv = np.median(np.array(lv), 0)
    print('flat tiles (%d): relative noise power, second over first, median, rings %s; level ratio %s' % (
        len(flat), RINGS, ' / '.join('%.3f' % v for v in lv)))
    for c, ch in enumerate('RGB'):
        print('   %s  %s' % (ch, ' / '.join('%.3f' % v for v in rel[c])))
    json.dump({'rings': RINGS, 'relative_noise_second_over_first': {ch: rel[c].tolist() for c, ch in enumerate('RGB')},
               'level_second_over_first': lv.tolist()}, open(out_p, 'w'), indent=1)


if __name__ == '__main__':
    {'pair': cmd_pair, 'equal': cmd_equal}[sys.argv[1]](*sys.argv[2:5])
