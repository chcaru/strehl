"""Print field.py outputs side by side: python sumfield.py <json> [<json> ...]"""
import json
import os
import sys

for f in sys.argv[1:]:
    o = json.load(open(f))
    print(os.path.basename(f), 'field rms x %.3f y %.3f' % (o['field_supported']['rms_x'], o['field_supported']['rms_y']),
          'rigid', [round(v, 3) for v in o['field_rigid_rms']], 'local', [round(v, 3) for v in o['field_local_rms']])
    for s, v in o['by_span'].items():
        print('  span %2s n %5d median %.3f -> %.3f   rms x %.3f -> %.3f   y %.3f -> %.3f' % (
            s, v['count'], v['median_before'], v['median_after'], v['rms_x_before'], v['rms_x_after'],
            v['rms_y_before'], v['rms_y_after']))
