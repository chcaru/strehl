"""hairs.py: the fine hairs that matte.py lost, given back, after matte.py and rim.py (mend 10). No place is named.

matte.py keeps only what is joined to the sure animal px by px, and then drops loose thin pieces. A fine hair with a dark root is not joined, so it
went as a whole. Here a hair is found by its shape: light on a line. For each px of the ground near the animal the mean light along a line of LONG px
is held against the light on both sides of it, in 16 directions. A line counts if it stands over the noise of this same measure on bare ground, is long
and thin, and its nearer end is close to the animal. Only then is it let in, by its own light, and nothing round it.
Writes alpha.npy (the old one is kept as alpha-rim.npy) and hairs.npy, the px given back. hairs.json: every hair, its ends, its length."""
import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
import os, json, shutil, numpy as np, cv2
from place import D
cv2.setNumThreads(4); DN = 14848.
LONG, SIDE, HIGH, LOW, LEAST, ROOT, REACH, WIDE = 25, 6, 6., 1.5, 26, 45, 220, 2.4      # px; px; DN over the lighter side; the same; px of length; px from the animal; px; px at half its light
disc = lambda r: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1,) * 2)
g = lambda x, s: cv2.GaussianBlur(x, (0, 0), s)


def kernels():
    n = LONG + 2 * SIDE + 6; n += 1 - n % 2; y, x = np.mgrid[-(n // 2):n // 2 + 1, -(n // 2):n // 2 + 1].astype(np.float32); K = []
    for a in np.arange(16) * np.pi / 16:
        u, v = x * np.cos(a) + y * np.sin(a), -x * np.sin(a) + y * np.cos(a); on = np.clip(LONG / 2 + .5 - np.abs(u), 0, 1); band = lambda c, w: (on * np.clip(w / 2 + .5 - np.abs(v - c), 0, 1)) / (on * np.clip(w / 2 + .5 - np.abs(v - c), 0, 1)).sum()
        K.append((band(0, 2.5), band(-SIDE, 3), band(SIDE, 3)))
    return K


def main():
    if not os.path.exists(D + 'alpha-rim.npy'): shutil.copyfile(D + 'alpha.npy', D + 'alpha-rim.npy')
    al, body = np.load(D + 'alpha-rim.npy'), np.load(D + 'body.npy'); m = np.load(D + 'up.npy', mmap_mode='r'); H, W = al.shape; seen = (al > 12).astype(np.uint8)
    q = cv2.resize(seen, (W // 4, H // 4), interpolation=cv2.INTER_AREA); near = cv2.resize(cv2.dilate(q, disc(REACH // 4)), (W, H), interpolation=0)
    R, E = np.zeros((H, W), np.float32), np.zeros((H, W), np.float32); K = kernels(); P = 40
    for y in range(0, H, 1024):
        for x in range(0, W, 1056):
            if not (near[y:y + 1024, x:x + 1056] & (1 - seen[y:y + 1024, x:x + 1056])).any(): continue
            a, b, c, d = max(y - P, 0), min(y + 1024 + P, H), max(x - P, 0), min(x + 1056 + P, W); v = np.clip(np.asarray(m[a:b, c:d]) * DN, -20, 60); v = v @ np.array([.45, .35, .2], np.float32)
            v = np.minimum(v, 40); r = np.full(v.shape, -99, np.float32)
            for on, l, k in K: p, i, j = (cv2.filter2D(v, -1, t) for t in (on, l, k)); r = np.maximum(r, p - np.maximum(i, j))      # over the LIGHTER side: a step is no line
            s = np.s_[y - a:y - a + min(1024, H - y), x - c:x - c + min(1056, W - x)]; R[y:y + 1024, x:x + 1056] = r[s]; E[y:y + 1024, x:x + 1056] = v[s]
    free = (near > 0) & (cv2.dilate(seen, disc(7)) == 0); mid = np.median(R[free][::7]); noise = 1.4826 * np.median(np.abs(R[free][::7] - mid)); print('noise of the line measure on bare ground %.2f DN: HIGH is %.0f times that, LOW %.0f times' % (noise, HIGH / noise, LOW / noise))
    solid = cv2.resize(cv2.morphologyEx(cv2.resize(body, (W // 4, H // 4), interpolation=cv2.INTER_AREA), cv2.MORPH_OPEN, disc(5)), (W, H), interpolation=0) > 0; R[(near == 0) | solid] = 0; lost = al < 60; line = ((R > np.maximum(LOW, .4 * cv2.dilate(R, disc(9)))) & (cv2.dilate(lost.astype(np.uint8), disc(2)) > 0)).astype(np.uint8); skirt = cv2.dilate(np.load(D + 'skirt.npy'), disc(6)); n, lab, st, _ = cv2.connectedComponentsWithStats(line, connectivity=8); top = np.zeros(n, np.float32); i = line > 0; np.maximum.at(top, lab[i], R[i])
    gap = np.full(n, 1e9, np.float32); far = cv2.distanceTransform((~solid).astype(np.uint8), cv2.DIST_L2, 5); np.minimum.at(gap, lab[i], far[i]); out = al.astype(np.float32) / 255; back = np.zeros((H, W), np.uint8); L = []; why = dict(faint=0, short=0, thick=0, far=0, edge=0, skirt=0, kept=0, blurred=0)
    for k in range(1, n):
        x, y, w, h, area = st[k]
        if area < 20: continue
        p = np.argwhere(lab[y:y + h, x:x + w] == k).astype(np.float32); z = p - p.mean(0); u = np.linalg.svd(z, full_matrices=False)[2][0]; t = z @ u; long = float(np.hypot(w, h) if w * h > area * 4 else np.ptp(t))
        if top[k] < HIGH: why['faint'] += 1; continue
        if long < LEAST: why['short'] += 1; continue
        if area / long > 5.5: why['thick'] += 1; continue
        if gap[k] > ROOT: why['far'] += 1; continue
        if (lost[y:y + h, x:x + w] & (lab[y:y + h, x:x + w] == k)).sum() < 40: why['kept'] += 1; continue
        if (far[y:y + h, x:x + w][lab[y:y + h, x:x + w] == k] > 9).mean() < .5: why['edge'] += 1; continue          # it runs along the animal's edge: glow
        if skirt[y:y + h, x:x + w][lab[y:y + h, x:x + w] == k].mean() > .2: why['skirt'] += 1; continue            # what rim.py took on purpose
        e = 6; s = np.s_[max(y - e, 0):y + h + e, max(x - e, 0):x + w + e]; b = (lab[s] == k).astype(np.uint8); v = g(E[s], .8); base = np.median(v[(cv2.dilate(b, disc(5)) > 0) & (cv2.dilate(b, disc(3)) == 0)])
        c = v - base; peak = g(cv2.dilate(c * b, disc(5)), 3); r = np.clip((c / np.maximum(peak, 1.) - .15) / .4, 0, 1); r = r * r * (3 - 2 * r) * np.clip(g(cv2.dilate(b, disc(1)).astype(np.float32), 1.) * 1.3, 0, 1)
        half = ((c > .5 * peak) & (b > 0)).sum() / long; gain = ((r > .3) & lost[s] & (cv2.dilate(seen[s], disc(2)) == 0)).sum()
        if half > WIDE: why['blurred'] += 1; continue                                   # a thing far out of focus, not a hair
        if gain < 30: why['kept'] += 1; continue
        out[s] = np.maximum(out[s], r); back[s] |= (r > .3).astype(np.uint8); a = p[t.argmin()], p[t.argmax()]; L.append([int(p[:, 1].mean() + x), int(p[:, 0].mean() + y), round(long), round(float(top[k]), 1), round(float(gap[k])), round(float(np.median(c[b > 0])), 1), round(float(half), 1)])
    np.save(D + 'alpha.npy', (np.clip(out, 0, 1) * 255 + .5).astype(np.uint8)); np.save(D + 'hairs.npy', back & (al < 76)); json.dump(L, open(D + 'hairs.json', 'w'))
    print('hairs given back: %d, %d px; lines not taken: %s' % (len(L), (back & (al < 76)).sum(), why)); [print(*t) for t in L]


if __name__ == '__main__': main()
