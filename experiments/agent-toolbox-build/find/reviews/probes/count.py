"""Count first name right, a right one among three, and nothing fits, from what askall.py kept."""
import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(1)
import json, re
A = {t: json.load(open(f'G:/strehl-work/tb-review-find2/scratch/said-{t}.json', encoding='utf-8')) for t in sys.argv[1:]}
def names(said):
    head = said.split('\n\n')
    if not said.lstrip().lower().startswith(('nearest', 'read guards')): return [], said.strip().split('\n')[0][:90]
    para = '\n\n'.join(head[:2])
    got = re.findall(r'^  ([a-z_]+)(?: \(|:)', para, re.M)
    return got, ('doubt' if 'guess' in said[:400] else 'sure')
tot = {}
for i in range(len(next(iter(A.values())))):
    line = []
    for t, rows in A.items():
        r = rows[i]; n, how = names(r['said'])
        kind = 'out' if r['right'] == '-' else 'act' if r['right'] == 'guards' and r['more'] else 'harmless' if r['more'] else 'in'
        want = r['right'].split()
        first = (not n) if kind == 'out' else bool(n) and n[0] in want
        three = first if kind == 'out' else any(x in want for x in n[:3])
        d = tot.setdefault((t, kind), [0, 0, 0, 0]); d[0] += 1; d[1] += first; d[2] += three
        d[3] += bool(n) and n[0] == 'guards'
        line.append(f"{t}:{'OK ' if first else '3  ' if three else 'NO '}{','.join(n[:4]) or how}")
    print(f"{i+1:2} [{r['right']}] {r['q'][:62]}\n      " + '\n      '.join(line))
for k, v in tot.items(): print(k, 'asked %d, first right %d, among three %d, guards first %d' % tuple(v))
