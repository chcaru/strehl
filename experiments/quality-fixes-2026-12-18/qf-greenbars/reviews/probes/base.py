"""Shared by the reader's probes: the guard, the kept window's planes (read only), and MY OWN way from a px of the picture to the sensor, from the map's text and the engine's rule."""
import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
import os, pathlib, struct, tomllib
import numpy as np
ROOT = pathlib.Path(__file__).resolve().parents[5]; sys.path.insert(0, str(ROOT / 'scripts'))
from bench import window
KEPT = pathlib.Path('G:/strehl-work/tb3-window/store3') / os.environ.get('PLACE', 'beetle'); OUT = pathlib.Path('G:/strehl-work/qf-review-greenbars/out')
W, H = 9504, 6336                                                              # the sensor's active area, lying
PROFILE = tomllib.loads((ROOT / 'crates/strehl-core/profiles/ilce-7cr.toml').read_text('utf-8'))['filled_sites']
FILLED = np.array(PROFILE['rows']) - PROFILE['active_area'][1]
M = np.float32([[2.87, -.34, -.17], [-.26, 1.89, -.24], [-.8, -1.28, 3.86]])     # camera to master, the author's
w = window(KEPT).wide; X0, Y0 = w.where(0, 0); HI, WI = w.shape; NUM = [int(v) for v in w.numbers]
T = {}
for l in open(KEPT / 'map.txt', encoding='utf-8'):
    t = l.split()
    if len(t) > 6 and t[1] == 'placed': T[int(t[0])] = [struct.unpack('>d', bytes.fromhex(v))[0] for v in t[2:6]]
EPS, TB = 285e-6 - 130e-6, (-.19, .26)                                         # blue against green, as the author has it; `slide.py` asks whether it is right
def sensor(n, blue):
    """Where the columns and the rows of the upright window lie on the sensor in plane n: (sensor row of each upright column, sensor column of each upright row)."""
    a, r, bx, by = T[n]; assert r == 0
    X, Y = W - 1 - (Y0 + np.arange(HI)), X0 + np.arange(WI); col, row = a * (X - W / 2) + 2 * bx + W / 2, a * (Y - H / 2) + 2 * by + H / 2
    return (row + EPS * (Y - H / 2) + TB[1], col + EPS * (X - W / 2) + TB[0]) if blue else (row, col)
def feeds(row):
    """The blue row of the sensor that an output row gets its blue from: blue stands on odd rows and columns, and the four shots lie one row and one column apart."""
    r = np.rint(row).astype(int); return np.where(r % 2 == 1, r, r - 1)
def kind(row, shift=0):
    """0 filled, 1 of the same rest of six and not filled, 2 all other blue rows."""
    r = feeds(np.asarray(row) + shift); return np.where(np.isin(r, FILLED), 0, np.where(r % 6 == 1, 1, 2))
def plane(n): return np.asarray(w.planes[n], np.float32)
