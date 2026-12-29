"""Ask every question of a tab-separated set of one tree's search, as a user types it, and keep what is printed."""
import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
sys.path.pop(0)
import contextlib, io, json, runpy
root, out, sets = sys.argv[1], sys.argv[2], sys.argv[3:]
sys.path.insert(0, root + '/scripts/bench')
rows = []
for s in sets:
    for line in open(s, encoding='utf-8'):
        q, right, *more = line.rstrip('\n').split('\t')
        b = io.StringIO()
        sys.argv = [root + '/scripts/bench', q]
        with contextlib.redirect_stdout(b), contextlib.redirect_stderr(b):
            try: runpy.run_path(root + '/scripts/bench', run_name='__main__')
            except SystemExit as e: print('exit', e.code)
        rows.append(dict(q=q, right=right, more=more, said=b.getvalue()))
json.dump(rows, open(out, 'w', encoding='utf-8'), indent=1)
print(len(rows))
