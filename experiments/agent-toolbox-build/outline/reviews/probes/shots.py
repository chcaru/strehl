from base import *
import types, pathlib
sys.path.insert(0, 'C:/strehl-scratch/impl/wt/tb-review-outline/scripts'); import bench
J = sys.modules['bench.judge']
class Shots:                                          # single shots of a kept window, by the merge's upright px
    def __init__(s, win, master):
        s.w = J._window(G + 'tb3-window/store3/' + win, (6336, 9504)).wide; s.x0, s.y0 = s.w.where(0, 0); S = J._photograph(pathlib.Path(master)); s.M = J._matrix([s.w], types.SimpleNamespace(base=types.SimpleNamespace(S=S), masters=(S,)))
        s.H, s.W = s.w.planes[0].shape[:2]
    def holds(s, x, y, r): return s.x0 + r <= x < s.x0 + s.W - r and s.y0 + r <= y < s.y0 + s.H - r
    def sharp(s, pts): return J._Shots(s.w, pts, cells=False).planes
    def cut(s, q, x, y, r): return np.asarray(s.w.planes[q][y-s.y0-r:y-s.y0+r, x-s.x0-r:x-s.x0+r], np.float32) @ s.M
