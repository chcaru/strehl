"""Summarise prof.py's runs.jsonl: wall seconds per arm, median and spread, hashes, host load.

  python summarise.py <runs.jsonl> <tag-prefix> [--drop=<run>@<HH:MM:SS> ...]

Groups runs by tag without the repetition suffix (capture, fold, state, arm). A --drop names
a run by tag and start time, discarded with its reason recorded in the lane's record (for
example a foreign build that overlapped it).
"""
import collections
import json
import re
import statistics
import sys

path, prefix = sys.argv[1], sys.argv[2]
drops = {tuple(a.split('=', 1)[1].split('@')) for a in sys.argv[3:] if a.startswith('--drop=')}
groups = collections.defaultdict(list)
for line in open(path, encoding='utf-8'):
    r = json.loads(line)
    if not r['run'].startswith(prefix + '-'):
        continue
    if (r['run'], r['start']) in drops:
        continue
    m = re.search(r'wall_s=([\d.]+) user_s=([\d.]+)', r['trace_summary'])
    load = r['host_before'].get('cpu_percent') if isinstance(r['host_before'], dict) else None
    groups[r['run'].rsplit('-r', 1)[0]].append(
        (float(m[1]), float(m[2]), load, r['exit'], r['master_sha256'][:12],
         r['result_pixels_sha256'][:12], r['intruders_after'], r['start']))
for k in sorted(groups):
    v = groups[k]
    walls = [x[0] for x in v]
    print('%-34s n=%d median %6.1f  min %6.1f  max %6.1f  walls %s  user med %7.1f  load %s  master %s  pixels %s  exits %s  intruders %s' % (
        k, len(v), statistics.median(walls), min(walls), max(walls), walls,
        statistics.median(x[1] for x in v), [x[2] for x in v], sorted({x[4] for x in v}),
        sorted({x[5] for x in v}), sorted({x[3] for x in v}), [x[6] for x in v if x[6]]))
