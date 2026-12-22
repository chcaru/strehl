"""Native crops of finished pictures side by side: python pairs2.py OUT.png [x,y,n] label=file.avif ...    light over 203 nits, Rec.2020 to sRGB, clipped; no scaling."""
import sys; sys.path.insert(0, 'C:/strehl-scratch/impl/wt/qf-glintsquares/experiments/quality-fixes-2026-12-18/qf-glintsquares')
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from finished import load, cut
box = None; a = sys.argv[2:]
if '=' not in a[0]: box = tuple(int(v) for v in a.pop(0).split(','))
P = []
for q in a:
    l, f = q.split('=', 1); im = load(f); h, w = im[1].shape[:2]; n = box[2] if box else min(h, w); x, y = box[:2] if box else (w // 2, h // 2); P.append((l, cut(im, x, y, n, 1, float(__import__('os').environ.get('WHITE', 203)))[:n, :n], (w, h)))
n = P[0][1].shape[0]; s = Image.new('RGB', (len(P) * (n + 4) - 4, n + 20), (40, 40, 40)); d = ImageDraw.Draw(s)
for i, (l, v, z) in enumerate(P): s.paste(Image.fromarray(v), (i * (n + 4), 20)); d.text((i * (n + 4) + 3, 3), l, (230, 230, 230), font=ImageFont.load_default(13))
s.save(sys.argv[1]); print(sys.argv[1], [z for *_, z in P])
