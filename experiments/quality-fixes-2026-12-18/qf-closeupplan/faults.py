"""qf-closeupplan: how the captures still on disk ended, and how many groups they took (read only: journals).

    python -I faults.py <folder holding capture folders> ...
"""
import collections
import json
import pathlib
import sys

ends, groups, runs, long_runs = collections.Counter(), 0, 0, 0
for parent in sys.argv[1:]:
    for path in sorted(pathlib.Path(parent).glob('*/events.jsonl')):
        n, last = 0, {}
        for line in path.read_text(encoding='utf-8', errors='replace').splitlines():
            try:
                e = json.loads(line)
            except ValueError:
                continue
            n += e['event'] == 'capture_buffered'
            if e['event'] == 'finished':
                last = e['data']
        runs, groups = runs + 1, groups + n
        long_runs += n >= 100
        end = last.get('outcome', 'no end recorded')
        ends[end] += 1
        if end not in ('complete', 'stopped'):
            print(f'{path.parent.name}: {n} groups, {end}: {str(last.get("message"))[:90]}')
print(f'{runs} captures, {groups} groups, {long_runs} captures of 100 groups or more; ends {dict(ends)}')
