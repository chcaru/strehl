"""Does the colours' offset at glints draw the one-sided violet rims? One strong grade for all arms (chosen.py graded()).
    python -B rimtest.py <subject> [comp]
Arms: the master; red and blue moved back by the offsets that colours.py fitted; moved the wrong way by as much; and, with comp, the window's sharp
shots (false.py's composite, so no fold, no layer, no restoration) against the finished window, and each with the correction.
Printed: violet px beside light, and on which side their light lies (as sides.py)."""
import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parents[1] / 'scripts'))
import mat
from whole import *
from sides import hue, HUES
from chosen import graded
from colours import fit


def moved(a, s, x0, y0, times):
    """Linear light with red and blue laid back on green, in camera colours; x0, y0 the crop's corner in master px."""
    M = np.array(mat.MATRIX.get(s, mat.MATRIX['beetle']), 'f4').T
    c = (a @ np.linalg.inv(M).astype('f4')).astype('f4')
    G_ = np.load(OUT / f'colours-{s}.npy')
    h, w = c.shape[:2]
    X, Y = np.meshgrid(np.arange(w, dtype='f4'), np.arange(h, dtype='f4'))
    for ch, k in ((0, 3), (2, 5)):
        kx, ky = fit(G_, G_[:, k]), fit(G_, G_[:, k + 1])
        u, v = (X + x0 - 3168) / 1000, (Y + y0 - 4752) / 1000
        c[..., ch] = cv2.remap(c[..., ch], (X + times * (kx[0] + kx[1] * u + kx[2] * v)).astype('f4'), (Y + times * (ky[0] + ky[1] * u + ky[2] * v)).astype('f4'), cv2.INTER_CUBIC)
    return c @ M


def tally(p, cut=slice(None)):
    D, L = odd(p)
    on = (D >= TD) & (L >= TL) & near_light(p)
    on[:8] = on[-8:] = on[:, :8] = on[:, -8:] = False
    z = np.zeros_like(on)
    z[cut] = on[cut]
    i, j = np.nonzero(z)
    if not len(i):
        return np.zeros((0, 3))
    t = light(DEC[p]).astype('f4')
    n = np.mgrid[-6:7, -6:7]
    w = t[i[:, None, None] + n[0], j[:, None, None] + n[1]]
    w = np.clip(w - np.median(w, (1, 2))[:, None, None], 0, None)
    T = np.maximum(w.sum((1, 2)), 1e-6)
    dx, dy = (w * n[1]).sum((1, 2)) / T, (w * n[0]).sum((1, 2)) / T
    v = lab(DEC[p[i[:, None, None] + n[0][2:11, 2:11], j[:, None, None] + n[1][2:11, 2:11]]])[..., 1:]
    c = v[:, 4, 4] - np.median(v.reshape(len(i), -1, 2), 1)
    return np.stack([hue(*c.T), dx, dy], 1)


def told(name, R):
    R = R[np.hypot(R[:, 1], R[:, 2]) >= .7]
    out = []
    for h in (4, 0, 2):
        q = R[R[:, 0] == h]
        d = np.degrees(np.arctan2(q[:, 2], q[:, 1]))
        out.append('%s %6d: right %5d, left %5d, below %5d, above %5d' % (HUES[h], len(q), (abs(d) < 45).sum(), (abs(d) > 135).sum(), ((d >= 45) & (d <= 135)).sum(), ((d <= -45) & (d >= -135)).sum()))
    print('%-28s %s' % (name, ' | '.join(out)), flush=True)


if __name__ == '__main__':
    mat.guard(1.9)
    s = sys.argv[1]
    if len(sys.argv) > 2:
        X, Y = mat.corner(s)
        for name, a in (('the finished window', mat.finished(s)), ('without the layer', mat.finished(s, 'today-no-layer')), ('the sharp shots', np.load(OUT / f'{s}-comp.npy', mmap_mode='r'))):
            for times in (0, 1):
                R = [tally(graded(moved(np.array(a[y:y + 860]), s, X, Y + y, times) if times else np.array(a[y:y + 860])), slice(30, 830)) for y in range(0, a.shape[0] - 860, 800)]
                told(name + (', moved back' if times else ''), np.concatenate(R))
    else:
        for times, name in ((0, 'the master'), (1, 'moved back'), (-1, 'moved the wrong way')):
            R = []
            for y in range(0, 9504 - 1060, 1000):
                m = mat.linear(s, 0, y, 6336, 1060)
                R.append(tally(graded(moved(m, s, 0, y, times) if times else m), slice(30, 1030)))
            told(name, np.concatenate(R))
