"""The six refused rows by their words, folder names and seconds aside: python -B cmp.py"""
import json, re
O = 'G:/strehl-work/tb-review-engine-recipe/out/'
a, b, c, d = (json.load(open(O + t + '.json')) for t in ('main3', 'new3', 'main', 'main2'))
c |= {k: v for k, v in d.items() if k not in c}
def bare(v): return re.sub(r'\d+\.\d s|finish-\w+|\d+ ms', '~', v[2][v[2].find('Error'):]) if v[0] == 'REFUSED' else v[:2]
print('pictures', sum(v[0] != 'REFUSED' for v in a.values()), 'refused', sum(v[0] == 'REFUSED' for v in a.values()), '| all the same:', all(bare(a[k]) == bare(b[k]) for k in a), '| pictures as in the first look:', all(bare(a[k]) == bare(c[k]) for k in a if k in c and a[k][0] != 'REFUSED'), sum(k in c for k in a))
for k in a:
    if a[k][0] == 'REFUSED': print(k, bare(a[k])[:150])
