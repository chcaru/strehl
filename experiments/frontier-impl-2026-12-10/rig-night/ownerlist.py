"""Lane rig (launcher proof): a listing with SHA-256 of the owner's Strehl folder (settings, library, hold programs,
and the engine cache with the restoration store, `strehl\\warpmaps`: one folder on Windows), the receiver's folder,
and any extra folders given (a source capture, read only). One line per file: path, size, modification time ns,
SHA-256.

    python ownerlist.py OUT [EXTRA_DIR ...]
"""
import hashlib
import os
import pathlib
import sys

local = pathlib.Path(os.environ.get('STREHL_OWNER_LOCALAPPDATA') or os.environ['LOCALAPPDATA'])
roots = [local / 'Strehl', local / 'StrehlCaptureReceiver'] + [pathlib.Path(a) for a in sys.argv[2:]]
rows = []
for r in roots:
    for p in sorted(r.rglob('*')):
        if p.is_file():
            st = p.stat()
            h = hashlib.sha256()
            with open(p, 'rb') as f:
                for c in iter(lambda: f.read(1 << 22), b''):
                    h.update(c)
            rows.append('%s\t%d\t%d\t%s' % (p, st.st_size, st.st_mtime_ns, h.hexdigest()))
pathlib.Path(sys.argv[1]).write_text('\n'.join(rows) + '\n', encoding='utf-8')
print(len(rows), 'files listed')
