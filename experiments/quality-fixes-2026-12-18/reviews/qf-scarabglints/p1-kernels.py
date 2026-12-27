"""Would `lie` refuse the RIGHT master? The whole render measures its own numbers (kernels from its half-stacks, the subject's level); the windows were
finished with today's. Finish `both` with numbers that a whole render could honestly have, and read `lie`'s figure."""
from rv import *
base = json.loads(NUMBERS.read_text())
other = json.loads((KEPT / FOLDER['scarab-2'] / 'finish.json').read_text())


def step(rec, a, b):
    """The kernels for a target of sigma b in place of a: the response times exp(-2 pi^2 (b^2 - a^2) f^2)."""
    r = json.loads(json.dumps(rec)); n = 64; f = np.fft.fftfreq(n); g = np.exp(-2 * np.pi ** 2 * (b * b - a * a) * (f[:, None] ** 2 + f[None] ** 2))
    for k in r['restoration']['Kernels']:
        q = 2 * k['radius'] + 1; t = np.zeros((n, n)); t[:q, :q] = np.reshape(k['taps'], (q, q)); t = np.fft.ifft2(np.fft.fft2(t) * g).real[:q, :q]
        k['taps'] = (t / t.sum()).ravel().tolist()
    return r


def mtf(rec, c=1):
    k = rec['restoration']['Kernels'][c]; q = 2 * k['radius'] + 1; t = np.zeros((100, 100)); t[:q, :q] = np.reshape(k['taps'], (q, q)); return np.abs(np.fft.fft2(t))[0, [20, 30, 40]].round(4)


print('gain of the green kernel at .2 .3 .4 cycles: today', mtf(base), 'the other fill', mtf(other), '.54', mtf(step(base, .53, .54)), '.52', mtf(step(base, .53, .52)), 'subjects', base['subject'], other['subject'])
A = {'today\'s again (must be 0)': base, 'subject 83.9, as the cure\'s render': base | {'subject': 83.9}, 'subject 76': base | {'subject': 76.}, 'the numbers of the other fill': other,
     'target .54 for .53': step(base, .53, .54), 'target .52': step(base, .53, .52), 'a fifth of a step': step(base, .53, .532)}
c = np.s_[256:-256, 256:-256]
for name in NAMES:
    w = inner(name); a = np.load(R / 'out' / f'merge-both-{name}.npy'); was = np.load(R / 'out' / f'fin-both-{name}.npy')
    for k, rec in A.items():
        f = R / 'tmp' / 'numbers.json'; f.write_text(json.dumps(rec)); b = finished(name, w, a, measured=f)
        d = np.abs(b - was)[c]; print(f'{name:<9} {k:<38} 99 % {np.quantile(d[::3, ::3], .99):.6f}  most {d.max():.4f}  over .02 in the root {np.mean(np.abs(root(b[c]) - root(was[c])).max(2) > .02):.4%}', flush=True)
