"""On which side of a glint do the odd px lie, by colour? A true colour has no side; a colour displaced by the lens or by a moved frame has one.
    python -B sides.py <subject> linear|final|control
Px with D >= 8 beside light (whole.py); the side is the direction from the px to the light's centre within 6 px (light over the middle of the 13 x 13).
Counted by hue of the px less its 9 x 9 middle: red, yellow, green, blue, violet. Printed: px whose light lies right, left, below, above (90 degrees each).
control: the linear master mirrored left to right, so that right and left must change places."""
import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parents[1] / 'scripts'))
import mat
from whole import *

HUES = ('red', 'yellow', 'green', 'blue', 'violet')


def hue(a, b):
    """red -25..60, yellow 60..120, green 120..215, blue 215..285, violet 285..335 degrees."""
    h = np.degrees(np.arctan2(b, a)) % 360
    return np.where((h < 60) | (h >= 335), 0, np.where(h < 120, 1, np.where(h < 215, 2, np.where(h < 285, 3, 4))))


def gather(s, what):
    pic = 'linear' if what == 'control' else what
    x0, y0, x1, y1 = area(s, pic)
    out = []
    for y in range(y0, y1, 1000):
        a, b = max(y - 30, y0), min(y + 1030, y1)
        p = picture(s, pic, x0, a, x1 - x0, b - a)
        if what == 'control':
            p = p[:, ::-1]
        D, L = odd(p)
        on = (D >= TD) & (L >= TL) & near_light(p)
        on[:y - a] = on[y - a + 1000:] = False
        on[:8] = on[-8:] = on[:, :8] = on[:, -8:] = False
        i, j = np.nonzero(on)
        if not len(i):
            continue
        t = light(DEC[p]).astype('f4')
        n = np.mgrid[-6:7, -6:7]
        w = t[i[:, None, None] + n[0], j[:, None, None] + n[1]]
        w = np.clip(w - np.median(w, (1, 2))[:, None, None], 0, None)
        T = np.maximum(w.sum((1, 2)), 1e-6)
        dx, dy = (w * n[1]).sum((1, 2)) / T, (w * n[0]).sum((1, 2)) / T
        v = lab(DEC[p[i[:, None, None] + n[0][2:11, 2:11], j[:, None, None] + n[1][2:11, 2:11]]])[..., 1:]
        c = v[:, 4, 4] - np.median(v.reshape(len(i), -1, 2), 1)
        out.append(np.stack([j + x0, i + a, D[i, j], hue(*c.T), dx, dy, *c.T], 1).astype('f4'))
    return np.concatenate(out)


if __name__ == '__main__':
    mat.guard(1.8)
    s, what = sys.argv[1:3]
    A = gather(s, what)
    np.save(OUT / f'sides-{s}-{what}.npy', A)
    print(s, what, len(A), 'px')
    far = np.hypot(A[:, 4], A[:, 5]) >= .7
    for h, name in enumerate(HUES):
        q = A[far & (A[:, 3] == h)]
        d = np.degrees(np.arctan2(q[:, 5], q[:, 4]))
        r = [(abs(d) < 45).sum(), (abs(d) > 135).sum(), ((d >= 45) & (d <= 135)).sum(), ((d <= -45) & (d >= -135)).sum()]
        print('  %-7s %6d px: the light lies right of it %5d, left %5d, below %5d, above %5d | mean direction x %+.2f y %+.2f' % (name, len(q), *r, np.cos(np.radians(d)).mean(), np.sin(np.radians(d)).mean()))
