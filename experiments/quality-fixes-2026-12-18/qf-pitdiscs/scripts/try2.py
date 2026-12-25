import torch, cure as c, replay as r
from try1 import *
f = c.fix_group(w, r.weights(True), L); go('c2', f, c.mask(raw, 4, 8))
