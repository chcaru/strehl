"""qf-restack: a minimal scratch catalog holding copies of chosen runs (for a test instance only). From a scratch
copy of the owner's projects.json: the runs whose directory names are given, their stack nodes and the nodes'
ancestors; every path of those runs rewritten to the copied folder under <copies dir>; no photo versions or
exports.

    python -I mincatalog.py <projects.json copy> <copies dir> <out catalog> <run dir name> [...]
"""
import json
import pathlib
import sys

src, copies, out = sys.argv[1], pathlib.Path(sys.argv[2]), pathlib.Path(sys.argv[3])
names = sys.argv[4:]
d = json.load(open(src, encoding='utf-8'))


def moved(p):
    for n in names:
        if n in p:
            tail = p.split(n, 1)[1]
            return '\\\\?\\' + str(copies / n) + tail
    return p


runs = [r for r in d['runs'] if any(n in r['directory'] for n in names)]
for r in runs:
    for k in ('directory', 'output', 'log'):
        r[k] = moved(r[k])
byid = {n['id']: n for n in d['nodes']}
keep = {}
for n in d['nodes']:
    revs = n.get('revisions') or []
    if any(any(x in rv for x in names) for rv in revs):
        n['revisions'] = [moved(rv) for rv in revs if any(x in rv for x in names)]
        cur = n
        while cur is not None:
            keep[cur['id']] = cur
            cur = byid.get(cur['parent'])
nodes = [keep[i] for i in sorted(keep)]
for n in nodes:
    if n['id'] not in [m['id'] for m in nodes if m.get('revisions')]:
        n['revisions'] = n.get('revisions') if any(x in str(n.get('revisions')) for x in names) else []
cat = {'format': d['format'], 'layout': d['layout'], 'runs': runs, 'nodes': nodes,
       'selected': nodes[-1]['id'], 'photo_versions': [], 'photo_exports': [], 'export_directories': {},
       'next_node_id': d['next_node_id']}
out.write_text(json.dumps(cat), encoding='utf-8')
print('catalog', out, 'runs', [r['directory'] for r in runs], 'nodes', [(n['id'], n['kind'], n['name']) for n in nodes])
