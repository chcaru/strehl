"""SHA-256 of every export of two runs, side by side (lane finish-export).

  python hashes.py <run-a-dir> <run-b-dir> [<out.json>]

Each run dir holds one folder per master with the exports of identity.json. Prints, per file, the two
hashes' first 16 hex digits and whether they are equal; exits 0 only when every compared file is equal.
"""
import hashlib
import json
import pathlib
import sys

a, b = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
rows, same = [], True
for fa in sorted(a.glob('*/*')):
    if fa.name == 'receipt.json':
        continue
    fb = b / fa.parent.name / fa.name
    ha = hashlib.sha256(fa.read_bytes()).hexdigest()
    hb = hashlib.sha256(fb.read_bytes()).hexdigest() if fb.exists() else None
    eq = ha == hb
    same &= eq
    rows.append({'file': '%s/%s' % (fa.parent.name, fa.name), 'a': ha, 'b': hb, 'equal': eq})
    print('%-26s %s %s %s' % (rows[-1]['file'], ha[:16], (hb or '-')[:16], 'equal' if eq else 'DIFFERENT'))
print('all equal' if same else 'NOT all equal', len(rows), 'files')
if len(sys.argv) > 3:
    pathlib.Path(sys.argv[3]).write_text(json.dumps(rows, indent=1))
sys.exit(0 if same else 1)
