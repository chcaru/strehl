"""Cut a saved whole master.npy down to the subject box (y0,x0,h,w) in place; writes box.txt."""
import pathlib
import sys

import numpy as np

d = pathlib.Path(sys.argv[1])
by, bx, bh, bw = (int(v) for v in sys.argv[2].split(','))
m = np.load(d / 'master.npy')
assert m.shape[0] == 6336, m.shape
c = np.ascontiguousarray(m[by:by + bh, bx:bx + bw])
del m
np.save(d / 'master-box.npy', c)
(d / 'master.npy').unlink()
(d / 'master-box.npy').rename(d / 'master.npy')
(d / 'box.txt').write_text(sys.argv[2] + '\n')
print(d.name, c.shape)
