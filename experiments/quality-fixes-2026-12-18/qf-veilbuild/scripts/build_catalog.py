"""qf-veilseam, step 2: a scratch catalogue for a headless test desktop holding three runs of the close-up
(today, cured-plain, cured), each a folder under <runs dir> with its own master.tiff.

    python -I build_catalog.py <owner projects.json copy> <owner export-presets.json copy>
                               <owner develop-presets.json copy> <runs dir> <capture dir> <cat dir>

The close-up (stack-1797591159745-115392) is not in the owner's catalogue, so its records are made from the shape
of an existing record (the glitter weevil's run strehl-1797683000194-2892-1 and its stack node 68 with ancestors):
directory, output, log, source, label, frames and sources rewritten to the close-up and the scratch runs; the
nodes renamed "veilseam close-up" so no export can take the owner's subject names. The presets are the owner's,
copied beside the catalogue; from export-presets.json the per-subject "destinations" and per-file "names" are
dropped (they name the owner's folders; the exports must land in scratch). Nothing else is changed.
"""
import copy
import json
import os
import pathlib
import sys
import time

src, exp_src, dev_src, runs, capture, catdir = sys.argv[1:7]
runs, capture, catdir = pathlib.Path(runs), pathlib.Path(capture), pathlib.Path(catdir)
TEMPLATE = 'strehl-1797683000194-2892-1'
NAMES = ['today', 'cured-plain', 'cured']
d = json.load(open(src, encoding='utf-8'))
run_t = next(r for r in d['runs'] if TEMPLATE in r['directory'])
node_t = next(n for n in d['nodes'] if any(TEMPLATE in rv for rv in (n.get('revisions') or [])))
byid = {n['id']: n for n in d['nodes']}
chain = []
cur = byid.get(node_t['parent'])
while cur is not None:
    chain.append(copy.deepcopy(cur))
    cur = byid.get(cur['parent'])


def lp(p):
    return '\\\\?\\' + str(p)


raws = sorted(p for p in capture.iterdir() if p.is_file() and ('.ARW' in p.name or '.arw' in p.name))
sources = [{'path': lp(p), 'bytes': p.stat().st_size, 'modified_ns': p.stat().st_mtime_ns} for p in raws]
new_runs = []
for i, name in enumerate(NAMES):
    r = copy.deepcopy(run_t)
    folder = runs / name
    r.update(directory=lp(folder), output=lp(folder / 'result.tiff'), log=lp(folder / 'render.log'),
             source=lp(capture), label=capture.name, created=int(time.time()) + i, frames=len(raws),
             sources=sources)
    new_runs.append(r)
node = copy.deepcopy(node_t)
st = json.loads(node['stack']) if isinstance(node['stack'], str) else node['stack']
st['source'] = lp(capture)
st['sources'] = sources
node['stack'] = json.dumps(st) if isinstance(node_t['stack'], str) else st
node['name'] = 'veilseam close-up ' + capture.name
node['notes'] = ''
node['revisions'] = [lp(runs / n) for n in NAMES]
for c in chain:
    c['name'] = 'veilseam close-up'
    c['revisions'] = []
    for k in ('notes',):
        if k in c:
            c[k] = ''
nodes = sorted(chain + [node], key=lambda n: n['id'])
cat = {'format': d['format'], 'layout': d['layout'], 'runs': new_runs, 'nodes': nodes, 'selected': node['id'],
       'photo_versions': [], 'photo_exports': [], 'export_directories': {}, 'next_node_id': d['next_node_id']}
catdir.mkdir(parents=True, exist_ok=True)
(catdir / 'projects.json').write_text(json.dumps(cat), encoding='utf-8')
ex = json.load(open(exp_src, encoding='utf-8'))
ex.pop('destinations', None)
ex.pop('names', None)
(catdir / 'export-presets.json').write_text(json.dumps(ex, indent=2), encoding='utf-8')
(catdir / 'develop-presets.json').write_bytes(open(dev_src, 'rb').read())
print('catalogue', catdir / 'projects.json', 'runs', [r['directory'] for r in new_runs], 'raws', len(raws),
      'nodes', [(n['id'], n['kind'], n['name'], n['parent']) for n in nodes], 'stack node', node['id'])
print('subject-meta keys of chain', [sorted(c.keys()) for c in chain])
