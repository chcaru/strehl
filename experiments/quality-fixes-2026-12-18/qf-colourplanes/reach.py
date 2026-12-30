"""Is a page of the second deck clean? How far from it lies the nearest px where the chosen finish kept its own light, and does the page touch the animal's outline.

Run: python -B reach.py <folder of the window> <copy of the finish that `through` keeps> <key of the deck>

The look carries light outwards. Read in its last row (grade.py): the opening of 3 px and its 15 steps back, 18 px; the colour, 10 px; at the animal's outline alone a blur of 9 px, 36 px."""
import json
import pathlib
import sys

sys.path.insert(0, r'C:\strehl-scratch\impl\root')
import memguard
memguard.limit(2.5)
import cv2
import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[3] / 'scripts'))
from bench import Window

w, kept, far = Window(sys.argv[1]).wide, pathlib.Path(sys.argv[2]), 400
x0, y0 = w.where(0, 0)
own, mask = np.load(kept / 'drawn.npy', mmap_mode='r'), np.load(kept / 'mask4.npy').astype(np.float32)
core = cv2.GaussianBlur(cv2.erode(mask, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))), (0, 0), 1.)
print('kept px in the window', int(own[y0:y0 + w.shape[0], x0:x0 + w.shape[1]].sum()))
for s in sorted(json.loads(pathlib.Path(sys.argv[3]).read_text('utf-8'))['pages'], key=lambda s: s['page']):
    x, y = s['at']                                                  # in the whole picture
    a, b = max(0, y - far), max(0, x - far)
    i, j = np.nonzero(np.array(own[a:y + far, b:x + far]))
    i, j = i + a - y, j + b - x                                     # the page is -100 to 99 both ways
    d = np.maximum(np.maximum(-100 - i, i - 99), np.maximum(-100 - j, j - 99)) if len(i) else np.array([far])
    rim = int((core[(y - 100) // 4 - 1:(y + 100) // 4 + 2, (x - 100) // 4 - 1:(x + 100) // 4 + 2] < .8).sum())
    print(f"{s['page']:02d} {s['kind']:7} nearest {max(int(d.min()), 0):3} px{' or more' if d.min() >= 300 else ''}; inside the page {(d <= 0).sum()}, within 18 px {(d <= 18).sum()}, within 36 px {(d <= 36).sum()}; cells of the outline {rim}")
