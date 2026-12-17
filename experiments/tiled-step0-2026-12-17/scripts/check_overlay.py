"""Lane step0-analysis: look at a registration and at where the tile pairs lie (orientation only).

    python -I check_overlay.py <detail out.json> <close master> <wide master> <out png>

Left: the close-up, binned 8, with the kept tile pairs outlined. Right: the wide picture warped onto the same grid
through the fitted similarity (then binned 8). Same tone for both (each scaled to its own 99.5th percentile).
"""
import json
import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw

import detail as D

r = json.loads(open(sys.argv[1]).read())
c = D.luma(sys.argv[2])
w = D.luma(sys.argv[3])
M = np.array(r['M_close_to_wide'])
H, W = c.shape
ww = cv2.warpAffine(w, M, (W, H), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP)


def small(a):
    s = cv2.resize(a, (W // 8, H // 8), interpolation=cv2.INTER_AREA)
    return (np.clip(s / np.percentile(s, 99.5), 0, 1) ** (1 / 2.2) * 255).astype(np.uint8)


a, b = Image.fromarray(small(c)).convert('RGB'), Image.fromarray(small(ww)).convert('RGB')
d = ImageDraw.Draw(a)
T = r['tile_close']
for cy, cx, _, _ in r['pair_list']:
    d.rectangle([(cx - T / 2) / 8, (cy - T / 2) / 8, (cx + T / 2) / 8, (cy + T / 2) / 8], outline=(255, 60, 0))
out = Image.new('RGB', (a.width * 2 + 8, a.height), (255, 255, 255))
out.paste(a, (0, 0))
out.paste(b, (a.width + 8, 0))
out.save(sys.argv[4])
print('pairs', len(r['pair_list']))
