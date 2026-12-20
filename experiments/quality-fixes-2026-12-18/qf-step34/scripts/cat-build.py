"""qf-step34: a scratch catalogue for a headless test desktop, holding one subject and one stack per arm, each with
one run: the arm's command-line render folder (master.tiff, result.tiff, render.log). The run and stack entries are
copied from the owner's newest four-shot run in this lane's scratch copy of projects.json (its settings are the
desktop's defaults) with every path replaced; the sources list is the arm's capture folder as it stands. Beside the
catalogue: copies of the develop presets and of the export presets with every destination and file name removed,
so a test export can only go to the photograph's own folder (in scratch).

    python -I cat-build.py <projects.json copy> <presets dir> <out dir> <arm>=<capture dir>=<run dir> ...
"""
import copy
import json
import os
import pathlib
import sys

src, presets, out = sys.argv[1], pathlib.Path(sys.argv[2]), pathlib.Path(sys.argv[3])
arms = [a.split('=', 2) for a in sys.argv[4:]]
d = json.load(open(src, encoding='utf-8'))
tpl_node = [n for n in d['nodes'] if n['kind'] == 'Stack' and n['revisions']][-1]
tpl_run = next(r for r in d['runs'] if r['directory'] == tpl_node['revisions'][0])
tpl_subject = next(n for n in d['nodes'] if n['kind'] == 'Subject')
out.mkdir(parents=True, exist_ok=True)


def lp(p):
    return '\\\\?\\' + str(pathlib.Path(p)).replace('/', '\\')


nodes = [{'id': 1, 'parent': None, 'name': 'qf-step34', 'kind': 'Project', 'notes': '', 'expanded': True,
          'stack': None, 'revisions': []}]
runs = []
nid = 2
for name, cap, run in arms:
    cap, run = pathlib.Path(cap), pathlib.Path(run)
    sources = [{'path': lp(p), 'bytes': p.stat().st_size, 'modified_ns': p.stat().st_mtime_ns}
               for p in sorted(cap.glob('frame-*.ARW.straw'))]
    subj = copy.deepcopy(tpl_subject)
    subj.update(id=nid, parent=1, name=name, revisions=[])
    st = copy.deepcopy(tpl_node)
    st.update(id=nid + 1, parent=nid, name=cap.name, revisions=[lp(run)])
    st['stack']['source'] = lp(cap)
    st['stack']['sources'] = sources
    r = copy.deepcopy(tpl_run)
    r.update(directory=lp(run), source=lp(cap), output=lp(run / 'result.tiff'), log=lp(run / 'render.log'),
             label=cap.name, frames=len(sources), sources=sources, pinned=False)
    nodes += [subj, st]
    runs.append(r)
    nid += 2
cat = {'format': d['format'], 'layout': d['layout'], 'runs': runs, 'nodes': nodes, 'selected': nodes[-1]['id'],
       'photo_versions': [], 'photo_exports': [], 'export_directories': {}, 'next_node_id': nid}
(out / 'c.projects.json').write_text(json.dumps(cat), encoding='utf-8')
(out / 'develop-presets.json').write_text((presets / 'develop-presets.json').read_text(encoding='utf-8'), encoding='utf-8')
ex = json.loads((presets / 'export-presets.json').read_text(encoding='utf-8'))
ex['destinations'] = {}
ex['names'] = {}
(out / 'export-presets.json').write_text(json.dumps(ex), encoding='utf-8')
print('catalogue', out / 'c.projects.json', [(n['id'], n['kind'], n['name']) for n in nodes])
print('template run', tpl_run['directory'][-40:], 'settings', json.dumps(tpl_run['settings']))
print('export presets', [(p['name'], p['enabled']) for p in ex['presets']], 'destinations', ex['destinations'])
