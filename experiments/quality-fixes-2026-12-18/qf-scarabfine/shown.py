"""How much of the picture moves on the screen: python -B shown.py <window> <base> <arms> ...   ('rgb' files) The display of crops.py with one
white (the highest tenth of a percent over), 8 bits; the share of 40 px cells whose middle difference is over 2 of 255, or whose worst tenth is over 8."""
from common import *
import arms
name, files = sys.argv[1], sys.argv[2:]
curve = lambda v: np.where(v <= .0031308, v * 12.92, 1.055 * np.maximum(v, 1e-9) ** (1 / 2.4) - .055)
p = [np.load(arms.path(name, f + '-rgb'), mmap_mode='r')[256:-256, 256:-256] for f in files]
white = float(np.quantile(np.asarray(p[0][::5, ::5]).max(2), .985)); s = [(curve(np.clip(np.asarray(v) / white, 0, 1)) * 255).round() for v in p]
n = [k // CELL for k in s[0].shape[:2]]
for f, v in list(zip(files, s))[1:]:
    d = np.abs(v - s[0]).max(2)[:n[0] * CELL, :n[1] * CELL].reshape(n[0], CELL, n[1], CELL).swapaxes(1, 2).reshape(n[0] * n[1], -1)
    print(f'{f:<22} px over 8 of 255: {np.mean(d > 8):.1%}; cells with a tenth of their px over 8: {np.mean(np.quantile(d, .9, 1) > 8):.1%}, over 25: {np.mean(np.quantile(d, .9, 1) > 25):.1%}')
