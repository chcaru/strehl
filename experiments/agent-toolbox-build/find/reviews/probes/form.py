"""The fault of form: `outside` adds up all its groups and is held against the ONE best call. What would it cost to hold it otherwise?"""
import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
sys.path.pop(0)
root = sys.argv[1]; sys.path.insert(0, root + '/scripts')
import bench
from bench import asked, taken as T
H = sys.modules['bench.help']; ask = asked.Asked([(n, f'{s}, {m}', l) for k, n, s, m, l in H._cards() if k != 'word']).ask
right = {q: c for rows in T.kept(root).values() for q, c in rows}
mine = {l.split('\t')[0]: [] if l.split('\t')[1].strip() == '-' else l.rstrip('\n').split('\t')[1].split() for l in open('G:/strehl-work/tb-review-find2/unseen/questions-40.tsv', encoding='utf-8')}
rules = {'as it is: the sum over the one best call': lambda o, c: sum(o) > c[0], 'the best group over the best call': lambda o, c: max(o, default=0) > c[0],
         'the sum over the best two calls': lambda o, c: sum(o) > sum(c[:2]), 'more than a half': lambda o, c: sum(o) > .5}
for name, some in (('kept', right), ('unseen 40', mine)):
    for rule, test in rules.items():
        first = three = told = 0; diff = []
        for q, r in some.items():
            f = ask(q); out = [s for s, n in f if n.startswith('- ')]; calls = [(s, n) for s, n in f if not n.startswith('- ')]
            c = [s for s, _ in calls] or [0]
            none = sum(out) >= asked.OUTSIDE and test(out, c) or c[0] < asked.ENOUGH
            if f.act: none = False; calls = [(1, 'guards'), *[x for x in calls if x[1] != 'guards']]
            if r: first += not none and calls[0][1] in r; three += not none and bool({n for _, n in calls[:3]} & set(r))
            else: told += none
        print(f'{name}: {rule}: first {first}, three {three} of {sum(map(bool, some.values()))}; told {told} of {sum(not r for r in some.values())}')
