"""Lane rig, day 8: the restoration and highlight lines of render logs, one block per arm.

    python d8lines.py NAME=log.txt [...]
"""
import re
import sys

for arg in sys.argv[1:]:
    name, path = arg.split('=', 1)
    lines = open(path, encoding='utf-8', errors='replace').read().splitlines()
    print('==', name)
    for i, l in enumerate(lines):
        if l.startswith('optical restore : ON (default'):
            print(l.strip())
            print(lines[i + 1].strip())
        if 'cutoffs R/G/B' in l:
            print(re.sub(r'\(C:[^)]*\)', '(cache)', l.strip()))
        if l.startswith('detail          :') or re.match(r'highlights      : \d+ planes fused', l) and ' of 3' not in l:
            print(l.strip()[:260])
        if l.startswith('exit '):
            print(l)
