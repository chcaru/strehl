"""Candidate 21: the CPU-fold part's renders (night session): master, wall, peak private, lowest available, from each
render's stack.log in c21\\work\\<tag> and the ledger.

    python -I cpuwalls21.py
"""
import pathlib
import re
from datetime import datetime

W = pathlib.Path(r'C:\strehl-scratch\impl\integration\c21\work')
TAGS = ('c21-ggs-lift-gpu-lean', 'c20-ggs-off-cpu', 'c21-ggs-off-cpu', 'c21-ggs-lift-cpu', 'c21-ggs-lift-cpu-2',
        'c21-ggs-off-cpu-2')
for t in TAGS:
    log = W / t / 'stack.log'
    if not log.exists():
        print(t, 'no log')
        continue
    text = log.read_text(encoding='utf-8', errors='replace')
    start = re.search(r'^start (\S+ \S+)', text, re.M)
    end = re.search(r'exit (-?\d+) stopped (\S+) lowest_available_gb (\S+) peak_private_gb (\S+) end (\S+ \S+)', text)
    fold = '+'.join(re.findall(r'^fold trace\s*: ([\d.]+) s of fold', text, re.M)) or None
    wall = None
    if start and end:
        f = '%Y-%m-%d %H:%M:%S'
        wall = (datetime.strptime(end.group(5), f) - datetime.strptime(start.group(1), f)).total_seconds()
    print('%-22s exit %s wall %s s fold traces (highlight pass + main) %s s lowest %s GB peak private %s GB' % (
        t, end.group(1) if end else None, wall, fold,
        end.group(3) if end else None, end.group(4) if end else None))
