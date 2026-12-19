"""Lane qf-veil-surface: every frame's own level-0 luminance in a dump region (the collapse of its own coefficients),
saved as one float32 stack for reading single planes by hand.

    python -I singles.py <dump prefix> <region> <out.npy>
"""
import pathlib
import sys

import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / 'qf-veil' / 'scripts'))
import dumplib as DL  # noqa: E402

d = DL.Dump(sys.argv[1], int(sys.argv[2]))
out = np.lib.format.open_memmap(sys.argv[3], mode='w+', dtype=np.float32,
                                shape=(len(d.frames),) + d.shape(0))
for i, f in enumerate(d.frames):
    out[i] = DL.single_frame(d, f).astype(np.float32)
out.flush()
np.save(sys.argv[3].replace('.npy', '-frames.npy'), np.array(d.frames))
print('frames', len(d.frames), 'shape', d.shape(0), 'cut', d.meta[0]['cut'])
