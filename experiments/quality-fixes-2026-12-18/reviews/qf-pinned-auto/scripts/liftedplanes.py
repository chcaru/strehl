"""The main-pass planes a run lifted under auto, as ranges a-b."""
import json
import sys

lifted = set()
for line in open(sys.argv[1], encoding='utf-8'):
    try:
        r = json.loads(line)
    except json.JSONDecodeError:
        continue
    a = r.get('pinned_hue_auto')
    if a and a['lift']:
        lifted.add(r['plane'])
s = sorted(lifted)
ranges, start = [], None
for i, p in enumerate(s):
    if start is None:
        start = p
    if i + 1 == len(s) or s[i + 1] != p + 1:
        ranges.append('%d-%d' % (start, p))
        start = None
print(','.join(ranges))
