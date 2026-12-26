"""Point D: the blind judge's answers against the key. RETURNED = a fault of size 2 or more in the picture with the guard, and at least one step less without it."""
from w import *; import collections
K = json.loads((G/'cols/s-key.json').read_text()); J = json.loads((G/'judge-answers.json').read_text()); T = collections.OrderedDict(); assert len(J) == 72 == len(K)
for i in sorted(K, key=lambda i: (K[i]['window'], K[i]['arm'], int(i))):
    k, j = K[i], J[i]; w = 'A' if k['A'] == 'with' else 'B'; o = 'AB'[w == 'A']; near = {'A': k['A'], 'B': k['B']}.get(j['nearer'], 'same'); a, b = j[w], j[o]
    t = T.setdefault((k['window'], k['arm']), collections.Counter()); t['nearer '+near] += 1; back = a['size'] >= 2 and a['size'] > b['size']; faint = a['size'] == 1 and b['size'] == 0; cured = b['size'] >= 2 and b['size'] > a['size']; lost = b['lost_size'] > a['lost_size']; more = a['lost_size'] > b['lost_size']
    for q, v in (('RETURNED', back), ('faint returned', faint), ('fault less with guard', cured), ('real thing kept', lost), ('real thing lost', more)): t[q] += v
    print(k['window'], k['arm'], i, (k['x'], k['y']), 'nearer', near, '| with', a['fault'], a['size'], 'lost', a['lost_size'], '| without', b['fault'], b['size'], 'lost', b['lost_size'], '| RETURNED' if back else '', '| guard is', w, '|', j['words'])
print(); [print(*k, dict(sorted(v.items()))) for k, v in T.items()]
