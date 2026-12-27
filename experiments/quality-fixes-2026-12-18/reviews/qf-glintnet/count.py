import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
import json; sys.path.insert(0, r'C:\strehl-scratch\impl\wt\qf-review-glintnet\scripts')
from bench import *
folder,ans,by=sys.argv[1:4]
d=judge(folder); a={int(k):v for k,v in json.load(open(ans)).items()}
r=d.read(a,by=by,before=0); print(r)
c=judge(folder).counts
print('TABLE',c.table); print('CHECKS',c.checks,'PASSED',c.passed,'CHANCE',c.chance,'COVERED',c.covered); print('NUMBERS',c.numbers)
for row in c.rows: print(row)
