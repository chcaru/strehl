"""Structure check for the proposal and this record: tables, relative links, leftover markers, item identifiers.

  python check-docs.py <markdown file> ...

Prints, per file: whether it ends in exactly one newline; tables whose rows differ in cell count or
that lack a rule line; relative links that do not resolve; lines with drafting markers, tabs or
trailing spaces; and, for a file with identified items ("- **V1. ..."), the count per prefix, any
identifier used twice and any gap in a prefix's numbering.
"""
import collections
import pathlib
import re
import sys

PIPE = re.compile(r'(?<!\\)\|')
RULE = re.compile(r'^\|[\s:\-|]+\|$')
LINK = re.compile(r'\]\(([^)#\s]+)(#[^)]*)?\)')
MARK = re.compile(r'TODO|TBD|XXX|FIXME|<<|>>|PLACEHOLDER|to be written')
ITEM = re.compile(r'^- \*\*([A-Z])(\d+)\. ', re.M)

for name in sys.argv[1:]:
    p = pathlib.Path(name)
    s = p.read_text(encoding='utf-8')
    lines = s.split('\n')
    print('==', name)
    print('  lines', len(lines) - 1, '| one final newline:', s.endswith('\n') and not s.endswith('\n\n'))
    bad, i, tables = [], 0, 0
    while i < len(lines):
        if lines[i].startswith('|'):
            j = i
            while j < len(lines) and lines[j].startswith('|'):
                j += 1
            tables += 1
            counts = {len(PIPE.findall(l)) for l in lines[i:j]}
            if len(counts) != 1 or j - i < 2 or not RULE.match(lines[i + 1]):
                bad.append((i + 1, sorted(counts)))
            i = j
        else:
            i += 1
    print('  tables', tables, '| uneven or unruled:', bad)
    missing = sorted({m.group(1) for m in LINK.finditer(s)
                      if not m.group(1).startswith(('http://', 'https://', 'mailto:')) and not (p.parent / m.group(1)).exists()})
    print('  relative links that do not resolve:', missing)
    print('  drafting markers:', [(k + 1, l[:70]) for k, l in enumerate(lines) if MARK.search(l)])
    print('  tabs or trailing spaces at lines:', [k + 1 for k, l in enumerate(lines) if '\t' in l or l != l.rstrip()][:12])
    ids = ITEM.findall(s)
    if ids:
        per = collections.defaultdict(list)
        for letter, number in ids:
            per[letter].append(int(number))
        twice = [k for k, v in collections.Counter(ids).items() if v > 1]
        gaps = {k: sorted(set(range(1, max(v) + 1)) - set(v)) for k, v in per.items() if set(range(1, max(v) + 1)) - set(v)}
        print('  items', len(ids), {k: len(v) for k, v in sorted(per.items())}, '| used twice:', twice, '| gaps:', gaps)
        print('  sections:', re.findall(r'^## (\d+)\. ', s, flags=re.M))
