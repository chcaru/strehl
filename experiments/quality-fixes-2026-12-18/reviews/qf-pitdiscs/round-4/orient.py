import numpy as np
SITES = [(0,0,0),(1,0,1),(0,1,1),(1,1,2),(0,0,1),(0,0,2),(1,0,0),(1,0,2),(0,1,0),(0,1,2),(1,1,0),(1,1,1)]
AT = dict(beetle=(3072, 2560), scarab=(3584, 3916), dragonfly=(1536, 1576))
def upright(w, p):
    h, wd = p.shape[1:]; o = np.empty((2 * h, 2 * wd, 3), np.float32)
    for x, (dx, dy, c) in zip(p, SITES): o[dy::2, dx::2, c] = x
    return np.rot90(o)
def grid(m): return np.rot90(m).repeat(2, 0).repeat(2, 1)          # a value a site, to the upright picture's px
