"""The three sheets for the owner, two panels at 3 to 1, upright as the picture is: python -B owner-sheets.py <work folder of finished.py> <folder>"""
from base import *
Z, out = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2]); out.mkdir(exist_ok=True); A, B = (np.load(Z / f'{k}.npy', mmap_mode='r') for k in ('old', 'new')); R = 115
for name, x, y, say in (('1-best', 3190, 3860, 'Best case'), ('2-typical', 3136, 4423, 'Typical change'), ('3-worst', 1890, 7870, 'The worst thing it does: a smooth darker patch in the blue band, middle')):
    X, Y = x + 44, y - 181; t = [cv2.resize((np.asarray(p[Y - R:Y + R, X - R:X + R], np.float32) / 257).round().astype(np.uint8)[..., ::-1], None, fx=3, fy=3, interpolation=cv2.INTER_NEAREST) for p in (A, B)]
    page = np.zeros((2 * 3 * R + 72, 4 * 3 * R + 10, 3), np.uint8); page[36:36 + 6 * R, :6 * R] = t[0]; page[36:36 + 6 * R, 6 * R + 10:] = t[1]
    for s, a, b in (('Newest finished picture', 6, 25), ('New, trial', 6 * R + 16, 25), (f'{say}. 3 times as large.', 6, 6 * R + 60)): cv2.putText(page, s, (a, b), cv2.FONT_HERSHEY_SIMPLEX, .7, (255, 255, 255), 1, cv2.LINE_AA)
    cv2.imwrite(str(out / f'scarab-glints-TRIAL-sheet-{name}.jpg'), page, [cv2.IMWRITE_JPEG_QUALITY, 93]); print(name, page.shape)
