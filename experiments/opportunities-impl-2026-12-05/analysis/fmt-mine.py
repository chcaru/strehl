"""rustfmt verdict on my own hunks only, for files that were not rustfmt-clean before.

  python fmt-mine.py <file.rs> ...

For each file: the line ranges `git diff -U0 HEAD` reports as changed, and the hunks rustfmt would change
(`rustfmt --edition 2024 --emit stdout` against the file); prints the rustfmt hunks that overlap a changed
range (those are mine to fix) and a count of those that do not (pre-existing).
"""
import difflib
import re
import subprocess
import sys

for f in sys.argv[1:]:
    diff = subprocess.run(['git', 'diff', '-U0', 'HEAD', '--', f], capture_output=True, text=True, encoding='utf-8').stdout
    mine = []
    for m in re.finditer(r'^@@ -\d+(?:,\d+)? \+(\d+)(?:,(\d+))? @@', diff, re.M):
        start, n = int(m.group(1)), int(m.group(2) or 1)
        mine.append((start, start + max(n, 1) - 1))
    src = open(f, encoding='utf-8', newline='').read().replace('\r\n', '\n').split('\n')
    out = subprocess.run(['rustfmt', '--edition', '2024', '--emit', 'stdout', f], capture_output=True, text=True, encoding='utf-8').stdout
    out = out.replace('\r\n', '\n').split('\n')
    # rustfmt prints a filename header line on stdout for --emit stdout; drop lines before the first source line
    if out and out[0].strip().endswith('.rs:') or (out and out[0].startswith(f)):
        out = out[1:]
    sm = difflib.SequenceMatcher(a=src, b=out, autojunk=False)
    overlap, other = [], 0
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == 'equal':
            continue
        lo, hi = i1 + 1, max(i2, i1 + 1)
        if any(not (hi < a - 2 or lo > b + 2) for a, b in mine):
            overlap.append((lo, hi, src[i1:i2], out[j1:j2]))
        else:
            other += 1
    print(f'{f}: {len(overlap)} rustfmt hunk(s) in my changes, {other} elsewhere (pre-existing)')
    for lo, hi, a, b in overlap:
        print(f'  lines {lo}-{hi}:')
        for line in a:
            print('   -' + line)
        for line in b:
            print('   +' + line)
