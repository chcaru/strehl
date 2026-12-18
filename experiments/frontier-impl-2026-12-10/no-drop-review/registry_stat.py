"""Review of lane no-drop, third look, item 4: what one receiver round's `registered_runs` costs on a registry: it
reads the run list (`receiver.runs.json`) and takes the modification time of each folder, its `events.jsonl` and
its `transfer-receipts.jsonl` (`last_activity`). READ ONLY: metadata of the listed paths, nothing opened but the
list. Python's `os.stat`, so indicative of the Rust call's cost, not equal to it.

    python -I registry_stat.py RUNS_JSON [ROUNDS]
"""
import json
import os
import sys
import time

path = sys.argv[1]
rounds = int(sys.argv[2]) if len(sys.argv) > 2 else 3
for n in range(rounds):
    t = time.perf_counter()
    with open(path, encoding='utf-8') as f:
        reg = json.load(f)
    stats = found = 0
    for v in reg.values():
        p = v if isinstance(v, str) else v.get('folder', '')
        for q in (p, os.path.join(p, 'events.jsonl'), os.path.join(p, 'transfer-receipts.jsonl')):
            stats += 1
            try:
                os.stat(q)
                found += 1
            except OSError:
                pass
    print('round %d: %d entries, %d stats, %d found, %.1f ms' % (n + 1, len(reg), stats, found,
                                                               1000 * (time.perf_counter() - t)))
