"""List a folder tree with sizes and modification times, or compare two such lists.

    python -I mtimes.py list <folder> <out.json>
    python -I mtimes.py diff <a.json> <b.json>

`diff` prints files added, removed, or whose size or mtime changed, and the folder's newest mtime in each.
"""
import json
import os
import sys

if sys.argv[1] == 'list':
    root, out = sys.argv[2], sys.argv[3]
    rows = {}
    for dp, dn, fn in os.walk(root):
        for n in dn + fn:
            p = os.path.join(dp, n)
            try:
                st = os.stat(p)
            except OSError:
                continue
            rows[os.path.relpath(p, root)] = [st.st_size if n in fn else -1, st.st_mtime_ns]
    json.dump(rows, open(out, 'w'))
    print(len(rows), 'entries')
else:
    a = json.load(open(sys.argv[2]))
    b = json.load(open(sys.argv[3]))
    added = sorted(set(b) - set(a))
    removed = sorted(set(a) - set(b))
    changed = sorted(k for k in set(a) & set(b) if a[k] != b[k])
    print('entries', len(a), len(b))
    print('added', added[:50])
    print('removed', removed[:50])
    print('changed', changed[:50])
    print('newest mtime a', max(v[1] for v in a.values()) if a else None,
          'b', max(v[1] for v in b.values()) if b else None)
