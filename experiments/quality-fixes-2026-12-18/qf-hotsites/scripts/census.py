"""qf-hotsites: the census from scan.py's accumulators.

    python census.py <out json> <scan npz of the long tier> [name=<scan npz> ...]

A sensor-fixed site: over the second largest of its eight same-colour neighbours by 3 sigma of the injected model in at least
FRAC of the frames, and in all four members at once in at least FRAC of the groups. The excess is the mean over all
frames of the site less the median of the eight. Prints counts by excess and colour, how many of the sites also stand out
in the other scans, and the excess there."""
import json
import sys
import numpy as np

FRAC = 0.8
out, first = sys.argv[1:3]
z = np.load(first)
nf, ng = int(z['frames']), int(z['groups'])
ex = z['sum_ex'] / nf
med = z['sum_med'] / nf
top = z['n_top'] / nf
grp = z['n_grp'] / ng
mn = z['sum_min'] / ng
print('%s: %d frames, %d groups' % (first, nf, ng))
fix = (top >= FRAC) & (grp >= FRAC)
fix[:4] = fix[-4:] = False
fix[:, :4] = fix[:, -4:] = False
y, x = np.nonzero(fix)
c = (x & 1) + (y & 1)
e = ex[y, x]
print('sensor-fixed sites at %.2f of frames and groups: %d' % (FRAC, len(x)))
for f in (0.5, 0.7, 0.9, 0.95, 0.99):
    q = (top >= f) & (grp >= f)
    print('  the same at %.2f: %d, of them over 20 DN %d, over 60 DN %d' % (f, q.sum(), (q & (ex > 20)).sum(), (q & (ex > 60)).sum()))
print('excess DN      red  green   blue   surroundings under 15 DN')
for lo, hi in ((0, 10), (10, 20), (20, 40), (40, 80), (80, 160), (160, 320), (320, 640), (640, 1e9)):
    q = (e >= lo) & (e < hi)
    print('%6d to %-6s %4d %5d %6d %8d' % (lo, '' if hi > 1e6 else int(hi), (q & (c == 0)).sum(), (q & (c == 1)).sum(), (q & (c == 2)).sum(),
                                           (q & (med[y, x] < 15)).sum()))
rows = [dict(x=int(a), y=int(b), colour='RGB'[k], excess=round(float(v), 1), smallest=round(float(mn[b, a]), 1), around=round(float(med[b, a]), 1),
             frames=round(float(top[b, a]), 3), groups=round(float(grp[b, a]), 3)) for a, b, k, v in zip(x, y, c, e)]
for s in sys.argv[3:]:
    name, p = s.split('=', 1)
    o = np.load(p)
    oe = o['sum_ex'][y, x] / int(o['frames'])
    ot = o['n_top'][y, x] / int(o['frames'])
    sh = float(o['shutter'][0])
    for r, v, t in zip(rows, oe, ot):
        r[name] = round(float(v), 2)
        r[name + '_frames'] = round(float(t), 2)
    for lo, hi in ((0, 20), (20, 40), (40, 80), (80, 1e9)):
        q = (e >= lo) & (e < hi)
        if q.any():
            print('%-10s %5.2f s: sites of %d DN and more here: %4d; excess there median %7.1f, 10 to 90 %% %6.1f to %6.1f; ratio there / here median %.3f; found there in 0.8 of frames: %d'
                  % (name, sh, lo, q.sum(), np.median(oe[q]), *np.percentile(oe[q], (10, 90)), np.median(oe[q] / e[q]), (ot[q] >= .8).sum()))
rows.sort(key=lambda r: -r['excess'])
json.dump(rows, open(out, 'w', newline='\n'), indent=0)
for r in rows[:40]:
    print(r)
