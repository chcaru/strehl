"""Kept windows with made hairs drawn into every plane as it is read (nothing is written): `nine`, the reviewers' nine hairs on the beetle, and `eighteen`, the pit lane's round 4 on the scarab: twelve beside a
glint, six over one. Drawn as edit.py and glinthair_edit.py draw them: sharp in one plane, blurred by a disc of 1 px a plane away from it, the light rounded to whole DN, the variance raised with it."""
import json, cv2, numpy as np, bench
from common import OUT, STORE
SET = dict(nine=('beetle', 'plant.json', 60), eighteen=('scarab', 'glinthair.json', 30), cross=('scarab', 'cross.json', 30))
def hairs(name): return [x for x in json.load(open(OUT / 'ref' / SET[name][1])) if x['kind'] in ('hair', 'beside', 'over', 'cross')]
class Planted(bench.Window):
    def __init__(s, name): base, _, s.half = SET[name]; b = bench.Window(STORE / base).wide; super().__init__(b.folder, None, 'G:/strehl-work/qf-review-pitfit/store', b.turn, b._rect); s.P = hairs(name)
    @property
    def wide(s): return s
    def _read(s, q):
        p = super()._read(q); A = s.about; H = s.shape; E = 200; hide = np.zeros((H[0] + 2 * E, H[1] + 2 * E), np.float32); glow = hide.copy(); g = np.arange(401) - 200; yy, xx = np.meshgrid(g, g, indexing='ij')
        for x in s.P:
            R = abs(q - (x['plane'] - x['nearer'])) * 1.; u, v = yy * np.sin(x['angle']) + xx * np.cos(x['angle']), -yy * np.cos(x['angle']) + xx * np.sin(x['angle'])
            m = (np.clip(x['wide'] / 2 - np.abs(v) + .5, 0, 1) * np.clip(s.half - np.abs(u) + .5, 0, 1)).astype(np.float32)
            if R >= .5: rr = int(R + 2); gg = np.arange(2 * rr + 1) - rr; d = np.clip(R - np.hypot(*np.meshgrid(gg, gg)) + .5, 0, 1); m = cv2.filter2D(m, -1, (d / d.sum()).astype(np.float32), borderType=cv2.BORDER_CONSTANT)
            i, j = x['floor']; c = np.s_[i - 200 + E:i + 201 + E, j - 200 + E:j + 201 + E]; hide[c] += m; glow[c] += m * x['light']
        hide, glow = (np.rot90(a[E:-E, E:-E], -s.turn) for a in (hide, glow)); clean, p = p, p.copy()
        for t, (dx, dy, c) in enumerate(A['sites']): a, b = hide[dy::2, dx::2], glow[dy::2, dx::2] * (.8, 1., .7)[c]; p[t] = np.where(a > 1e-4, np.maximum(np.round(p[t] * (1 - a) + b), 0), p[t])
        ch = (p[1] != clean[1]) | (p[2] != clean[2]); p[-1] = np.where(ch, np.maximum(clean[-1] + .1 * (p[1] + p[2] - clean[1] - clean[2]), .5), p[-1]); return p
def planted(name): return Planted(name)
