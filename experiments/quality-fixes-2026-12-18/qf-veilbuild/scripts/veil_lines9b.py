"""qf-veilbuild: the review's restated bright-side and halves lines (section 9b of reviews/qf-depthwin.md, commit
7ce3cedac), written here from their wording; the reviewer's scripts were not used.

    python -I veil_lines9b.py <out.txt> <arm master> [<arm master> ...]

Bright side (verbatim): "per row 4100..4250, the arm over today across [e + 4, e + 40] px. e is the far surface's
edge, found on the far side's own plane-window render (P10to20 here): the first column in 700..840 whose 5 px row
mean passes the midpoint between that render's level at 660..700 and its 60th percentile over 760..860, then a
median over 9 rows. The median ratio must be at least 0.99, with no row under 0.95. Neither the arm nor the eye
judges place the edge."
Halves (verbatim): "at 16, 24, 32 and 48 px inside the same edge e, |arm minus the mean of the two half judges
(P41to46, P47to52)| over that mean's level at 100..150 px in, median over rows, at most 0.10."

Reading choices here: luma BT.709 of the linear masters; the 5 px row mean is centred (columns c-2..c+2); "passes"
is >= the midpoint; the 9-row median is centred and clipped to the rows read (4096..4254 are read so every row
has nine). The window renders are read at their own shift onto today's grid, measured here by phase correlation of
log green over 512 px about (740, 4170) (the review used +27,-8 and +18,-6 for the halves; checked, not assumed).
Today is the review's Coff (cc01f466), also run as an arm (a control: it must read 1.000 and today's lift).
"""
import sys

import numpy as np
import tifffile

LUMA = np.array([0.2126, 0.7152, 0.0722], np.float32)
R = 'C:/strehl-scratch/impl/qf-review-depthwin/work/'
TODAY = R + 'Coff/master.tiff'
_t = [a for a in sys.argv if a.startswith('--today=')]
if _t:
    # The pair's own today (e.g. the restoration-off pair's): it also places the halves' shifts.
    TODAY = _t[0][8:]
    sys.argv = [a for a in sys.argv if not a.startswith('--today=')]
Y0, Y1 = 4096, 4255          # rows read (4100..4250 plus the 9-row median's reach)
X0, X1 = 400, 1100           # columns read
out = open(sys.argv[1], 'w')


def say(s):
    print(s, flush=True)
    out.write(s + '\n')


def shift(path, cx=740, cy=4170, size=512):
    ref = tifffile.memmap(TODAY, mode='r')
    m = tifffile.memmap(path, mode='r')
    x, y = cx - size // 2, cy - size // 2
    a = np.log(np.maximum(np.asarray(ref[y:y + size, x:x + size, 1], np.float64), 1e-4))
    b = np.log(np.maximum(np.asarray(m[y:y + size, x:x + size, 1], np.float64), 1e-4))
    a -= a.mean()
    b -= b.mean()
    win = np.outer(np.hanning(size), np.hanning(size))
    fa, fb = np.fft.fft2(a * win), np.fft.fft2(b * win)
    r = fb * np.conj(fa)
    c = np.real(np.fft.ifft2(r / np.maximum(np.abs(r), 1e-12)))
    iy, ix = np.unravel_index(np.argmax(c), c.shape)
    return (int(ix if ix < size // 2 else ix - size), int(iy if iy < size // 2 else iy - size), float(c.max()))


def load(path, dx=0, dy=0):
    m = tifffile.memmap(path, mode='r')
    return np.asarray(m[Y0 + dy:Y1 + dy, X0 + dx:X1 + dx, :3], dtype=np.float32).astype(np.float64) @ LUMA


def col(x):
    return x - X0


today = load(TODAY)
sh = {}
for name in ('P10to20', 'P41to46', 'P47to52'):
    sh[name] = shift(R + name + '/master.tiff')
    say('%s shift onto today (dx, dy, peak): %s' % (name, sh[name]))
far = load(R + 'P10to20/master.tiff', sh['P10to20'][0], sh['P10to20'][1])
j1 = load(R + 'P41to46/master.tiff', sh['P41to46'][0], sh['P41to46'][1])
j2 = load(R + 'P47to52/master.tiff', sh['P47to52'][0], sh['P47to52'][1])
jm = 0.5 * (j1 + j2)

# e per row on the far render.
raw = np.zeros(Y1 - Y0, np.int64)
for i in range(Y1 - Y0):
    row = far[i]
    lev = row[col(660):col(700)].mean()
    p60 = np.percentile(row[col(760):col(860)], 60)
    mid = 0.5 * (lev + p60)
    m5 = np.convolve(row, np.ones(5) / 5, mode='same')
    hit = np.nonzero(m5[col(700):col(841)] >= mid)[0]
    raw[i] = 700 + hit[0] if hit.size else 840
rows = np.arange(4100, 4251)
e = np.array([int(np.median(raw[r - 4 - Y0:r + 5 - Y0])) for r in rows])
say('e on P10to20: median %d p10 %d p90 %d' % (np.median(e), np.percentile(e, 10), np.percentile(e, 90)))

DS = (16, 24, 32, 48)
_ds = [a for a in sys.argv[2:] if a.startswith('--ds=')]
if _ds:
    # Extra depths for the darkening question (not the line): --ds=64,96,128
    DS = tuple(int(v) for v in _ds[0][5:].split(','))
    sys.argv = [a for a in sys.argv if not a.startswith('--ds=')]
fl = []
for jn, j in (('P41to46', j1), ('P47to52', j2)):
    v = []
    for r, c in zip(rows, e):
        i = r - Y0
        base = jm[i, col(c - 150):col(c - 100)].mean()
        v.append([(j[i, col(c - d)] - jm[i, col(c - d)]) / base for d in DS])
    say('noise floor: %s against the mean: %s' % (jn, ' / '.join('%+.3f' % x for x in np.median(np.array(v), 0))))


def read(path):
    a = today if path == TODAY else load(path)
    br, li = [], []
    for r, c in zip(rows, e):
        i = r - Y0
        br.append(a[i, col(c + 4):col(c + 41)].mean() / today[i, col(c + 4):col(c + 41)].mean())
        base = jm[i, col(c - 150):col(c - 100)].mean()
        li.append([(a[i, col(c - d)] - jm[i, col(c - d)]) / base for d in DS])
    br = np.array(br)
    li = np.median(np.array(li), 0)
    bpass = np.median(br) >= 0.99 and br.min() >= 0.95
    hpass = bool(np.all(np.abs(li) <= 0.10))
    say('%s' % path)
    say('  bright: median %.3f min %.3f (row %d), rows under 0.95 %d, under 0.99 %d -> %s' % (
        np.median(br), br.min(), rows[int(np.argmin(br))], int((br < 0.95).sum()), int((br < 0.99).sum()),
        'PASS' if bpass else 'FAIL'))
    say('  halves at %s px: %s -> %s' % ('/'.join(map(str, DS)), ' / '.join('%+.3f' % x for x in li),
                                         'PASS' if hpass else 'FAIL'))


read(TODAY)
for p in sys.argv[2:]:
    read(p)
out.close()
