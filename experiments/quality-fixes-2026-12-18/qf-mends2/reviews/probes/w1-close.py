"""The close cards larger, with the place where A and B differ (x6 on grey, B less A): it says where to look and not which side is which. Still blind: only the cards are read."""
import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
import cv2, numpy as np, pathlib
D = pathlib.Path('G:/strehl-work/qf-mends2/trial-4/deck'); O = pathlib.Path('G:/strehl-work/qf-review-mends2/deckv'); L = [1, 2, 3, 7, 9, 10, 22, 23, 29, 32, 33, 35, 36, 47, 49, 52]; t = []
for n in L:
    q = cv2.imread(str(D / f'card-{n:02d}.png')); s, a, b = (q[30:300, x:x + 270] for x in (0, 280, 560)); s2, a2, b2 = (q[306:576, x:x + 270] for x in (0, 280, 560)); d = np.int16(b) - a; print(n, 'most', int(np.abs(d).max()), 'px over 4', int((np.abs(d).max(2) > 4).sum() // 9)); lit = (s, a, b) if s.mean() > 70 else (s2, a2, b2); v = [cv2.resize(p, None, fx=5 / 3, fy=5 / 3, interpolation=cv2.INTER_NEAREST) for p in lit + (np.clip(128 + 6 * d, 0, 255).astype(np.uint8),)]; r = np.hstack([np.pad(p, ((22, 4), (0, 6), (0, 0))) for p in v]); cv2.putText(r, f'{n}   shot | A | B | B less A x6', (4, 16), 0, .5, (255,) * 3, 1); t.append(r)
for i in range(0, 16, 4): cv2.imwrite(str(O / f'c{i // 4}.png'), np.vstack(t[i:i + 4]))
