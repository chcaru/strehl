"""What are the 36 cells that the reviewer's measure counts in the newer final? How far apart are their lines, and which merge has them?   python thirty-six.py"""
from common import *
R = json.load(open(G / 'tb-review-outline/probes/g4.json'))
k3 = np.float32([-1, 2, -1]) / 4


def his(v, ax):
    """The reviewer's measure at the middle of a cut of 32 px: true where it calls it striped. `v`: the mean of the three roots."""
    h = cv2.filter2D(v, -1, k3[None] if ax else k3[:, None])
    s = T._turned(0 if ax else 1, v.shape)
    A, R_, L = abs((h * s)[12:21, 12:21].mean()), np.sqrt((h * h)[12:21, 12:21].mean()), v[12:21, 12:21].mean()
    return bool(A > .02 * L and A > .75 * R_), 100 * A / L


def apart(v, ax):
    """px from one line to the next: the strongest wave between 1.6 and 4.5 px over 16 px along, the lines averaged over 8 px across. A grid gives 2.00."""
    q = (v[12:20, 8:24].mean(0) if ax else v[8:24, 12:20].mean(1)).astype(np.float64)
    q = (q - np.polyval(np.polyfit(np.arange(16), q, 3), np.arange(16))) * np.hanning(16)
    f = np.fft.rfftfreq(1024)
    p = np.abs(np.fft.rfft(q, 1024))
    ok = (f > 1 / 4.5)
    return 1 / f[ok][p[ok].argmax()]


def cut(read, x, y):
    return read.root(read.cut(x - 16, y - 16, 32, 32)).mean(2)


if __name__ == '__main__':
    for which, name in (('chosen', 'scarab chosen'), ('newer', 'scarab newer')):
        cells = [c for c in R[which] if np.isfinite(c[3])]
        read = light(FINISHED[name][0])
        w = [apart(cut(read, x, y), kind == 'columns') for x, y, kind, _ in cells]
        print(f'{which:7} {len(cells)} cells, px from line to line: quarters', np.percentile(w, [10, 25, 50, 75, 90]).round(2), '| within 1.95 to 2.05:', sum(1.95 <= q <= 2.05 for q in w), '| over 2.1:', sum(q > 2.1 for q in w))
        if which == 'newer':
            newer = list(zip(cells, w))
        del read
    mask = np.load(GL / 'mixed-final/mask.npy', mmap_mode='r')
    print('the mask of the mix', mask.shape, mask.dtype)
    out = []
    reads = {n: light(MERGES[n]) for n in ('scarab merge, newer', 'scarab pit cure', 'scarab one exposure')}
    print('   x, y of the finished file, kind, px apart, how much of the second master is there (0 to 1) | striped, strength, px apart in: mix, pit cure, one exposure')
    tally = {n: 0 for n in reads}
    for (x, y, kind, d), px in newer:
        X, Y, ax = x - 44, y + 181, kind == 'columns'
        row = [his(cut(r, X, Y), ax) + (round(float(apart(cut(r, X, Y), ax)), 2),) for r in reads.values()]
        for n, q in zip(reads, row):
            tally[n] += q[0]
        share = float(np.asarray(mask[Y - 4:Y + 4, X - 4:X + 4], np.float32).mean()) / (255 if mask.dtype == np.uint8 else 1)
        out.append((x, y, kind, share, row))
        print(f'{x},{y} {kind:7} {px:.2f} {share:.2f} |', ' | '.join(f'{"YES" if a else "no ":3} {b:4.1f} {c}' for a, b, c in row))
    print('striped by his measure in', tally, '| outside the mask (under .05):', sum(o[3] < .05 for o in out), ' inside (over .95):', sum(o[3] > .95 for o in out))
