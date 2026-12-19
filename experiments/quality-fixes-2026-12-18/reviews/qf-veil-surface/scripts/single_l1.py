"""Review qf-review-veil-surface: today, the composite and the single frame sharp there, at level 1 (one level-1 px =
4 x 4 master px), from a level-1 dump and wsurf.py's npz, to judge whether a change removes glow or makes voids.
The single frame is the frame nearest the surface's median depth in the window: a real photograph, not a fold.
Display: grey, (v / white) with white = the 99.5th percentile of today in the window, sRGB curve, same for all three.
python -I single_l1.py <dump prefix> <region> <npz> <x master> <y master> <s master> <out.png>"""
import sys, pathlib
import numpy as np
from PIL import Image
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import wsurf as W
prefix, region, zp = sys.argv[1], int(sys.argv[2]), sys.argv[3]
x, y, s = map(int, sys.argv[4:7]); outp = sys.argv[7]
d = W.RDump(prefix, region); z = np.load(zp); c1 = z['cut1']
ly, lx, n = y // 4 - c1[1], x // 4 - c1[0], s // 4
T1 = z['today1'][ly:ly + n, lx:lx + n].astype(np.float64); D1 = z['diff1'][ly:ly + n, lx:lx + n].astype(np.float64)
Dm = z['Dm'][ly:ly + n, lx:lx + n]
f0 = float(np.nanmedian(Dm)); fr = np.array(d.frames); f = int(fr[np.argmin(np.abs(fr - f0))])
lv = {k: d.load(f, k, 'l') for k in d.levels}
S1 = W.collapse_to(d, lv, 1)[ly:ly + n, lx:lx + n]
white = np.percentile(T1, 99.5)
def disp(v):
    v = np.clip(v / white, 0, 1); v = np.where(v <= 0.0031308, 12.92 * v, 1.055 * v ** (1 / 2.4) - 0.055)
    return (v * 255 + .5).astype(np.uint8)
gap = np.full((n, 2), 255, np.uint8)
Image.fromarray(np.hstack([disp(T1), gap, disp(T1 + D1), gap, disp(S1)])).save(outp)
gm = (T1 < np.percentile(T1, 30))
print(outp, 'frame', f, 'darkest 30 %% mean: today %.1f composite %.1f single %.1f' % (T1[gm].mean(), (T1 + D1)[gm].mean(), S1[gm].mean()))
