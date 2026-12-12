"""Lane restore-gear, round 4, item 4: the cutoff fit with its grid floor lowered (restoration.md R1 step 7, the
`fit-low-floor` arm), offline on round 2's probes.

  python floor.py > results/round4/floor.txt

The fits are the review's numpy ports of `fit_cutoff` and `fit_cutoff_joint` (reviews/restore-gear/tiles.py,
VERIFIED there to reproduce the engine's fits exactly), copied with the grid's floor as a parameter:
  today   fc 0.40 to 0.90 in 0.004 steps, window 0.20-0.49 cycles/px (the engine);
  low     fc 0.15 to 0.90, the same window (the floor alone);
  low+snr fc 0.15 to 0.90, the window ending at the last bin whose reference signal-to-noise is at least 2
          (R1 step 7's full change).
Control first: the `today` arm must give round 2's `own` rows (results/round2/own.jsonl) exactly. Per stack (today's
arm, every usable tile pooled as the engine pools them): green's and red's own fits, the joint green, and the
model-free cube-root zero (blend.py's port), against the DERIVED physical cutoff at the stack's focus
(restoration.md R1: 0.38-0.40 at 62 700, 0.41-0.43 at 56 300; linear between them).
"""
import gzip
import json
import pathlib

import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
PZ = HERE.parents[0] / 'results' / 'round2' / 'probes'
OWN = HERE.parents[0] / 'results' / 'round2' / 'own.jsonl'
C = (np.arange(72) + 0.5) * 0.01
WL = [0.600, 0.535, 0.465]
SINC = np.sinc(C)
NAMES = [('F2 near 59 800', ['held-A', 'furn-A', 'dn1-A', 'dn2-A', 'dn3-A', 'dn4-A']),
         ('F1 near 56 360', ['prod-A', 'g-A', 'b1-A', 'b6-A', 'b5-A', 'b5-C', 'b6-C', 'b7-C']),
         ('butterfly, focus 22 657', ['bf-A'])]


def mtf_d(s):
    s = np.clip(s, 0.0, 1.0)
    return (2 / np.pi) * (np.arccos(s) - s * np.sqrt(1 - s * s))


def window(sr, nr, snr_end):
    m = (C > 0.20) & (C < 0.49)
    if snr_end:
        ok = np.nonzero((sr >= 2.0 * np.maximum(nr, 0)) & m)[0]
        if len(ok):
            m = m & (C <= C[ok[-1]])
    return m


def fit_cutoff(sig, lo, m):
    cube = np.cbrt(np.maximum(sig[m], 0.0))
    best = (np.inf, 0, 0)
    for a in range(int(round((0.90 - lo) / 0.004)) + 1):
        fc = lo + 0.004 * a
        base = (mtf_d(C[m] / fc) * SINC[m]) ** 2
        for b in range(57):
            al = 0.4 + 0.05 * b
            mm = np.cbrt(C[m] ** (-al) * base)
            k = (cube * mm).sum() / max((mm * mm).sum(), 1e-30)
            r = np.sqrt(((cube - k * mm) ** 2).sum() / m.sum())
            if r < best[0]:
                best = (r, fc, al)
    return best[1], best[2]


def fit_joint(sigs, lo, m):
    cubes = [np.cbrt(np.maximum(s[m], 0.0)) for s in sigs]
    best = (np.inf, 0)
    for a in range(int(round((0.90 - lo) / 0.004)) + 1):
        fg = lo + 0.004 * a
        tot = 0.0
        for c, cube in enumerate(cubes):
            fc = fg * WL[1] / WL[c]
            base = (mtf_d(C[m] / fc) * SINC[m]) ** 2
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


def cube_root(sig, fc):
    m = (C > 0.75 * fc) & (C < min(0.97 * fc, 0.49)) & (sig > 0)
    if m.sum() < 4:
        return None
    k = np.polyfit(C[m], np.cbrt(sig[m]), 1)
    return -k[1] / k[0] if k[0] < 0 else None


def physical(focus):
    # DERIVED (restoration.md R1): 0.38-0.40 at 62 700 and 0.41-0.43 at 56 300, linear between, held outside.
    t = np.clip((focus - 56300) / (62700 - 56300), 0, 1)
    return 0.41 + t * (0.38 - 0.41), 0.43 + t * (0.40 - 0.43)


def main():
    own = {}
    for line in OWN.read_text().splitlines():
        r = json.loads(line)
        if r.get('tag') == 'own':
            own[r['probe']] = r
    print('Control: the `today` arm against round 2\'s own rows (joint green; own R / G / B).')
    for fam, names in NAMES:
        print('==', fam)
        for n in names:
            p = PZ / (n + '.json.gz')
            if not p.exists():
                continue
            v = json.loads(gzip.decompress(p.read_bytes()))
            T = v['tiles']
            if not T:
                continue
            sig = [np.mean([np.array(t['reference'][c]['signal']) for t in T], axis=0) for c in range(3)]
            noi = [np.mean([np.array(t['reference'][c]['noise']) for t in T], axis=0) for c in range(3)]
            focus = v['source']['focus']
            lo_p, hi_p = physical(focus)
            row = {}
            for arm, lo, snr in (('today', 0.40, False), ('low', 0.15, False), ('low+snr', 0.15, True)):
                ms = [window(sig[c], noi[c], snr) for c in range(3)]
                g = fit_cutoff(sig[1], lo, ms[1])[0]
                r = fit_cutoff(sig[0], lo, ms[0])[0]
                b = fit_cutoff(sig[2], lo, ms[2])[0]
                j = fit_joint(sig, lo, ms[1])
                row[arm] = (j, r, g, b, cube_root(sig[1], g))
            o = own.get(n)
            ctl = ''
            if o:
                t = row['today']
                same = abs(t[0] - o['joint_g']) < 1e-9 and all(abs(t[1 + c] - o['own_fit'][c]) < 1e-9 for c in range(3))
                ctl = 'control %s' % ('EQUAL' if same else 'DIFFERS (%.3f %s)' % (o['joint_g'], o['own_fit']))
            print('%-7s focus %5.0f tiles %3d  physical green %.3f-%.3f (red %.3f-%.3f)  %s' % (
                n, focus, len(T), lo_p, hi_p, lo_p * 0.535 / 0.6, hi_p * 0.535 / 0.6, ctl))
            for arm in ('today', 'low', 'low+snr'):
                j, r, g, b, cr = row[arm]
                print('   %-8s joint %.3f | own R %.3f G %.3f B %.3f | G cube-root %s | G over physical %.2f-%.2f' % (
                    arm, j, r, g, b, '%.3f' % cr if cr else '-', g / hi_p, g / lo_p))


if __name__ == '__main__':
    main()
