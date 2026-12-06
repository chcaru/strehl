"""Undo a patch script written with edit(rel, [(old, new, count)...]): python patch-revert.py <patch.py>"""
import pathlib
import sys

src = pathlib.Path(sys.argv[1]).read_text()
calls = []
ns = {'__name__': 'x'}
code = src.replace('def edit(rel, pairs):', 'def edit(rel, pairs):\n    calls.append((rel, pairs))\n    return\n\ndef _old(rel, pairs):')
ns['calls'] = calls
exec(compile(code, 'p', 'exec'), ns)
ROOT = pathlib.Path(r'C:\dev\blog\death-of-software\projects\strehl\crates')
for rel, pairs in calls:
    p = ROOT / rel
    raw = p.read_bytes().decode('utf-8')
    crlf = '\r\n' in raw
    t = raw.replace('\r\n', '\n')
    for old, new, count in reversed(pairs):
        n = t.count(new)
        assert n == count, (rel, new[:70], n)
        t = t.replace(new, old)
    if crlf:
        t = t.replace('\n', '\r\n')
    p.write_bytes(t.encode('utf-8'))
    print('reverted', rel)
