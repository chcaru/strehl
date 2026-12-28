"""Which kept windows are of the same stack as the newest merge of the black jewel beetle? Prints no folder name of a capture."""
import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
import json, pathlib, re, hashlib
W = pathlib.Path('G:/strehl-work'); h = lambda s: hashlib.sha256(str(s).casefold().replace('/', '\\').rstrip('\\').encode()).hexdigest()[:8]
def strings(v):
    if isinstance(v, dict):
        for x in v.values(): yield from strings(x)
    elif isinstance(v, list):
        for x in v: yield from strings(x)
    elif isinstance(v, str): yield v
def tell(j): return {k: (type(v).__name__ if isinstance(v, (dict, list)) else (v if not re.search(r'[\\/]', str(v)) and k not in ('label', 'name') else 'path ' + h(v))) for k, v in j.items()}
for d in ('second-cure', 'second-cure3', 'second-unset', 'second-untied', 'second-cure-guard', 'second-crossed-cure3', 'beetle-cure', 'scarab-cure3'):
    f = W / 'qf-pitcard/whole' / d; j = json.loads((f / 'run.json').read_text('utf-8')); print(d, tell(j), [p.name for p in f.iterdir()], {k: v if not re.search(r'[\\/]', str(v)) else 'path' for k, v in j.get('set', {}).items()})
print()
import os
for top in sorted(W.iterdir()):
    for f in list(top.glob('window.json')) + list(top.glob('*/window.json')) + list(top.glob('*/*/window.json')) + list(top.glob('*/*/*/window.json')):
        try: j = json.loads(f.read_text('utf-8'))
        except Exception: continue
        print(f.parent.relative_to(W) if not re.search(r'\d{8}', str(f.parent)) else top.name + '/…', 'grid', j.get('grid'), 'rect', j.get('rect'), 'paths', sorted({h(s) for s in strings(j) if re.match(r'[A-Za-z]:[\\/]', s)})[:5], 'planes', len(j.get('planes', [])) if isinstance(j.get('planes'), list) else j.get('planes'))
