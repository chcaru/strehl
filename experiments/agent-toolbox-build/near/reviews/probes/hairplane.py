import json, numpy as np
g=json.load(open('G:/strehl-work/tb-review-near/out/lot-1.json'))['places']
for k,p in enumerate(g):
    if 1675<=p[0]<=1750 and 3440<=p[1]<=3510: print(k,p)
print([ (k,p) for k,p in enumerate(json.load(open('G:/strehl-work/tb-review-near/out/lot-1.json'))['places'][:0])])
