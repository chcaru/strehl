"""Lane restore-gear, second subject: two questions the beetle's fits raise, offline on its probes.

  python beetle_channels.py > results/night3/channels.txt

1. Blue's own fit reads 0.72-0.81 (diffraction from green's predicts about 0.47). Is blue's fit a cutoff at all: blue's
   pooled reference signal-to-noise by band, the cube-root zero, and the joint fit with blue left out (red and green
   only, the same grid and window as the engine's joint fit; floor.py's port).
2. n3 (1 s) fails the screen on red over green (1.29-1.32) while its repeat n1 passes (0.95). What differs: red's own fit
   on the tiles the two plans share (by tile origin) and on each plan's own tiles; the tiles' red reference power past
   0.40 cycles/px, to see whether a few tiles carry it (as B5's contaminated reference did).
"""
import gzip
import importlib.util
import json
import pathlib

import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
RES = HERE.parents[0] / 'results'
_s = importlib.util.spec_from_file_location('floor', HERE / 'floor.py')
F = importlib.util.module_from_spec(_s)
_s.loader.exec_module(F)
C = F.C


def probe(n):
    return json.loads(gzip.decompress((RES / 'night3' / 'probes' / (n + '.json.gz')).read_bytes()))


def pooled(T, c, what='signal'):
    return np.mean([np.array(t['reference'][c][what]) for t in T], axis=0)


def own(T, c, lo=0.40):
    s, n = pooled(T, c), pooled(T, c, 'noise')
    return F.fit_cutoff(s, lo, F.window(s, n, False))[0]


def joint_rg(T):
    sig = [pooled(T, c) for c in range(3)]
    m = F.window(sig[1], pooled(T, 1, 'noise'), False)
    cubes = [np.cbrt(np.maximum(s[m], 0.0)) for s in sig[:2]]
    best = (np.inf, 0)
    for a in range(int(round((0.90 - 0.40) / 0.004)) + 1):
        fg = 0.40 + 0.004 * a
        tot = 0.0
        for c, cube in enumerate(cubes):
            fc = fg * F.WL[1] / F.WL[c]
            base = (F.mtf_d(C[m] / fc) * F.SINC[m]) ** 2
            power = max((cube * cube).sum(), 1e-300)
            ch = np.inf
            for b in range(41):
                al = 0.1 * b
                mm = np.cbrt(C[m] ** (-al) * base)
                k = (cube * mm).sum() / max((mm * mm).sum(), 1e-30)
                ch = min(ch, ((cube - k * mm) ** 2).sum() / power)
            tot += ch
        if tot < best[0]:
            best = (tot, fg)
    return best[1]


def snr_band(T, c, lo, hi):
    s, n = pooled(T, c), pooled(T, c, 'noise')
    m = (C >= lo) & (C < hi)
    return float(s[m].sum() / max(np.maximum(n[m], 0).sum(), 1e-30))


def main():
    print('1. Blue: pooled reference signal-to-noise by band (signal over noise power), own fits, joint without blue')
    for n in ('n1-A', 'n2-A', 'n3-A', 'n4-A', 'n1-C', 'n2-C', 'n3-C', 'n4-C'):
        T = probe(n)['tiles']
        bands = [(0.20, 0.30), (0.30, 0.40), (0.40, 0.47), (0.47, 0.50)]
        snr = {c: [snr_band(T, ci, a, b) for a, b in bands] for ci, c in enumerate('RGB')}
        jb = F.fit_joint([pooled(T, c) for c in range(3)], 0.40, F.window(pooled(T, 1), pooled(T, 1, 'noise'), False))
        jrg = joint_rg(T)
        cr = F.cube_root(pooled(T, 2), own(T, 2))
        print('  %-5s own R/G/B %.3f/%.3f/%.3f | joint RGB %.3f, RG only %.3f | blue cube-root %s | S/N in 0.20-0.30/'
              '0.30-0.40/0.40-0.47/0.47-0.50: R %s G %s B %s' % (
                  n, own(T, 0), own(T, 1), own(T, 2), jb, jrg, '%.3f' % cr if cr else '-',
                  '/'.join('%.2f' % v for v in snr['R']), '/'.join('%.2f' % v for v in snr['G']),
                  '/'.join('%.2f' % v for v in snr['B'])))
    print()
    print('2. Red on the 1 s pair: shared and own tiles (by origin)')
    for g in ('A', 'C'):
        a, b = probe('n1-' + g)['tiles'], probe('n3-' + g)['tiles']
        key = lambda t: (t['y0'], t['x0'])  # noqa: E731
        ka, kb = {key(t) for t in a}, {key(t) for t in b}
        shared = ka & kb
        print('  gate %s: n1 %d tiles, n3 %d, shared %d' % (g, len(a), len(b), len(shared)))
        for name, T in (('n1 all', a), ('n3 all', b), ('n1 shared', [t for t in a if key(t) in shared]),
                        ('n3 shared', [t for t in b if key(t) in shared]),
                        ('n3 own only', [t for t in b if key(t) not in shared])):
            if len(T) < 3:
                print('   %-12s %d tiles' % (name, len(T)))
                continue
            r, gg = own(T, 0), own(T, 1)
            print('   %-12s %3d tiles: red own %.3f, green own %.3f, red/green %.2f; red S/N 0.40-0.47 %.2f' % (
                name, len(T), r, gg, r / gg, snr_band(T, 0, 0.40, 0.47)))
        # the tiles carrying red power past 0.40: share of the pooled red signal in 0.40-0.47
        m = (C >= 0.40) & (C < 0.47)
        p = np.array([max(np.array(t['reference'][0]['signal'])[m].sum(), 0) for t in b])
        o = np.argsort(-p)
        tot = p.sum()
        top = [(key(b[i]), round(float(p[i] / tot), 3)) for i in o[:5]]
        print('   n3: the five tiles with the most red signal in 0.40-0.47 carry %.0f %% of it: %s' % (
            100 * p[o[:5]].sum() / max(tot, 1e-30), top))
        keep = [b[i] for i in o[5:]]
        print('   n3 without those five: red own %.3f, green own %.3f, red/green %.2f' % (
            own(keep, 0), own(keep, 1), own(keep, 0) / own(keep, 1)))


if __name__ == '__main__':
    main()
