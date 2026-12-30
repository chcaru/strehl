import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
import json, re, ast
t=open('C:/strehl-scratch/impl/wt/tb-retouch/experiments/agent-toolbox-build/outline/second.py',encoding='utf-8').read(); i=t.index('WINDOWS = '); W=ast.literal_eval(t[i+10:t.index('}}',i)+2])
for n in W:
    R=json.load(open(f'G:/strehl-work/tb-review-outline/probes/line1-{n}-master.json'))
    I=[r for r in R if any(x<=r['x']<x+w and y<=r['y']<y+h for x,y,w,h in W[n].values())]
    print(n, 'pieces', len(R), 'unnamed', sum(not r['named'] for r in R), 'in windows', len(I), 'unnamed there', sum(not r['named'] for r in I), W[n])
