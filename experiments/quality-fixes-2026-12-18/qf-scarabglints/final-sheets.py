"""The two mended places, three panels in one framing at 3 to 1: the chosen picture, the trial, the final: python -B final-sheets.py <work folder of final-checks.py> <folder>"""
from base import *
Z, out = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2]); out.mkdir(exist_ok=True, parents=True); V = [np.load(Z / f'{k}.npy', mmap_mode='r') for k in ('old', 'trial', 'new')]; R, S = 76, 3; w = 2 * R * S
for name, x, y, say in (('patch', 1897, 7861, 'The dark patch in the blue band, middle'), ('seam', 4998, 6132, 'The faint line beside the green band, middle')):
    X, Y = x + 44, y - 181; page = np.zeros((w + 66, 3 * w + 20, 3), np.uint8)
    for i, (v, label) in enumerate(zip(V, ('Your chosen picture', 'Trial', 'Final'))):
        page[32:32 + w, i * (w + 10):i * (w + 10) + w] = cv2.resize((np.asarray(v[Y - R:Y + R, X - R:X + R], np.float32) / 257).round().astype(np.uint8)[..., ::-1], None, fx=S, fy=S, interpolation=cv2.INTER_NEAREST); cv2.putText(page, label, (i * (w + 10) + 6, 23), 0, .65, (255, 255, 255), 1, cv2.LINE_AA)
    cv2.putText(page, f'{say}. 3 times as large.', (6, w + 54), 0, .65, (255, 255, 255), 1, cv2.LINE_AA); cv2.imwrite(str(out / f'final-sheet-{name}.jpg'), page, [cv2.IMWRITE_JPEG_QUALITY, 94]); print(name, page.shape)
