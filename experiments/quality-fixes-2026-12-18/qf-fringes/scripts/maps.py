"""qf-fringes: the offset map drawn over the picture. python -I maps.py <out png> <npy dir> name=<master> ...
Left red against green, right blue. An arrow is the offset 200 times larger; a cross: the tile was refused."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).parent))
import cv2, numpy as np, fr
S = 8; rows = []
for s in sys.argv[3:]:
    n, p = s.split('=', 1); a = np.ascontiguousarray(fr.master(p)[S // 2::S, S // 2::S]); t = np.load(pathlib.Path(sys.argv[2]) / (n + '.npy'))
    base = fr.srgb8(a / np.percentile(a[..., 1], 97) * .5)[..., ::-1] // 2; q = np.percentile(t[:, 3], 50); im = []
    for c, k, col in ((4, 'red', (80, 80, 255)), (8, 'blue', (255, 160, 60))):
        o = base.copy()
        for r in t[t[:, 3] >= q]:
            x, y = int(r[0] / S), int(r[1] / S)
            if r[c + 3]: cv2.arrowedLine(o, (x, y), (int(x + r[c] * 200 / S), int(y + r[c + 1] * 200 / S)), col, 2, cv2.LINE_AA, tipLength=.3)
            else: cv2.drawMarker(o, (x, y), (130, 130, 130), cv2.MARKER_TILTED_CROSS, 6)
        cv2.putText(o, '%s: %s against green, arrows x200 (25 px here = 1 px)' % (n, k), (8, 18), 0, .5, (255, 255, 255), 1, cv2.LINE_AA); im.append(o)
    rows.append(np.hstack([im[0], np.zeros((im[0].shape[0], 6, 3), np.uint8), im[1]]))
cv2.imwrite(sys.argv[1], np.vstack(rows))
