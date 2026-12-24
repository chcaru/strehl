"""B-deep with and without its mending, in one tone, so that only the mending differs. python before_after.py B-DEEP.tiff OUT.jpg"""
import sys, cv2, numpy as np, tifffile
from grade import run
import deep, showpiece
from hand import SHOWPIECE as B, SHOWPIECE_DEEP as H
from measure_lib import L
from where import D
def fields(F):
    keep = dict(H); H.update(quiet=B['quiet'], calm=0., sink=B['sink'], dodge=B['dodge']); deep.fields(F); H.update(keep)
new = tifffile.imread(sys.argv[1]); old, _ = run(dict(deep.p, source='clean.npy', fields=fields)); rows = []
for t, x, y in (('green patches, left', 2500, 2900), ('green patches, right', 3800, 3130), ('lower end', 1500, 9000), ('leg flap', 440, 3290), ('smudge', 5738, 4680), ('blurred scrap', 2280, 1190)):
    x, y = max(x - 250, 0), y - 200; r = []
    for s, a in (('before: ', old), ('after: ', new)):
        c = np.pad((a[y:y + 400, x:x + 500, ::-1] / 257. + .5).astype(np.uint8), ((20, 4), (0, 4), (0, 0)), constant_values=60); cv2.putText(c, s + t + ' %d,%d' % (x, y), (4, 14), 0, .45, (255, 255, 255), 1); r.append(c)
    rows.append(np.hstack(r))
cv2.imwrite(sys.argv[2], np.vstack([np.hstack(rows[i:i + 2]) for i in (0, 2, 4)]), [1, 92])
p = cv2.imread(D + 'lay-deep.png', 0); k = lambda r: cv2.getStructuringElement(2, (2 * r + 1,) * 2); ring = (cv2.dilate(p, k(40)) > 0) & (cv2.dilate(p, k(12)) == 0)
for s, a in (('before', old), ('after', new)):
    b = a[1600:4000]; l = L(b); q, w = p[1600:4000] > 0, ring[1600:4000]; print(s, 'patch L* %.1f, shell round it %.1f; chroma green over red of 255: %.1f and %.1f' % (np.median(l[q]), np.median(l[w]), *(np.median((b[..., 1].astype(float) - b[..., 0])[z]) / 257 for z in (q, w))))
