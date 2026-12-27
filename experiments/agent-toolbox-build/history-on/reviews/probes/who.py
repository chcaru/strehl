"""An agent's slider goes in while a line is damaged. Whose step is it after the shutting out?"""
from kit import *
d = sorted((R / 'tmp').glob('shot-*'))[-1]; e = d / 'p/result.strehl-edits.json'
g = model(HEAD, e, d / 'st', 'shut out', True); say('shut out', g.get('shut_out') or g)
for l in (d / 'p/result.strehl-history.jsonl').read_text('utf-8').splitlines()[-2:]: o = json.loads(l); say('  line', {k: o.get(k) for k in ('n', 'do', 'by', 'why', 'name', 'changes')})
