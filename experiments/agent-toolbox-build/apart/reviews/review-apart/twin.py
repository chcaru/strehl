"""H's twin: where on the turned plate does Pdfium draw otherwise than the bench, and does it shrink with finer dots, as edges do, or not, as a wrong place does?"""
from common import *
import cv2
import pypdfium2
from bench import compose

os.environ['BENCH_STORE'] = str(store())
pathlib.Path(os.environ['BENCH_STORE']).mkdir()
c = quiet(pages.begun, 'plate', 0, pages.GROUPS['plate'])[0]
out = pathlib.Path(os.environ['REVIEW_WORK']) / 'twin'
out.mkdir(exist_ok=True)


def apartness(a, b):
    d = np.zeros(a.shape[:2], np.float32)
    for i in range(3):
        d = np.maximum(d, np.abs(cv2.GaussianBlur(a[..., i].astype(np.float32), (0, 0), 1.5) - cv2.GaussianBlur(b[..., i].astype(np.float32), (0, 0), 1.5)))
    return d


for turned in (False, True):
    if turned:
        c.apart, c.turn, c.tilt = 1, 52, 8
    f = store().with_suffix('.pdf')
    quiet(c.write, f)
    doc = pypdfium2.PdfDocument(str(f))
    for dpi in (300, 450):
        drawn = doc[0].render(scale=dpi / 72).to_numpy()[..., 2::-1]
        ours = (quiet(c.picture, dpi)[0] / 257.).astype(np.float32)
        h, w = min(ours.shape[0], drawn.shape[0]), min(ours.shape[1], drawn.shape[1])
        a, b = ours[:h, :w], drawn[:h, :w]
        d = apartness(a, b)
        bad = d > 24
        print(f'turned {turned}, {dpi} dpi, {ours.shape} against {drawn.shape}: off in {bad.mean():.6f}, {int(bad.sum())} dots')
        for way, m in (('one dot right', (0, 1)), ('one dot left', (0, -1)), ('one dot down', (1, 0)), ('one dot up', (-1, 0))):
            print(f'    the bench moved {way}: {(apartness(np.roll(a, m, (0, 1)), b) > 24).mean():.6f}')
        n, lab, st, _ = cv2.connectedComponentsWithStats(cv2.dilate(bad.astype(np.uint8), np.ones((25, 25), np.uint8)))
        inside = [(int(bad[lab == i].sum()), i) for i in range(1, n)]
        for count, i in sorted(inside, reverse=True)[:12]:
            x, y, ww, hh = st[i][:4]
            print(f'    {count:5d} dots at x {x}, y {y}, {ww} x {hh}; most {d[lab == i].max():.0f}')
        if dpi == 300:
            top = [i for _, i in sorted(inside, reverse=True)[:4]]
            rows = []
            for i in top:
                x, y, ww, hh = st[i][:4]
                X, Y = min(max(x + ww // 2 - 100, 0), w - 200), min(max(y + hh // 2 - 60, 0), h - 120)
                s = np.s_[Y:Y + 120, X:X + 200]
                rows.append(np.hstack([a[s], b[s].astype(np.float32), np.repeat(bad[s][..., None] * 255., 3, 2).astype(np.float32)]))
            cv2.imwrite(str(out / f'turned-{turned}.png'), cv2.resize(np.vstack(rows)[..., ::-1], None, fx=2, fy=2, interpolation=cv2.INTER_NEAREST))
    doc.close()
