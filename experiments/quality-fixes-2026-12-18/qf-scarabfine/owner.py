"""The one sheet for a phone: python -B owner.py <x,y> <plane> <out.png>       after both.py scarab-3 pits one
Three finished lights of scarab-3 in one display, 110 px at 4:1. The single shot goes through the same finish as the merges (the same kernels, colours
and noise gate), but without the glint layer, which would lay other planes over it. No Develop, no hand work."""
from common import *
from PIL import Image, ImageDraw, ImageFont
import arms

(x, y), k, out = map(int, sys.argv[1].split(',')), int(sys.argv[2]), sys.argv[3]
name, SIDE, ZOOM, GAP = 'scarab-3', 110, 4, 6
w = arms.place(name, 256); x0, y0 = w.where(0, 0); s = np.s_[y - y0 - SIDE // 2:y - y0 + SIDE // 2, x - x0 - SIDE // 2:x - x0 + SIDE // 2]
kept = G / 'out' / f'shot-{name}-{k}-finished-rgb.npy'
if not kept.exists():
    np.save(kept, arms.finished(name, w, np.array(w.planes[k], np.float32), arms.RING[name] | {'STREHL_GLINT_LAYER': 'off'}))
three = {'single sharp shot': np.load(kept, mmap_mode='r'), 'newest merge (pit cure)': np.load(arms.path(name, 'b-pits-rgb'), mmap_mode='r'),
         'one-exposure merge': np.load(arms.path(name, 'b-one-rgb'), mmap_mode='r')}
three = {n: np.array(v[s], np.float32) for n, v in three.items()}
white = float(np.quantile(three['single sharp shot'].max(2), .985))
curve = lambda v: np.where(v <= .0031308, v * 12.92, 1.055 * np.maximum(v, 1e-9) ** (1 / 2.4) - .055)
P = SIDE * ZOOM; TOP, LOW = 50, 26
page = Image.new('RGB', (3 * P + 2 * GAP, TOP + P + LOW)); draw = ImageDraw.Draw(page)
font, small = (ImageFont.truetype('C:/Windows/Fonts/arial.ttf', n) for n in (34, 16))
for q, (label, v) in enumerate(three.items()):
    a = (curve(np.clip(v / white, 0, 1)) * 255).round().astype(np.uint8)
    page.paste(Image.fromarray(a).resize((P, P), Image.NEAREST), (q * (P + GAP), TOP))
    draw.text((q * (P + GAP) + P // 2, TOP // 2), label, fill='white', font=font, anchor='mm')
draw.text((4, TOP + P + LOW // 2), f'{x},{y}', fill=(170, 170, 170), font=small, anchor='lm')
page.save(out); print(out, page.size, 'white', round(white, 3), 'of full light')
