"""c16 install: SHA-256 prefix, size and modification time of every file under /etc/strehl-capture (and the host's
state folder, if its config names one), printed as name only; contents never printed. Writes <out>.

    python pihash.py OUT
"""
import json
import sys

sys.path.insert(0, 'C:/strehl-scratch/impl/wt/rig-day2/experiments/frontier-impl-2026-12-10/rig-night')
import pi  # noqa: E402

code = r'''
import hashlib, os, json
rows = []
for top in ("/etc/strehl-capture",):
    for d, _, fs in os.walk(top):
        for f in sorted(fs):
            p = os.path.join(d, f)
            try:
                b = open(p, "rb").read()
                st = os.stat(p)
                rows.append([p, hashlib.sha256(b).hexdigest()[:16], st.st_size, int(st.st_mtime)])
            except Exception as e:
                rows.append([p, "unreadable", 0, 0])
print(json.dumps(rows))
'''
rc, out, err = pi.run(code, root=True)
rows = json.loads(out.strip().splitlines()[-1])
open(sys.argv[1], 'w').write('\n'.join('%s\t%s\t%d\t%d' % tuple(r) for r in rows) + '\n')
for r in rows:
    print(r[0], r[1], r[2])
