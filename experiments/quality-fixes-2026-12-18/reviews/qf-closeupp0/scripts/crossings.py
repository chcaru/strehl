"""Review of qf-closeupp0: places where a near part stands over a far one, or over the ground; as displayed and 8 times brighter.
python -I crossings.py <close-up avif> <published avif> <reg> <out png> x,y ... : 400 px of the close-up; the published resampled."""
import json, sys
import cv2, numpy as np
from PIL import Image, ImageDraw
sys.dont_write_bytecode = True
sys.path.insert(0, 'C:/strehl-scratch/impl/wt/qf-closeupp0/experiments/quality-fixes-2026-12-18/qf-closeupp0/scripts')
import pairs as P
a, p = P.load(sys.argv[1]), P.load(sys.argv[2]); M = np.array(json.load(open(sys.argv[3]))['M_close_to_wide']); n = 400; C = [tuple(map(int, q.split(','))) for q in sys.argv[5:]]
im = Image.new('RGB', (4 * (n + 6) - 6, len(C) * (n + 18))); d = ImageDraw.Draw(im)
for j, (cx, cy) in enumerate(C):
    x, y = min(max(cx - n // 2, 0), 9504 - n), min(max(cy - n // 2, 0), 6336 - n)
    t = a[y:y + n, x:x + n]; u = np.maximum(cv2.warpAffine(p, M @ np.array([[1, 0, x], [0, 1, y], [0, 0, 1.]]), (n, n), flags=cv2.INTER_LANCZOS4 | cv2.WARP_INVERSE_MAP), 0)
    for i, (v, g, l) in enumerate(((t, 1, 'close-up %d,%d' % (x, y)), (u, 1, 'published'), (t, 8, 'close-up, 8 x brighter'), (u, 8, 'published, 8 x brighter'))):
        im.paste(P.show(v * g), (i * (n + 6), j * (n + 18) + 18)); d.text((i * (n + 6) + 3, j * (n + 18) + 3), l, fill=(255, 255, 255))
im.save(sys.argv[4])
