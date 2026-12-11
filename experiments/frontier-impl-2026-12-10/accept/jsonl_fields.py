"""Compare two highlight reports (JSON lines) as multisets of lines, timing fields removed.

    python -I jsonl_fields.py <a.jsonl> <b.jsonl>

The report is appended in completion order (planes finish in parallel), so lines are compared without regard to
order. `seconds` and every field starting `seconds_` are timings and are dropped first.
"""
import collections
import json
import sys


def lines(path):
    out = collections.Counter()
    for line in open(path):
        d = {k: v for k, v in json.loads(line).items() if k != 'seconds' and not k.startswith('seconds_')}
        out[json.dumps(d, sort_keys=True)] += 1
    return out


a, b = lines(sys.argv[1]), lines(sys.argv[2])
print('lines', sum(a.values()), sum(b.values()), 'equal as multisets without timings:', a == b,
      'only a:', sum((a - b).values()), 'only b:', sum((b - a).values()))
