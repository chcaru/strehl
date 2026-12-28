"""Under what were the kept windows filled, and under what was the chosen master rendered? No folder is printed."""
from base import *
import re
for n in SCARAB:
    w = window(KEPT / n); s = (w.about.get('switches') or {}); print(n, 'recipe', w.recipe, 'switches', {k: v for k, v in s.items() if not re.search(r'[\\/]', str(v))})
r = pathlib.Path('G:/strehl-work/qf-pitcard/whole/scarab-unset'); j = json.loads((r / 'run.json').read_text())
def walk(o, at=''):
    for k, v in (o.items() if isinstance(o, dict) else []):
        if isinstance(v, dict): walk(v, at + k + '.')
        elif re.match(r'STREHL_', k) and not re.search(r'[\\/]', str(v)): print('  run', k, v)
walk(j); print(' run keys', list(j))
t = (r / 'live.strehl').read_bytes()[:0]
for l in open(r / 'render.log', encoding='utf-8', errors='replace'):
    if re.search(r'STREHL_[A-Z_]+=', l) and not re.search(r'[\\/]', l): print('  log', l.strip()[:300]); break
