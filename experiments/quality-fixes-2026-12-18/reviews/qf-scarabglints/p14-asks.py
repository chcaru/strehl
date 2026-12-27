"""Five of the thirty answers: the chosen picture, the trial, and the trial's master with the tone of a plain curve 3 stops up, where nothing is cut away. Outline of what the finish lets through in magenta."""
from rv import *
V = {k: np.load(R / f'out/{k}.npy', mmap_mode='r') for k in ('chosen', 'same', 'new')}; TM = HIS.parent / 'mixed-TRIAL-3/master.tiff'; rows = []
for x, y, w in ((4681, 5091, 'take'), (2859, 8840, 'take'), (1666, 4567, 'let'), (4472, 6888, 'let'), (1740, 3215, 'take'), (4254, 6873, 'take')):
    p = 60; X, Y = x + 44, y - 181; s = np.s_[Y - p:Y + p, X - p:X + p]; c = cut(TM, y - p, x - p, 2 * p, 2 * p); t = [(np.asarray(v[s]) >> 8).astype(np.uint8)[..., ::-1] for v in V.values()] + [(np.clip(curve(np.clip(c * 60, 0, 1)), 0, 1) * 255).astype(np.uint8)[..., ::-1]]
    t = [cv2.resize(v, None, fx=3, fy=3, interpolation=cv2.INTER_NEAREST) for v in t]; k = cv2.resize((np.asarray(V['new'][s]).max(2) > 0).astype(np.uint8), None, fx=3, fy=3, interpolation=cv2.INTER_NEAREST); e = t[-1].copy(); cv2.drawContours(e, cv2.findContours(k, cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)[0], -1, (255, 60, 255), 1); t.append(e)
    r = np.hstack([np.pad(v, ((0, 2), (0, 4), (0, 0))) for v in t]); b = np.zeros((15, r.shape[1], 3), np.uint8); cv2.putText(b, f'{x},{y} {w}: chosen | cure same finish | trial | trial master, dark lifted | what is let through', (2, 11), 0, .38, (255, 255, 255), 1, cv2.LINE_AA); rows += [b, r]
cv2.imwrite(str(R / 'look/asks.png'), np.vstack(rows))
