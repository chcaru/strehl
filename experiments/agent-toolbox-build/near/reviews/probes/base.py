"""Shared: the guard, the kept windows (read only), this tree's bench. NEAR_SCRATCH etc. come from env.sh."""
import sys
sys.path.insert(0, r'C:\strehl-scratch\impl\root')
import memguard; memguard.limit(6)
import os, pathlib, contextlib, io, json, pickle
S = pathlib.Path('G:/strehl-work/tb-review-near'); OUT = S / 'out'
KEPT = pathlib.Path('G:/strehl-work/tb3-window/store3')
sys.path.insert(0, os.environ.get('NEAR_TREE', 'C:/strehl-scratch/impl/wt/tb-review-near/scripts'))
import numpy as np, cv2, bench
from bench import near, drawing, fold, finish, lost, seam, window, stack, through, render
SCARAB = ['scarab', '300be2a2eb35247acef07706', '0d51e8906c6fe35784abf9c0']
FACE = cv2.FONT_HERSHEY_DUPLEX
def show(light, white):
    """One display for a row: camera light, white balanced by eye, a cube-root-like curve. For the eye alone."""
    v = np.clip(np.asarray(light, np.float32) * np.float32([1.9, 1, 1.6]) / white, 0, 1)
    return (np.where(v < .0031, 12.92 * v, 1.055 * v ** (1 / 2.4) - .055) * 255).astype(np.uint8)
def row(cells, times, file, side=None, titles=()):
    """Cells [i,j,3] uint8 RGB side by side, enlarged by whole pixels, a title over each."""
    big = [c.repeat(times, 0).repeat(times, 1) for c in cells]
    h = max(b.shape[0] for b in big); gap = 8
    page = np.full((h + 30, sum(b.shape[1] + gap for b in big) - gap, 3), 25, np.uint8); x = 0
    for n, b in enumerate(big):
        page[30:30 + b.shape[0], x:x + b.shape[1]] = b
        if n < len(titles): cv2.putText(page, titles[n], (x + 3, 21), FACE, .55, (120, 220, 255), 1, cv2.LINE_AA)
        x += b.shape[1] + gap
    cv2.imwrite(str(file), page[..., ::-1]); return page.shape
def card(what, need=14): return render.held('tb-review-near ' + what, need=need)
def wide(n, off=0):
    w = window(KEPT / n).wide
    x, y, a, b = w._rect; W, H = w._size
    l, t, r, d = (off if x else 0), (off if y else 0), (off if x + a < W else 0), (off if y + b < H else 0)
    w._place = [x + l, y + t, a - l - r, b - t - d]; return w
