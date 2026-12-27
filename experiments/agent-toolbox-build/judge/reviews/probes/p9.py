import json, re, pathlib, sys
import bench; J = sys.modules['bench.judge']
from names import gather
R = pathlib.Path('G:/strehl-work/tb-review-judge/d')
g = [n for n in gather() if len(n) > 5 and n not in ('master.tiff',)]
for k in ('k1','k2','k3','k4'):
    for f in ('record.json','answers.json','deck.json'):
        t = (R/k/f).read_text('utf-8')
        print(k, f, 'names', sum(n.lower() in t.lower() for n in g), 'paths', len(re.findall(r'[A-Za-z]:[\\/]|\\\\|/Users/', t)), 'days or clock', len(re.findall(r'20\d\d-\d\d|\d\d:\d\d', t)))
    p = re.sub(r'base64,[A-Za-z0-9+/=]+', '', (R/k/'page.html').read_text('utf-8')); print(k, 'page', sum(n.lower() in p.lower() for n in g if '-' in n or re.search(r'\d', n)))
