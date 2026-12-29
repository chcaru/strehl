"""Six close cards larger still (the middle 66 px of 90 at 9 times), without grain in the shot taken off. Still blind."""
import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
import cv2, numpy as np, pathlib
D = pathlib.Path('G:/strehl-work/qf-mends2/trial-4/deck'); O = pathlib.Path('G:/strehl-work/qf-review-mends2/deckv'); t = []
for n, x0, y0 in ((3, 14, 8), (7, 14, 16), (10, 0, 0), (32, 0, 26), (29, 10, 14), (52, 0, 0)):
    q = cv2.imread(str(D / f'card-{n:02d}.png')); v = [q[31:300:3, x + 1:x + 270:3][y0:y0 + 62, x0:x0 + 66] for x in (0, 280, 560)]; li = min(2.2, 235 / np.percentile(v[0], 98)); v = [cv2.resize(np.clip(p * li, 0, 255).astype(np.uint8), None, fx=9, fy=9, interpolation=cv2.INTER_NEAREST) for p in v]; r = np.hstack([np.pad(p, ((20, 4), (0, 6), (0, 0))) for p in v]); cv2.putText(r, f'{n}   shot | A | B', (4, 15), 0, .5, (255,) * 3, 1); t.append(r)
for i in range(0, 6, 2): cv2.imwrite(str(O / f'd{i // 2}.png'), np.vstack(t[i:i + 2]))
