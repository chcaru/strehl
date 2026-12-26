"""Shared by the scripts of qf-curefinals. Frames: beetle picture px = master px; green scarab picture px = master px + (44, -181)."""
import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
import os, json, pathlib, cv2, numpy as np, tifffile
Z = pathlib.Path('G:/strehl-work/qf-curefinals'); DN = 14848.; H, W = 9504, 6336; cv2.setNumThreads(4)
KEPT = pathlib.Path('G:/strehl-work/tb3-window/store3'); WHOLE = 'G:/strehl-work/qf-pitcard/whole/'
MASTER = {('beetle', 'base'): WHOLE + 'beetle-unset/master.tiff', ('beetle', 'new'): WHOLE + 'beetle-cure/master.tiff', ('scarab', 'base'): WHOLE + 'scarab-unset/master.tiff', ('scarab', 'new'): WHOLE + 'scarab-cure3/master.tiff'}
CHOSEN = {'beetle': str(next(pathlib.Path('G:/strehl-work/finals-2026-12-26').glob('*-b-deep.tiff'))), 'scarab': 'G:/strehl-work/finals-2026-12-26/green-scarab-a2.tif'}
OFF = {'beetle': (0, 0), 'scarab': (44, -181)}
WIN = {'beetle': ['beetle'], 'scarab': ['scarab', '300be2a2eb35247acef07706', '0d51e8906c6fe35784abf9c0']}
_h, _f = {}, {}
def head(n):
    if n not in _h: _h[n] = json.loads((KEPT / n / 'window.json').read_bytes())
    return _h[n]
def frame(n):
    """x, y, width, height of a kept window, upright"""
    X, Y, w, h = (2 * v for v in head(n)['rect']); return Y, 2 * head(n)['grid'][0] - w - X, h, w
def up(s, c):
    """the master, upright, a view on the file"""
    return np.rot90(tifffile.memmap(MASTER[s, c], mode='r'))
