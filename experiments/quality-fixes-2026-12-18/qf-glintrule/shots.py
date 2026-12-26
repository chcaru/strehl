"""Single sharp shots to hold the arms against, each through the same restoration without a glint layer. Upright cuts.
    python -B shots.py glints              the beetle's glints by round 3's rule (its shots.py), and each one's sharp shot
    python -B shots.py places <file.json>  {subject: [[x, y, plane or null], ...]}: a cut of 151 px round each; without a plane, the one with the most fine structure in green within 12 px (the glint reviewer's rule)
The scarab's 311 glints and the dragonfly's 1,087 have theirs from round 3."""
import cv2

from fin import *
from mine import guard

b3 = lambda g: cv2.blur(np.ascontiguousarray(g), (3, 3))


def green(name, v):
    _, _, w, h = head(name)['rect']
    out = np.empty((2 * h, 2 * w), '<f4')
    for p, (dx, dy, c) in zip(v, head(name)['sites']):
        if c == 1:
            out[dy::2, dx::2] = p
    return out


def find(name):
    """Round 3's rule: the brightest 3 x 3 px of each 64 px cell over all planes, over 8 times the lit middle, nothing brighter within 8 px."""
    _, _, W, H = (2 * v for v in head(name)['rect'])
    today = green(name, np.fromfile(KEPT[name] / 'whole.f32', '<f4').reshape(12, H // 2, W // 2))
    lit, e = np.median(today[today > 40]), 200
    top, at = np.zeros((H, W), 'f4'), np.zeros((H, W), 'i2')
    for q, v in planes(name):
        m = b3(green(name, v))
        k = m > top
        top[k], at[k] = m[k], q
    P = []
    for i in range(e, H - e - 63, 64):
        for j in range(e, W - e - 63, 64):
            a, b = np.unravel_index(top[i:i + 64, j:j + 64].argmax(), (64, 64))
            a, b = a + i, b + j
            if top[a, b] > 8 * lit and top[a, b] >= top[a - 8:a + 9, b - 8:b + 9].max():
                P.append((a, b, at[a, b]))
    print(name, 'lit middle %.0f DN, %d glints on %d planes' % (lit, len(P), len({p[2] for p in P})), flush=True)
    return np.array(P)


def restored(name, wanted, take):
    """Every wanted plane finished; take(plane, lying array)."""
    left = sorted(wanted)
    while left:
        with render.held('shots-' + name, 14):
            some = left[:12]
            for q, v in planes(name, only=set(some)):
                a, _ = finish(name, KEPT[name], OFF, light=v, tag='shot')
                take(q, a)
            left = left[12:]
        print(name, len(left), 'planes left', flush=True)


def place_file(name, x, y):
    return OUT / name / 'cuts' / ('%d-%d.npz' % (x, y))


def places(want):
    for name, some in want.items():
        (OUT / name / 'cuts').mkdir(exist_ok=True)
        some = [p for p in some if not place_file(name, *p[:2]).exists()]
        free = [p for p in some if p[2] is None]
        if free:
            best = {tuple(p[:2]): (-1, None) for p in free}
            for q, v in planes(name):
                g = green(name, v)
                for x, y, _ in free:
                    i, j = where(name, x, y)
                    c = np.sqrt(np.maximum(g[max(i - 12, 0):i + 12, max(j - 12, 0):j + 12], 0) + 25)
                    s = np.abs(np.diff(c, 2, 0)).mean() + np.abs(np.diff(c, 2, 1)).mean()
                    if s > best[x, y][0]:
                        best[x, y] = s, q
            for p in free:
                p[2] = best[p[0], p[1]][1]
        by = {}
        for x, y, q in some:
            by.setdefault(q, []).append((x, y))

        def take(q, a):
            a = np.pad(up(a), ((75, 75), (75, 75), (0, 0)))
            X, Y = corner(name)
            for x, y in by[q]:
                np.savez(place_file(name, x, y), plane=q, cut=a[y - Y:y - Y + 151, x - X:x - X + 151])
        restored(name, by, take)
        print(name, {p: qs for p, qs in ((tuple(p[:2]), p[2]) for p in some)}, flush=True)


if __name__ == '__main__':
    guard(6)
    if sys.argv[1] == 'glints':
        name = 'beetle'
        P = find(name)
        cuts = np.zeros((len(P), 96, 96, 3), 'f4')

        def take(q, a):
            for k in np.flatnonzero(P[:, 2] == q):
                i, j, _ = P[k]
                cuts[k] = a[i - 48:i + 48, j - 48:j + 48]
        restored(name, set(P[:, 2].tolist()), take)
        np.savez(OUT / name / 'glints.npz', P=P, cuts=cuts)
    else:
        places(json.loads(pathlib.Path(sys.argv[2]).read_text()))
