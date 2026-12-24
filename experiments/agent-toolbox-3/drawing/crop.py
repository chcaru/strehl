"""One look at a master: python crop.py NAME X Y W H STEP WHITE OUT   (STEP averages; 1 is native)"""
import sys
import numpy as np
from common import W, master, save, show
n, x, y, w, h, k, wh, out = sys.argv[1:]
x, y, w, h, k = map(int, (x, y, w, h, k))
a = np.array(master(n)[y:y + h // k * k, x:x + w // k * k])
a = a.reshape(h // k, k, w // k, k, 3).mean((1, 3))
save(W / 'look' / out, show(a, float(wh)))
