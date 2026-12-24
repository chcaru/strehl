"""python bites.py : notches the outline cuts into the animal: what a closing of 14 px fills and the outline does not, over 150 px of area, with the light of both masters there against the ground 30 to 60 px outside. A sheet of the likely ones."""
import cv2, numpy as np
from grade import disc
from reg import warp
from see import enc
from where import W
al = (np.load(W + 'm/floor/alpha.npy') > 127).astype(np.uint8); A = np.load(W + 'm/floor/up.npy', mmap_mode='r'); B = warp(np.load(W + 'm/crossed/up.npy')); al[:604] = 0
r = cv2.morphologyEx(al, cv2.MORPH_CLOSE, disc(14)) & (1 - al); r = cv2.morphologyEx(r, cv2.MORPH_OPEN, disc(3)); n, lab, st, c = cv2.connectedComponentsWithStats(r)
far = cv2.dilate(al, disc(60)) & (1 - cv2.dilate(al, disc(30))); L = []
for i in range(1, n):
    x, y, w, h, a = st[i]
    if a < 150: continue
    s = np.s_[max(y - 80, 0):y + h + 80, max(x - 80, 0):x + w + 80]; k = lab[s] == i; f = far[s] > 0
    if f.sum() < 50: f = (al[s] == 0) & ~k
    v = [np.median(m[s][k], 0) * 14848 - (np.median(m[s][f], 0) * 14848 if f.any() else 0) for m in (A, B)]; q = [min(t[0], t[1]) for t in v]
    L.append((min(q), a, x + w // 2 - 100, y + h // 2 - 604, v[0].round(1), v[1].round(1)))
L.sort(key=lambda t: -t[0]); print(len(L)); [print(*t) for t in L[:22]]; T = []
for q, a, x, y, *_ in L[:22]:
    for m in (A, B):
        v = np.asarray(m[y + 604 - 60:y + 664, x + 40:x + 160]).clip(0) * 14848 / 20; v = v / (1 + v.max(-1, keepdims=True) * .6); p = np.ascontiguousarray((enc(np.clip(v, 0, 1))[..., ::-1] * 255).astype(np.uint8).repeat(2, 0).repeat(2, 1))
        cs, _ = cv2.findContours(al[y + 544:y + 664, x + 40:x + 160].repeat(2, 0).repeat(2, 1), cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE); cv2.drawContours(p, cs, -1, (0, 230, 230), 1); cv2.putText(p, '%d,%d' % (x, y), (3, 12), 0, .4, (255, 255, 255), 1); T.append(cv2.copyMakeBorder(p[:240, :240], 0, 4 + 240 - p.shape[0], 0, 4 + 240 - p.shape[1], 0))
cv2.imwrite(W + 'look/z/bites.png', np.vstack([np.hstack(T[i:i + 8] + [np.zeros_like(T[0])] * (8 - len(T[i:i + 8]))) for i in range(0, len(T), 8)]))
