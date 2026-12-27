import sys, pathlib, os
from bench import judge
R = pathlib.Path('G:/strehl-work/tb-review-judge')
for k in sys.argv[1:]:
    d = judge(R/'d'/k)
    if not d.filed: d.read((R/'r'/('r'+k[1])/'answers.txt').read_text('utf-8'), by='a fresh reader who had the page only')
    print('=====', k); print(repr(d.counts)[:3800])
