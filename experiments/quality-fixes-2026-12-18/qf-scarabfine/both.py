"""The two merges that bring drawing back, each finished with other glint caps: python -B both.py <window>
The pit cure as the scarab's last finished picture was made (glint limit 3), and the one-exposure rule in its two forms."""
from common import *
from bench import render
import arms

name = sys.argv[1]; w = arms.place(name, 256)
BASE = arms.RING[name] | {'STREHL_GLINT_LAYER_CONSERVE': '3'}
caps = lambda k: {'STREHL_GLINT_LAYER_SPLIT_CAP': str(k), 'STREHL_RESTORE_GLINTS_CAP': str(k)}
MERGES = {'pits': {'STREHL_PYRAMID_PITS': 'two-reads'}, 'pits from 1': {'STREHL_PYRAMID_PITS': 'two-reads', 'STREHL_PYRAMID_COARSE_EVIDENCE_FINEST': '1'},
          'one': {'STREHL_PYRAMID_ONE_EXPOSURE': 'on'}, 'untied': {'STREHL_PYRAMID_ONE_EXPOSURE': 'untied'}}
for merge in sys.argv[2:] or MERGES:
    change = MERGES[merge]
    with render.held('scarabfine both', need=14):
        a = bench.fold(w, arms.HAZE | change, filled_by=w.build, camera=None if w.about.get('noise') else arms.CAMERA)
    for tail, more in {'': {}, ', caps 8': caps(8), ', caps 16': caps(16), ', caps 64': caps(64)}.items():
        if merge not in ('pits', 'one', 'untied') and tail:
            continue
        f = arms.finished(name, w, a, (BASE if merge.startswith('pits') else arms.RING[name]) | more)
        np.save(arms.path(name, 'b-' + merge + tail), arms.full(name, f @ arms.camera(name)[:, 1], w))
        if merge in ('pits', 'one', 'untied'):
            np.save(arms.path(name, 'b-' + merge + tail + '-rgb'), f)
        print(name, merge + tail, 'done', flush=True)
