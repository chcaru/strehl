"""qf-specks: what the one-frame events on the dark frames are (reads darks.py's file).

    python -I darkstat.py <darks.npz> <out txt>

An event: a cluster whose brightest site is over T, at a site that swings in no other frame (no excursion over 15 DN
within 1 site in any other of the dark frames). The three explanations predict different things:
  a particle     a rate per second of shutter, no recurrence by site, clusters and tracks, any colour, and the same
                 charge at every ISO
  a blinking site  recurrence at the same site in other frames, one site only
  read noise     a rate per frame whatever the shutter, one site, levels falling off steeply
"""
import sys
import numpy as np
from scipy.stats import chi2
sys.path.insert(0, __file__.replace('\\', '/').rsplit('/', 1)[0])
import sp

z = np.load(sys.argv[1])
E, C, M = z['exc'], z['clu'], z['meta']
L = []


def say(s=''):
    L.append(s)
    print(s, flush=True)


def ci(n, t):
    return n / t, (chi2.ppf(.025, 2 * n) / 2 if n else 0) / t, chi2.ppf(.975, 2 * n + 2) / 2 / t


# how many frames each site swings in
key = E[:, 2].astype(np.int64) * sp.W + E[:, 1].astype(np.int64)
u, cnt = np.unique(key, return_counts=True)
grid = np.zeros((sp.H + 2, sp.W + 2), np.uint16)
grid[u // sp.W + 1, u % sp.W + 1] = cnt
sh, iso = M[:, 0], M[:, 1]
nf = len(M)
say('%d dark frames, %.0f s of shutter at ISO 100, %.0f s at ISO 320; %d excursions over 11 sigma at %d sites' % (nf, sh[iso == 100].sum(), sh[iso == 320].sum(), len(E), len(u)))
fr, x, y, pk, tot, ns, w, h = C.T
fr = fr.astype(int); x = x.astype(int); y = y.astype(int)
other = np.array([grid[b:b + 3, a:a + 3].sum() for a, b in zip(x, y)]) - ns.clip(max=9)
g = np.where(iso[fr] == 320, 3.2, 1.0)                 # DN per electron against ISO 100
once = np.array([grid[b + 1, a + 1] == 1 for a, b in zip(x, y)])
say('clusters over 15 DN: %d, of them at a site that swings in another frame too: %d' % (len(C), (~once).sum()))
say()
say('recurrence by strength (ISO 100): events, share at a site with an excursion in another frame; chance that a random site has one: %.4f' % ((cnt >= 1).sum() / (sp.W * sp.H)))
for lo, hi in ((15, 20), (20, 30), (30, 60), (60, 100), (100, 200), (200, 400), (400, 1000), (1000, 1e5)):
    q = (iso[fr] == 100) & (pk >= lo) & (pk < hi)
    say('  %5d to %6d DN: %6d events, recur %.3f, more than one site %.2f' % (lo, hi, q.sum(), 1 - once[q].mean() if q.any() else 0, (ns[q] > 1).mean() if q.any() else 0))
say()
say('events at quiet sites, by shutter (95 % range); a rate per second that holds over the shutters is a particle\'s')
for T in (40, 60, 100, 200, 400, 1000):
    tn = tt = 0
    line = []
    for s in sorted(set(np.round(sh, 4))):
        f = (np.round(sh, 4) == s) & (iso == 100)
        q = once & f[fr] & (pk >= T)
        n, t = q.sum(), f.sum() * s
        tn += n; tt += t
        line.append('%.3g s: %d in %d' % (s, n, f.sum()))
    r = ci(tn, tt)
    say('  over %4d DN: %s; %.4f a second [%.4f, %.4f]' % (T, '; '.join(line), *r))
for T in (60, 100, 200):
    q = once & (iso[fr] == 100) & (pk >= T)
    # is a constant per second better than a constant per frame? log likelihood ratio, one rate each
    n = np.bincount(fr[q], minlength=nf)[iso == 100]; s = sh[iso == 100]
    ls = n.sum() / s.sum() * s; lf = np.full(len(s), n.mean())
    ll = lambda m: (n * np.log(m) - m).sum()
    say('  over %d DN: a rate per second fits better than a rate per frame by %.1f in log likelihood' % (T, ll(ls) - ll(lf)))
# an extra term that does not grow with the shutter
s8 = {T: ci((once & (iso[fr] == 100) & (sh[fr] >= 4) & (pk >= T)).sum(), sh[(iso == 100) & (sh >= 4)].sum()) for T in (60, 200)}
s2 = {T: ci((once & (iso[fr] == 100) & (sh[fr] < 4) & (pk >= T)).sum(), sh[(iso == 100) & (sh < 4)].sum()) for T in (60, 200)}
for T in (60, 200):
    say('  over %d DN a second: shutters of 4 s and more %.3f [%.3f, %.3f], shorter %.3f [%.3f, %.3f]' % (T, *s8[T], *s2[T]))
area = sp.W * sp.H * (3.76e-4) ** 2
r = ci((once & (iso[fr] == 100) & (tot >= 60)).sum(), sh[iso == 100].sum())
say('  charge over 60 DN (150 electrons) in the cluster: %.3f a second [%.3f, %.3f] on %.2f cm2 = %.3f per cm2 a minute [%.2f, %.2f] (sea-level muons: about 1 on a level sensor, about half on an upright one)' % (*r, area, *(v / area * 60 for v in r)))
say()
q = once & (iso[fr] == 100) & (pk >= 60)
p = q & (sh[fr] >= 4)
for name, k in (('shutter 4 s and more', p), ('shorter', q & ~p)):
    say('shape over 60 DN, %s: %d events; sites over 8 sigma 1: %d, 2: %d, 3 or 4: %d, 5 to 9: %d, 10 and more: %d; longest side %s' % (
        name, k.sum(), (ns[k] == 1).sum(), (ns[k] == 2).sum(), ((ns[k] > 2) & (ns[k] < 5)).sum(), ((ns[k] > 4) & (ns[k] < 10)).sum(), (ns[k] > 9).sum(), sorted(np.maximum(w, h)[k].astype(int))[::-1][:8]))
c = sp.colour(x, y)
say('colour of the brightest site: red %d, green %d, blue %d (sites are 1 : 2 : 1)' % tuple((c[q] == i).sum() for i in range(3)))
e = np.where(iso[fr] == 320, tot / 3.2, tot) / sp.GAIN100
for name, k in (('ISO 100', once & (iso[fr] == 100) & (tot >= 60)), ('ISO 320', once & (iso[fr] == 320) & (tot >= 60 * 3.2))):
    say('charge a cluster, %s: %d events, a second %.3f; electrons 25 / 50 / 75 / 90 %%: %s' % (name, k.sum(), k.sum() / sh[iso == int(name[4:])].sum(), np.round(np.percentile(e[k], [25, 50, 75, 90])).astype(int) if k.any() else ''))
early = np.array(['D-early' in n for n in z['names']])
for name, f in (('camera on 16 min', early), ('camera on 1 h 45 min and more', ~early)):
    k = q & f[fr]
    say('%s: over 60 DN %.3f a second [%.3f, %.3f]' % (name, *ci(k.sum(), sh[f & (iso == 100)].sum())))
say()
say('the brightest 25 (frame, x, y, peak DN, cluster DN, sites, box)')
for i in np.argsort(-pk * once)[:25]:
    say('  %s %.3g s iso %d (%d, %d) %s %5.0f %5.0f %2d %dx%d' % (z['names'][fr[i]].split('\\')[-1][:12], sh[fr[i]], iso[fr[i]], x[i], y[i], ('red', 'green', 'blue')[c[i]], pk[i], tot[i], ns[i], w[i], h[i]))
open(sys.argv[2], 'w', newline='\n').write('\n'.join(L) + '\n')
