"""Read-only: how many PC free-space readings each capture on disk made (the host's 5 s rule replayed on its
journal), and how long its uploads took (transfer receipts). Journals and receipts only.

Rule replayed (transfer.rs prepare_capture): before a group, a reading when the last one is 5 s old or more.
The reading's time is taken as the group's capture_intent.

    python -I readings.py <folder holding capture folders> ...
"""
import json
import math
import pathlib
import statistics as st
import sys

tot_g = tot_r = runs = 0
gaps_all = []
slow = []
for parent in sys.argv[1:]:
    for path in sorted(pathlib.Path(parent).glob('*/events.jsonl')):
        g = r = 0
        last = None
        for line in path.read_text(encoding='utf-8', errors='replace').splitlines():
            try:
                e = json.loads(line)
            except ValueError:
                continue
            if e['event'] == 'capture_intent':
                g += 1
                t = e['unix_ms'] / 1000
                if last is None or t - last >= 5:
                    r += 1
                    last = t
        if not g:
            continue
        runs += 1
        tot_g += g
        tot_r += r
        if g >= 100:
            print(f'{path.parent.name}: groups {g}, readings {r}, {r / g:.2f} a group')
        rec = path.parent / 'transfer-receipts.jsonl'
        if rec.is_file():
            ts = []
            for line in rec.read_text(encoding='utf-8', errors='replace').splitlines():
                try:
                    ts.append(json.loads(line))
                except ValueError:
                    pass
            t = [x['saved_unix_ms'] for x in ts if str(x.get('logical_name', '')).endswith('.ARW') and 'saved_unix_ms' in x]
            gaps_all += [(b - a) / 1000 for a, b in zip(t, t[1:])]
print(f'{runs} captures, {tot_g} groups, {tot_r} readings; 95 % upper limit a reading {3 / tot_r:.2e}')
for n in (374, 561):
    print(f'   a run of {n} readings: at most {1 - math.exp(-3 * n / tot_r):.2f} (95 %)')
    print(f'   as the plan counts it, per group: at most {1 - math.exp(-3 * n / tot_g):.2f}')
print('longest gaps between saved RAWs, s:', [round(x, 1) for x in sorted(gaps_all)[-12:]])
