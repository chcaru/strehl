"""Optics lane, part 4: the transfer the restoration delivers, measured on rendered masters.

  python delivered.py <off master.tiff> <dump.json of the restored render> <name=master.tiff> ...

Each named master is the same render as the first with the restoration on (default, crisp, ...).
The restoration is one filter per channel, so on a tile the power spectrum of the restored master
over that of the unrestored master is the filter's power gain at every frequency, signal and noise
alike (both renders hold the same noise). Tiles: the dump's usable in-focus tiles (512 px of the
master each); the median over tiles of the ring ratio, green of the linear BT.709 master.

What fools it: the glint carry and the noise gate act per sample, so the ratio on a tile is the
filter's gain only where neither acts; a median over tiles and the comparison with the designed gain
printed in the render log show how much they take. A flat control (tiles of the ground) reads the
gain on noise alone.
"""
import json
import sys

import numpy as np
import tifffile

EDGES = np.round(np.arange(0.02, 0.5001, 0.02), 4)
CENT = 0.5 * (EDGES[:-1] + EDGES[1:])
T = 512
fy = np.fft.fftfreq(T)[:, None]
fx = np.fft.fftfreq(T)[None, :]
FR = np.hypot(fy, fx)
RING = np.digitize(FR, EDGES) - 1
AXIS = (np.abs(fy * T) <= 1.5) | (np.abs(fx * T) <= 1.5)
WIN = np.outer(np.hanning(T), np.hanning(T))


def green(path):
    a = tifffile.imread(path)
    g = np.asarray(a[..., 1], dtype=np.float32)
    del a
    return g


def ring_power(t):
    m = float(t.mean())
    F = np.abs(np.fft.fft2((t / max(m, 1e-9) - 1) * WIN)) ** 2
    out = np.zeros(24)
    for r in range(24):
        k = (RING == r) & ~AXIS
        out[r] = F[k].mean()
    return out, m


def main():
    off_path, dump_path = sys.argv[1:3]
    arms = [a.split('=', 1) for a in sys.argv[3:]]
    D = json.load(open(dump_path))
    tiles = [(t['x0'] * 2, t['y0'] * 2, t['hot']) for t in D['tile_records']]
    off = green(off_path)
    print('master', off.shape, off.dtype, 'tiles', len(tiles), 'usable', sum(1 for t in tiles if not t[2]))
    Hh, Ww = off.shape
    # ground control: the 40 darkest 512-px tiles on a coarse grid
    grid = [(x, y) for y in range(0, Hh - T, T) for x in range(0, Ww - T, T)]
    means = [float(off[y:y + T, x:x + T].mean()) for x, y in grid]
    dark = [grid[i] for i in np.argsort(means)[:40]]
    P_off, P_dark = {}, {}
    for (x, y, hot) in tiles:
        if not hot and x + T <= Ww and y + T <= Hh:
            P_off[(x, y)] = ring_power(off[y:y + T, x:x + T])
    for (x, y) in dark:
        P_dark[(x, y)] = ring_power(off[y:y + T, x:x + T])
    lev = np.median([v[1] for v in P_off.values()])
    print('usable tiles read', len(P_off), 'median level %.4g; ground tiles level %.4g' % (lev, np.median([v[1] for v in P_dark.values()])))
    del off
    res = {}
    for name, path in arms:
        g = green(path)
        ratio = np.array([ring_power(g[y:y + T, x:x + T])[0] / P_off[(x, y)][0] for (x, y) in P_off])
        rdark = np.array([ring_power(g[y:y + T, x:x + T])[0] * (max(float(g[y:y + T, x:x + T].mean()), 1e-9) / max(P_dark[(x, y)][1], 1e-9)) ** 2 / P_dark[(x, y)][0] for (x, y) in P_dark])
        res[name] = (np.sqrt(np.median(ratio, 0)), np.sqrt(np.quantile(ratio, 0.25, 0)), np.sqrt(np.quantile(ratio, 0.75, 0)), np.median(rdark, 0))
        del g
    print('--- amplitude gain of the restoration by ring (median over usable tiles, quartiles), and power gain on the ground tiles')
    print('   f     ' + '   '.join('%-34s' % n for n, _ in arms))
    for r in range(24):
        row = '  %.2f  ' % CENT[r]
        for n, _ in arms:
            a, lo, hi, d = res[n]
            row += '%5.2f (%5.2f-%5.2f)  ground x%5.2f      ' % (a[r], lo[r], hi[r], d[r])
        print(row)
    for n, _ in arms:
        a = res[n][0]
        d = res[n][3]
        print(n, 'amplitude gain by band 0.1-0.2 / 0.2-0.3 / 0.3-0.4 / 0.4-0.5: ' + ' / '.join('x%.2f' % a[(CENT > lo) & (CENT < hi)].mean() for lo, hi in ((0.1, 0.2), (0.2, 0.3), (0.3, 0.4), (0.4, 0.5))),
              '; ground power 0.30-0.50 x%.2f' % d[(CENT > 0.30)].mean())
    json.dump({'centres': CENT.tolist(), 'arms': {n: {'gain': res[n][0].tolist(), 'q25': res[n][1].tolist(), 'q75': res[n][2].tolist(), 'ground_power': res[n][3].tolist()} for n, _ in arms}},
              open('results/delivered-%s.json' % arms[0][0].split('-')[0], 'w'))


if __name__ == '__main__':
    main()
