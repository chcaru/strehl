"""Colour-focus lane: join the crop folders of a stack captured in chunks into one sequence.

  python merge_chunks.py <out folder> <chunk crop folder> [<chunk crop folder> ...]

Each chunk folder holds extract_crops.py's p<plane>.npz for one crop; plane numbers restart in every
chunk. The files are copied (hard-linked where possible) in order of their focus target under new
running numbers, so register_crops.py reads one stack. Chunks are given in any order.
"""
import glob
import os
import pathlib
import shutil
import sys

import numpy as np

out = pathlib.Path(sys.argv[1])
out.mkdir(parents=True, exist_ok=True)
files = []
for folder in sys.argv[2:]:
    for f in glob.glob(str(pathlib.Path(folder) / 'p*.npz')):
        files.append((float(np.load(f)['target']), f))
files.sort()
for k, (t, f) in enumerate(files, 1):
    dst = out / ('p%04d.npz' % k)
    if dst.exists():
        dst.unlink()
    try:
        os.link(f, dst)
    except OSError:
        shutil.copyfile(f, dst)
print(len(files), 'planes', files[0][0], '..', files[-1][0], 'steps', sorted(set(round(b[0] - a[0]) for a, b in zip(files, files[1:]))))
