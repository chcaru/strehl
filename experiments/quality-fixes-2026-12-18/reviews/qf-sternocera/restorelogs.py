"""Question 2: how many renders already on this PC lost the detail restoration, and why?   python restorelogs.py LIST.txt OUT.json

LIST: log files under C:/strehl-scratch that name the restoration's outcome (grep, names only). One render = one start line and output name; copies of
the same log (same first 40 lines after the command) count once. Logs are only read."""
import collections
import hashlib
import json
import re
import sys

R = 'C:/strehl-scratch/'
seen, rows = {}, []
for f in open(sys.argv[1]).read().split('\n'):
    if not f:
        continue
    try:
        t = open(R + f[2:], encoding='utf-8', errors='replace').read()
    except OSError:
        continue
    parts = re.split(r'(?m)^(?=cmd: )', t)
    for p in parts:
        on = re.search(r'optical restore : ON \(default', p)
        no = re.findall(r'optical restore : NOT (?:RESTORED|APPLIED)[^\n]*', p)
        if not on and not no:
            continue
        k = hashlib.sha1('\n'.join(x for x in p.split('\n') if 'PROGRESS' not in x)[:20000].encode()).hexdigest()
        if k in seen:
            continue
        seen[k] = 1
        cap = re.search(r'(?:frames +: \d+ from )(\S+)', p)
        n = re.search(r'frames +: (\d+) from', p)
        ta = re.search(r'member-1 plan: (\d+) of (\d+) planned', p)
        plain = [x for x in no if 'NOT RESTORED' in x] or no
        build = re.search(r'desktop-[0-9a-f]{16}', p)
        rows.append(dict(log=f[2:], capture=(cap.group(1).replace('\\', '/').rstrip('/') if cap else None), frames=int(n.group(1)) if n else None, build=build.group(0) if build else None,
                         applied=bool(on), hot=[int(ta.group(1)), int(ta.group(2))] if ta else None, fallback=bool(re.search(r'judged on the merged planes instead|judged on the merged', p)), why=plain[0][:420] if no and not on else None))
c = collections.Counter(r['applied'] for r in rows)
print('renders', len(rows), 'restored', c[True], 'not', c[False])
why = collections.defaultdict(list)
for r in rows:
    if not r['applied']:
        w = re.sub(r'[\d.]+', '#', r['why'])[:170]
        why[w].append(r)
for w, q in sorted(why.items(), key=lambda x: -len(x[1])):
    print('\n', len(q), w)
    for cap, m in collections.Counter((r['capture'], r['frames'], tuple(r['hot'] or ())) for r in q).most_common(12):
        print('     ', m, cap)
json.dump(rows, open(sys.argv[2], 'w'), indent=0)
