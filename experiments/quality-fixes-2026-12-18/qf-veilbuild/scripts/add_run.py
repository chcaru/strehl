"""qf-veilbuild: add one run folder to the scratch catalogue that build_catalog.py made (stage C, 2026-12-20: v6's
open failed with "cannot find the file" because v6 was never in the catalogue, so the desktop tried to import the
folder as a CLI session). The new run is a copy of the `cured` run's record with its paths rewritten, and its folder
is added to the same stack node's revisions. Only the scratch catalogue is written.

    python -I add_run.py <cat dir>\\projects.json <runs dir> <name>
"""
import copy
import json
import pathlib
import sys
import time

cat_path, runs, name = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2]), sys.argv[3]


def lp(p):
    return '\\\\?\\' + str(p)


d = json.loads(cat_path.read_text(encoding='utf-8'))
src = lp(runs / 'cured')
new = lp(runs / name)
if any(r['directory'] == new for r in d['runs']):
    sys.exit('already present: %s' % new)
r = copy.deepcopy(next(r for r in d['runs'] if r['directory'] == src))
r.update(directory=new, output=lp(runs / name / 'result.tiff'), log=lp(runs / name / 'render.log'),
         created=int(time.time()))
d['runs'].append(r)
nodes = [n for n in d['nodes'] if src in (n.get('revisions') or [])]
assert len(nodes) == 1, len(nodes)
nodes[0]['revisions'].append(new)
cat_path.write_text(json.dumps(d), encoding='utf-8')
print('added', new, 'to node', nodes[0]['id'], 'revisions', len(nodes[0]['revisions']), 'runs', len(d['runs']))
