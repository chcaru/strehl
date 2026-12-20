"""qf-restack: the green-gold scarab's node id in the scratch copy of the catalogue. Reads only."""
import json
import pathlib

cat = json.loads(pathlib.Path(r'C:\strehl-scratch\impl\qf-restack\live\state-before3\projects.json').read_text(
    encoding='utf-8'))
print('top keys', list(cat)[:20])
for key in ('projects', 'nodes', 'stacks'):
    for n in cat.get(key, []) if isinstance(cat.get(key), list) else []:
        s = json.dumps(n)
        if 'stack-1796516720085-650' in s or 'strehl-1796517716087-30520' in s:
            print(key, {k: v for k, v in n.items() if not isinstance(v, (list, dict))})
