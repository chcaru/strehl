"""The grid test: runs of a scan by position modulo 2 to 256, in master px and in the picture's own px.   python fold.py <name> [...]"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / 'scripts'))
import mat                                                                                                                      # noqa: E402

import numpy as np                                                                                                              # noqa: E402

mat.guard()
for name in sys.argv[1:]:
    z = np.load('G:/strehl-work/qf-hunt2/h3/%s.npz' % name)
    r, (X, Y) = z['runs'], z['corner']
    print('== %s: %d runs, lit %.1f Mpx' % (name, len(r), z['lit'] / 1e6))
    for what, k in (('all', np.ones(len(r), bool)), ('cornered', r[:, 6] > 0), ('12 px or longer', r[:, 4] >= 12)):
        for frame in (('master',) if X == 0 and Y == 0 or name.split('-')[0] != 'final' else ('master', 'own')):
            for d in (0, 1):
                q = r[k & (r[:, 0] == d)]
                g = q[:, 2].astype(int) - (0 if frame == 'master' else int((X, Y)[d]))
                line = ''
                for m in (2, 4, 8, 16, 32, 64, 128, 256):
                    n = np.bincount(g % m, minlength=m)
                    med = np.median(n) if m > 2 else n.min()
                    top = [int(i) for i in np.argsort(-n) if n[i] > 1.3 * med and n[i] > med + 5 * max(med, 1)**.5]
                    if m == 8:
                        line += ' mod 8 %s;' % n.tolist()
                    if top:
                        line += ' %d: %s;' % (m, ' '.join('%d(%d/%.0f)' % (i, n[i], med) for i in top[:6]))
                print('  %-16s %-6s %-7s n %5d %s' % (what, frame, ('upright', 'level')[d], len(q), line))
