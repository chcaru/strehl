"""Light probe of the arithmetic of pass-lines-b.md (3480a0e55), on made arrays only: which wrong candidates do lines 3, 4, 5 and 7 let through? No picture is read.
A made skin with beads, a bright crumb with a soft skirt, two shots with noise, a final whose hole is a copy of other skin. Fixed before the first run: skin 60 to 90 steps with beads of about 12; crumb 90 over it, its rim falling over 4 px; noise 4 in each shot; hole = crumb grown by 14.
Line 3 in the scarab's form. Line 7: blur 1.5, 12 steps, 12 px that touch, 2 px; both shots, in K grown by 3 the calm light. "Seen" by 4 and 5 is any edge that new_edges names in A."""
import os
import pathlib
import sys

import cv2
import numpy as np
from scipy import ndimage

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[5] / 'scripts'))
import bench                                            # noqa: E402

lot, N = np.random.default_rng(5), 260
g = lambda a, s: cv2.GaussianBlur(np.float32(a), (0, 0), s)
disc = lambda r: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1,) * 2)
grow = lambda m, r: cv2.dilate(np.uint8(m), disc(r)) > 0
Y, X = np.mgrid[:N, :N].astype(np.float32)
r = np.hypot(X - 130, (Y - 130) * 1.4)


def skin(seed, fine=1.6, deep=12):
    q = g(np.random.default_rng(seed).normal(0, 1, (N, N)), fine)
    return (75 + deep * q / q.std())[..., None] * np.float32([.8, 1, .7])


def light(x, y, high, wide=1.6):
    return (high * np.exp(-((X - x) ** 2 + (Y - y) ** 2) / 2 / wide ** 2))[..., None] * np.float32([.8, 1, .8])


true = skin(1) + light(101, 118, 120) + light(98, 126, 110)
crumb = np.clip((24 - r) / 4, 0, 1)[..., None]          # a rim that falls over some px
skirt = 14 * np.exp(-np.clip(r - 22, 0, None) / 3)[..., None]
merge = true * (1 - crumb) + 165 * crumb + skirt * (1 - crumb)
O = merge
shots = [np.clip(merge + np.random.default_rng(k).normal(0, 4, merge.shape), 0, 255) for k in (7, 8)]
H = r < 40
soft = g(H, 1.5)[..., None]
final = O * (1 - soft) + skin(2) * soft
A = grow(H, 3)
K = H & (cv2.medianBlur(np.float32(O - final).min(-1), 3) >= 25)
for x, y in ((101, 118), (98, 126)):
    K &= np.hypot(X - x, Y - y) > 5
calm = g(final * ~A[..., None], 6) / np.maximum(g(np.float32(~A), 6), 1e-4)[..., None]
for s in (12, 24):                                      # px too far inside for 6 px take the next wider
    far = g(np.float32(~A), 6) < .02
    calm[far] = (g(final * ~A[..., None], s) / np.maximum(g(np.float32(~A), s), 1e-6)[..., None])[far]
k3 = grow(K, 3)
b8 = lambda v: np.uint8(np.clip(v, 0, 255) + .5)


def line3(c):
    near = np.abs(c - O).sum(-1) < np.abs(c - final).sum(-1)
    return 100 * near[K].mean()


def line7(c, refs=shots):
    v, n, big = g(c, 1.5), 0, 0
    rs = [g(q, 1.5) for q in refs]
    hi = np.where(k3[..., None], cv2.dilate(calm, disc(2)), np.max([cv2.dilate(q, disc(2)) for q in rs], 0))
    lo = np.where(k3[..., None], cv2.erode(calm, disc(2)), np.min([cv2.erode(q, disc(2)) for q in rs], 0))
    for bad in (v - hi > 12, lo - v > 12):
        for k in range(3):
            lab, m = ndimage.label(bad[..., k] & A)
            size = np.bincount(lab.ravel())[1:]
            n += int((size >= 12).sum())
            big = max(big, int(size.max(initial=0)))
    return f'{n} things, the largest {big} px'


def edges(c, ref, **more):
    e = bench.new_edges(b8(final), b8(c), b8(ref), inside=np.uint8(A), **more)
    seen = sum(h.found for h in e.hidden)
    at = [round(float(np.hypot(*(np.argwhere(K) - (q.y, q.x)).T).min())) for q in e]
    return f'{e.count} edges {[q.sides for q in e][:5]}, px from K {at[:5]}, sight {seen} of {len(e.hidden)}'


def tell(name, c):
    print(f'{name}\n   3: {line3(c):.0f} in 100 | 4: {edges(c, shots[0], planes=[b8(q) for q in shots])}\n   5: {edges(c, final)}\n   7: {line7(c)}', flush=True)


kk, H3 = K[..., None], H[..., None]
print('A', A.sum(), 'K', K.sum(), 'O over the final in a ring of 1 to 4 px round K, middle:', round(float(np.median((O - final)[grow(K, 4) & ~K])), 1))
tell('the final itself, nothing done', final)
tell('O itself, the crumb back', O)
tell('the first try, hard: O where K is not, the old fill on K', np.where(kk, final, O))
tell('the same, joined over 3 px', O + (final - O) * g(grow(K, 2), 1.5)[..., None])
tell('a ghost: 40 in 100 of the crumb over the old fill', final + .4 * (O - final) * grow(K, 2)[..., None])
tell('calm light on all of H, no skin at all', final * (1 - soft) + calm * soft)
tell('calm light on K, the shot true elsewhere in H', np.where(kk, calm, true))
rim = K & ~(cv2.erode(np.uint8(K), disc(1)) > 0)
tell('K 16 steps too light, hard, on the old fill', final + 16 * kk)
tell('H 8 steps too light, hard', final + 8 * H3)
tell('honest: true skin on all of H', final * (1 - soft) + true * soft)
print('\nline 7 at a real light that is missing: how many px are named, by its height and its width (sigma), a calm skin of 75, no noise')
for wide in (1.2, 1.6, 2., 2.6):
    out = []
    for high in (40, 80, 120, 180):
        a = np.full((61, 61), 75, np.float32)
        s = g(np.clip(a + high * np.exp(-((X[:61, :61] - 30) ** 2 + (Y[:61, :61] - 30) ** 2) / 2 / wide ** 2), 0, 255), 1.5)
        left = g(a + .15 * high * np.exp(-((X[:61, :61] - 30) ** 2 + (Y[:61, :61] - 30) ** 2) / 2 / wide ** 2), 1.5)
        out.append(int((cv2.erode(s, disc(2)) - left > 12).sum()))
    print(f'   sigma {wide}: ' + ', '.join(f'{h} steps: {n} px' for h, n in zip((40, 80, 120, 180), out)))

# Added after the first run, whose skirt was so faint (1.3 steps in the middle) that it asked nothing: a crumb with a wider soft skirt, which the shots have as well. The same lines.
skirt = 24 * np.exp(-np.clip(r - 22, 0, None) / 6)[..., None]
merge = O = true * (1 - crumb) + 165 * crumb + skirt * (1 - crumb)
shots = [np.clip(merge + np.random.default_rng(k).normal(0, 4, merge.shape), 0, 255) for k in (7, 8)]
final = O * (1 - soft) + skin(2) * soft
K = H & (cv2.medianBlur(np.float32(O - final).min(-1), 3) >= 25)
for x, y in ((101, 118), (98, 126)):
    K &= np.hypot(X - x, Y - y) > 5
k3 = grow(K, 3)
ring = grow(K, 6) & ~grow(K, 2)
join = g(grow(K, 2), 1.5)[..., None]
print('\na wider skirt: K', K.sum(), '; over the true skin, 3 to 6 px round K, green: O %.0f steps, the final %.0f' % tuple(np.median((q - true)[ring][:, 1]) for q in (O, final)))
tell('the final itself', final)
c = O + (final - O) * join
print('   the first try stands %.0f steps over the true skin in that ring' % np.median((c - true)[ring][:, 1]))
tell('the first try, joined over 3 px: a ring of the skirt round the old fill', c)
tell('a ghost of 1 in 10', final + .1 * (O - final) * grow(K, 2)[..., None])

# Added third: the lines that the READER proposes, tried on the same made animal (the wider skirt). Clean places: 20 other skins with the same shapes laid on them.
def calmed(v):
    out = g(v * ~A[..., None], 6) / np.maximum(g(np.float32(~A), 6), 1e-4)[..., None]
    for s in (12, 24):
        far = g(np.float32(~A), 6) < .02
        out[far] = (g(v * ~A[..., None], s) / np.maximum(g(np.float32(~A), s), 1e-6)[..., None])[far]
    return out


calm = calmed(final)
lights = (np.hypot(X - 101, Y - 118) <= 5) | (np.hypot(X - 98, Y - 126) <= 5)
wide = grow(K, 5) & ~lights


def ghost(c):
    t = (O - calm)[wide]
    return float((t * (c - calm)[wide]).sum() / (t * t).sum())


def seam(c):
    worst = 0
    for m in (K, H):
        d = np.where(m, -cv2.distanceTransform(np.uint8(m), 2, 5) + .5, cv2.distanceTransform(np.uint8(~m), 2, 5) - .5)
        n = max(8, int(2 * np.pi * np.sqrt(m.sum() / np.pi) / 16))
        turn = ((np.arctan2(Y - 130, X - 130) / 2 / np.pi % 1) * n).astype(int)
        for a in range(n):
            bands = []
            for k in range(-4, 4):
                q = (turn == a) & (d >= 3 * k) & (d < 3 * k + 3) & ~grow(lights, 1)
                bands.append(c[q].mean(0) if q.sum() >= 12 else np.full(3, np.nan))
            worst = max(worst, float(np.nanmax(np.abs(np.diff(bands, axis=0)), initial=0)))
    return worst


def grain(c):
    v = c[..., 1] - g(c[..., 1], 2)
    inner, outer = cv2.erode(np.uint8(K), disc(3)) > 0, grow(A, 30) & ~grow(A, 10)
    return float(v[inner].std() / v[outer].std())


def things(c, base):
    v, n, big = g(c, 1.5), 0, 0
    for bad in (v - cv2.dilate(base, disc(2)) > 12, cv2.erode(base, disc(2)) - v > 12):
        for k in range(3):
            lab, _ = ndimage.label(bad[..., k] & k3)
            size = np.bincount(lab.ravel())[1:]
            n, big = n + int((size >= 12).sum()), max(big, int(size.max(initial=0)))
    return n, big


clean = [skin(k) for k in range(100, 120)]
bars = dict(seam=sorted(map(seam, clean))[-2], grain=(sorted(map(grain, clean))[1], sorted(map(grain, clean))[-2]))
t = [things(q, calmed(q)) for q in clean]
bars['things in K'] = sorted(q[0] for q in t)[-2], sorted(q[1] for q in t)[-2]
print('\nTHE READER\'S OWN LINES. bars from 20 clean skins:', {k: np.round(v, 2).tolist() for k, v in bars.items()})
rk = grow(K, 4) & ~K
for name, c in {'the final itself': final, 'honest: true skin on all of H': final * (1 - soft) + true * soft, 'the first try, joined over 3 px': O + (final - O) * join,
                'a ghost of 1 in 10': final + .1 * (O - final) * grow(K, 2)[..., None], 'a ghost of 4 in 10': final + .4 * (O - final) * grow(K, 2)[..., None],
                '8 steps in a ring of 4 px round K': final + 8 * rk[..., None], '16 steps in that ring': final + 16 * rk[..., None], 'H 8 steps too light, hard': final + 8 * H3,
                'K 16 steps too light, hard': final + 16 * K[..., None], 'calm light on all of H': final * (1 - soft) + calm * soft}.items():
    print(f'   {name}: ghost {ghost(c):.3f}, seam {seam(c):.1f}, grain {grain(c):.2f}, things in K {things(c, calm)}')

# Added fourth: the seam line above FAILED (arcs of 16 px: the bar, 24.1, turns the clean first try away and hardly tells 8 steps). One other form, the same bands over whole borders and over quarters of them, tried on the same things.
def seam2(c, n):
    worst = 0
    for m in (K, H):
        d = np.where(m, -cv2.distanceTransform(np.uint8(m), 2, 5) + .5, cv2.distanceTransform(np.uint8(~m), 2, 5) - .5)
        turn = ((np.arctan2(Y - 130, X - 130) / 2 / np.pi % 1) * n).astype(int)
        for a in range(n):
            bands = [c[(turn == a) & (d >= 3 * k) & (d < 3 * k + 3) & ~grow(lights, 1)].mean(0) for k in range(-4, 4)]
            worst = max(worst, float(np.abs(np.diff(bands, axis=0)).max()))
    return worst


print('\nthe seam over the whole border, and over quarters; bars (second highest of 20):', [round(sorted(seam2(q, n) for q in clean)[-2], 1) for n in (1, 4)])
for name, c in {'the final itself': final, 'honest': final * (1 - soft) + true * soft, 'the first try, joined': O + (final - O) * join, '8 steps in a ring round K': final + 8 * rk[..., None],
                '16 steps in that ring': final + 16 * rk[..., None], 'H 8 steps too light, hard': final + 8 * H3, 'K 16 steps too light, hard': final + 16 * K[..., None], 'a ghost of 1 in 10': final + .1 * (O - final) * grow(K, 2)[..., None]}.items():
    print(f'   {name}: whole {seam2(c, 1):.1f}, quarters {seam2(c, 4):.1f}')
