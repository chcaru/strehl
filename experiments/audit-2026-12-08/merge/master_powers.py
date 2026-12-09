"""The master's contrast power per tile and band in the capture lane's unit (capture/bands.py).

  python master_powers.py <master.tiff> <out.npz>

Linear green of the master on the shared grid (256 px tiles from the origin, bands B1-B3, axis bins
left out, contrast power). A master has only its auto power (signal + noise); the capture lane's
per-tile frame signal (cross power of a group's two greens) is the thing to divide it by.
Writes auto (24 x 37 x 3), level (24 x 37) and the fine profile.
"""
import pathlib
import sys

import numpy as np
import tifffile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / 'capture'))
import bands  # noqa: E402

g = np.asarray(tifffile.memmap(sys.argv[1])[..., 1], np.float32)
r = bands.pair_powers(g, g)
np.savez(sys.argv[2], auto=r['auto'], level=r['level'], peak=r['peak'], prof_auto=r['prof_auto'],
         bands=np.array(bands.BANDS), profile_edges=bands.PROFILE_EDGES)
print(sys.argv[1], 'tiles', r['auto'].shape, 'median auto per band', np.median(r['auto'].reshape(-1, 3), 0))
