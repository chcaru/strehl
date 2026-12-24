"""Is the floor ever worse than the DEFAULT on real faint texture?  Made stacks through the product's CPU fold (faint-fold.rs).

    python -B faint.py make <folder>            writes the stacks and list.txt
    python -B faint.py read <folder>            the table
    python -B faint.py numbers <folder>         the glint cases with other numbers for the floor
    python -B faint.py show <folder> <png>      one case, native and four times

41 planes, 512 x 512 px. A flat surface of light L is sharp in plane 20. Its texture: fine grain of contrast c (rms of the finest Laplacian band over the light, which is what the
floor looks at) and soft mottling, 4 px wide, of twice that. In plane 38 lies one other thing: dark hairs, bright hairs, or a glint. All blur as a disc of radius |p - own plane|.
The glint's disc has a rim and grain of 15 % of its light; `d` is its light at 10 px over L. Noise as fitted on the dump of a real stack: 0.202 light + 0.9.
Judged by the distance to the thing, outside its own blur in plane 20 (over 20 px), against the clean plane 20: E fine (band 0.7 to 4 px) and E coarse (2 to 12 px), each the error over
the texture's own rms: 0 is right, 1 is as bad as no texture. `beside` is 22 to 36 px away, `far` 60 to 110. A first set with the judged zone inside the glint's own blur was thrown
away: every arm failed in it."""
import pathlib
import sys

import numpy as np
from scipy.ndimage import convolve1d, gaussian_filter

N, S, P0, P1 = 41, 512, 20, 38
yy, xx = np.mgrid[:S, :S]
K = np.array([1, 4, 6, 4, 1]) / 16
HAIRS = [(0, 128), (0, 384)]                    # two upright hairs, 3 px wide
R = np.hypot(yy - S / 2, xx - S / 2)
KINDS = ('dark hair', 'bright hair', 'glint d 0.5', 'glint d 2')


def fine(v):
    g = convolve1d(convolve1d(v, K, 0), K, 1)[::2, ::2]
    u = np.zeros_like(v)
    u[::2, ::2] = g
    return v - convolve1d(convolve1d(u, 2 * K, 0), 2 * K, 1)


def disc(r):
    f = np.fft.fftfreq(S, 1 / S)
    d = 1 / (1 + np.exp(np.clip(4 * (np.hypot(f[:, None], f[None]) - max(r, .5)), -50, 50)))
    return np.fft.rfft2(d / d.sum())


BL = [disc(r) for r in range(N)]
blur = lambda v, r: v if r == 0 else np.fft.irfft2(np.fft.rfft2(v) * BL[r], s=(S, S))  # noqa: E731


def away(kind):
    return R if kind.startswith('glint') else np.minimum(np.abs(xx - 128), np.abs(xx - 384))


def cases():
    for kind in KINDS:
        for L in (200, 1000, 4000):
            for c in (.01, .02, .03, .04, .06, .10):
                yield kind, L, c


def stack(kind, L, c, seed):
    q = np.random.default_rng(seed)
    n = lambda s: gaussian_filter(q.standard_normal((S, S)), s, mode='wrap')  # noqa: E731
    t, m = n(.7), n(4)
    t = c * t / np.sqrt((fine(t)[8:-8, 8:-8] ** 2).mean()) + 2 * c * m / m.std()
    sur = L * (1 + t.clip(-.9))
    grain = n(1.5)
    grain /= grain.std()
    hair = np.exp(-.5 * (np.minimum(np.abs(xx - 128), np.abs(xx - 384)) / 1.2) ** 2) * (1 + .3 * grain.clip(-2, 2))
    out, clean = [], None
    for p in range(N):
        v, r = blur(sur, abs(p - P0)), abs(p - P1)
        if kind == 'dark hair':
            v = v * (1 - .7 * blur(hair, r).clip(0, 1.3))
        elif kind == 'bright hair':
            v = v + L * blur(hair, r)
        else:
            rr = max(r, 1.5)
            v = v + float(kind.split()[-1]) * L * (10 / rr) ** 2 / (1 + np.exp(np.clip(4 * (R - rr), -50, 50))) * (1 + .45 * np.exp(-.5 * ((R - rr + 1.2) / .8) ** 2) + .15 * grain)
        if p == P0:
            clean = v.copy()
        out.append(v + q.standard_normal((S, S)) * np.sqrt(.202 * v.clip(0) + .9))
    return np.float32(out), np.float32(clean)


if __name__ == '__main__':
    O = pathlib.Path(sys.argv[2])
    if sys.argv[1] == 'make':
        lines = []
        for i, k in enumerate(cases()):
            v, c = stack(*k, 11 + i)
            v.tofile(O / ('%03d.f32' % i))
            c.tofile(O / ('%03d.clean' % i))
            lines.append('%s %d %d %d 6\n' % ((O / ('%03d.f32' % i)).as_posix(), S, S, N))
        (O / 'list.txt').write_text(''.join(lines))
        sys.exit()
    bands = (lambda v: gaussian_filter(v, .7) - gaussian_filter(v, 4), lambda v: gaussian_filter(v, 2) - gaussian_filter(v, 12))
    if sys.argv[1] == 'numbers':
        ARM = ('default', 'rule', 'floor1', 'floor2', 'floor3', 'floor', 'floor6')
        print('E fine beside the glint, then E coarse: ' + ', '.join(ARM) + '   (floor is 4 and 8 %)')
        for i, k in enumerate(cases()):
            if not k[0].startswith('glint'):
                continue
            c, *a = (np.fromfile(O / ('%03d.%s' % (i, n)), np.float32).reshape(S, S) for n in ('clean', *('f32.' + n for n in ARM)))
            near = (R > 22) & (R < 36)
            print('%-12s %4d %.2f |' % k, ' | '.join(' '.join('%.2f' % np.sqrt(((b(v) - b(c))[near] ** 2).mean() / (b(c)[near] ** 2).mean()) for v in a) for b in bands))
        sys.exit()
    if sys.argv[1] == 'show':
        import cv2
        i = list(cases()).index(('glint d 2', 4000, .03))
        v = [np.fromfile(O / ('%03d.%s' % (i, n)), np.float32).reshape(S, S)[206:306, 206:306] for n in ('clean', 'f32.default', 'f32.rule', 'f32.floor')]
        g = [((np.clip((q / 4000 - .8) / .5, 0, 1)) * 255).astype(np.uint8) for q in v]
        cv2.imwrite(sys.argv[3], np.hstack([np.pad(cv2.resize(q, None, fx=4, fy=4, interpolation=cv2.INTER_NEAREST), ((0, 0), (0, 6)), constant_values=255) for q in g]))
        sys.exit()
    print('kind, light, contrast | beside: E fine default, rule, floor; E coarse; light off %% | far: E coarse')
    for i, k in enumerate(cases()):
        c, *a = (np.fromfile(O / ('%03d.%s' % (i, n)), np.float32).reshape(S, S) for n in ('clean', 'f32.default', 'f32.rule', 'f32.floor'))
        d = away(k[0])
        near, far = (d > 22) & (d < 36), (d > 60) & (d < 110)
        E = []
        for b, z in ((bands[0], near), (bands[1], near), (bands[1], far)):
            bc = b(c)
            E.append([np.sqrt(((b(v) - bc)[z] ** 2).mean() / (bc[z] ** 2).mean()) for v in a])
        li = [100 * (v[near].mean() / c[near].mean() - 1) for v in a]
        w = '  WORSE THAN THE DEFAULT' if max(E[0][2] - E[0][0], E[1][2] - E[1][0], E[2][2] - E[2][0]) > .05 else ''
        w += '  worse than the rule' if max(E[0][2] - E[0][1], E[1][2] - E[1][1], E[2][2] - E[2][1]) > .05 else ''
        w += '  better than the default' if min(E[0][2] - E[0][0], E[1][2] - E[1][0]) < -.05 else ''
        print('%-12s %4d %.2f | %.2f %.2f %.2f; %.2f %.2f %.2f; %+4.0f %+4.0f %+4.0f | %.2f %.2f %.2f%s' % (*k, *E[0], *E[1], *li, *E[2], w))
