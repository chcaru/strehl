"""Test function names in a crate's sources at a commit (functions right after #[test]).

    python -I testnames.py <repo> <commit> <crate dir>
"""
import re
import subprocess
import sys

repo, commit, crate = sys.argv[1:4]
files = subprocess.run(['git', '-C', repo, 'ls-tree', '-r', '--name-only', commit, crate],
                       capture_output=True, text=True, check=True).stdout.split()
names = set()
for f in files:
    if not f.endswith('.rs'):
        continue
    text = subprocess.run(['git', '-C', repo, 'show', f'{commit}:{f}'], capture_output=True, text=True,
                          encoding='utf-8', errors='replace').stdout
    for m in re.finditer(r'#\[test\]\s*(?:#\[[^\]]*\]\s*)*(?:pub(?:\([^)]*\))?\s+)?fn\s+(\w+)', text):
        names.add(f'{f.rsplit("/", 1)[-1]}::{m.group(1)}')
print('\n'.join(sorted(names)))
