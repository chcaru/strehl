"""Highlights lane: which compiler/clippy/rustfmt diagnostics fall on lines this branch changed.

  git -C <wt> diff -U0 <base> | python mine.py <diagnostics log>

Prints each diagnostic location (`--> path:line:col`, or rustfmt's `Diff in path:line`) whose line
lies in an added hunk of the diff; then how many locations were checked.
"""
import re
import sys

ranges = {}
f = None
for line in sys.stdin:
    if line.startswith('+++ b/'):
        f = line[6:].strip()
    m = re.match(r'@@ -\d+(?:,\d+)? \+(\d+)(?:,(\d+))? @@', line)
    if m and f:
        a, n = int(m.group(1)), int(m.group(2) or 1)
        ranges.setdefault(f, []).append((a, a + max(n, 1) - 1))
locs = set()
for line in open(sys.argv[1], encoding='utf-8', errors='replace'):
    m = re.search(r'--> (crates[\\/][^:]+):(\d+):\d+', line) or re.search(r'Diff in .*?(crates[\\/][^:]+):(\d+)', line)
    if m:
        locs.add((m.group(1).replace('\\', '/'), int(m.group(2))))
for p, ln in sorted(locs):
    for a, b in ranges.get(p, []):
        if a - 3 <= ln <= b + 3:
            print('MINE', p, ln)
print('checked', len(locs))
