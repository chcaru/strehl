"""Write a capture folder's listing (name, size, mtime_ns) to a file, or compare two listings.

  python -I listing.py save <dir> <out.txt>
  python -I listing.py same <a.txt> <b.txt>
"""
import pathlib
import sys

if sys.argv[1] == 'save':
    d = pathlib.Path(sys.argv[2])
    rows = []
    for p in sorted(d.rglob('*')):
        st = p.stat()
        rows.append('%s\t%d\t%d' % (p.relative_to(d), st.st_size, st.st_mtime_ns))
    pathlib.Path(sys.argv[3]).write_text('\n'.join(rows) + '\n', encoding='utf-8')
    print(len(rows), 'entries')
else:
    a = pathlib.Path(sys.argv[2]).read_text(encoding='utf-8')
    b = pathlib.Path(sys.argv[3]).read_text(encoding='utf-8')
    print('same' if a == b else 'DIFFERENT')
    sys.exit(0 if a == b else 1)
