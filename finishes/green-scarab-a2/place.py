"""place.py: the one work folder of a master. `remake` names it, empty at the beginning and gone at the end.
And counting in pieces, which every program here gets with it: np.bincount makes 64 bit copies of its whole input, and that
breaks the limit of 2.5 GB. The counts are the same, for the weights here are whole numbers."""
import os
import numpy as np
D = os.environ['REMAKE_WORK'].rstrip('/\\') + '/'
_whole = np.bincount


def _in_pieces(x, w=None, minlength=0):
    if x.size < 8e6: return _whole(x, w, minlength)
    n = max(minlength, int(x.max()) + 1); o = np.zeros(n, np.float64 if w is not None else np.int64)
    for i in range(0, x.size, 1 << 21): o += _whole(x[i:i + (1 << 21)], None if w is None else w[i:i + (1 << 21)], n)
    return o


np.bincount = _in_pieces
