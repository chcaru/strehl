"""Candidate 24: the table of check renders from ledger.txt.  python -B table24.py"""
import re
W = {'a-p1': 'd8cc0d6c4dcadf16', 'a-p2': '66d7ee0917e0b69e', 'a-ggs': '704a43aa6ca53337', 'a-dfly': '754588422a1482eb',
     'b-p2-1': 'b3b9a48303f172d9', 'b-p2-2': 'b3b9a48303f172d9', 'c-p1-1': '904da938c2817263', 'c-p1-2': '904da938c2817263',
     'i-p1': 'd8cc0d6c4dcadf16', 'j-p1': '904da938c2817263', 'd-p2-1': None, 'd-p2-2': None, 'e-p2': '66d7ee0917e0b69e', 'c-p2': None}
got, low = {}, []
for s in open('C:/strehl-scratch/impl/qf-c24/ledger.txt', encoding='utf-8'):
    m = re.match(r'(\S+ \S+) (\S+) stack .*exit (-?\d+) .*?master ([0-9a-f]{64}).*?input unchanged (\w+) low ([\d.]+)', s)
    if m:
        got[m[2]] = m[1][11:], m[4][:16], m[5]
        low.append(float(m[6]))
for t, w in W.items():
    g = got.get(t)
    print(t, 'OWED' if not g else '%s %s expected %s %s input unchanged %s' % (*g[:2], w, '-' if not w else 'EQUAL' if g[1] == w else 'DIFFERENT', g[2]))
print('lowest available memory', min(low), 'GB')
