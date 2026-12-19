"""qf-fusion: per colour, where the input-range clamp acts in a box of a finish dump.

    python -I clampstate.py <dump dir> <call> <x y w h master px> <out.png>

For each of red, green, blue (camera-native, full resolution from the site planes): the share of the box's pixels
whose reconstruction fell under the frames' minimum (pinned at lo), over their maximum (pinned at hi), or stayed
inside; the reconstruction's excursion beyond the hull in units of the hull's width; and how often the three
colours disagree (one pinned, another not). The PNG: per colour, the state (black inside, grey at lo, white at
hi), then the post-clamp camera RGB with a fixed white balance (1.9, 1, 1.6) through x^(1/2.2) at a fixed scale.
"""
import sys

import numpy as np

sys.path.insert(0, __file__.rsplit('\\', 1)[0].rsplit('/', 1)[0])
from finishdump import load, mosaic  # noqa: E402

W = 15871.0


def main():
    d, call = sys.argv[1], int(sys.argv[2])
    x, y, w, h = (int(v) for v in sys.argv[3:7])
    out = sys.argv[7]
    m, a = load(d, call)
    x0, y0 = m['roi'][0] * 2, m['roi'][1] * 2
    s = (slice(y - y0, y - y0 + h), slice(x - x0, x - x0 + w))
    img = {k: {c: mosaic(a[k], c)[s] for c in 'rgb'} for k in ('pre', 'post', 'lo', 'hi')}
    tol = 1e-3 * W
    states = {}
    print('%s call %d box (%d,%d %dx%d)' % (d, call, x, y, w, h))
    for c in 'rgb':
        pre, lo, hi = img['pre'][c], img['lo'][c], img['hi'][c]
        under, over = pre < lo - tol, pre > hi + tol
        span = np.maximum(hi - lo, tol)
        exc = np.where(under, (lo - pre) / span, np.where(over, (pre - hi) / span, 0.0))
        states[c] = np.where(under, 1, np.where(over, 2, 0))
        print('  %s: pinned at lo %.3f, at hi %.3f, inside %.3f; excursion beyond the hull / hull width: p50 %.2f '
              'p90 %.2f max %.1f (over clamped px); hull width / white p50 %.3f; post / white max %.2f' % (
                  c, under.mean(), over.mean(), 1 - under.mean() - over.mean(),
                  np.median(exc[under | over]) if (under | over).any() else 0,
                  np.percentile(exc[under | over], 90) if (under | over).any() else 0,
                  exc.max(), np.median(span) / W, img['post'][c].max() / W))
    st = np.stack([states[c] for c in 'rgb'])
    clamped = st > 0
    disagree = clamped.any(0) & ~clamped.all(0)
    print('  colours disagree (some pinned, some not): %.3f of px; all three pinned %.3f; none %.3f' % (
        disagree.mean(), clamped.all(0).mean(), (~clamped.any(0)).mean()))
    if out != '-':
        from PIL import Image
        z = 4
        pans = [np.choose(states[c], [0, 128, 255]).astype(np.uint8) for c in 'rgb']
        pans = [np.stack([p] * 3, -1) for p in pans]
        rgb = np.stack([img['post'][c] for c in 'rgb'], -1) / W * np.array([1.9, 1.0, 1.6])
        top = max(np.percentile(rgb, 99.5), 1e-6)
        rgbv = (np.clip(rgb / top, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8)
        pans.append(rgbv)
        sep = np.full((h, 2, 3), 255, np.uint8)
        row = np.concatenate(sum([[p, sep] for p in pans], [])[:-1], 1)
        Image.fromarray(row.repeat(z, 0).repeat(z, 1)).save(out)
        print('  wrote', out, '(post RGB scaled to its p99.5 = %.2f white)' % (top))


if __name__ == '__main__':
    main()
