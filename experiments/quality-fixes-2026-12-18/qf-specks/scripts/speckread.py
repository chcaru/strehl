"""qf-specks, copied from the review of qf-closeupp0: do planted lone bright sites reach the finished master?

    python -I speckread.py <specks csv> <out txt> label=<planted master>,<clean master>,<planted map>,<name> [...]

Each speck's site is carried into the master through the plane's placement in the planted arm's own map (master px =
reference px inside the kept field; the field's shrink is fitted from the strongest specks). Read there: the largest rise
of planted over clean within 4 px, any colour, in the master's units, against the same reading 24 px away (chance)."""
import re, struct, sys
import numpy as np, tifffile
t = np.genfromtxt(sys.argv[1], delimiter=',', names=True)
out = sys.argv[2]; L = []
def say(s): L.append(s); print(s, flush=True)
def rd(p):
    o = []
    for x in open(p, encoding='utf-8'):
        q = x.split()
        if len(q) > 5 and q[0].isdigit() and q[1] == 'placed':
            o.append([struct.unpack('>d', bytes.fromhex(v))[0] for v in q[2:6]])
    return np.array(o)
W, H = 9504, 6336
for a in sys.argv[3:]:
    lab, r = a.split('=', 1); pm, cm, mp, cov = r.split(',')
    p, c = tifffile.imread(pm), tifffile.imread(cm)
    k = float(cov)
    m = rd(mp)
    d = np.abs(p - c).max(2) if False else (p - c).max(2)
    base = c[..., 1]
    m = m[t['plane'].astype(int)]
    A = m[:, 0] + 1j * m[:, 1]; B = m[:, 2] + 1j * m[:, 3]
    z = (t['x'] + .5 - W / 2) + 1j * (t['y'] + .5 - H / 2)          # native px from the centre
    ref = (z - 2 * B) / A / k                                         # reference frame, then enlarged by 1 / coverage
    X, Y = ref.real + W / 2 - .5, ref.imag + H / 2 - .5
    def at(x, y):
        o = np.full(len(x), np.nan)
        for i, (u, v) in enumerate(zip(np.round(x).astype(int), np.round(y).astype(int))):
            if 40 < u < W - 40 and 40 < v < H - 40: o[i] = d[v - 4:v + 5, u - 4:u + 5].max()
        return o
    v, n = at(X, Y), at(X + 24, Y + 17)
    b = np.array([base[int(np.clip(y, 0, H - 1)), int(np.clip(x, 0, W - 1))] for x, y in zip(X, Y)])
    ph = np.median(np.abs(p - c)[::7, ::7])
    say('%s: background difference of the two masters %.2e (median); chance reading 24 px off: median %.2e, 99 %% %.2e' % (lab, ph, np.nanmedian(n), np.nanpercentile(n, 99)))
    thr = max(np.nanpercentile(n, 99), 1e-4)
    for g, sel in (('on ground or defocused (site under 60 DN)', t['under'] < 60), ('on lit parts', t['under'] >= 60)):
        for s in (100, 300, 630, 2000):
            q = sel & (t['dn'] == s) & np.isfinite(v)
            say('   %-42s %5d DN: %3d planted, %3d show (rise over %.1e); median rise %.2e, largest %.2e' % (g, s, q.sum(), (v[q] > thr).sum(), thr, np.median(v[q]), v[q].max()))
    np.savetxt(out.replace('.txt', '-%s.csv' % lab), np.c_[t['plane'], X, Y, t['dn'], t['under'], v, n, b], delimiter=',', header='plane,mx,my,dn,under,rise,chance,master', comments='', fmt='%.6g')
open(out, 'w', newline='\n').write('\n'.join(L) + '\n')
