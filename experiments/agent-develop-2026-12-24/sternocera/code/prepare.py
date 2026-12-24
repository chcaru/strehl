"""python prepare.py MASTER.tiff NAME : everything that hangs on the master, into m/NAME/ . Then the looks run on NAME.

up.npy, master-up.tiff (turned a quarter: samples copied), quarter.npy (area average), auto4.npy, mask4.npy (the animal), proof."""
import os, sys, subprocess
import numpy as np, tifffile
from where import W
src, name = sys.argv[1:3]
D = W + 'm/' + name + '/'; os.makedirs(D, exist_ok=True)
t = tifffile.TiffFile(src); p = t.pages[0]
m = np.ascontiguousarray(np.rot90(t.asarray(), 1))
np.save(D + 'up.npy', m)
tifffile.imwrite(D + 'master-up.tiff', m, photometric='rgb', description=p.tags[270].value, metadata=None, software=p.tags[305].value, iccprofile=p.tags[34675].value, rowsperstrip=9)
del m
open(D + 'source.txt', 'w').write(src + '\n')
for s in ('mask.py', 'mask2.py'):
    subprocess.check_call([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), s)], env=dict(os.environ, MASTER=name))
