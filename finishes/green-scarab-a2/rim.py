"""rim.py: takes the skirt of light off a bright rim, after matte.py. No place is named.

A gold or green rim is about 8 px wide, but its light runs on for 12 px more at a tenth to a hundredth of its strength, and
the outline of matte.py, which asks only for 'more than the ground', keeps that skirt; lifted, it makes the rim wide and
stepped. Here the light is read inwards from each point of the outline. Where it climbs to a bright rim within DEEP px, and
the skirt has the rim's own colour, the edge is set at the share EDGE of the rim's light, evened along the outline.
Dark skin beside a flash has another colour or no such climb, and stays. Hairs stay: they are colourless.
"""
import os, shutil, numpy as np, cv2
from scipy.ndimage import median_filter, gaussian_filter1d
from place import D
cv2.setNumThreads(4)
DEEP, BRIGHT, EDGE, HUE, GREY, EVEN = 24, .05, .16, .12, .35, 7.   # px; least light of a rim; share; distance of colour; weakest over strongest colour; px along the outline


def main():
    for f in ('alpha', 'body'):                              # always from what matte.py made, so that it may be run again
        if not os.path.exists(D + f + '-matte.npy'): shutil.copyfile(D + f + '.npy', D + f + '-matte.npy')
    al, body = np.load(D + 'alpha-matte.npy'), np.load(D + 'body-matte.npy'); m = np.load(D + 'up.npy', mmap_mode='r'); H, W = body.shape
    g = np.empty((H, W, 3), np.float32)
    for y in range(0, H, 1024): a = max(y - 8, 0); g[y:y + 1024] = cv2.GaussianBlur(np.maximum(m[a:y + 1032], 0), (0, 0), 1.)[y - a:y - a + 1024]
    soft = cv2.GaussianBlur(body.astype(np.float32), (0, 0), 5.); nx, ny = cv2.Sobel(soft, cv2.CV_32F, 1, 0), cv2.Sobel(soft, cv2.CV_32F, 0, 1); del soft
    cs, _ = cv2.findContours(body, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE); new = []; cut = n = 0
    for c in cs:
        p = c[:, 0].astype(np.float32); new.append(p)
        if len(p) < 200: continue
        i = c[:, 0]; v = np.stack([nx[i[:, 1], i[:, 0]], ny[i[:, 1], i[:, 0]]], -1); v /= np.linalg.norm(v, axis=1, keepdims=True) + 1e-6
        k = np.arange(DEEP + 1, dtype=np.float32); P = p[:, None] + v[:, None] * k[None, :, None]; C = np.empty(P.shape[:2] + (3,), np.float32)
        for s in range(0, len(p), 30000): C[s:s + 30000] = cv2.remap(g, P[s:s + 30000, :, 0], P[s:s + 30000, :, 1], cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        N = .7 * C.max(-1) + .1 * C.sum(-1); top = np.minimum(N.max(1), 2.); r = np.arange(len(p))
        kp = (N >= .5 * top[:, None]).argmax(1); over = N >= EDGE * top[:, None]; ke = over.argmax(1)
        a, b = np.log(N[r, np.maximum(ke - 1, 0)] + 1e-6), np.log(N[r, ke] + 1e-6); e = ke - np.clip((b - np.log(EDGE * top + 1e-6)) / np.maximum(b - a, 1e-3), 0, 1) * (ke > 0)
        h = lambda q: q / (q.sum(-1, keepdims=True) + 1e-6); mid = np.maximum(ke - 3, 0)
        ok = (top > BRIGHT) & (ke >= 2) & (ke <= 18) & (kp - ke < 6) & (np.abs(h(C[r, mid]) - h(C[r, kp])).max(-1) < HUE) & (N[r, 0] < .08 * top) & (C[r, kp].min(-1) < GREY * C[r, kp].max(-1))
        w = median_filter(ok.astype(np.uint8), 41, mode='wrap').astype(np.float32); e = np.where(ok, e, 0); q = gaussian_filter1d(ok.astype(np.float32), 9, mode='wrap')
        e = median_filter(np.where(ok, e, gaussian_filter1d(e, 9, mode='wrap') / np.maximum(q, 1e-3)), 15, mode='wrap')
        w = gaussian_filter1d(w, 4, mode='wrap'); e = gaussian_filter1d(e, EVEN, mode='wrap') * w * (w > .02); new[-1] = p + v * e[:, None]
        cut += int((e > 1).sum()); n += len(p)
    del nx, ny
    f = np.zeros((H, W), np.uint8); cv2.fillPoly(f, [np.round(p * 16).astype(np.int32) for p in new], 255, cv2.LINE_AA, 4)
    f = np.minimum(f, body * 255); gone = ((body > 0) & (f < 128)).astype(np.uint8); gone = cv2.morphologyEx(gone, cv2.MORPH_OPEN, np.ones((2, 2), np.uint8))
    zone = cv2.GaussianBlur(cv2.dilate(gone, np.ones((7, 7), np.uint8)).astype(np.float32), (0, 0), 1.5)
    f = cv2.GaussianBlur(f, (0, 0), 1.3); out = np.empty((H, W), np.float32)
    for y in range(0, H, 512): q = np.s_[y:y + 512]; edge = np.clip(f[q].astype(np.float32) * 1.25 - 40, 0, 255); out[q] = al[q] * (1 - zone[q]) + np.minimum(al[q], edge) * zone[q]
    del f, zone
    body2 = body & (1 - gone); k, lab, st, _ = cv2.connectedComponentsWithStats(body2)    # loose pieces: slivers of the skirt, and a faint coloured stain
    for i in range(1, k):
        x, y, w, h, area = st[i]
        if area > 5000: continue
        q = np.percentile(g[y:y + h, x:x + w][lab[y:y + h, x:x + w] == i], 99, axis=0)
        if area < 100 or (q.max() < .002 and q.min() < .35 * q.max()):
            body2[lab == i] = 0; e = cv2.dilate((lab[max(y - 9, 0):y + h + 9, max(x - 9, 0):x + w + 9] == i).astype(np.uint8), np.ones((9, 9), np.uint8))
            if area >= 100: out[max(y - 9, 0):y + h + 9, max(x - 9, 0):x + w + 9][e > 0] = 0; print('stain dropped at', y, x, area, 'px')
    np.save(D + 'alpha.npy', (out + .5).astype(np.uint8)); np.save(D + 'body.npy', body2); np.save(D + 'skirt.npy', gone)
    print('rim: %d of %d outline px moved in, skirt %d px, %.2f %% of the animal' % (cut, n, gone.sum(), 100 * gone.sum() / body.sum()))


if __name__ == '__main__': main()
