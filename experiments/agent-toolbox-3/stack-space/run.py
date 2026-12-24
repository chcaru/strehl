"""Runs weave programs over a whole subject and keeps each result as half-size linear float (render/<subject>-<name>.npy).

    python -B run.py SUBJECT BATCH          BATCH names a function below
"""
import json
import sys

import cv2
import numpy as np

import ask
import look
import refocus as R
import weave as W

ROOT = W.ROOT
FRONT = {}                                          # +1 where plane 0 is the nearest; the owner's captures start at the back


def ground(subject):
    """Depth over the whole frame, how sure, and where the animal is."""
    s1, c1, s2, c2, fl = ask.surfaces(subject)
    L = np.load(ROOT / subject / 'light.npy', mmap_mode='r')
    lit = np.median(np.asarray(L[::8, ..., 1], np.float32), 0)
    sure = np.clip((c1 - 2 * fl) / .04, 0, 1) * (c1 > .02)
    D = ask.fill(s1, sure ** 2 + 1e-6)
    return D, sure, lit, (s1, c1, s2, c2, fl)


full = lambda f: cv2.resize(np.asarray(f, np.float32), (4752, 3168), interpolation=cv2.INTER_LINEAR)      # noqa: E731


def keep(subject, out):
    d = ROOT / 'render'
    d.mkdir(exist_ok=True)
    for k, v in out.items():
        np.save(d / ('%s-%s.npy' % (subject, k)), v.astype(np.float32))


def law(subject):
    return json.load(open(ROOT / subject / 'lens.json'))['radius_px_a_plane']


def plain(subject):
    """The all-sharp picture by the prototype's own fold: the before arm that differs from the others in the program only."""
    keep(subject, W.weave(W.Stack(subject), {'fold': W.fold()}, say=True))


def wishes(subject, spec):
    """spec: json {name: [focus, keep, strength]}; every wish is one program of one pass, beside the plain fold."""
    D, sure, lit, _ = ground(subject)
    k, f = law(subject), W.Fields()
    P = {'fold': W.fold()}
    for name, a in json.loads(spec).items():
        S = R.surface(D, R.falloff(*a), k, front=FRONT.get(subject, -1), n=len(np.load(ROOT / subject / 'light.npy', mmap_mode='r')))
        f.add(name, full(S))
        f.add(name + '-t', full(np.clip(np.abs(S - D) * .12, 1.2, 6)))          # the deeper the blur, the more planes may share it
        P[name] = (lambda nm: lambda q, z, F: np.exp(-.5 * ((z - F(nm, q)) / F(nm + '-t', q)) ** 2) + 1e-20)(name)
    out = W.weave(W.Stack(subject), P, f, say=True)
    for name in json.loads(spec):                              # where the wish is sharpness, the product's own choice stands
        a = f(name + '-t', 0)[..., None]
        a = np.clip((2.4 - a) / .8, 0, 1)
        out[name] += (out['fold'] - out[name]) * a
    keep(subject, out)


def rack(subject, *foci):
    """One reading, many photographs: the focus travels through the animal. Quarter size."""
    D, sure, lit, _ = ground(subject)
    k, f, st, out = law(subject), W.Fields(), W.Stack(subject, small=2), {}
    q = lambda v: cv2.resize(np.asarray(v, np.float32), (2376, 1584), interpolation=cv2.INTER_LINEAR)      # noqa: E731
    P = {'rfold': W.fold()}
    for a in foci:
        n = 'r' + a
        S = R.surface(D, R.falloff(float(a), 5, 1.0), k, front=FRONT.get(subject, -1), n=st.n)
        f.add(n, q(S)), f.add(n + 't', q(np.clip(np.abs(S - D) * .12, 1.2, 6)))
        P[n] = (lambda nm: lambda j, z, F: np.exp(-.5 * ((z - F(nm, j)) / F(nm + 't', j)) ** 2) + 1e-20)(n)
    f.add('D', q(D))
    for away in (-45, 30):                        # sharp skin, light from planes far out of focus
        P['glow%d' % away] = (lambda w: lambda j, z, F: (W.near('D', 6, W.fold())(j, z, F) + 1e-27) if j < 3 else
                              np.exp(-.5 * ((z - np.clip(F('D', j) + w, 3, st.n - 4)) / 3) ** 2) + 1e-20)(away)
    r = W.weave(st, P, f, say=True)
    for a in foci:
        t = f('r' + a + 't', 0)[..., None]
        r['r' + a] += (r['rfold'] - r['r' + a]) * np.clip((2.4 - t) / .8, 0, 1)
    keep(subject, r)


def close(subject, scale='-8e-4', reach='5'):
    """Bend and weave together: the point of view moves further than the lens was wide. The fold alone then smears what is out of
    focus, so each place is held near its own surface, which is first found again in the new view (nearest surface wins)."""
    D, sure, lit, _ = ground(subject)
    kap, z0 = float(scale), 99.0
    n = W.Stack(subject).n
    yy, xx = np.mgrid[0:792, 0:1188].astype(np.float32)
    cx, cy, f4 = 593.5, 395.5, np.float32
    new, seen = np.full((792, 1188), np.nan, np.float32), np.zeros((792, 1188), np.float32)
    good = (sure > .5).astype(np.float32)
    for z in np.arange(n - 1, -1, -1.0):
        s = 1 + kap * (z - z0)
        d = cv2.remap(D, f4((xx - cx) * s + cx), f4((yy - cy) * s + cy), cv2.INTER_NEAREST, borderMode=cv2.BORDER_REPLICATE)
        g = cv2.remap(good, f4((xx - cx) * s + cx), f4((yy - cy) * s + cy), cv2.INTER_NEAREST)
        hit = np.isnan(new) & (np.abs(d - z) < 1.2) & (g > .5)
        new[hit], seen[hit] = d[hit], 1
    N = ask.fill(np.nan_to_num(new), seen + 1e-6)
    st = W.Stack(subject, small=2)
    q = lambda v: cv2.resize(np.asarray(v, np.float32), (2376, 1584), interpolation=cv2.INTER_LINEAR)      # noqa: E731
    f, plane0 = W.Fields(D=q(N)), st.plane
    c = np.array([1187.5, 791.5])

    def bent(z):
        s = 1 + kap * (z - z0)
        return cv2.warpAffine(plane0(z), np.array([[s, 0, c[0] * (1 - s)], [0, s, c[1] * (1 - s)]]), (2376, 1584), flags=cv2.INTER_CUBIC | cv2.WARP_INVERSE_MAP)
    st.plane = bent
    r = W.weave(st, {'bent': W.fold(), 'held': W.near('D', float(reach), W.fold())}, f, say=True)
    m = q(cv2.GaussianBlur(cv2.dilate(seen, np.ones((3, 3))), (0, 0), 1.0))[..., None]
    r['held'] = r['held'] * m
    keep(subject, r)


def skin(subject, reach=14., small=1):
    """One dial from matte to jewel: near the surface, let the planes with the least light (or the most) have the say.
    The mirror light of a glint is spread wide a few planes away, the skin under it is not: less light is less glare."""
    D, sure, lit, _ = ground(subject)
    st = W.Stack(subject, small=int(small))
    f = W.Fields(D=cv2.resize(D, (4752 // st.small, 3168 // st.small), interpolation=cv2.INTER_LINEAR))
    reach = float(reach)

    def dial(p, sharp, wide):
        def g(k, z, F):
            t = np.exp(-.5 * ((z - F('D', k)) / reach) ** 2)
            e = np.exp(np.clip(sharp * .7 ** k * np.log(np.maximum(F.ev(k) - 2, 1e-4) / 64), -40, 40))
            L = F.light(k)
            for _ in range(wide):                                # judged over a wider place than it is used in, or edges ring
                L = W.smooth(cv2.dilate(L, np.ones((3, 3))) if p < 0 else L)
            return t * e * (np.maximum(L + 30, 5) / 300) ** p + 1e-27
        return g
    n = '' if st.small == 1 else 'q'
    keep(subject, W.weave(st, {n + 'fold': W.fold(), n + 'matte': dial(-3, 2., 2), n + 'satin': dial(-1.5, 4., 2), n + 'jewel': dial(4, 2., 0)}, f, say=True))


if __name__ == '__main__':
    cv2.setNumThreads(4)
    globals()[sys.argv[2]](sys.argv[1], *sys.argv[3:])
