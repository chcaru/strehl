"""What an arm costs: python -B price.py <window> <base file> <arm files> ...      Green, DN, inside the cells' own 512 px.
grain    in plain dark cells (the two shots share less drawing than one noise, half the grown animal's middle light or less): scatter of the
         finest size (1.48 x the middle of |value|), the arm over the base, and the base over one shot's
ground   the same on the darkest tenth of all plain cells, and its level, DN
dark     of the px in a ring 3 to 8 px from a glint: under half of the merge before glint layer and restoration (GR1's own measure), and
         under half of the darker of the two sharp shots there (the least of 3 x 3 px)
edges    px outside what either sharp shot has within 1 px round, by over 3 noises and 10 %: above, below. In cells that count as drawing only
glints   px over 4 times the body: how many, their light over the base's, the brightest"""
from common import *
from skin import body

name, base, files = sys.argv[1], sys.argv[2], sys.argv[3:]
w = window(name); c = Cells(w); bend = J._steady(w); s = shots(name); load = lambda f: np.nan_to_num(np.load(G / 'out' / f'arm-{name}-{f}.npy'))
B = load(base); BODY = np.maximum(body(B), 2); plainly = load('p-neither'); a, b = np.array(s['a']), np.array(s['b'])
fine = lambda v: v - blur(v, .8); mad = lambda v: 1.48 * float(np.median(np.abs(v)))
light = c.mean(B); hidden = strength(a, a, b, c)
plain = c.inside & (np.abs(hidden['1 to 2']['both']) < .05) & (np.abs(hidden['2 to 4']['both']) < .05)
lit = np.median(light[c.inside & s['real']]); dark = plain & (light < lit / 2); g = plain & (light <= np.quantile(light[plain], .1)) if plain.any() else plain
P, D_, I = (c.spread(m) for m in (plain, dark & ~g, g)); R = c.spread(s['real'] & c.inside)
over = (B > 4 * BODY).astype(np.uint8); d = cv2.distanceTransform(1 - over, cv2.DIST_L2, 5); ring = ((d >= 3) & (d <= 8))[c.on] & R
k3 = np.ones((3, 3), np.uint8)
hi, lo = cv2.dilate(np.maximum(a, b), k3)[c.on], cv2.erode(np.minimum(a, b), k3)[c.on]
fb, fa = fine(bend(B))[c.on], fine(a)[c.on]; pn = plainly[c.on]; Bo = B[c.on]; ov = over[c.on].astype(bool) & R
print(f'## {name}: {int((dark & ~g).sum())} plain dark cells at {np.median(light[dark & ~g]) if (dark & ~g).any() else 0:.0f} DN, {int(g.sum())} darkest at {np.median(light[g]) if g.any() else 0:.1f} DN; '
      f'{ring.sum()} px beside glints, {ov.sum()} px of glint')
if (dark & ~g).any():
    print('   base grain over one shot: plain dark %.2f, darkest %.2f' % (mad(fb[D_]) / mad(fa[D_]), mad(fb[I]) / mad(fa[I])), '; one shot, in the noise unit of the model (one photosite = 1): %.2f, %.2f' % (mad(fa[D_]), mad(fa[I])))
for f in [base] + files:
    A = load(f); S = bend(A); fA = fine(S)[c.on]; A, S = A[c.on], S[c.on]
    grain = (mad(fA[D_]) / mad(fb[D_]) if D_.any() else np.nan, mad(fA[I]) / mad(fb[I]) if I.any() else np.nan)
    dk1 = (A < pn / 2)[ring].mean()
    up, dn = ((S > hi + np.maximum(3, .05 * hi)) & R)[R].mean(), ((S < lo - np.maximum(3, .05 * lo)) & R)[R].mean()
    dn_ring = (S < lo - np.maximum(3, .15 * lo))[ring].mean()
    print(f'{f:<24} grain x{grain[0]:.2f} ground x{grain[1]:.2f} at {np.median(A[I]) if I.any() else np.nan:6.2f} DN | dark ring {dk1:6.2%}, under both shots {dn_ring:6.2%} | '
          f'edges above {up:6.2%} below {dn:6.2%} | glint px {int((A > 4 * BODY[c.on])[R].sum())}, light x{A[ov].sum() / Bo[ov].sum():.3f}, 99.9 % {np.quantile(A[ov], .999):.0f}', flush=True)
for f in files:                                                                   # the level itself, cell by cell
    m = (c.mean(load(f)) - light)[plain & (light < lit / 2)]
    print(f'{f:<24} level of a plain dark cell against the base, DN: middle {np.median(m):+.3f}, highest hundredth {np.quantile(m, .99):+.2f}, lowest {np.quantile(m, .01):+.2f}')
print('what each arm moved, by the distance from a glint px: the share of px that differ by over 2 %, brighter / darker, and by over 10 % of the light')
at = {'on it': d[c.on] == 0, '1 to 3': (d[c.on] > 0) & (d[c.on] < 3), '3 to 8': (d[c.on] >= 3) & (d[c.on] <= 8), 'over 8': d[c.on] > 8}
for f in files:
    A = load(f)[c.on]; r = A / np.maximum(Bo, 5)
    r0 = Bo / np.maximum(Bo, 5)
    print(f'{f:<24} ' + ' | '.join(f'{n}: {((r - r0) > .02)[m & R].mean():.1%} / {((r - r0) < -.02)[m & R].mean():.1%}, {((r - r0) > .1)[m & R].mean():.1%} / {((r - r0) < -.1)[m & R].mean():.1%}' for n, m in at.items()), flush=True)
