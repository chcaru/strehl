"""python pair.py out.jpg name ... : the 2400 px pictures of out/ side by side, no transform"""
import sys, numpy as np
from PIL import Image
from where import W
r = [np.asarray(Image.open(W + 'out/%s-2400.jpg' % n)) for n in sys.argv[2:]]; Image.fromarray(np.hstack(r)).save(sys.argv[1], quality=90, subsampling=0)
