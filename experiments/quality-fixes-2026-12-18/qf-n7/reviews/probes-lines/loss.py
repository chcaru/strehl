"""Made arrays only. Does a plane far off 'hold' a thing cut from another far plane, and does the sharp pair, only blurred, hold it too? The rule of line 1.1: box grown by 3 px, calm light of 6 px off, shifts of 1 px."""
import sys
sys.path.insert(0, r'C:\strehl-scratch\impl\root')
import memguard
memguard.limit(2.5)
import numpy as np
import cv2
rng = np.random.default_rng(5)
b = lambda v, s: cv2.GaussianBlur(np.float32(v), (0, 0), s)
calm = lambda v: v - b(v, 6)
H = 160


def disc(r, x, y):
    i, j = np.indices((H, H))
    return np.float32(np.clip(r + .5 - np.hypot(i - y, j - x), 0, 1))


def held(e, E, box):
    best = (-1, 0)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            v = np.roll(e, (dy, dx), (0, 1))[box].ravel(); u = E[box].ravel()
            v, u = v - v.mean(), u - u.mean()
            l = float((v * u).sum() / np.sqrt((v * v).sum() * (u * u).sum() + 1e-12)); best = max(best, (l, float((v * u).sum() / (u * u).sum())))
    return best


for kind in ('skin alone', 'skin and a light of the far depth, 15 steps', 'the same, 40 steps'):
    other, blurred, ok, okb, okh = [], [], 0, 0, 0
    for n in range(60):
        skin = b(rng.normal(size=(H, H)), .8) + 2 * b(rng.normal(size=(H, H)), 2.)
        skin *= 12 / skin.std()
        step = 0 if kind == 'skin alone' else 15 if '15' in kind else 40
        noise = lambda: b(rng.normal(size=(H, H)), .5) * 5
        ex, ey = rng.uniform(70, 90, 2)
        far = lambda r: b(skin, r / 2) + step * disc(r, ex + r * .8, ey) + noise()          # a rim of the disc runs through the box
        near = skin + noise()
        E = calm((far(20) - near)); box = np.s_[80 - 10:80 + 11, 80 - 13:80 + 14]
        l, h = held(calm(far(32) - near), E, box); other.append(l); ok += l >= .7 and h >= .5
        bs = [held(calm(b(near, s) - near), E, box) for s in (1, 2, 4, 8)]
        l, h = max(bs); blurred.append(l); okb += l >= .7 and h >= .5
    print(f'{kind:45s} a plane 12 further off: likeness {np.median(other):.2f}, held {ok} of 60 | the sharp pair only blurred: {np.median(blurred):.2f}, held {okb} of 60')

print('\nTHE REST: what the best sum of the pair blurred by 1, 2, 4 and 8 px explains is taken off, from E and from each e')


def rest(v, basis):
    A = np.stack([q.ravel() for q in basis], 1)
    return (v.ravel() - A @ np.linalg.lstsq(A, v.ravel(), rcond=None)[0]).reshape(v.shape)


for step in (0, 15, 25, 40):
    for half in (1., .5):
        own, off, size, kept = [], [], [], []
        for n in range(60):
            skin = b(rng.normal(size=(H, H)), .8) + 2 * b(rng.normal(size=(H, H)), 2.)
            skin *= 12 / skin.std()
            noise = lambda: b(rng.normal(size=(H, H)), .5) * 5
            ex, ey = rng.uniform(70, 90, 2)
            far = lambda r: b(skin, r / 2) + step * disc(r, ex + r * .8, ey) + noise()
            near = skin + noise() * .7
            box = np.s_[80 - 10:80 + 11, 80 - 13:80 + 14]
            basis = [calm(b(near, s) - near)[box] for s in (1, 2, 4, 8)]
            one, two = far(20), far(20.5)
            E = rest(half * calm((one + two) / 2 - near)[box], basis)
            size.append(np.abs(b(E, 1)).max())
            out = []
            for v in (one, far(20), far(32), far(8)):
                e = rest(calm(v - near)[box], basis)
                l = float((e * E).sum() / np.sqrt((e * e).sum() * (E * E).sum())); out.append((l, float((e * E).sum() / (E * E).sum())))
            own.append(out[0][0]); kept.append(out[1][0]); off.append(max(out[2][0], out[3][0]))
        q = lambda v: f'{np.median(v):.2f} ({np.mean(np.array(v) >= .7) * 60:.0f} of 60 at .7)'
        print(f'light {step:2d} steps, height {half}: the rest stands at {np.median(size):4.1f} steps | the plane it was cut from {q(own)} | the same depth, other grain {q(kept)} | planes 12 off {q(off)}')
