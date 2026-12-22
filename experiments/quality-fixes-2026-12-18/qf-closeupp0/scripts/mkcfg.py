"""qf-closeupp0: the settings files for tiled-step0's detail.py and its review's readers.

    python -I mkcfg.py <out json> <label> <close A run> <close B run> <wide A run> <wide B run> <plants,comma> [key=value ...]

A run is a folder under runs\\ holding master.tiff. A render with the restoration off writes no depth map, so the depth
maps are those of the whole stacks: ct1 (close tile), the step-34 review's s17-s4 (night 11), the published weevil's own.
They lie a few px off the halves (another coverage scale), against tiles of 512 px and cells of 16 px.
"""
import json
import pathlib
import sys

R = 'C:/strehl-scratch/impl/qf-closeupp0/runs/'
out, label, ca, cb, wa, wb, plants, *kv = sys.argv[1:]


DEPTH = {'s': 'C:/strehl-scratch/impl/qf-review-step34/runs/s17-s4/result.depth',   # the survey: night 11's, a few px off
         'x': R + 'ct1/result.depth', 'y': 'C:/Users/chris/Pictures/Strehl/strehl-1797683000194-2892-1/result.partial.depth',
         'n': 'C:/strehl-scratch/impl/qf-review-step34/runs/s17-s4/result.depth', 'z': R + 'depth22/result.depth'}


def side(a, b):
    d = DEPTH['z' if a == 'nka22' else a[0]]
    return {'a': R + a + '/master.tiff', 'b': R + b + '/master.tiff', 'depth': d + '.tif', 'depth_json': d + '.json'}


c = {'label': label, 'close': side(ca, cb), 'wide': side(wa, wb), 'm0': 2.83, 'tile': 512, 'stride': 256, 'boot': 400,
     'plants': plants.split(','), 'clip_channels': True}
for x in kv:
    k, v = x.split('=', 1)
    c[k] = json.loads(v)
pathlib.Path(out).write_text(json.dumps(c, indent=1) + '\n', newline='\n')
