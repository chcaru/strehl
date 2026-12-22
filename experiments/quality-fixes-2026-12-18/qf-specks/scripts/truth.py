"""qf-specks: hit or glint? The same plane's 1.3 s group as an independent witness for the 8 s specks of night 11.

    python -I truth.py <scan npz of all tiers> <out txt>

The rung shots of a plane stand on the same sensor steps minutes at most after the base shots, so a real point of light
is on the same site of the same shot, 1.3 / 8 as strong. For each 8 s speck over 129 DN (the parked switch's floor) on
a plane with a 1.3 s group: the 1.3 s site over the median of its eight neighbours, times 8 / 1.3, over the same in the
8 s shot. A hit reads 0, a glint 1. Error: the 1.3 s noise at that level, scaled. Controls: lone sites the other three
shots do see (share over 0.5, a random 2000) must read about 1; the same specks 40 sites to the right about 0."""
import sys
import numpy as np
sys.path.insert(0, __file__.replace('\\', '/').rsplit('/', 1)[0])
import sp

z = np.load(sys.argv[1])
R = z['rows']
G = [g for g in sp.groups(sp.STACKS['night11']) if len(g['files']) == 4]
B = {g['ordinal']: g for g in G if g['shutter'] == 8}
S = {g['ordinal']: g for g in G if abs(g['shutter'] - 1.3) < .01}
R = R[(R[:, 8] == 8) & (R[:, 5] >= 129.3) & np.isin(R[:, 0], list(S))]
rng = np.random.default_rng(3)
L, out, con, off = [], [], [], []


def say(s):
    L.append(s)
    print(s, flush=True)


def rise(a, x, y):
    o = sp.GR if (x + y) & 1 else sp.RB
    m = float(np.median([a[y + dy, x + dx] for dy, dx in o]))
    return float(a[y, x]) - m, m


for o in sorted(S):
    Q = R[R[:, 0] == o]
    for m in range(4):
        q = Q[Q[:, 1] == m]
        if not len(q) and m:
            continue
        a, b = sp.decode(str(z['folder']), B[o]['files'][m]), sp.decode(str(z['folder']), S[o]['files'][m])
        for r in q:
            x, y = int(r[2]), int(r[3])
            (p, pm), (s, sm) = rise(a, x, y), rise(b, x, y)
            out.append((o, m, x, y, r[5], r[7], pm, s * 8 / 1.3 / p, sp.sigma(max(sm, 0)) * 1.2 * 8 / 1.3 / p))
            if x + 40 < sp.W - 8:
                off.append(rise(b, x + 40, y)[0] * 8 / 1.3 / p)
        if m == 0 and o % 4 == 0:
            r = sp.specks([a] + [sp.decode(str(z['folder']), B[o]['files'][i]) for i in (1, 2, 3)])
            r = r[(r[:, 0] == 0) & (r[:, 4] >= 129.3) & (r[:, 6] > .5) & (r[:, 7] == 0)]
            for r in r[rng.permutation(len(r))[:250]]:
                x, y = int(r[1]), int(r[2])
                con.append(rise(b, x, y)[0] * 8 / 1.3 / rise(a, x, y)[0])
O = np.array(out)
np.save(sys.argv[2].replace('.txt', '.npy'), O)
say('controls: %d witnessed lone sites read %.2f median, %.2f to %.2f for 90 %%; specks read 40 sites aside %.2f median, %.2f to %.2f' % (
    len(con), np.median(con), *np.percentile(con, [5, 95]), np.median(off), *np.percentile(off, [5, 95])))
t, e = O[:, 7], O[:, 8]
glint, hit = (t > .5) & (t > 3 * e), (t < .5) & (t + 2 * e < .6)
for n, w in (('dark ground (median under 10 DN)', O[:, 6] < 10), ('dim, 10 to 300 DN', (O[:, 6] >= 10) & (O[:, 6] < 300)), ('lit, 300 DN and more', O[:, 6] >= 300)):
    say('%-34s %3d specks: %3d hits, %3d glints, %3d undecided' % (n, w.sum(), (w & hit).sum(), (w & glint).sum(), (w & ~hit & ~glint).sum()))
for c, cn in enumerate(('red', 'green', 'blue')):
    w = sp.colour(O[:, 2].astype(int), O[:, 3].astype(int)) == c
    say('%-34s %3d specks: %3d hits, %3d glints, %3d undecided' % (cn, w.sum(), (w & hit).sum(), (w & glint).sum(), (w & ~hit & ~glint).sum()))
say('the glints: plane, shot, site, DN over its largest neighbour, share the other shots see, over what, reading in the 1.3 s shot')
for r in O[glint][np.argsort(-O[glint][:, 4])]:
    say('  plane %d shot %d (%d, %d) %5.0f DN, share %.2f, on %.0f DN: %.2f +- %.2f' % (r[0], r[1] + 1, r[2], r[3], r[4], r[5], r[6], r[7], r[8]))
for T in (.05, .1, .15, .2, .25):
    w = O[:, 5] < T
    say('witness under %.2f: %3d hits kept as hits, %3d glints taken' % (T, (w & hit).sum(), (w & glint).sum()))
open(sys.argv[2], 'w', newline='\n').write('\n'.join(L) + '\n')
