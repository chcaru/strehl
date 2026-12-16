"""Lane rig, night 7: the desktop's capture snapshot, the given dotted keys under data.capture, written whole to
<scratch>/snap-<name>.json (desk.py snap shortens its print).

    python n7snap.py NAME KEY [KEY ...]
"""
import json
import sys

import desk
import nl

name, keys = sys.argv[1], sys.argv[2:]
c = desk.capture(desk.snapshot())
out = {k: desk.get(c, k) for k in keys}
p = nl.SCR / ('snap-%s.json' % name)
p.write_text(json.dumps(out, indent=1))
print(p, len(p.read_text()))
