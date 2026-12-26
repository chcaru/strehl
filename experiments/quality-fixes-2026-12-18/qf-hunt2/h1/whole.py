"""D over a whole picture, in strips; and for a chosen picture, D where its own master is not odd.
    python -B whole.py <subject> linear|final"""
import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
import sys

sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parents[1] / 'scripts'))
import mat
from false import *

GAIN = {'beetle': .165, 'scarab': .76, 'dragonfly': 1., 'second': .5}      # the middle of as developed over the master; the second: 1.6 the chosen picture


def picture(s, what, x, y, w, h):
    """What is shown there, 8 bit, at master px."""
    if what == 'linear':
        return mat.show(mat.linear(s, x, y, w, h) * GAIN[s])
    dx, dy = mat.frame(s)
    return (mat.final(s, x - dx, y - dy, w, h) >> 8).astype(np.uint8)


def area(s, what):
    if what == 'linear':
        return 0, 0, 6336, 9504
    dx, dy = mat.frame(s)
    h, w = mat.final_shape(s)
    return max(dx, 0), max(dy, 0), min(dx + w, 6336), min(dy + h, 9504)


def strips(s, what):
    x0, y0, x1, y1 = area(s, what)
    out, lit, odd_px, new = [], 0, 0, 0
    for y in range(y0, y1, 1000):
        a, b = max(y - 30, y0), min(y + 1030, y1)
        p = picture(s, what, x0, a, x1 - x0, b - a)
        D, L = odd(p)
        on = (D >= TD) & (L >= TL) & near_light(p)
        lit += (L[y - a:y - a + 1000] >= TL).sum()
        odd_px += on[y - a:y - a + 1000].sum()
        if what == 'final':
            m = picture(s, 'linear', x0, a, x1 - x0, b - a)
            d, _ = odd(m)
            on &= cv2.dilate(d, np.ones((5, 5))) <= D / 2
        new += on[y - a:y - a + 1000].sum()
        out += [(q[0], q[1] + x0, q[2] + a, *q[3:]) for q in places(on, D * on) if y <= q[2] + a < y + 1000]
    print(s, what, 'px shown at L 0.25 or more %d, odd beside light %d, of these counted %d, places %d' % (lit, odd_px, new, len(out)), flush=True)
    out = sorted(out, reverse=True)
    np.save(OUT / f'whole-{s}-{what}.npy', np.array(out))
    return out


if __name__ == '__main__':
    mat.guard(1.6)
    s, what = sys.argv[1:3]
    out = strips(s, what)
    for q in out[:20]:
        print('%.0f  %d,%d  %d px, narrow %d' % q)
