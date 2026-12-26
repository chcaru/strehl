"""The blind counts: the answers against the lead's key."""
import csv
import pathlib
from collections import defaultdict
H = pathlib.Path(__file__).resolve().parent
K = {r['number']: r['find'] for r in csv.DictReader(open('G:/strehl-work/qf-hunt2/shared/key-LEAD-ONLY.csv'))}
n = defaultdict(lambda: defaultdict(int))
for r in csv.DictReader(open(H / 'blind-answers.csv')):
    a = {'fault': 'fault, seen at once' if r['plain'] == '2' else 'fault, seen when looked for'}.get(r['verdict'], r['verdict'])
    for k in (K[r['number']], 'all by lot' if K[r['number']] == 'random' else 'all of the hunters'): n[k][a] += 1
for k in sorted(n): print('%-20s' % k, dict(n[k]))
