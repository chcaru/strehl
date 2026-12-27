"""Each place held by hand: the cure, the mix before, the mix after, 4 times as large, 1 stop brighter: python -B held-sheet.py <first mix> <second mix> <out.png>"""
from base import *
import hand
A = [MASTER['cure'], pathlib.Path(sys.argv[1]) / 'master.tiff', pathlib.Path(sys.argv[2]) / 'master.tiff']; page = np.zeros((2200, 1500, 3), np.uint8); X = Y = tall = 0
show = lambda v, w: (np.clip(np.where(v / w <= .0031308, v / w * 12.92, 1.055 * np.maximum(v / w, 1e-9) ** (1 / 2.4) - .055), 0, 1) * 255).round().astype(np.uint8)[..., ::-1]
for x, y, r, s, _ in hand.HELD:
    H = r + 9; S = 4 if r < 15 else 3; v = [strip(f, y - H, x - H, 2 * H + 1, 2 * H + 1) for f in A]; w = min(max(float(np.quantile(v[0].max(2), .9)), .02), 1.2) / 2; im = np.hstack([np.pad(cv2.resize(show(q, w), None, fx=S, fy=S, interpolation=cv2.INTER_NEAREST), ((0, 13), (0, 2), (0, 0))) for q in v])
    cv2.putText(im, f'{x},{y} r{r} {s}', (0, im.shape[0] - 3), 0, .34, (255, 255, 255), 1, cv2.LINE_AA); h, wd = im.shape[:2]
    if X + wd > 1500: X, Y, tall = 0, Y + tall + 3, 0
    page[Y:Y + h, X:X + wd] = im[:2200 - Y]; X += wd + 7; tall = max(tall, h)
cv2.imwrite(sys.argv[3], page[:Y + tall])
