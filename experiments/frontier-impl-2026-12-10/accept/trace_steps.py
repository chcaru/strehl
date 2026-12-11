"""The render pass's fold-trace steps and totals per arm, from timed.py's kept logs.

    python -I trace_steps.py <timed dir> <step> [<step> ...]

Arms are the run names less their trailing `-<repeat>`. Prints, per arm: pass 2's `total`, its `fold trace` and
each named step's seconds (the trace's "<step>  X s over N" line in pass 2), as the runs' values and their mean.
"""
import collections
import pathlib
import re
import statistics
import sys

root = pathlib.Path(sys.argv[1])
steps = sys.argv[2:]
arms = collections.defaultdict(lambda: collections.defaultdict(list))
for log in sorted(root.glob('*/log.txt')):
    arm = re.sub(r'-\d+$', '', log.parent.name)
    t = log.read_text(encoding='utf-8', errors='replace')
    totals = re.findall(r'^total\s*: ([0-9.]+) s', t, re.M)
    folds = re.findall(r'^fold trace\s*: ([0-9.]+) s of fold', t, re.M)
    if not totals or not folds:
        continue
    arms[arm]['total pass 2'].append(float(totals[-1]))
    arms[arm]['fold pass 2'].append(float(folds[-1]))
    block = t.split('fold trace      :')[-1]
    for s in steps:
        m = re.search(r'^\s+' + re.escape(s) + r'\s+([0-9.]+) s over', block, re.M)
        if m:
            arms[arm][s].append(float(m.group(1)))
for arm, d in sorted(arms.items()):
    print(arm)
    for k, v in d.items():
        print('  %-36s mean %7.2f  %s' % (k, statistics.mean(v), v))
