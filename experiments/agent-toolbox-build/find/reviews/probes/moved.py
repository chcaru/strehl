"""The reader's 106 questions on two heads: which printed answers differ, but for the sentence on where the question was written down?"""
import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(1)
import json, re
a, b = (json.load(open(f'G:/strehl-work/tb-review-find2/scratch/said-{c}.json', encoding='utf-8')) for c in sys.argv[1:3])
def plain(t): return re.sub(r' It is (?:not )?written down.*?(?= python scripts/bench shows every)', '', ' '.join(t.split()))
def names(t): return re.findall(r'(?m)^  (\S+) \((?:a call|a page|not built)', t)
moved = [(x, y) for x, y in zip(a, b) if plain(x['said']) != plain(y['said'])]
print(len(a), len(b), 'questions; same but for that sentence:', len(a) - len(moved))
for x, y in moved: print('*', x['q'], '| right:', x['right'], '\n   was:', plain(x['said'])[:330], '\n   is: ', plain(y['said'])[:330])
