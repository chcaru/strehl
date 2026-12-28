import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
import json, pathlib, re
B = pathlib.Path('G:/strehl-work/tb3-window/store3/beetle'); print(sorted(p.name for p in B.iterdir()))
def show(v, p=''):
    if isinstance(v, dict):
        for k, x in v.items(): show(x, p + '/' + k)
    elif isinstance(v, list): print(p, 'list', len(v), v if len(v) < 5 and not re.search(r'[\\/]', str(v)) else '')
    else: print(p, v if not re.search(r'[\\/]|\d{8}', str(v)) or re.fullmatch('[0-9a-f]{40,64}', str(v)) else '(hidden)')
for n in ('window.json', 'finish.json'):
    f = B / n
    if f.is_file(): print('==', n); show(json.loads(f.read_text('utf-8')))
F = pathlib.Path('G:/strehl-work/qf-pitcard/whole/beetle-cure'); 
for l in (F / 'render.log').read_text('utf-8', errors='replace').splitlines():
    if re.match(r'gpu fold|optical restore|\s+[RGB]: cutoff|detail  |strehl 0|highlight|glint|pits|pit ', l, re.I) and not re.search(r'[A-Z]:[\\/]', l): print(l[:220])
