"""Could the control of a second round hold: the lights the file keeps, in the bare merge, from the lane's own list.   python -B held.py"""
import sys
sys.path.insert(0, r'C:\strehl-scratch\impl\root')
import memguard
memguard.limit(2.5)
import json
import numpy as np
for n in ('one', 'two'):
    p = json.load(open(f'G:/strehl-work/qf-r3/local/specks-{n}.json', encoding='utf-8'))['specks']
    low = np.array([min(q['shots']) for q in p])
    share = {s: np.array([q[s] for q in p]) / low for s in ('file', 'bare', 'restored', 'mean of the two beside')}
    for word, m in (('kept in the file (four fifths or more)', share['file'] >= .8), ('under a quarter in the file', share['file'] < .25), ('between', (share['file'] >= .25) & (share['file'] < .8))):
        b, r = share['bare'][m], share['restored'][m]
        print(n, word, int(m.sum()), '| bare: four fifths or more', int((b >= .8).sum()), 'under a quarter', int((b < .25).sum()), 'under a half', int((b < .5).sum()), '| restored under a quarter', int((r < .25).sum()), '| mean of the two planes beside, under a quarter', int((share['mean of the two beside'][m] < .25).sum()))
