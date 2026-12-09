"""Compiler/clippy findings that fall on lines this branch changed (gather lane, fix round 2 of 2026-12-09).

  git diff -U0 <base> > hunks.diff; python mine.py hunks.diff <clippy --message-format=short log>
"""
import re
import sys

hunks, cur = {}, None
for line in open(sys.argv[1], encoding='utf-8', errors='replace'):
    if line.startswith('+++ '):
        cur = line[6:].strip()
    elif line.startswith('@@'):
        m = re.search(r'\+(\d+)(?:,(\d+))?', line)
        a, n = int(m.group(1)), int(m.group(2) or 1)
        hunks.setdefault(cur, []).append((a, a + n))
hits = total = 0
for line in open(sys.argv[2], encoding='utf-8', errors='replace'):
    m = re.match(r'(crates[\\/][^:]+):(\d+):\d+: (warning|error)', line)
    if not m:
        continue
    total += 1
    f, ln = m.group(1).replace(chr(92), '/'), int(m.group(2))
    if any(a <= ln < b for a, b in hunks.get(f, [])):
        print(line.rstrip())
        hits += 1
print(f'{total} findings, {hits} on changed lines')
