"""Straight thin lines, 41 px long, over a glint's core, found in the shots only.   WIN=<window> [PLANT=cross] python cross5.py
Every second plane, green. 24 directions 7.5 degrees apart: the ridge across (scale 1.3 px, lit or dark) over the light there (blurred by 4 px), the best of 3 x 3 px, and of that the LEAST along 41 px. A line: that least is .15 or more,
its middle stands on the engine's core (its dump, 2 px round it), and the plane is 6 or more from the plane where the light under it is greatest. Of lines within 12 px and 20 degrees, any plane, the strongest."""
import os, json, pathlib, numpy as np, cv2, bench; from thin_k import kernel; from orient import AT
WI = os.environ['WIN']; PL = os.environ.get('PLANT'); O = pathlib.Path('G:/strehl-work/qf-review-pitfit/out'); D = dict(scarab='gs', dragonfly='dfly', beetle='sternA')[WI]; N = PL or WI
w = __import__('plant').planted(PL) if PL else bench.Window(pathlib.Path('G:/strehl-work/tb3-window/store3') / WI).wide; n = len(w.planes); X, Y = AT[WI]; h, wd = w.shape
C = np.memmap(f'G:/strehl-work/qf-glintring/dump/{D}-core.f32', np.float32, 'r').reshape(3168, 4752); c = np.rot90(np.asarray(C[X // 2:(X + wd) // 2, 4752 - (Y + h) // 2:4752 - Y // 2])).repeat(2, 0).repeat(2, 1); core = cv2.dilate((c > .5).astype(np.uint8), np.ones((5, 5), np.uint8)) > 0; core[:40] = core[-40:] = False; core[:, :40] = core[:, -40:] = False
TH = np.arange(24) * np.pi / 24; K = [kernel(t, 1.3) for t in TH]; S = []; yy, xx = np.nonzero(core)
for t in TH: k = np.zeros((41, 41), np.uint8); u = np.linspace(-20, 20, 121); k[np.round(20 + u * np.sin(t)).astype(int), np.round(20 + u * np.cos(t)).astype(int)] = 1; S.append(k)
top = np.zeros(len(yy), np.float32); at = np.zeros(len(yy), np.int16); best = {s: (np.zeros((n + 1) // 2 * len(yy), np.float32).reshape(-1, len(yy)), np.zeros(((n + 1) // 2, len(yy)), np.uint8)) for s in (1, -1)}; L1 = np.ones((3, 3), np.uint8); nz = np.sqrt((K[0] ** 2).sum())
for q in range(0, n, 2):
    v = np.ascontiguousarray(w.planes[q][..., 1]).astype(np.float32); b = cv2.blur(v, (3, 3))[yy, xx]; g = b > top; top[g] = b[g]; at[g] = q; L = np.maximum(cv2.GaussianBlur(v, (0, 0), 4), 20)
    for j, k in enumerate(K):
        r = cv2.filter2D(v, -1, k) / L
        for s in (1, -1): e = cv2.erode(cv2.dilate(s * r, L1), S[j])[yy, xx]; m, a = best[s]; g = e > m[q // 2]; m[q // 2][g] = e[g]; a[q // 2][g] = j
T = []; far = np.abs(np.arange(0, n, 2)[:, None] - at[None]) >= 6
for s in (1, -1):
    m, a = best[s]; ls = L if 0 else None; i, j = np.nonzero((m >= .15) & far); o = np.argsort(-m[i, j]); taken = []
    for z in o:
        p = (yy[j[z]], xx[j[z]]); t = int(a[i[z], j[z]])
        if any(abs(p[0] - y) <= 12 and abs(p[1] - x) <= 12 and min(abs(t - t2), 24 - abs(t - t2)) <= 2 for y, x, t2 in taken): continue
        taken.append((*p, t)); T.append(dict(sign=s, plane=int(2 * i[z]), glint=int(at[j[z]]), at=[int(p[0]), int(p[1])], way=t, s=round(float(m[i[z], j[z]]), 3)))
        if len(taken) >= 4000: break
print(N, 'px on a core', len(yy), 'lines', len(T), 'lit', sum(o['sign'] > 0 for o in T), 'in front (lower plane)', sum(o['plane'] < o['glint'] for o in T), '| over .3:', sum(o['s'] > .3 for o in T), flush=True); json.dump(T, open(O / f'{N}-x5.json', 'w'))
