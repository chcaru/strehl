"""Has each row of the cards a run behind it?  python -B rows.py SRC FINAL"""
import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
import importlib, json, pathlib
SRC, F = map(pathlib.Path, sys.argv[1:3])
sys.path.insert(0, str(SRC / 'scripts')); importlib.import_module('bench'); S = sys.modules['bench.studies']
runs = [(p.parent.name, json.loads(p.read_text('utf-8'))) for p in F.rglob('made.json')]
n = bad = 0
for s in S.every():
    for r in s.card.get('ran', []):
        n += 1
        some = [(d, m) for d, m in runs if m.get('study') == s.name and r['subject'].replace(' ', '-').lower() in d.lower()]
        ok = [d for d, m in some if m.get('text') == r.get('text')]
        mem = [m['numbers'].get('memory_gb') for d, m in some]
        flags = ('' if r.get('text') == s.mark else 'ROW OF AN OLDER TEXT ') + ('' if ok else 'NO RUN OF THIS TEXT KEPT ') + ('' if r.get('memory') in mem else f'memory {r.get("memory")} against {mem}')
        bad += bool(flags)
        if flags: print(s.name, '|', r['subject'], r['result'], '|', flags, [d for d, m in some])
print(n, 'rows,', bad, 'with a word on them;', len(runs), 'runs kept')
