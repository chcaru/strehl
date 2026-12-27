"""The pink spot at 3240,2706 (scarab-3): in which step does the colour come in? python -B pink.py
The light of its middle, 5 x 5 px, as red and blue over green in the camera's colours: single shots, merges before the finish, the finished arms, the mix."""
from base import *
import mask as M
from bench import render

name, X, Y = 'scarab-3', 3240, 2706; w = arms.place(name, 256); x0, y0 = w.where(0, 0); f = window(name); fx, fy = f.where(0, 0)
b = lambda v, x, y: np.asarray(v[Y - y - 2:Y - y + 3, X - x - 2:X - x + 3], np.float32).mean((0, 1)); G_ = lambda v: f'R/G {v[0] / v[1]:.2f}  B/G {v[2] / v[1]:.2f}  green {v[1]:6.0f} DN'
P = np.asarray(f.planes[:, Y - fy - 2:Y - fy + 3, X - fx - 2:X - fx + 3], np.float32).mean((1, 2)) if hasattr(f.planes, 'ndim') else np.stack([b(f.planes[k], fx, fy) for k in range(100, 160)])
off = 0 if len(P) > 60 else 100
print('single shots:'); [print(f'  plane {k + off}: {G_(P[k])}') for k in range(118 - off, 146 - off, 2)]
for a in ('cure', 'on', 'both'):
    m = np.load(G / 'out' / f'merge-{name}-{a}.npy', mmap_mode='r'); v = np.load(G / 'out' / f'{a}2-{name}.npy', mmap_mode='r')
    print(f'{a:<5} merge before the finish: {G_(b(m, x0, y0))} | finished: {G_(b(v, x0, y0) @ M.CAMERA * 14848)}')
with render.held('scarabglints pink', need=14):
    pass
light = np.load(G / 'out' / f'merge-{name}-both.npy')
for what, r in (('no glint layer', {'STREHL_GLINT_LAYER': 'off'}), ('the layer with its limit at 2', {'STREHL_GLINT_LAYER_CONSERVE': '2'}), ('glints not carried round the restoration', {'STREHL_RESTORE_GLINTS': 'off'})):
    try:
        q = arms.finished(name, w, light, arms.LAYER | {'STREHL_GLINT_LAYER_CONSERVE': '3'} | r); print(f'both, {what}: {G_(b(q, x0, y0) @ M.CAMERA * 14848)}', flush=True)
        if 'no glint' in what: np.save(G / 'out' / 'pink-nolayer.npy', q[2560 - y0:2860 - y0, 3090 - x0:3390 - x0])
    except Exception as e:
        print('refused:', what, str(e)[:200])
