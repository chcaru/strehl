"""Review of lane restore-short: a store copy with one planted, unscreened f/5.6 record for the weevil's gear near
the weevil window's focus (25 360), to test what the stand-in does with an unscreened fit that is wrong. The record
copies the owner's f/5.6 record (camera, lens, model) and changes only focus, green, capture, tiles, residual,
origin and time; it carries no screen, as every record written before 2026-12-11 does.

  python -I plant.py <store in> <store out> <green>
"""
import copy
import json
import sys

src, dst, green = sys.argv[1], sys.argv[2], float(sys.argv[3])
s = json.load(open(src))
base = next(f for f in s['fits'] if abs(f['f_number'] - 5.6) < 0.05 and abs(f['focus'] - 22667) < 1)
p = copy.deepcopy(base)
p.update(focus=25300.0, green=green, capture='stack-planted-review', tiles=9, residual=0.01,
         origin='planted by the review (unscreened)', recorded_unix_ms=base['recorded_unix_ms'] + 1)
p.pop('screen', None)
s['fits'].append(p)
json.dump(s, open(dst, 'w'), indent=2)
print('planted', json.dumps(p))
