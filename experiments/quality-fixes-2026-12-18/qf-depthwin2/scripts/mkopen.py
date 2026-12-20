"""qf-depthwin2: a v2 window that admits every frame everywhere, with the windowed mean on (a plumbing control).

    python -I mkopen.py <v1 window dir> <out dir> [mean=1] [mean_widen=0]

Copies the header (cells, origin, size, frames, levels, taper) of an existing window of the same capture; every
level's interval 1 is open (-1e9..1e9) and interval 2 empty (1e9..-1e9); glint off. With the windowed mean on, the
render must equal the switch-off render up to the rounding of usum / wsum against usum x 1/n.
"""
import json
import pathlib
import sys

import numpy as np

src, out = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
kv = dict(a.split('=', 1) for a in sys.argv[3:])
doc = json.loads((src / 'window.json').read_text())
cw, ch = doc['cells']
n = cw * ch
out.mkdir(parents=True, exist_ok=True)
with open(out / 'window.bin', 'wb') as f:
    for _ in range(doc['levels']):
        for v in (-1.0e9, 1.0e9, 1.0e9, -1.0e9):
            f.write(np.full(n, v, '<f4').tobytes())
new = {k: doc[k] for k in ('cells', 'cell_plane_px', 'analysis_origin_plane_px', 'analysis_size_plane_px', 'frames',
                           'levels', 'taper')}
new.update({'schema': 'qf-depthwin-window-v2', 'glint': False, 'mean': bool(int(kv.get('mean', '1'))),
            'mean_widen': float(kv.get('mean_widen', '0')), 'data': 'window.bin',
            'made_from': 'mkopen.py from %s: every frame admitted everywhere' % src})
(out / 'window.json').write_text(json.dumps(new, indent=1))
print('wrote %s: %d levels of %d x %d cells, %d frames, mean %s' % (out, doc['levels'], cw, ch, len(doc['frames']),
                                                                    new['mean']))
