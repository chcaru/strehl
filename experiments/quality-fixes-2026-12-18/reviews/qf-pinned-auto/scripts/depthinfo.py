"""What a depth map holds: shape, dtype, range; and its json."""
import json
import sys

import numpy as np
import tifffile

t = tifffile.TiffFile(sys.argv[1])
p = t.pages[0]
print('shape', p.shape, 'dtype', p.dtype)
a = p.asarray()
print('min', float(np.nanmin(a)), 'max', float(np.nanmax(a)), 'unique (first 10)', np.unique(a)[:10])
if len(sys.argv) > 2:
    j = json.load(open(sys.argv[2], encoding='utf-8'))
    print(json.dumps(j, indent=1)[:1500])
