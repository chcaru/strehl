"""Quarter-size overview of a PNG (orientation only, resampled) with a 256 px grid."""
import sys

import numpy as np
from PIL import Image

a = np.asarray(Image.open(sys.argv[1]).convert('RGB')).copy()
a[::256, :] = 255
a[:, ::256] = 255
im = Image.fromarray(a)
f = int(sys.argv[3]) if len(sys.argv) > 3 else 4
im = im.resize((a.shape[1] // f, a.shape[0] // f), Image.BOX)
im.save(sys.argv[2])
print(a.shape)
