"""Why does the desktop's 1024 px preview differ from the HDR export reduced to it? python previewcheck.py <HDR avif> <preview png>
The preview against the export reduced four ways, then both averaged over 8 px squares (which removes the reduction)."""
import sys; sys.dont_write_bytecode = True
sys.path.insert(0, 'C:/strehl-scratch/impl/wt/qf-closeupfinish/experiments/quality-fixes-2026-12-18/qf-closeupp0/scripts')
import cv2, numpy as np
from PIL import Image
import pairs as P
B = P.load(sys.argv[1]); p = np.asarray(Image.open(sys.argv[2]).convert('RGB')).astype(np.float32); h, w = p.shape[:2]
lin = lambda v: np.where(v / 255 <= .04045, v / 255 / 12.92, ((v / 255 + .055) / 1.055) ** 2.4)
small = lambda v: cv2.resize(v[:h // 8 * 8, :w // 8 * 8], (w // 8, h // 8), interpolation=cv2.INTER_AREA)
full = np.asarray(P.show(B)).astype(np.float32)
for n, q in (('area, light', np.asarray(P.show(np.maximum(cv2.resize(B, (w, h), interpolation=cv2.INTER_AREA), 0)))),
             ('area, after the display transform', cv2.resize(full, (w, h), interpolation=cv2.INTER_AREA)),
             ('nearest', cv2.resize(full, (w, h), interpolation=cv2.INTER_NEAREST)),
             ('bilinear', cv2.resize(full, (w, h), interpolation=cv2.INTER_LINEAR))):
    q = q.astype(np.float32)
    x, y = small(p), small(q); xl, yl = small(lin(p)), small(lin(q)); k = yl.max(-1) > .002
    print('%-34s correlation %.4f; over 8 px squares: coded %.4f, light %.4f, light ratio preview/export per channel %s' % (n, np.corrcoef(p.ravel(), q.ravel())[0, 1], np.corrcoef(x.ravel(), y.ravel())[0, 1], np.corrcoef(xl.ravel(), yl.ravel())[0, 1], np.round([np.median(xl[k][:, c] / np.maximum(yl[k][:, c], 1e-5)) for c in range(3)], 3)))
