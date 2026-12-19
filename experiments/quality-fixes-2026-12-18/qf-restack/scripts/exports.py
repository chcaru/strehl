"""qf-restack: list the owner's exports from a scratch copy of projects.json, with the run, capture and recipe.

    python -I exports.py <projects.json>
"""
import datetime
import json
import os
import sys

d = json.load(open(sys.argv[1], encoding='utf-8'))
runs = {r['output']: r for r in d['runs']}
runs_by_dir = {r['directory']: r for r in d['runs']}
versions = {v['id']: v for v in d['photo_versions']}


def ts(t):
    return datetime.datetime.fromtimestamp(t).strftime('%Y-%m-%d %H:%M')


for e in d['photo_exports']:
    v = versions.get(e['version'], {})
    owner = v.get('owner', {})
    run = runs.get(owner.get('output')) or runs_by_dir.get(owner.get('run'))
    on_disk = os.path.exists(e['path'])
    print('EXPORT', ts(e['created']), e['path'], 'bytes', e.get('bytes'), 'on_disk', on_disk)
    print('   settings', json.dumps(e['settings'], sort_keys=True))
    print('   other keys', sorted(k for k in e if k not in ('settings',)))
    print('   version', e['version'], 'name', v.get('name'), 'created', ts(v['created']) if v else None)
    print('   owner', json.dumps(owner))
    if v:
        print('   photo', v['photo'].get('canonical_path'), v['photo'].get('dimensions'), v['photo'].get('sha256')[:12])
        print('   version other keys', sorted(k for k in v if k not in ('photo', 'decoded_source', 'owner')))
    if run:
        print('   run', run['directory'], 'source', run['source'], 'created', ts(run['created']), 'frames', run['frames'])
        print('   run settings', json.dumps(run['settings'], sort_keys=True), 'exposure', run.get('exposure'),
              'gate', run.get('gate'), 'imported', run.get('imported'))
