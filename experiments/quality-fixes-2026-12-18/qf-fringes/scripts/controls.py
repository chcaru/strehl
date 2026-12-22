"""qf-fringes stage 1: the measure's failing inputs, on real green tiles of a master. python -I controls.py <master>"""
import sys; sys.path.insert(0, __file__.rsplit('\\', 1)[0].rsplit('/', 1)[0])
import cv2, numpy as np, fr
a = fr.master(sys.argv[1]); g = np.maximum(fr.cam(a[512:6336 - 512])[..., 1], 0); T = fr.T; rng = np.random.default_rng(7)
P = []
for y in range(64, g.shape[0] - T - 64, 192):
    for x in range(64, g.shape[1] - T - 64, 192): P.append((fr.band(g[y:y + T, x:x + T]).std(), y, x))
P.sort(reverse=True); P = [P[i] for i in rng.permutation(len(P) // 6)[:120]]


def cut(y, x, dx=0., dy=0., sig=0.):
    s = g[y - 32:y + T + 32, x - 32:x + T + 32].astype(np.float32)
    if dx or dy: s = np.fft.irfft2(np.fft.rfft2(s) * np.exp(-2j * np.pi * (np.fft.rfftfreq(320)[None] * dx + np.fft.fftfreq(320)[:, None] * dy)), s.shape).astype(np.float32)
    if sig: s = cv2.GaussianBlur(s, (0, 0), sig)
    return s


def b(s): return fr.band(s)[32:-32, 32:-32]


def noise(s, k): return np.maximum(s, 0) + rng.standard_normal(s.shape).astype(np.float32) * k * np.sqrt(np.maximum(s, 0) * s.mean())


def report(name, truth, make):
    R = [fr.tile(*make(y, x, i)) for i, (_, y, x) in enumerate(P)]; ok = np.array([r[2] for r in R]); d = np.array([r[0] for r in R]) - truth
    e = np.hypot(*d[ok].T) if ok.any() else np.array([np.nan])
    print('%-68s counts %3d of %d; mean read (%+.3f, %+.3f); error median %.3f, 90 %% %.3f px' % (name, ok.sum(), len(P), *(d[ok].mean(0) + truth if ok.any() else [np.nan] * 2), np.median(e), np.percentile(e, 90)))


z = np.array([0., 0.]); N = .05
G = lambda y, x: b(noise(cut(y, x), N))
report('no shift, own noise', z, lambda y, x, i: (G(y, x), b(noise(.4 * cut(y, x), N))))
report('0.3 px right', np.array([.3, 0]), lambda y, x, i: (G(y, x), b(noise(.4 * cut(y, x, .3), N))))
report('(-0.2, +0.3) px, red blurred by 1.2 px', np.array([-.2, .3]), lambda y, x, i: (G(y, x), b(noise(.4 * cut(y, x, -.2, .3, 1.2), N))))
report('no shift, red blurred by 2.5 px', z, lambda y, x, i: (G(y, x), b(noise(cut(y, x, sig=2.5), N))))


def other(i): _, y, x = P[(i * 37 + 11) % len(P)]; return cut(y, x)


def hair(s, i):
    q = np.zeros(s.shape, np.float32); p = rng.uniform(40, s.shape[0] - 40, 4)
    for o in (0, 60, -70): cv2.line(q, (int(p[0] + o), int(p[1])), (int(p[2] + o), int(p[3])), 1., 5, cv2.LINE_AA)
    return cv2.GaussianBlur(q, (0, 0), 1.2) * np.percentile(s, 98)


report('red is another place altogether (must be refused)', z, lambda y, x, i: (G(y, x), b(noise(other(i), N))))
report('red half this place, half another place', z, lambda y, x, i: (G(y, x), b(noise(.5 * cut(y, x) + .5 * other(i), N))))
report('red hairs over a green scale, red elsewhere faint (0.15)', z, lambda y, x, i: (G(y, x), b(noise(.15 * cut(y, x) + hair(cut(y, x), i), N))))
report('red hairs, red elsewhere 0.6', z, lambda y, x, i: (G(y, x), b(noise(.6 * cut(y, x) + .5 * hair(cut(y, x), i), N))))
report('red hairs over a flat scale, no other red', z, lambda y, x, i: (G(y, x), b(noise(.05 * cut(y, x) + .05 * cut(y, x).mean() + hair(cut(y, x), i), N))))
C = np.linalg.inv(fr.C709)
print('BT.709 from camera colour:', np.round(C, 2).tolist())
from skimage.registration import phase_cross_correlation as pc


def review(y, x, k, B=1.3):
    """The reading of reviews/qf-closeupp0/scripts/fringe.py: log light, phase correlation, on the master's own red, no gate."""
    R, Gn, Bl = k * noise(cut(y, x, sig=1.), N), noise(cut(y, x), N), B * noise(cut(y, x, sig=.6), N)
    r, gg = (np.maximum(C[j, 0] * R + C[j, 1] * Gn + C[j, 2] * Bl, 0)[32:-32, 32:-32] for j in (0, 1))
    nz = lambda v: (lambda q: (q - q.mean()) * fr._w)(np.log(v + .3 * v.mean()))
    return -pc(nz(gg), nz(r), upsample_factor=20)[0][::-1]


print('camera colours in register (red 1.0 px and blue 0.6 px softer than green), read on BT.709 red the way the review read it:')
for k in (1., .6, .45, .38, .33):
    d = np.array([review(y, x, k) for _, y, x in P]); q = np.hypot(*d.T); print('  red %.2f of green in camera colour: size median %.2f, 90 %% %.2f px' % (k, np.median(q), np.percentile(q, 90)))
    report('  the same pixels, this measure in camera colour', z, lambda y, x, i: (G(y, x), b(k * noise(cut(y, x, sig=1.), N))))
