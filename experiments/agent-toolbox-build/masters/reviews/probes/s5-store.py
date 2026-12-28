import sys; sys.path.insert(0, 'C:/strehl-scratch/impl/wt/tb-review-masters/scripts')
import numpy as np, bench, pathlib
from bench import *
err = lambda s: print('--', s, file=sys.stderr, flush=True)
err('help'); help('mix'); err('pieces, which writes nothing'); m = np.zeros((400, 500), np.uint8); m[50:90, 60:120] = 255; pieces(m)
err('made_stack'); q = made_stack(); err('a second call that keeps'); made_stack(); err('stack or window'); 
try: window(q.stack, at=q.places['pit'], size=200)
except Exception as e: err(type(e).__name__ + ' ' + str(e)[:160])
err('end')
