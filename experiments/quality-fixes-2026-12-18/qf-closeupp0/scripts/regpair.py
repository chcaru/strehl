"""qf-closeupp0: the close-up onto the published weevil, by tiled-step0's register(): python regpair.py <close master>
<wide master> <out json>. Writes M_close_to_wide as detail.py does."""
import json
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[3] / 'tiled-step0-2026-12-17' / 'scripts'))
import detail as D  # noqa: E402

M, m, reg = D.register(D.luma(sys.argv[1]), D.luma(sys.argv[2]), 2.83, print)
json.dump(dict(M_close_to_wide=np.asarray(M).tolist(), m=m, registration=reg, close=sys.argv[1], wide=sys.argv[2]),
          open(sys.argv[3], 'w', newline='\n'), indent=1)
