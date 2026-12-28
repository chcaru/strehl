"""The state at the half-way point (asked.txt of 9015c0f08), on every set: what the 667 ways written between the two openings brought, on the set they were not to know and on mine."""
from lib import *
import subprocess
def parse(t):
    asked, says, name = {}, {}, None
    for l in t.splitlines():
        if l.startswith('['): name = l.strip('[]'); asked[name] = []
        elif l.startswith('say: '): says[name] = l[5:]
        elif l and l[0] != '#': asked[name].append(l)
    return asked, says
for c in ('9015c0f08', '08f13b8b7', '94b3a9133'):
    a = asker(parse(subprocess.run(['git', '-C', TREE, 'show', c + ':scripts/bench/asked.txt'], capture_output=True, text=True, encoding='utf-8').stdout)); print(c, len(a.ways), end=': ')
    for s, r in SETS.items():
        y = [ok(a, q, k) for q, k in r if k]; n = [ok(a, q, k) for q, k in r if not k]; print(f'{s} {sum(y)}/{len(y)} {sum(n)}/{len(n)}', end='; ')
    print()
