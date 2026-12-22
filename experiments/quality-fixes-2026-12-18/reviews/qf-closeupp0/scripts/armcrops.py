"""Review of qf-closeupp0: native crops of the two-by-two arms, one linear gain each to one level, one sRGB curve.
python -I armcrops.py <out dir> <gain> <x,y>[;<x,y>] : corners in e8x4 px, 256 px shown x2 (nearest)"""
import pathlib, sys
import cv2, numpy as np, tifffile
from PIL import Image, ImageDraw
S = 'C:/strehl-scratch/impl/qf-review-closeupp0/runs/'
out = pathlib.Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True); gain = float(sys.argv[2])
N = ['e13m1', 'e8m1', 'e13x4', 'e8x4']; lab = ['one shot of 1.3 s', 'one shot of 8 s', 'four shots of 1.3 s', 'four shots of 8 s']
A = [np.ascontiguousarray(tifffile.imread(S + k + '/master.tiff')) for k in N]
for p in sys.argv[3].split(';'):
    x, y = (int(v) for v in p.split(',')); n = 256
    ref = A[3][y:y + n, x:x + n]
    im = Image.new('RGB', (4 * (2 * n + 6) - 6, 2 * n + 18)); d = ImageDraw.Draw(im)
    for k, a in enumerate(A):
        t = a[y - 8:y + n + 8, x - 8:x + n + 8, :]
        r = cv2.matchTemplate(np.sqrt(np.maximum(t[..., 1], 0)), np.sqrt(np.maximum(ref[..., 1], 0)), cv2.TM_CCOEFF_NORMED)
        _, _, _, (dx, dy) = cv2.minMaxLoc(r)
        t = t[dy:dy + n, dx:dx + n]
        v = np.clip(t * gain * np.median(ref[..., 1]) / np.median(t[..., 1]) / np.median(ref[..., 1]) * .1, 0, 1)
        v = np.where(v <= .0031308, 12.92 * v, 1.055 * v ** (1 / 2.4) - .055)
        im.paste(Image.fromarray((v * 255 + .5).astype(np.uint8)).resize((2 * n, 2 * n), Image.NEAREST), (k * (2 * n + 6), 18))
        d.text((k * (2 * n + 6) + 3, 3), lab[k], fill=(255, 255, 255))
    im.save(out / ('arms-%d-%d.png' % (x, y)))
