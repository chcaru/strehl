"""The engine's own verdicts on short (highlight) groups: python verdicts.py <index.json> <pixel-shift.json>

Counts each tier's verdicts and whether its members' whole-frame fits are placeable (structure > 0.8,
`measured_assembly::placeable`); prints the engine's whole-frame placements per group for joining with
glints.py's (group ordinal -> members' offset + residual).
"""
import collections
import json
import sys

idx = {g['group']: g for g in json.load(open(sys.argv[1]))}
rep = json.load(open(sys.argv[2]))
by = collections.defaultdict(collections.Counter)
place = {}
for g in rep['groups']:
    i = idx.get(g['group_id'])
    if not i:
        continue
    tier = '%s %.4g s' % (i['tier'], i['shutter_s'])
    v = g['verdict'].split(':')[0]
    s = g.get('structure') or []
    placeable = sum(1 for x in s if x > 0.8)
    by[tier]['%s, %d of 3 placeable' % (v, placeable)] += 1
    place[i['ordinal']] = {'offsets': g['offsets'], 'residual_px': g['residual_px'], 'structure': s, 'verdict': g['verdict']}
for t, c in sorted(by.items()):
    print(t, dict(c))
json.dump(place, open(sys.argv[2].replace('.json', '-placements.json'), 'w'))
